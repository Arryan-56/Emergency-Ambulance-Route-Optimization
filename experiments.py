"""
experiments.py — All numerical tables, timings, update scenarios and plots.

Run:  python experiments.py        (writes results/*.csv and plots/*.png)

Timing method
-------------
* time.perf_counter() wall-clock, garbage collector disabled while timing.
* Every measurement is repeated and the MEDIAN is reported (robust to OS noise).
* "Algorithm execution time" is in MILLISECONDS (computer time);
  "route travel time" is in MINUTES (edge weights). The two are never mixed.
"""

import gc
import math
import os
import random
import statistics
import time

import pandas as pd

from algorithms import (INF, dijkstra, dijkstra_counted, dispatch_dijkstra, dispatch_floyd,
                        floyd_warshall, floyd_warshall_numpy, path_cost, path_from_next,
                        path_from_prev)
from graph_gen import assign_roles, dense_edges, generate_city, sparse_edges

SIZES = (20, 50, 100, 200)
QS = (1, 10, 100)
DENSITIES = {"sparse": sparse_edges, "dense": dense_edges}
REPEATS = 7
HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
PLOTS = os.path.join(HERE, "plots")


def seed_for(V, density):
    """Fixed seed per graph => identical graphs for both algorithms, every run."""
    return V * 10 + (0 if density == "sparse" else 1)


def make_graph(V, density):
    return generate_city(V, DENSITIES[density](V), seed=seed_for(V, density))


def query_sources(V, Q, seed):
    """Q DIFFERENT sources where possible (Q <= V); if Q > V sources repeat."""
    rng = random.Random(seed)
    if Q <= V:
        return rng.sample(range(V), Q)
    return [rng.randrange(V) for _ in range(Q)]


def timed(fn, repeats=REPEATS):
    """Median wall-clock time of fn() in milliseconds."""
    samples = []
    gc_was_on = gc.isenabled()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            fn()
            samples.append((time.perf_counter() - t0) * 1000.0)
    finally:
        if gc_was_on:
            gc.enable()
    return statistics.median(samples), samples


# -----------------------------------------------------------------------------
# Requirement 4 — growth proxies (NOT operation counts, NOT milliseconds)
# -----------------------------------------------------------------------------
def proxy_table():
    rows = []
    for V in SIZES:
        for density, fE in DENSITIES.items():
            E = fE(V)
            dj = (V + E) * math.log2(V)
            row = {"V": V, "density": density, "E": E,
                   "(V+E)log2V": round(dj, 1), "V^3": V ** 3}
            for Q in QS:
                row[f"Q={Q}: Q(V+E)log2V"] = round(Q * dj, 1)
            row["proxy break-even Q (V^3 / (V+E)log2V)"] = round(V ** 3 / dj, 1)
            rows.append(row)
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# Requirement 5 — measured single-query and preprocessing times
# -----------------------------------------------------------------------------
def runtime_table():
    rows = []
    for V in SIZES:
        for density in DENSITIES:
            g = make_graph(V, density)
            adj = g.adjacency_list()
            srcs = query_sources(V, min(10, V), seed=V)

            # one Dijkstra query = full single-source run from one source
            per_query = []
            for s in srcs:
                med, _ = timed(lambda s=s: dijkstra(adj, s))
                per_query.append(med)
            dj_ms = statistics.median(per_query)

            reps = REPEATS if V <= 100 else 5
            fw_ms, _ = timed(lambda: floyd_warshall(g.n, g.weights), repeats=reps)
            np_ms, _ = timed(lambda: floyd_warshall_numpy(g.n, g.weights), repeats=reps)

            ops = dijkstra_counted(adj, srcs[0])
            rows.append({
                "V": V, "density": density, "E": g.m,
                "Dijkstra proxy (V+E)log2V": round((V + g.m) * math.log2(V), 1),
                "Floyd proxy V^3": V ** 3,
                "Measured Dijkstra (ms)": round(dj_ms, 4),
                "Measured Floyd preprocessing (ms)": round(fw_ms, 3),
                "Floyd NumPy (ms)": round(np_ms, 3),
                "Dijkstra heap pops": ops["pops"],
                "Dijkstra edge scans": ops["edge_scans"],
                "Dijkstra heap pushes": ops["pushes"],
            })
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# Requirement 5 — end-to-end cost for Q requests
# -----------------------------------------------------------------------------
def end_to_end_table(runtime_df):
    rows = []
    for V in SIZES:
        for density in DENSITIES:
            g = make_graph(V, density)
            adj = g.adjacency_list()
            fw_ms = float(runtime_df.query("V == @V and density == @density")
                          ["Measured Floyd preprocessing (ms)"].iloc[0])
            D, _ = floyd_warshall(g.n, g.weights)
            for Q in QS:
                srcs = query_sources(V, Q, seed=V * 7 + Q)
                rng = random.Random(Q)
                tgts = [rng.randrange(V) for _ in range(Q)]
                pairs = list(zip(srcs, tgts))

                # (a) DIFFERENT sources: Dijkstra must run once per request
                dj_diff, _ = timed(lambda: [dijkstra(adj, s) for s, _ in pairs], repeats=5)
                # (b) SAME source: one Dijkstra run answers every request
                s0 = srcs[0]
                def same_source():
                    dist, _ = dijkstra(adj, s0)
                    return [dist[t] for t in tgts]
                dj_same, _ = timed(same_source, repeats=5)
                # Floyd: preprocessing once + Q O(1) table lookups
                lookup, _ = timed(lambda: [D[s][t] for s, t in pairs], repeats=REPEATS)

                floyd_total = fw_ms + lookup
                rows.append({
                    "V": V, "density": density, "E": g.m, "Q": Q,
                    "Dijkstra different sources (ms)": round(dj_diff, 3),
                    "Dijkstra same source (ms)": round(dj_same, 3),
                    "Floyd pre + lookups (ms)": round(floyd_total, 3),
                    "Floyd lookups only (ms)": round(lookup, 4),
                    "Faster (different sources)": "Dijkstra" if dj_diff < floyd_total else "Floyd",
                })
    return pd.DataFrame(rows)


