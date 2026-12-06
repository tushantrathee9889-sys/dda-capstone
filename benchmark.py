"""
Phase 4: Multi-Run Performance Testing, Mean/Median Benchmarking & Chart Generation
Author  : Tushant Rahtee
Roll No : 2501660047

Evaluates the Intelligent Courier Planning System across 5 dataset sizes using
1 warm-up run + 10 timed runs per dataset, reporting BOTH Average (Mean) and
Median execution times in milliseconds, and plotting `runtime_chart.png`.
"""

import random
import statistics
import time
from typing import Callable, List, Tuple

from courier_system import (
    DeliveryGraph,
    Parcel,
    dijkstra_shortest_paths,
    knapsack_packing_dp,
    merge_sort_parcels,
    nearest_neighbor_tsp,
)

NUM_RUNS = 10


def generate_synthetic_dataset(
    num_parcels: int, num_nodes: int, capacity: int, seed: int = 42
) -> Tuple[List[Parcel], DeliveryGraph, str]:
    """Generates a connected random delivery graph and synthetic parcel list."""
    rng = random.Random(seed)
    depot = "Warehouse"
    nodes = [depot] + [f"Node_{i}" for i in range(1, num_nodes)]

    graph = DeliveryGraph()
    for i in range(1, num_nodes):
        parent = rng.randint(0, i - 1)
        graph.add_edge(nodes[parent], nodes[i], rng.randint(2, 20))

    for _ in range(num_nodes * 2):
        u, v = rng.sample(nodes, 2)
        graph.add_edge(u, v, rng.randint(2, 25))

    parcels = [
        Parcel(
            parcel_id=f"P{i+1}",
            destination=rng.choice(nodes[1:]),
            weight=rng.randint(1, max(2, capacity // 5)),
            priority_value=rng.randint(10, 100),
            deadline=rng.randint(1, 12),
        )
        for i in range(num_parcels)
    ]

    return parcels, graph, depot


def measure_multi_run(func: Callable, runs: int = NUM_RUNS) -> Tuple[float, float]:
    """
    Runs 1 warm-up execution followed by `runs` timed executions.
    Returns (mean_ms, median_ms).
    """
    func()
    timings_ms: List[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        func()
        timings_ms.append((time.perf_counter() - t0) * 1000.0)
    return statistics.mean(timings_ms), statistics.median(timings_ms)


def run_benchmarks(runs: int = NUM_RUNS) -> None:
    test_configs = [
        ("Tiny (N=10)", 10, 8, 25),
        ("Small (N=25)", 25, 15, 50),
        ("Medium (N=60)", 60, 30, 100),
        ("Large (N=120)", 120, 50, 150),
        ("X-Large (N=250)", 250, 80, 200),
    ]

    labels: List[str] = []
    sort_avg, sort_med = [], []
    dp_avg, dp_med = [], []
    dijk_avg, dijk_med = [], []
    tsp_avg, tsp_med = [], []

    print("=" * 104)
    print(f"     PHASE 4: MULTI-RUN PERFORMANCE BENCHMARKING ({runs} Timed Runs + 1 Warm-Up per Dataset)")
    print("=" * 104)
    header = (
        f"{'Dataset':<16} {'Nodes':<6} {'Cap':<5} "
        f"{'Sort Avg/Med(ms)':<18} {'DP Avg/Med(ms)':<19} "
        f"{'Dijk Avg/Med(ms)':<18} {'TSP Avg/Med(ms)':<18}"
    )
    print(header)
    print("-" * 104)

    for label, n_parcels, n_nodes, cap in test_configs:
        parcels, graph, depot = generate_synthetic_dataset(n_parcels, n_nodes, cap)

        sorted_p = merge_sort_parcels(parcels)
        _, selected_p, _ = knapsack_packing_dp(sorted_p, cap)
        stops = [p.destination for p in selected_p]

        s_avg, s_med = measure_multi_run(lambda: merge_sort_parcels(parcels), runs)
        d_avg, d_med = measure_multi_run(lambda: knapsack_packing_dp(sorted_p, cap), runs)
        j_avg, j_med = measure_multi_run(lambda: dijkstra_shortest_paths(graph, depot), runs)
        t_avg, t_med = measure_multi_run(lambda: nearest_neighbor_tsp(graph, depot, stops), runs)

        labels.append(label)
        sort_avg.append(s_avg); sort_med.append(s_med)
        dp_avg.append(d_avg); dp_med.append(d_med)
        dijk_avg.append(j_avg); dijk_med.append(j_med)
        tsp_avg.append(t_avg); tsp_med.append(t_med)

        print(
            f"{label:<16} {n_nodes:<6} {cap:<5} "
            f"{s_avg:>7.4f} / {s_med:<8.4f} "
            f"{d_avg:>7.4f} / {d_med:<9.4f} "
            f"{j_avg:>7.4f} / {j_med:<8.4f} "
            f"{t_avg:>7.4f} / {t_med:<8.4f}"
        )

    print("=" * 104)

    try:
        import matplotlib.pyplot as plt

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=160, sharey=True)
        x = range(len(labels))
        short_labels = ["Tiny\n(N=10)", "Small\n(N=25)", "Medium\n(N=60)", "Large\n(N=120)", "X-Large\n(N=250)"]

        ax1.plot(x, sort_avg, marker="o", linewidth=2, color="#1f77b4", label="Merge Sort O(n log n)")
        ax1.plot(x, dp_avg, marker="s", linewidth=2, color="#ff7f0e", label="Deadline-Aware DP O(n*W)")
        ax1.plot(x, dijk_avg, marker="^", linewidth=2, color="#2ca02c", label="Dijkstra (Single Source)")
        ax1.plot(x, tsp_avg, marker="D", linewidth=2, color="#d62728", label="Nearest-Neighbor TSP")
        ax1.set_title(f"Average (Mean) Runtime — {runs} Runs", fontsize=11, fontweight="bold")
        ax1.set_xticks(list(x))
        ax1.set_xticklabels(short_labels, fontsize=9)
        ax1.set_ylabel("Execution Time (milliseconds)", fontsize=10, fontweight="bold")
        ax1.set_xlabel("Dataset Configuration", fontsize=9.5, fontweight="bold")
        ax1.grid(True, linestyle="--", alpha=0.45)
        ax1.legend(loc="upper left", fontsize=8.5, frameon=True)

        ax2.plot(x, sort_med, marker="o", linewidth=2, color="#1f77b4", label="Merge Sort O(n log n)")
        ax2.plot(x, dp_med, marker="s", linewidth=2, color="#ff7f0e", label="Deadline-Aware DP O(n*W)")
        ax2.plot(x, dijk_med, marker="^", linewidth=2, color="#2ca02c", label="Dijkstra (Single Source)")
        ax2.plot(x, tsp_med, marker="D", linewidth=2, color="#d62728", label="Nearest-Neighbor TSP")
        ax2.set_title(f"Median Runtime — {runs} Runs", fontsize=11, fontweight="bold")
        ax2.set_xticks(list(x))
        ax2.set_xticklabels(short_labels, fontsize=9)
        ax2.set_xlabel("Dataset Configuration", fontsize=9.5, fontweight="bold")
        ax2.grid(True, linestyle="--", alpha=0.45)
        ax2.legend(loc="upper left", fontsize=8.5, frameon=True)

        fig.suptitle(
            "Intelligent Courier Planning System — Multi-Run Performance Comparison",
            fontsize=13,
            fontweight="bold",
            y=0.98,
        )
        plt.tight_layout(rect=[0, 0, 1, 0.94])
        plt.savefig("runtime_chart.png")
        plt.close()
        print("\n[OK] Saved multi-run Mean & Median chart to: runtime_chart.png")
    except ImportError:
        print(
            "\n[INFO] matplotlib is not installed. Run `pip install -r requirements.txt` "
            "to regenerate runtime_chart.png."
        )


if __name__ == "__main__":
    run_benchmarks()
