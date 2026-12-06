# Intelligent Courier Planning System (DAA Capstone Project)

**Student Name:** Tushant Rahtee  
**Roll Number:** 2501660047  
**Language:** Python 3  
**GitHub Repository:** https://github.com/Kamal088/DAA-CAPSTONE  

An intelligent courier dispatch and delivery route planning system built in Python. Integrates **Merge Sort**, **Deadline-Aware 0/1 Knapsack Dynamic Programming**, **Validated Dijkstra's Shortest-Path Algorithm**, **Nearest-Neighbor TSP Approximation**, **Unreachable Location Detection**, **Deadline Feasibility Auditing**, and **10-Run Mean/Median Performance Benchmarking**.

---

## 1. Problem Design & Algorithmic Architecture

![System Architecture and Algorithmic Pipeline](diagrams/problem_design_diagram.png)

| Phase | Module / Focus | Algorithm / Safeguard | Time Complexity |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Input, Graph & Validation | JSON/CLI Input, Adjacency List, Positive-Weight Validation | $O(V + E)$ space |
| **Phase 2A** | Package Prioritization | **Merge Sort** (Deadline ASC, Effective Priority DESC) | $O(n \log n)$ |
| **Phase 2B** | Optimal Van Packing | **Deadline-Aware 0/1 Knapsack DP** (`Base + round(60/dl)`) | $O(n \times W)$ |
| **Phase 3A** | Shortest Paths & Safety | **Dijkstra (Min-Heap)** + Unreachable Node Detection | $O((V + E) \log V)$ |
| **Phase 3B** | Route Sequencing | **Nearest-Neighbor TSP Approximation** + Road Paths | $O(K(V + E) \log V + K^2)$ |
| **Phase 4** | Empirical Benchmarking | 1 Warm-Up + 10 Timed Runs (Average & Median) | Empirical Runtime Plot |

---

## 2. Weighted Delivery Road Network & Verified TSP Route

![Weighted Delivery Graph and TSP Route](diagrams/delivery_graph_route.png)

- **Van Capacity:** `12 kg` | **Loaded Parcels:** `P2 (3 kg, 1h), P4 (2 kg, 1h), P5 (4 kg, 2h), P7 (1 kg, 2h)`
- **Total Weight Used:** `10 / 12 kg` | **Max Effective Priority Score:** `315` (Base Sum: `135`)
- **Final Ordered Route:** `Warehouse -> Sector_B -> Sector_D -> Sector_E -> Warehouse` *(return via `Sector_C -> Sector_B`)*
- **Total Route Distance:** `17.0 km` | **Deadline Feasibility Audit:** All 4 loaded parcels **ON TIME**

---

## 3. Complete Project & Submission Structure

```text
intelligent-courier-planning-system/
├── courier_system.py                     # Main prototype (JSON/CLI, Deadline-Aware DP, Dijkstra, TSP)
├── sample_data.json                      # External JSON dataset
├── test_edge_cases.py                    # Automated tests (Deadline, Unreachable Nodes, Negative Edges)
├── benchmark.py                          # Multi-run (10x) Mean & Median performance benchmark
├── FINAL_REPORT.html                     # Complete formatted final report (open in any browser)
├── DEMO_EVIDENCE.md                      # Rubric checklist, live demo commands & Viva Q&A
├── sample_output.txt                     # Full verified console trace (main + tests + benchmarks)
├── runtime_chart.png                     # Side-by-side Mean & Median runtime comparison chart
├── diagrams/
│   ├── problem_design_diagram.png        # End-to-end architecture & pipeline diagram
│   └── delivery_graph_route.png          # Weighted road graph & 17.0 km TSP route map
├── screenshots/
│   ├── vscode_live_execution.jpg         # Actual local VS Code execution proof
│   ├── screenshot_dp_table.png           # Phase 2 Merge Sort & Deadline-Aware DP table
│   ├── screenshot_route_output.png       # Phase 3 Dijkstra, TSP route & Deadline Audit
│   ├── screenshot_validations.png        # Edge-case verification suite screenshot
│   ├── screenshot_benchmark_output.png   # Phase 4 10-run Mean/Median benchmark output
│   └── runtime_chart.png                 # Performance chart copy
├── requirements.txt                      # Optional plotting dependency (matplotlib)
├── .gitignore                            # Python & VS Code ignore rules
└── README.md                             # Project documentation
```

