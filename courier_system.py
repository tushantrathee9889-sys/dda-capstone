"""
Intelligent Courier Planning System (DAA Capstone Project)
Author  : Tushant Rahtee
Roll No : 2501660047

Features & Engineering Safeguards:
  1. Dynamic Input Support: Load from JSON file (--json) or Interactive CLI (--interactive).
  2. Strict Graph & Parcel Validation: Rejects negative/zero/NaN/infinite edge weights,
     self-loops, and invalid parcel parameters so Dijkstra's preconditions always hold.
  3. Deadline-Aware 0/1 Knapsack DP: Combines base priority value with an explicit deadline
     urgency bonus (effective_score = priority_value + round(urgency_scale / deadline))
     so urgent short-deadline parcels are properly prioritized during packing.
  4. Unreachable Destination Detection: Explicitly detects disconnected or missing delivery
     nodes in Dijkstra and Nearest-Neighbor TSP; prevents infinity (inf) route lengths and
     reports clear error diagnostics.
  5. Post-Routing Deadline Feasibility Audit: Verifies estimated arrival time (ETA) against
     each loaded parcel's deadline along the constructed route.
"""

import argparse
import heapq
import json
import math
import os
from dataclasses import dataclass
from typing import Dict, List, Tuple


DEFAULT_URGENCY_SCALE = 60


class UnreachableLocationError(Exception):
    """Raised when one or more delivery destinations cannot be reached from the depot."""


# =============================================================================
# PHASE 1: PROBLEM DESIGN, VALIDATION & DATA STRUCTURES
# =============================================================================

@dataclass
class Parcel:
    """Represents a single courier parcel with validated delivery constraints."""
    parcel_id: str
    destination: str
    weight: int          # Weight in kg (strictly positive integer for DP indexing)
    priority_value: int  # Base business priority / revenue score (>= 0)
    deadline: int        # Delivery deadline in hours (strictly positive integer)

    def __post_init__(self) -> None:
        if not isinstance(self.parcel_id, str) or not self.parcel_id.strip():
            raise ValueError("Parcel ID must be a non-empty string.")
        if not isinstance(self.destination, str) or not self.destination.strip():
            raise ValueError(f"Parcel {self.parcel_id}: destination must be a non-empty string.")
        if isinstance(self.weight, bool) or not isinstance(self.weight, int) or self.weight <= 0:
            raise ValueError(f"Parcel {self.parcel_id}: weight must be a positive integer (got {self.weight}).")
        if isinstance(self.priority_value, bool) or not isinstance(self.priority_value, int) or self.priority_value < 0:
            raise ValueError(
                f"Parcel {self.parcel_id}: priority_value must be a non-negative integer (got {self.priority_value})."
            )
        if isinstance(self.deadline, bool) or not isinstance(self.deadline, int) or self.deadline <= 0:
            raise ValueError(
                f"Parcel {self.parcel_id}: deadline must be a positive integer in hours (got {self.deadline})."
            )

    def urgency_bonus(self, urgency_scale: int = DEFAULT_URGENCY_SCALE) -> int:
        """Computes deadline urgency bonus inversely proportional to deadline hours."""
        return int(round(urgency_scale / self.deadline))

    def effective_priority(self, urgency_scale: int = DEFAULT_URGENCY_SCALE) -> int:
        """
        Combined score used by 0/1 Knapsack DP:
            effective_priority = priority_value + round(urgency_scale / deadline)
        Ensures urgent short-deadline parcels (e.g., 1-hour deadline) receive
        strong priority over distant-deadline parcels (e.g., 8-hour deadline).
        """
        return self.priority_value + self.urgency_bonus(urgency_scale)


