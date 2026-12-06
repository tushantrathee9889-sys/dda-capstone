"""
Automated Edge-Case & Validation Test Suite
Author  : Tushant Rahtee
Roll No : 2501660047

Verifies all 4 critical algorithmic safeguards:
  Test 1: Deadline-aware Knapsack prioritizes 1-hour urgent parcel over 8-hour parcel.
  Test 2: Dijkstra & Nearest-Neighbor TSP detect unreachable/disconnected destinations
          (never allowing infinity 'inf' into the delivery route).
  Test 3: DeliveryGraph.add_edge() strictly rejects negative, zero, NaN, inf, and self-loop edges.
  Test 4: Parcel validation rejects invalid weights or non-positive deadlines.
"""

import math
from courier_system import (
    DeliveryGraph,
    Parcel,
    UnreachableLocationError,
    knapsack_packing_dp,
    nearest_neighbor_tsp,
)


def test_deadline_urgency_in_knapsack() -> None:
    print("[TEST 1] Deadline Urgency in 0/1 Knapsack (1h Urgent vs 8h Non-Urgent)")
    urgent = Parcel("P_URGENT", "Sector_A", weight=5, priority_value=40, deadline=1)
    late = Parcel("P_LATE", "Sector_B", weight=5, priority_value=55, deadline=8)
    capacity = 5  # Can only pick ONE parcel

    # Without deadline urgency: P_LATE (55) beats P_URGENT (40)
    _, raw_selected, _ = knapsack_packing_dp([urgent, late], capacity, use_deadline_urgency=False)
    # With deadline urgency: P_URGENT (40 + 60 = 100) beats P_LATE (55 + 8 = 63)
    eff_score, aware_selected, _ = knapsack_packing_dp([urgent, late], capacity, use_deadline_urgency=True)

    assert raw_selected[0].parcel_id == "P_LATE"
    assert aware_selected[0].parcel_id == "P_URGENT"
    print(f"  - Raw Priority Only : Selected {raw_selected[0].parcel_id} (deadline={raw_selected[0].deadline}h)")
    print(f"  - Deadline-Aware DP : Selected {aware_selected[0].parcel_id} (deadline={aware_selected[0].deadline}h, EffScore={eff_score})")
    print("  -> PASSED: 1-hour urgent parcel is properly selected over 8-hour parcel!\n")


def test_unreachable_location_detection() -> None:
    print("[TEST 2] Dijkstra & TSP Unreachable Location Detection")
    g = DeliveryGraph()
    g.add_edge("Warehouse", "Sector_A", 3)
    g.add_edge("Sector_A", "Sector_B", 4)
    g.add_node("Island_Z")  # Disconnected node with no road links

    # Strict mode must raise UnreachableLocationError
    raised = False
    try:
        nearest_neighbor_tsp(g, "Warehouse", ["Sector_A", "Island_Z"], strict=True)
    except UnreachableLocationError as err:
        raised = True
        print(f"  - Strict Mode Error Caught : {err}")
    assert raised, "Strict mode failed to raise UnreachableLocationError!"

    # Safe mode must exclude Island_Z and return a finite valid route
    route, total_dist, _, _, unreachable = nearest_neighbor_tsp(
        g, "Warehouse", ["Sector_A", "Island_Z", "Unknown_Node"], strict=False
    )
    assert math.isfinite(total_dist), "Total distance must never be infinity!"
    assert "Island_Z" in unreachable and "Unknown_Node" in unreachable
    assert "Island_Z" not in route
    print(f"  - Safe Mode Unreachable    : {unreachable}")
    print(f"  - Safe Mode Valid Route    : {' -> '.join(route)} ({total_dist:.1f} km)")
    print("  -> PASSED: Unreachable locations detected & excluded; zero 'inf' routes!\n")


def test_graph_edge_validation() -> None:
    print("[TEST 3] Graph Validation (Negative, Zero, NaN, Inf & Self-Loop Rejection)")
    g = DeliveryGraph()
    invalid_cases = [
        ("Negative distance (-5 km)", ("Warehouse", "Sector_A", -5)),
        ("Zero distance (0 km)", ("Warehouse", "Sector_A", 0)),
        ("Infinite distance (inf)", ("Warehouse", "Sector_A", float("inf"))),
        ("NaN distance (nan)", ("Warehouse", "Sector_A", float("nan"))),
        ("Self-loop (A -> A)", ("Sector_A", "Sector_A", 3)),
    ]
    for label, (u, v, d) in invalid_cases:
        try:
            g.add_edge(u, v, d)
            raise AssertionError(f"Failed to reject: {label}")
        except ValueError as exc:
            print(f"  - Rejected [{label:<26}]: {exc}")
    print("  -> PASSED: All invalid and negative edges rejected before Dijkstra!\n")


def test_parcel_validation() -> None:
    print("[TEST 4] Parcel Attribute Validation")
    invalid_parcels = [
        ("Zero weight", dict(parcel_id="PX", destination="Sector_A", weight=0, priority_value=20, deadline=2)),
        ("Negative deadline", dict(parcel_id="PY", destination="Sector_A", weight=2, priority_value=20, deadline=-1)),
    ]
    for label, kwargs in invalid_parcels:
        try:
            Parcel(**kwargs)
            raise AssertionError(f"Failed to reject parcel: {label}")
        except ValueError as exc:
            print(f"  - Rejected [{label:<18}]: {exc}")
    print("  -> PASSED: Invalid parcel attributes rejected cleanly!\n")


if __name__ == "__main__":
    print("=" * 78)
    print("     AUTOMATED VALIDATION & EDGE-CASE TEST SUITE (ALL 4 SAFEGUARDS)")
    print("=" * 78 + "\n")
    test_deadline_urgency_in_knapsack()
    test_unreachable_location_detection()
    test_graph_edge_validation()
    test_parcel_validation()
    print("=" * 78)
    print("     ALL 4 TEST SUITES PASSED SUCCESSFULLY!")
    print("=" * 78)