---

## 4. How to Run (VS Code / Terminal)

```bash
# Run interactive menu (JSON file or manual user input)
python courier_system.py

# Run directly with sample_data.json
python courier_system.py --json sample_data.json

# Run automated validation & edge-case tests
python test_edge_cases.py

# Run 10-run Mean & Median performance benchmarks + regenerate chart
pip install -r requirements.txt
python benchmark.py
```

---

## 5. Key Engineering Improvements Implemented

1. **Deadline Urgency in 0/1 Knapsack:** Uses `effective_priority = priority_value + round(60 / deadline)` so urgent 1-hour parcels (`P2`, `P4`) are prioritized over distant 8-hour parcels (`P6`), paired with a post-routing ETA feasibility audit.
2. **Unreachable Destination Detection:** Verifies node presence and finite Dijkstra distances before TSP sequencing; prevents `inf` distances from ever entering a route and raises clear error diagnostics.
3. **Strict Graph & Parcel Validation:** `DeliveryGraph.add_edge()` rejects negative, zero, `NaN`, infinite distances, and self-loops to protect Dijkstra's correctness.
4. **Multi-Run Benchmarking (Mean & Median):** Runs 1 warm-up + 10 timed iterations per dataset across 5 scales (`N=10` to `N=250`).

---

## 6. Multi-Run Performance Results (10 Timed Runs + 1 Warm-Up)

| Dataset | Nodes | Cap | Merge Sort Avg / Med (ms) | Deadline DP Avg / Med (ms) | Dijkstra Avg / Med (ms) | NN-TSP Avg / Med (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Tiny (N=10) | 8 | 25 | 0.0249 / 0.0248 | 0.1280 / 0.1239 | 0.0142 / 0.0126 | 0.0917 / 0.0891 |
| Small (N=25) | 15 | 50 | 0.0945 / 0.0932 | 0.5942 / 0.5931 | 0.0265 / 0.0261 | 0.3035 / 0.3000 |
| Medium (N=60) | 30 | 100 | 0.2933 / 0.2911 | 3.2018 / 2.7599 | 0.0547 / 0.0521 | 1.1203 / 1.0683 |
| Large (N=120) | 50 | 150 | 0.6376 / 0.6407 | 9.2802 / 8.2430 | 0.0905 / 0.0863 | 2.6177 / 2.4182 |
| X-Large (N=250) | 80 | 200 | 1.6781 / 1.6737 | 23.3276 / 22.5361 | 0.2272 / 0.2659 | 5.8080 / 5.1573 |

![Multi-Run Mean and Median Runtime Comparison](runtime_chart.png)

---

## 7. Execution Screenshots & Demonstration Proof

### Actual Local VS Code Execution
![VS Code Live Execution](screenshots/vscode_live_execution.jpg)

### Phase 2: Merge Sort & Deadline-Aware 0/1 Knapsack DP Table
![DP Table Output](screenshots/screenshot_dp_table.png)

### Phase 3: Dijkstra Shortest Paths, TSP Route & Deadline Audit
![Route Output](screenshots/screenshot_route_output.png)

### Automated Safeguard Verification (Deadline, Unreachable Nodes & Negative Edges)
![Validation Tests](screenshots/screenshot_validations.png)

---

## 8. Future Optimization Suggestions

1. **2-Opt Local Search for TSP:** Edge-swap refinement reduces Nearest-Neighbor route length by 10%–20%.
2. **1D Space-Optimized Knapsack DP:** Reduces DP memory from $O(n \times W)$ to $O(W)$ in production deployments.
3. **A* Search & Distance Caching:** GPS heuristics and precomputed static city distance tables accelerate large-scale routing.
4. **Capacitated VRPTW:** Jointly optimizes hard delivery time windows and capacity in a single unified solver.
