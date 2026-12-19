# Emergency Ambulance Route Optimization — Dijkstra vs Floyd–Warshall
DAA Complex Computing Problem, BS-AI 5A, Bahria University Islamabad.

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