def break_even_table(runtime_df):
    df = runtime_df[["V", "density", "E", "Measured Dijkstra (ms)",
                     "Measured Floyd preprocessing (ms)"]].copy()
    df["Measured break-even Q*"] = (df["Measured Floyd preprocessing (ms)"]
                                    / df["Measured Dijkstra (ms)"]).round(1)
    df["Proxy break-even Q*"] = [round(V ** 3 / ((V + E) * math.log2(V)), 1)
                                 for V, E in zip(df["V"], df["E"])]
    return df


# -----------------------------------------------------------------------------
# Requirement 6 — dynamic traffic: weight increase + road closure
# -----------------------------------------------------------------------------
def update_scenarios(sizes=(50, 100, 200)):
    rows, logs = [], []
    for V in sizes:
        for density in DENSITIES:
            g = make_graph(V, density)
            roles = assign_roles(V, seed=seed_for(V, density))
            inc = roles["incidents"][0]
            D, NXT = floyd_warshall(g.n, g.weights)
            base = dispatch_floyd(D, NXT, roles, inc)
            s, route = base["station"], base["route_to_incident"]

            # pick edges on the CURRENT route so the update really matters
            mid = len(route) // 2
            jam_edge = (route[mid - 1], route[mid]) if mid > 0 else (route[0], route[1])
            updates = [("traffic jam (weight x4)", jam_edge)]
            for label, edge in updates + [("road closure", None)]:
                if label == "road closure":
                    # close the first road of whatever the route is NOW
                    d_now, prev_now = dijkstra(g.adjacency_list(), s)
                    r_now = path_from_prev(prev_now, s, inc, d_now)
                    edge = (r_now[0], r_now[1])
                    old_w = g.weights[edge]
                    g.close_road(*edge)
                    change = f"closed {edge} (was {old_w} min)"
                else:
                    old_w = g.weights[edge]
                    g.set_weight(*edge, round(old_w * 4, 1))
                    change = f"{edge}: {old_w} -> {g.weights[edge]} min"

                stale = D[s][inc]                         # Floyd table NOT recomputed

                # Dijkstra: update-to-answer = rebuild adjacency list + 1 run
                def dj_answer():
                    a = g.adjacency_list()
                    return dijkstra(a, s)
                dj_ms, _ = timed(dj_answer, repeats=5)
                dist, prev = dj_answer()

                # Floyd: update-to-answer = full O(V^3) recomputation + lookup
                fw_ms, _ = timed(lambda: floyd_warshall(g.n, g.weights), repeats=3)
                D, NXT = floyd_warshall(g.n, g.weights)

                new_route = path_from_prev(prev, s, inc, dist)
                assert math.isclose(dist[inc], D[s][inc]), "algorithms disagree"
                assert math.isclose(path_cost(g.weights, new_route), dist[inc])

                rows.append({
                    "V": V, "density": density, "E": g.m, "update": label,
                    "change": change,
                    "stale Floyd table answer (min)": round(stale, 1),
                    "correct new route (min)": round(dist[inc], 1),
                    "route changed?": new_route != route,
                    "Dijkstra update-to-answer (ms)": round(dj_ms, 3),
                    "Floyd recompute-to-answer (ms)": round(fw_ms, 2),
                    "Floyd / Dijkstra": round(fw_ms / dj_ms, 1),
                })
                logs.append((V, density, label, route, new_route))
                route = new_route
    return pd.DataFrame(rows), logs


