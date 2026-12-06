# Live Demonstration Evidence & Verification Guide

**Student:** Tushant Rahtee  
**Roll Number:** 2501660047  
**Project:** Intelligent Courier Planning System (DAA Capstone)  
**Repository:** https://github.com/Kamal088/DAA-CAPSTONE  

---

## 1. Complete Submission Rubric Verification Matrix

| Required Evidence | Status | Exact File Inside Repository / ZIP |
| :--- | :---: | :--- |
| Problem Design Diagram | Included | `diagrams/problem_design_diagram.png` |
| Delivery Graph & Route Map | Included | `diagrams/delivery_graph_route.png` |
| Parcel Attributes & Dynamic Input | Included | `courier_system.py` + `sample_data.json` (JSON & CLI Input) |
| Deadline-Aware 0/1 Knapsack DP | Included | `courier_system.py` (`effective_priority`) + `test_edge_cases.py` |
| DP Table & Selected Parcel List | Included | `screenshots/screenshot_dp_table.png` & `sample_output.txt` |
| Graph Validation (No Negative Edges) | Included | `DeliveryGraph.add_edge()` + `screenshots/screenshot_validations.png` |
| Unreachable Destination Detection | Included | `nearest_neighbor_tsp()` + `screenshots/screenshot_validations.png` |
| Dijkstra Output & TSP Route (17.0 km) | Included | `screenshots/screenshot_route_output.png` & `sample_output.txt` |
| Multi-Run (10x) Mean/Median Testing | Included | `benchmark.py` & `screenshots/screenshot_benchmark_output.png` |
| Runtime Comparison Chart | Included | `runtime_chart.png` |
| Optimization Suggestions | Included | `README.md` & `FINAL_REPORT.html` |
| Proper Final Report (Inside ZIP) | Included | `FINAL_REPORT.html` (plus standalone downloadable PDF) |
| Actual VS Code & Output Screenshots | Included | `screenshots/vscode_live_execution.jpg` + 4 terminal captures |
| Demonstration Evidence & Commands | Included | `DEMO_EVIDENCE.md` (this file) |

---

## 2. Live Demonstration Commands (Viva / Faculty Evaluation)

```bash
# 1. Run default external JSON dataset (Phases 1, 2, 3 + Deadline Audit)
python courier_system.py --json sample_data.json

# 2. Run interactive user-input mode (enter custom parcels & roads live)
python courier_system.py --interactive

# 3. Run automated verification suite (proves all 4 safeguards)
python test_edge_cases.py

# 4. Run 10-iteration Mean & Median benchmarks + regenerate runtime_chart.png
python benchmark.py
```

---

## 3. Quick Viva Q&A Summary

1. **How is deadline urgency handled inside 0/1 Knapsack?**  
   Each parcel receives `effective_priority = priority_value + round(60 / deadline)`. Thus a 1-hour parcel gets `+60` urgency bonus vs `+8` for an 8-hour parcel, guaranteeing urgent deliveries (`P2`, `P4`) are packed first (`Max Effective Score = 315`).
2. **What happens if a road distance is negative or zero?**  
   `DeliveryGraph.add_edge()` immediately raises a `ValueError` because Dijkstra's greedy relaxation is invalid with negative edge weights.
3. **What happens if a parcel's destination is unreachable / disconnected?**  
   `nearest_neighbor_tsp()` runs Dijkstra from the depot first, detects missing or infinite-distance (`math.inf`) destinations, reports a clear error (or raises `UnreachableLocationError` in strict mode), and never includes `inf` in the delivery route.
4. **Why take 10 runs (Mean & Median) instead of a single timing run?**  
   Single runs suffer from CPU frequency scaling and OS scheduling jitter; 1 warm-up + 10 timed runs give stable, reproducible empirical measurements.
