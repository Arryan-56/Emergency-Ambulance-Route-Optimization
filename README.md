
# 🚑 Emergency Ambulance Route Optimization

**Time-complexity analysis of Dijkstra vs Floyd–Warshall for emergency dispatch**

Design and Analysis of Algorithms (DAA) — Complex Computing Problem (Assignment 4)
BS Artificial Intelligence, 5th Semester (5A) — Bahria University, Islamabad Campus

| | |
|---|---|
| **Authors** | Arryan Muhammad & Taimoor Shahid |
| **Language** | Python 3.10+ |

---

## 📌 About the project

A city's ambulance service must find the fastest route from a station to an accident, and then on to a hospital. Roads are **directed edges** with a **travel time in minutes**, and traffic jams and road closures change those times.

This project models that city as a weighted directed graph and answers one question:

> **Which shortest-path algorithm is computationally better for emergency dispatch: Dijkstra (greedy, single-source) or Floyd–Warshall (dynamic programming, all-pairs)?**

We derive the theoretical running time, calculate growth proxies, **measure real execution times**, test traffic updates and road closures, and recommend an algorithm for each workload.

## 🔑 Key findings

| Workload | Recommended | Why |
|---|---|---|
| A single emergency call | **Dijkstra** | Floyd's table costs Θ(V³) before answering anything. At V = 200 (sparse), one Dijkstra run took about 0.10 ms and Floyd's preprocessing about 112 ms. |
| Many calls on a stable map | **Dijkstra** (Floyd only for small maps) | Floyd won only at V = 20–50 with Q = 100 (V = 50 is within noise). From V = 100 up, Dijkstra won at every Q tested. The measured break-even Q ranged from about 29 to 1,156. |
| Frequent traffic changes or closures | **Dijkstra** | After one road changes, the Floyd table is stale and must be rebuilt. Rebuilding was **59× to 812×** slower than re-running Dijkstra, and the stale table gave wrong (too optimistic) routes. |

**Practical design:** keep one cached Dijkstra tree for each station and hospital (5 runs) instead of an all-pairs table.

> Milliseconds depend on your computer. The trends and ratios should hold on yours, but the exact numbers will differ.

## 🧠 Algorithms

| | Dijkstra | Floyd–Warshall |
|---|---|---|
| Type | Greedy | Dynamic programming |
| Structure | Adjacency list + binary min-heap (`heapq`) | V × V distance matrix + `NEXT` matrix |
| Answers | One source to all places | Every pair of places |
| Time | O((V + E) log V) | Θ(V³) |
| Q queries (different sources) | Q · O((V + E) log V) | Θ(V³) preprocessing + O(Q) lookups |
| Needs non-negative weights | Yes | No (but our weights are non-negative anyway) |

Other design rules:
- Road closures **remove the edge**. We never use negative or fake weights.
- If a place cannot be reached, the distance is `∞` and the path is `None`. The dispatcher never uses an `∞` route and reports `UNREACHABLE` or `PARTIAL`.
- Bellman–Ford is used **only as a test oracle** to check that both algorithms are correct.

## 🗺️ How the test city is generated

(`graph_gen.py`, fully reproducible from a seed)

1. Every intersection gets a random `(x, y)` position in a 100 × 100 km square.
2. A **ring road** connects all intersections, so every place can reach every other place.
3. More roads are added between **nearest neighbours** until there are exactly E roads.
4. **Cost of a road** (travel minutes) = `distance ÷ 0.8 km/min × congestion`, where distance is Euclidean (`math.hypot`), congestion is a random value in 0.9–1.6, the minimum is 0.5 min, and the result is rounded to 1 decimal.
5. Graph sizes: V = 20, 50, 100, 200. **Sparse:** E = 4V. **Dense:** E = V(V−1)/4.
6. Each city has 3 ambulance stations, 2 hospitals and 5 incident locations.

## 📁 Project structure

```
ambulance_routing/
├── graph_gen.py        # Seeded city generator, RoadNetwork class, road closure / traffic update
├── algorithms.py       # Dijkstra, Floyd–Warshall (+ NumPy variant), path rebuild, dispatch
├── tests.py            # 8 correctness tests (Bellman–Ford oracle, hand example, unreachable, closures)
├── experiments.py      # Growth proxies, median timings, Q-query costs, updates, plots
├── analysis.ipynb      # Full analysis notebook: derivations, tables, plots, conclusions
├── app.py              # Optional Streamlit demo (map, jam and closure buttons, live timings)
├── requirements.txt    # Python packages
├── results/            # Raw CSV output (proxy, runtime, end-to-end, break-even, updates)
└── plots/              # Generated charts (PNG)
```

## ⚙️ Setup