class DeliveryGraph:
    """Undirected weighted graph represented as an adjacency list with strict validation."""

    def __init__(self) -> None:
        self.adj: Dict[str, List[Tuple[str, float]]] = {}

    def add_node(self, node: str) -> None:
        """Registers a node explicitly (useful even for isolated/disconnected locations)."""
        if not isinstance(node, str) or not node.strip():
            raise ValueError("Node name must be a non-empty string.")
        self.adj.setdefault(node.strip(), [])

    def add_edge(self, u: str, v: str, distance: float) -> None:
        """
        Adds a bidirectional road connection between two delivery points.
        Strictly validates inputs to guarantee Dijkstra's non-negative weight precondition.
        """
        if not isinstance(u, str) or not u.strip() or not isinstance(v, str) or not v.strip():
            raise ValueError("Node names must be non-empty strings.")
        u, v = u.strip(), v.strip()
        if u == v:
            raise ValueError(f"Self-loop detected for node '{u}'. Road edges must connect two distinct locations.")
        if isinstance(distance, bool) or not isinstance(distance, (int, float)):
            raise ValueError(f"Invalid distance type for edge ({u}, {v}): expected a numeric value.")
        dist_val = float(distance)
        if not math.isfinite(dist_val):
            raise ValueError(f"Invalid distance for edge ({u}, {v}): distance must be a finite number.")
        if dist_val <= 0:
            raise ValueError(
                f"Invalid distance {dist_val} km for edge ({u}, {v}). "
                "Distances must be strictly positive (> 0); Dijkstra's algorithm is unreliable with negative weights."
            )

        self.adj.setdefault(u, []).append((v, dist_val))
        self.adj.setdefault(v, []).append((u, dist_val))

    def has_node(self, node: str) -> bool:
        return node in self.adj

    def get_nodes(self) -> List[str]:
        return list(self.adj.keys())

    def display(self) -> None:
        print("Graph Representation (Adjacency List):")
        for node, neighbors in self.adj.items():
            if neighbors:
                formatted = ", ".join(f"{nbr} ({dist:g} km)" for nbr, dist in neighbors)
            else:
                formatted = "(No outgoing road connections — isolated node)"
            print(f"  {node:12s} -> {formatted}")


# =============================================================================
# INPUT LOADERS: JSON FILE, INTERACTIVE USER INPUT, AND DEFAULT FALLBACK
# =============================================================================