def frequent_update_table(runtime_df, calls_between=(1, 10, 100)):
    """Cost per update cycle when k calls arrive between two traffic updates.

    Dijkstra cycle: k runs.  Floyd cycle: 1 recomputation + k lookups.
    """
    rows = []
    for _, r in runtime_df.iterrows():
        for k in calls_between:
            dj = k * r["Measured Dijkstra (ms)"]
            fw = r["Measured Floyd preprocessing (ms)"]
            rows.append({"V": r["V"], "density": r["density"], "calls between updates (k)": k,
                         "Dijkstra per cycle (ms)": round(dj, 3),
                         "Floyd per cycle (ms)": round(fw, 3),
                         "Better": "Dijkstra" if dj < fw else "Floyd"})
    return pd.DataFrame(rows)


# -----------------------------------------------------------------------------
# Plots
# -----------------------------------------------------------------------------
def make_plots(runtime_df, e2e_df, upd_df, out=PLOTS):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(out, exist_ok=True)
    C = {"Dijkstra": "#2a6fdb", "Floyd": "#d9534f", "NumPy": "#8e8e8e"}
    files = []

    # 1. runtime vs V
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, density in zip(axes, DENSITIES):
        d = runtime_df[runtime_df.density == density]
        ax.plot(d.V, d["Measured Dijkstra (ms)"], "o-", c=C["Dijkstra"], label="Dijkstra (1 query)")
        ax.plot(d.V, d["Measured Floyd preprocessing (ms)"], "s-", c=C["Floyd"], label="Floyd preprocessing")
        ax.plot(d.V, d["Floyd NumPy (ms)"], "^--", c=C["NumPy"], label="Floyd (NumPy)")
        ax.set_yscale("log"); ax.set_xlabel("V (intersections)"); ax.set_title(f"{density} graphs")
        ax.grid(alpha=.3, which="both")
    axes[0].set_ylabel("median execution time (ms, log scale)")
    axes[0].legend()
    fig.suptitle("Execution time vs number of vertices")
    fig.tight_layout(); p = os.path.join(out, "1_runtime_vs_V.png"); fig.savefig(p, dpi=150); files.append(p)

    # 2. Dijkstra vs E
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for density, mk in (("sparse", "o"), ("dense", "s")):
        d = runtime_df[runtime_df.density == density]
        ax.plot(d.E, d["Measured Dijkstra (ms)"], mk, ms=8, c=C["Dijkstra"], label=density,
                mfc="white" if density == "dense" else C["Dijkstra"])
        for _, r in d.iterrows():
            ax.annotate(f"V={r.V}", (r.E, r["Measured Dijkstra (ms)"]), fontsize=8,
                        xytext=(5, -10), textcoords="offset points")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("E (road segments)"); ax.set_ylabel("Dijkstra single query (ms)")
    ax.set_title("Dijkstra time grows with E"); ax.grid(alpha=.3, which="both"); ax.legend()
    fig.tight_layout(); p = os.path.join(out, "2_dijkstra_vs_E.png"); fig.savefig(p, dpi=150); files.append(p)

    # 3. end-to-end vs Q
    fig, axes = plt.subplots(2, 4, figsize=(15, 7))
    for row, density in enumerate(DENSITIES):
        for col, V in enumerate(SIZES):
            ax = axes[row][col]
            d = e2e_df[(e2e_df.V == V) & (e2e_df.density == density)]
            ax.plot(d.Q, d["Dijkstra different sources (ms)"], "o-", c=C["Dijkstra"], label="Dijkstra (diff. sources)")
            ax.plot(d.Q, d["Dijkstra same source (ms)"], "o:", c=C["Dijkstra"], alpha=.6, label="Dijkstra (same source)")
            ax.plot(d.Q, d["Floyd pre + lookups (ms)"], "s-", c=C["Floyd"], label="Floyd pre + lookups")
            ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks(QS); ax.set_xticklabels(QS)
            ax.set_title(f"V={V}, {density} (E={d.E.iloc[0]})", fontsize=10); ax.grid(alpha=.3, which="both")
            if col == 0: ax.set_ylabel("end-to-end time (ms)")
            if row == 1: ax.set_xlabel("Q (dispatch queries)")
    axes[0][0].legend(fontsize=8)
    fig.suptitle("End-to-end computational cost for Q requests")
    fig.tight_layout(); p = os.path.join(out, "3_end_to_end_vs_Q.png"); fig.savefig(p, dpi=150); files.append(p)

    # 4. measured / proxy ratio (flat line => theory predicts scaling well)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for density, mk in (("sparse", "o-"), ("dense", "s--")):
        d = runtime_df[runtime_df.density == density]
        axes[0].plot(d.V, d["Measured Dijkstra (ms)"] / d["Dijkstra proxy (V+E)log2V"] * 1e6, mk,
                     c=C["Dijkstra"], label=density)
        axes[1].plot(d.V, d["Measured Floyd preprocessing (ms)"] / d["Floyd proxy V^3"] * 1e6, mk,
                     c=C["Floyd"], label=density)
    axes[0].set_title("Dijkstra: ns per unit of (V+E)log2V"); axes[1].set_title("Floyd: ns per unit of V^3")
    for ax in axes:
        ax.set_xlabel("V"); ax.grid(alpha=.3); ax.legend(); ax.set_ylim(bottom=0)
    axes[0].set_ylabel("measured ms / proxy  (x10^6)")
    fig.suptitle("Constant-factor check: a flat line means measured time follows the asymptotic bound")
    fig.tight_layout(); p = os.path.join(out, "4_measured_over_proxy.png"); fig.savefig(p, dpi=150); files.append(p)

    # 5. update-to-answer
    fig, ax = plt.subplots(figsize=(11, 4.2))
    labels = [f"V={r.V} {r.density}\n{r['update'].split(' (')[0]}" for _, r in upd_df.iterrows()]
    x = range(len(upd_df)); w = 0.4
    ax.bar([i - w / 2 for i in x], upd_df["Dijkstra update-to-answer (ms)"], w, color=C["Dijkstra"], label="Dijkstra")
    ax.bar([i + w / 2 for i in x], upd_df["Floyd recompute-to-answer (ms)"], w, color=C["Floyd"], label="Floyd recompute")
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_yscale("log"); ax.set_ylabel("update-to-answer time (ms, log)")
    ax.set_title("After a traffic update: time until the dispatcher has the new route")
    ax.legend(); ax.grid(alpha=.3, axis="y", which="both")
    fig.tight_layout(); p = os.path.join(out, "5_update_to_answer.png"); fig.savefig(p, dpi=150); files.append(p)
    plt.close("all")
    return files


def main():
    os.makedirs(RESULTS, exist_ok=True)
    proxy = proxy_table()
    print("Proxies done"); rt = runtime_table()
    print("Runtimes done"); e2e = end_to_end_table(rt)
    print("End-to-end done"); be = break_even_table(rt)
    upd, _ = update_scenarios()
    freq = frequent_update_table(rt)
    for name, df in [("proxy_table", proxy), ("runtime_table", rt), ("end_to_end", e2e),
                     ("break_even", be), ("updates", upd), ("frequent_updates", freq)]:
        df.to_csv(os.path.join(RESULTS, f"{name}.csv"), index=False)
    make_plots(rt, e2e, upd)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(rt.to_string(index=False)); print(be.to_string(index=False)); print(upd.to_string(index=False))


if __name__ == "__main__":
    main()