1. Install **Python 3.10 or newer**.
2. Clone the repository and open the folder:
   ```bash
   git clone https://github.com/<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```
3. (Recommended) create a virtual environment, then install the packages:
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows
   # source venv/bin/activate     # macOS / Linux
   python -m pip install -r requirements.txt
   ```

## ▶️ How to run

| What | Command |
|---|---|
| Run the correctness tests | `python tests.py` |
| Regenerate all CSV tables and plots | `python experiments.py` |
| Open the full analysis notebook | `jupyter notebook analysis.ipynb` → **Run All** |
| Launch the demo | `python -m streamlit run app.py` |

On Windows, if `streamlit` is "not recognized", use `python -m streamlit run app.py` (or `py -m streamlit run app.py`). The first time Streamlit starts it may ask for an email, so just press **Enter**.

### Demo walkthrough
1. Choose V and the density, then click **Generate**.
2. Pick an incident. The map shows the route **station → incident** (blue) and **incident → hospital** (green), with total travel minutes.
3. Compare **Dijkstra time** with **Floyd preprocessing time**.
4. Click **Traffic jam** (one road's time ×4) or **Close first road**, and watch the route change.
5. Notice that Floyd's table becomes **stale** and has to be rebuilt, while Dijkstra simply runs again.

## ✅ Testing

`python tests.py` runs 8 tests, all passing:
- a 5-node example solved by hand
- unreachable destinations
- zero-weight edges
- random sparse and dense graphs compared with Bellman–Ford
- graphs after road closures
- the three Floyd variants agree, and exactly V³ inner iterations are counted
- dispatch with Dijkstra and with Floyd gives the same answer
- a stale Floyd table after a closure gives a wrong answer

## 📊 Experiments

| Experiment | Output |
|---|---|
| Growth proxies (V+E)log₂V, V³, Q(V+E)log₂V for Q = 1, 10, 100 | `results/proxy_table.csv` |
| Median runtimes (7 repeats, GC off) at V = 20, 50, 100, 200 | `results/runtime_table.csv`, `plots/1_runtime_vs_V.png`, `plots/2_dijkstra_vs_E.png` |
| End-to-end cost for Q = 1, 10, 100 (different sources) | `results/end_to_end.csv`, `plots/3_end_to_end_vs_Q.png` |
| Measured vs predicted break-even | `results/break_even.csv`, `plots/4_measured_over_proxy.png` |
| Traffic jam and road closure, update-to-answer time | `results/updates.csv`, `results/frequent_updates.csv`, `plots/5_update_to_answer.png` |

Two kinds of time are kept separate throughout:
- **Travel time** (minutes): the edge weight and the route result.
- **Execution time** (milliseconds): how long the computer takes to run an algorithm.

The growth proxies are **illustrative only**, not exact operation counts or measured milliseconds.

## ⚠️ Limitations

- The data is synthetic (random city), not a real road map.
- Timings come from pure Python, so constant factors are larger than compiled code. The NumPy Floyd variant is 4–30× faster than the pure Python one but has the same Θ(V³) growth.
- Timings vary by machine and by background load. Medians reduce but do not remove noise.
- Only V up to 200 was tested. At real city scale (tens of thousands of intersections), Floyd–Warshall would not be practical.

## 📚 References

1. T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to Algorithms*, 4th ed., MIT Press, 2022 — Chapter 22 (single-source shortest paths) and Chapter 23 (all-pairs shortest paths).
2. Python `heapq` documentation — https://docs.python.org/3/library/heapq.html

## 📄 Academic note

This repository was created for a university course assignment at Bahria University, Islamabad. All data is generated by the included code.

## Setup (once)
1. Install Python 3.10+.
2. Open this folder in VS Code / Antigravity.
3. Install the packages: `pip install -r requirements.txt`

## Run
| What | How |
|---|---|
| Full analysis (report + tables + plots) | Open `analysis.ipynb` → **Run All** |
| Correctness tests | Run `tests.py` |
| Regenerate CSVs and plots | Run `experiments.py` → `results/`, `plots/` |
| Live demo (optional GUI) | `streamlit run app.py` |

## Files
- `graph_gen.py` — seeded, reproducible city generator (sparse E=4V, dense E=V(V-1)/4)
- `algorithms.py` — Dijkstra (heap), Floyd–Warshall, path reconstruction, dispatch
- `tests.py` — 8 tests vs a Bellman–Ford oracle, hand-worked example, unreachable cases
- `experiments.py` — proxy tables, median timings, Q-query costs, traffic updates, plots
- `results/` — raw CSVs · `plots/` — PNG charts

Timings are machine-specific; re-running on your laptop gives different milliseconds but the same trends.