def load_dataset_from_json(
    filepath: str,
) -> Tuple[List[Parcel], DeliveryGraph, int, str, int, float, float]:
    """Loads and validates parcels, graph edges, depot, and van capacity from a JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    depot = str(data.get("depot", "Warehouse")).strip()
    van_capacity = int(data["van_capacity"])
    if van_capacity <= 0:
        raise ValueError(f"van_capacity must be positive (got {van_capacity}).")
    urgency_scale = int(data.get("urgency_scale", DEFAULT_URGENCY_SCALE))
    avg_speed_kmph = float(data.get("avg_speed_kmph", 15.0))
    service_time_hours = float(data.get("service_time_hours", 0.25))

    parcels = [
        Parcel(
            parcel_id=str(item["parcel_id"]),
            destination=str(item["destination"]),
            weight=int(item["weight"]),
            priority_value=int(item["priority_value"]),
            deadline=int(item["deadline"]),
        )
        for item in data["parcels"]
    ]

    graph = DeliveryGraph()
    for node in data.get("isolated_nodes", []):
        graph.add_node(str(node))
    for edge in data["edges"]:
        u, v, dist = edge
        graph.add_edge(str(u), str(v), float(dist))

    return parcels, graph, van_capacity, depot, urgency_scale, avg_speed_kmph, service_time_hours


def _prompt_int(prompt: str, min_val: int = 1) -> int:
    while True:
        try:
            val = int(input(prompt).strip())
            if val < min_val:
                print(f"  Please enter an integer >= {min_val}.")
                continue
            return val
        except ValueError:
            print("  Invalid input. Please enter a valid integer.")


def load_dataset_from_user_input() -> Tuple[List[Parcel], DeliveryGraph, int, str, int, float, float]:
    """Collects parcels, van capacity, and road graph interactively from the user."""
    print("\n--- INTERACTIVE COURIER DATASET ENTRY ---")
    depot = input("Enter Depot / Warehouse node name [default: Warehouse]: ").strip() or "Warehouse"
    van_capacity = _prompt_int("Enter Delivery Van Capacity (kg): ", min_val=1)

    num_edges = _prompt_int("Enter number of road connections (edges): ", min_val=1)
    graph = DeliveryGraph()
    print("Enter each road edge as: <Node1> <Node2> <Distance_km> (e.g., Warehouse Sector_A 4)")
    for i in range(1, num_edges + 1):
        while True:
            raw = input(f"  Edge {i}: ").strip().split()
            if len(raw) == 3:
                try:
                    u, v, dist = raw[0], raw[1], float(raw[2])
                    graph.add_edge(u, v, dist)
                    break
                except ValueError as exc:
                    print(f"  Rejected: {exc}")
                    continue
            print("  Invalid format. Use: Node1 Node2 Distance (e.g., Warehouse Sector_A 4)")

    num_parcels = _prompt_int("\nEnter number of parcels: ", min_val=1)
    parcels: List[Parcel] = []
    valid_nodes = sorted(graph.get_nodes())
    print(f"Available graph nodes: {', '.join(valid_nodes)}")
    for i in range(1, num_parcels + 1):
        print(f"Parcel {i}:")
        pid = input(f"  Parcel ID [default: P{i}]: ").strip() or f"P{i}"
        dest = input("  Destination node: ").strip()
        wt = _prompt_int("  Weight (kg): ", min_val=1)
        val = _prompt_int("  Base Priority Value: ", min_val=0)
        dl = _prompt_int("  Deadline (hours): ", min_val=1)
        parcels.append(Parcel(pid, dest, wt, val, dl))

    return parcels, graph, van_capacity, depot, DEFAULT_URGENCY_SCALE, 15.0, 0.25


def build_sample_dataset() -> Tuple[List[Parcel], DeliveryGraph, int, str, int, float, float]:
    """Loads sample_data.json if present; otherwise uses validated built-in data."""
    default_json = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data.json")
    if os.path.exists(default_json):
        return load_dataset_from_json(default_json)

    parcels = [
        Parcel("P1", "Sector_A", weight=4, priority_value=45, deadline=2),
        Parcel("P2", "Sector_B", weight=3, priority_value=35, deadline=1),
        Parcel("P3", "Sector_C", weight=5, priority_value=60, deadline=3),
        Parcel("P4", "Sector_D", weight=2, priority_value=30, deadline=1),
        Parcel("P5", "Sector_E", weight=4, priority_value=50, deadline=2),
        Parcel("P6", "Sector_F", weight=6, priority_value=55, deadline=8),
        Parcel("P7", "Sector_B", weight=1, priority_value=20, deadline=2),
    ]
    graph = DeliveryGraph()
    for u, v, d in [
        ("Warehouse", "Sector_A", 4),
        ("Warehouse", "Sector_B", 2),
        ("Warehouse", "Sector_D", 6),
        ("Sector_A", "Sector_B", 3),
        ("Sector_A", "Sector_C", 5),
        ("Sector_B", "Sector_C", 4),
        ("Sector_B", "Sector_D", 3),
        ("Sector_C", "Sector_E", 2),
        ("Sector_D", "Sector_E", 4),
        ("Sector_D", "Sector_F", 5),
        ("Sector_E", "Sector_F", 3),
    ]:
        graph.add_edge(u, v, d)
    return parcels, graph, 12, "Warehouse", DEFAULT_URGENCY_SCALE, 15.0, 0.25


# =============================================================================
# PHASE 2: PACKAGE PRIORITIZATION (MERGE SORT) & DEADLINE-AWARE 0/1 KNAPSACK DP
# =============================================================================

def merge_sort_parcels(
    parcels: List[Parcel], urgency_scale: int = DEFAULT_URGENCY_SCALE
) -> List[Parcel]:
    """
    Sorts parcels using Merge Sort in O(n log n) worst-case time.
    Primary key  : deadline ascending (earliest deadline first)
    Secondary key: effective_priority descending (higher deadline-weighted value first)
    """
    if len(parcels) <= 1:
        return parcels

    mid = len(parcels) // 2
    left_half = merge_sort_parcels(parcels[:mid], urgency_scale)
    right_half = merge_sort_parcels(parcels[mid:], urgency_scale)
    return _merge(left_half, right_half, urgency_scale)


def _merge(left: List[Parcel], right: List[Parcel], urgency_scale: int) -> List[Parcel]:
    merged: List[Parcel] = []
    i = j = 0

    while i < len(left) and j < len(right):
        if (left[i].deadline < right[j].deadline) or (
            left[i].deadline == right[j].deadline
            and left[i].effective_priority(urgency_scale) >= right[j].effective_priority(urgency_scale)
        ):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def knapsack_packing_dp(
    parcels: List[Parcel],
    capacity: int,
    urgency_scale: int = DEFAULT_URGENCY_SCALE,
    use_deadline_urgency: bool = True,
) -> Tuple[int, List[Parcel], List[List[int]]]:
    """
    Solves the Deadline-Aware 0/1 Knapsack problem using Bottom-Up Dynamic Programming.
    Time Complexity : O(n * W)
    Space Complexity: O(n * W)

    When `use_deadline_urgency=True` (default), each parcel's optimization value is:
        effective_priority = priority_value + round(urgency_scale / deadline)
    This ensures urgent short-deadline parcels (e.g., 1h) are strongly favored
    over late-deadline parcels (e.g., 8h) instead of being dropped by raw priority alone.
    """
    if capacity < 0:
        raise ValueError(f"Capacity cannot be negative (got {capacity}).")

    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        p = parcels[i - 1]
        score = p.effective_priority(urgency_scale) if use_deadline_urgency else p.priority_value
        for w in range(capacity + 1):
            if p.weight <= w:
                include = score + dp[i - 1][w - p.weight]
                exclude = dp[i - 1][w]
                dp[i][w] = max(include, exclude)
            else:
                dp[i][w] = dp[i - 1][w]

    selected_parcels: List[Parcel] = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen = parcels[i - 1]
            selected_parcels.append(chosen)
            w -= chosen.weight

    selected_parcels.reverse()
    return dp[n][capacity], selected_parcels, dp


def print_dp_table(parcels: List[Parcel], dp: List[List[int]], capacity: int) -> None:
    """Prints the 0/1 Knapsack DP table cleanly."""
    header = f"{'Item / Cap':<13}" + "".join(f"{w:>5}" for w in range(capacity + 1))
    print(header)
    print("-" * len(header))
    for i in range(len(parcels) + 1):
        label = "0 (None)" if i == 0 else f"{parcels[i - 1].parcel_id} (w={parcels[i - 1].weight})"
        row_str = f"{label:<13}" + "".join(f"{dp[i][w]:>5}" for w in range(capacity + 1))
        print(row_str)


# =============================================================================
# PHASE 3: ROUTE MAKER (DIJKSTRA + UNREACHABLE CHECK + NEAREST-NEIGHBOR TSP)
# =============================================================================

def dijkstra_shortest_paths(
    graph: DeliveryGraph, source: str
) -> Tuple[Dict[str, float], Dict[str, str]]:
    """
    Computes shortest path distances from `source` to all nodes in `graph`
    using Dijkstra's Algorithm with a Min-Heap priority queue.
    Time Complexity: O((V + E) log V)
    """
    if not graph.has_node(source):
        raise ValueError(f"Source location '{source}' does not exist in the delivery graph.")

    distances: Dict[str, float] = {node: math.inf for node in graph.adj}
    predecessors: Dict[str, str] = {}
    distances[source] = 0.0

    min_heap: List[Tuple[float, str]] = [(0.0, source)]

    while min_heap:
        curr_dist, u = heapq.heappop(min_heap)
        if curr_dist > distances[u]:
            continue

        for neighbor, weight in graph.adj.get(u, []):
            new_dist = curr_dist + weight
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                predecessors[neighbor] = u
                heapq.heappush(min_heap, (new_dist, neighbor))

    return distances, predecessors


def reconstruct_path(predecessors: Dict[str, str], source: str, target: str) -> List[str]:
    """Reconstructs the shortest node path from source to target (empty if unreachable)."""
    if source == target:
        return [source]
    path = []
    curr = target
    while curr in predecessors:
        path.append(curr)
        curr = predecessors[curr]
    if curr == source:
        path.append(source)
        path.reverse()
        return path
    return []


def nearest_neighbor_tsp(
    graph: DeliveryGraph,
    depot: str,
    stops: List[str],
    strict: bool = False,
) -> Tuple[
    List[str],
    float,
    Dict[str, Dict[str, float]],
    List[Tuple[str, str, float, List[str]]],
    List[str],
]:
    """
    Constructs an ordered delivery route starting and ending at `depot`
    using Nearest-Neighbor TSP approximation backed by Dijkstra shortest paths.

    Unreachable Location Safeguard:
      - Verifies that `depot` exists in the graph.
      - Checks every destination stop for missing nodes or infinite (inf) distance
        from the depot.
      - If `strict=True`, raises `UnreachableLocationError` immediately.
      - If `strict=False`, separates unreachable stops into `unreachable_stops` so
        they are NEVER included in the route with `inf` distance.
    """
    if not graph.has_node(depot):
        raise UnreachableLocationError(f"Depot '{depot}' does not exist in the delivery graph.")

    unique_stops = list(dict.fromkeys([s for s in stops if s != depot]))

    # Step 1: Run Dijkstra from depot first to detect unreachable stops
    depot_dists, depot_preds = dijkstra_shortest_paths(graph, depot)
    reachable_stops: List[str] = []
    unreachable_stops: List[str] = []

    for stop in unique_stops:
        if (not graph.has_node(stop)) or (not math.isfinite(depot_dists.get(stop, math.inf))):
            unreachable_stops.append(stop)
        else:
            reachable_stops.append(stop)

    if unreachable_stops and strict:
        raise UnreachableLocationError(
            f"Unreachable delivery location(s) from '{depot}': {', '.join(unreachable_stops)}. "
            "Verify road graph connectivity before routing."
        )

    # Step 2: Run Dijkstra from every reachable stop
    dist_matrix: Dict[str, Dict[str, float]] = {depot: depot_dists}
    pred_map: Dict[str, Dict[str, str]] = {depot: depot_preds}
    for node in reachable_stops:
        dists, preds = dijkstra_shortest_paths(graph, node)
        dist_matrix[node] = dists
        pred_map[node] = preds

    # Step 3: Nearest-Neighbor greedy traversal over reachable stops only
    unvisited = set(reachable_stops)
    current = depot
    route_sequence = [depot]
    total_distance = 0.0
    leg_details: List[Tuple[str, str, float, List[str]]] = []

    while unvisited:
        nearest_stop = min(unvisited, key=lambda s: dist_matrix[current][s])
        leg_dist = dist_matrix[current][nearest_stop]
        if not math.isfinite(leg_dist):
            raise UnreachableLocationError(
                f"Cannot travel from '{current}' to '{nearest_stop}': no valid road path exists."
            )
        leg_path = reconstruct_path(pred_map[current], current, nearest_stop)
        leg_details.append((current, nearest_stop, leg_dist, leg_path))
        total_distance += leg_dist
        route_sequence.append(nearest_stop)
        unvisited.remove(nearest_stop)
        current = nearest_stop

    # Step 4: Return to Depot (only if at least one stop was visited)
    if reachable_stops:
        return_dist = dist_matrix[current][depot]
        if not math.isfinite(return_dist):
            raise UnreachableLocationError(f"Cannot return from '{current}' to depot '{depot}'.")
        return_path = reconstruct_path(pred_map[current], current, depot)
        leg_details.append((current, depot, return_dist, return_path))
        total_distance += return_dist
        route_sequence.append(depot)

    return route_sequence, total_distance, dist_matrix, leg_details, unreachable_stops


def evaluate_deadline_feasibility(
    selected_parcels: List[Parcel],
    leg_details: List[Tuple[str, str, float, List[str]]],
    unreachable_stops: List[str],
    avg_speed_kmph: float = 15.0,
    service_time_hours: float = 0.25,
) -> List[Tuple[Parcel, float, str]]:
    """
    Post-routing deadline feasibility audit.
    Calculates estimated arrival time (ETA) for every loaded parcel along the
    TSP route and verifies whether it arrives before its deadline.
    """
    arrival_times: Dict[str, float] = {}
    elapsed_hours = 0.0

    # Exclude final return-to-depot leg for customer drop-off ETAs
    customer_legs = leg_details[:-1] if len(leg_details) > 1 else []
    for _, dst, dist_km, _ in customer_legs:
        elapsed_hours += dist_km / avg_speed_kmph
        arrival_times[dst] = elapsed_hours
        elapsed_hours += service_time_hours

    unreachable_set = set(unreachable_stops)
    audit_results: List[Tuple[Parcel, float, str]] = []
    for p in selected_parcels:
        if p.destination in unreachable_set:
            audit_results.append((p, math.inf, "UNREACHABLE (Excluded from Route)"))
        else:
            eta = arrival_times.get(p.destination, 0.0)
            status = "ON TIME" if eta <= p.deadline else "LATE (Deadline Risk)"
            audit_results.append((p, eta, status))
    return audit_results


# =============================================================================
# END-TO-END EXECUTION & CLI MENU
# =============================================================================

def run_courier_planner(
    parcels: List[Parcel],
    graph: DeliveryGraph,
    capacity: int,
    depot: str,
    urgency_scale: int = DEFAULT_URGENCY_SCALE,
    avg_speed_kmph: float = 15.0,
    service_time_hours: float = 0.25,
    source_label: str = "sample_data.json",
) -> None:
    print("=" * 78)
    print("         INTELLIGENT COURIER PLANNING SYSTEM - EXECUTION TRACE")
    print("         Student: Tushant Rahtee | Roll No: 2501660047")
    print(f"         Input Source: {source_label} | Urgency Scale: {urgency_scale}")
    print("=" * 78)

    # --- Phase 1 Output ---
    print("\n[PHASE 1] INPUT PARCELS & DELIVERY GRAPH (WITH DEADLINE URGENCY SCORING)")
    print(f"Depot: {depot} | Delivery Van Capacity: {capacity} kg")
    print(f"Effective Priority Formula: Base Priority + round({urgency_scale} / Deadline)\n")
    print(
        f"{'ID':<5} {'Dest':<10} {'Wt(kg)':<7} {'BasePri':<8} "
        f"{'Deadl(h)':<9} {'UrgBonus':<9} {'EffScore':<9}"
    )
    print("-" * 62)
    for p in parcels:
        print(
            f"{p.parcel_id:<5} {p.destination:<10} {p.weight:<7} {p.priority_value:<8} "
            f"{p.deadline:<9} +{p.urgency_bonus(urgency_scale):<8} {p.effective_priority(urgency_scale):<9}"
        )
    print()
    graph.display()

    # --- Phase 2 Output ---
    print("\n" + "=" * 78)
    print("[PHASE 2] MERGE SORT PRIORITIZATION & DEADLINE-AWARE 0/1 KNAPSACK DP")
    print("=" * 78)

    sorted_parcels = merge_sort_parcels(parcels, urgency_scale)
    print("\nSorted Parcels (by Deadline ASC, Effective Priority DESC):")
    for idx, p in enumerate(sorted_parcels, 1):
        print(
            f"  {idx}. {p.parcel_id} -> {p.destination:<10} | Deadline: {p.deadline}h "
            f"| Base: {p.priority_value:<3} | EffScore: {p.effective_priority(urgency_scale):<3} "
            f"| Weight: {p.weight} kg"
        )

    max_eff, selected_parcels, dp_table = knapsack_packing_dp(
        sorted_parcels, capacity, urgency_scale, use_deadline_urgency=True
    )
    print(f"\nDeadline-Aware 0/1 Knapsack DP Table (Capacity = {capacity} kg):")
    if capacity <= 20:
        print_dp_table(sorted_parcels, dp_table, capacity)
    else:
        print(f"  [DP table ({len(sorted_parcels)+1} x {capacity+1}) computed; omitted for brevity]")

    total_weight = sum(p.weight for p in selected_parcels)
    total_base_pri = sum(p.priority_value for p in selected_parcels)
    print("\nOptimized Packing Plan (Deadline-Aware):")
    for p in selected_parcels:
        print(
            f"  [LOADED] {p.parcel_id} | Dest: {p.destination:<10} | Wt: {p.weight} kg "
            f"| Base: {p.priority_value:<3} | EffScore: {p.effective_priority(urgency_scale):<3} "
            f"| Deadline: {p.deadline}h"
        )
    print(f"  -> Total Parcels Loaded        : {len(selected_parcels)} / {len(parcels)}")
    print(f"  -> Total Weight Used           : {total_weight} / {capacity} kg")
    print(f"  -> Max Effective Priority Score: {max_eff} (Base Priority Sum: {total_base_pri})")

    # --- Phase 3 Output ---
    print("\n" + "=" * 78)
    print("[PHASE 3] DIJKSTRA SHORTEST PATHS & NEAREST-NEIGHBOR TSP DELIVERY ROUTE")
    print("=" * 78)

    delivery_stops = [p.destination for p in selected_parcels]
    route, total_dist, dist_matrix, leg_details, unreachable_stops = nearest_neighbor_tsp(
        graph, depot, delivery_stops, strict=False
    )

    if unreachable_stops:
        print(
            f"\n[ERROR] Unreachable delivery location(s) detected from '{depot}': "
            f"{', '.join(unreachable_stops)}"
        )
        print("        These destinations have no road path from the depot and were excluded from the route.")

    print(f"\nDijkstra Shortest Distances from {depot}:")
    for node, d in sorted(dist_matrix[depot].items()):
        dist_str = f"{d:.1f} km" if math.isfinite(d) else "UNREACHABLE (inf)"
        print(f"  {depot} -> {node:<10} : {dist_str}")

    print("\nStep-by-Step Delivery Route (Nearest-Neighbor TSP):")
    for step, (src, dst, dist, path) in enumerate(leg_details, 1):
        path_str = " -> ".join(path)
        print(f"  Leg {step}: {src:<10} -> {dst:<10} | Distance: {dist:4.1f} km | Road Path: {path_str}")

    print("\nFinal Ordered Delivery Route:")
    print("  " + " -> ".join(route))
    print(f"  Total Route Length: {total_dist:.1f} km")

    # --- Post-Routing Deadline Feasibility Audit ---
    print("\n[DEADLINE FEASIBILITY AUDIT]")
    print(f"Assumptions: Avg Speed = {avg_speed_kmph:g} km/h | Stop Service Time = {service_time_hours*60:g} mins")
    audit = evaluate_deadline_feasibility(
        selected_parcels, leg_details, unreachable_stops, avg_speed_kmph, service_time_hours
    )
    for p, eta, status in audit:
        eta_str = f"{eta:.2f}h" if math.isfinite(eta) else "N/A"
        print(
            f"  {p.parcel_id} ({p.destination:<10}) | ETA: {eta_str:<6} | Deadline: {p.deadline:.2f}h | Status: {status}"
        )
    print("=" * 78)


def main() -> None:
    parser = argparse.ArgumentParser(description="Intelligent Courier Planning System")
    parser.add_argument("--json", type=str, help="Path to a JSON input dataset file")
    parser.add_argument("--interactive", action="store_true", help="Enter parcels and graph manually")
    parser.add_argument("--default", action="store_true", help="Run default sample_data.json directly")
    args = parser.parse_args()

    if args.json:
        parcels, graph, cap, depot, scale, spd, srv = load_dataset_from_json(args.json)
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label=args.json)
        return

    if args.interactive:
        parcels, graph, cap, depot, scale, spd, srv = load_dataset_from_user_input()
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label="Interactive User Input")
        return

    if args.default:
        parcels, graph, cap, depot, scale, spd, srv = build_sample_dataset()
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label="sample_data.json")
        return

    print("============================================================")
    print("   INTELLIGENT COURIER PLANNING SYSTEM - INPUT SELECTION")
    print("============================================================")
    print("  1. Load default JSON dataset (sample_data.json)")
    print("  2. Load custom JSON file path")
    print("  3. Enter parcels & graph manually (User Input)")
    choice = input("Select option (1/2/3) [default: 1]: ").strip() or "1"

    if choice == "2":
        path = input("Enter JSON file path: ").strip()
        parcels, graph, cap, depot, scale, spd, srv = load_dataset_from_json(path)
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label=path)
    elif choice == "3":
        parcels, graph, cap, depot, scale, spd, srv = load_dataset_from_user_input()
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label="Interactive User Input")
    else:
        parcels, graph, cap, depot, scale, spd, srv = build_sample_dataset()
        run_courier_planner(parcels, graph, cap, depot, scale, spd, srv, source_label="sample_data.json")


if __name__ == "__main__":
    main()
