"""
app.py — Optional Streamlit demo (GUI carries no marks; used for the live demo).

Run:  streamlit run app.py
"""

import gc
import statistics
import time

import matplotlib.pyplot as plt
import streamlit as st

from algorithms import dispatch_dijkstra, dispatch_floyd, floyd_warshall
from graph_gen import assign_roles, dense_edges, generate_city, sparse_edges

st.set_page_config(page_title="Ambulance Routing", page_icon="🚑", layout="wide")

# ---------------- colour palettes (follow the app's light / dark theme) ----------------
LIGHT = dict(bg="#F5F7FB", panel="#FFFFFF", text="#0F172A", muted="#64748B", border="#E2E8F0",
             grid="#E2E8F0", edge="#94A3B8", node="#475569", accent="#E11D48",
             route1="#7C3AED", route2="#0D9488", station="#2563EB", hospital="#16A34A",
             incident="#DC2626", mark_edge="#0F172A")
DARK = dict(bg="#0B1220", panel="#121B2E", text="#E5EDF7", muted="#94A3B8", border="#24324D",
            grid="#1E2A44", edge="#5B6F94", node="#A5B4D0", accent="#FB7185",
            route1="#A78BFA", route2="#2DD4BF", station="#60A5FA", hospital="#4ADE80",
            incident="#F87171", mark_edge="#E5EDF7")
try:
    THEME = "dark" if st.context.theme.type == "dark" else "light"
except Exception:                                   # older Streamlit: fall back to light
    THEME = "light"
P = dict(DARK if THEME == "dark" else LIGHT)

st.markdown(
    f"""
<style>
.block-container {{ padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1400px; }}
.hero {{
    background: linear-gradient(120deg, #E11D48 0%, #9333EA 100%);
    border-radius: 18px; padding: 1.3rem 1.6rem; margin-bottom: 0.9rem;
    box-shadow: 0 6px 20px rgba(147, 51, 234, 0.25);
}}
.hero h1 {{ color: #FFFFFF !important; font-size: 1.85rem; margin: 0; padding: 0; line-height: 1.25; }}
.hero p  {{ color: rgba(255,255,255,0.88) !important; margin: 0.35rem 0 0 0; font-size: 0.95rem; }}
section[data-testid="stSidebar"] {{ border-right: 1px solid {P["border"]}; }}
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {{
    color: {P["accent"]}; font-size: 1.05rem; letter-spacing: 0.02em;
}}
[data-testid="stMetric"] {{
    background-color: {P["panel"]}; border-radius: 14px;
    border-left: 5px solid {P["accent"]};
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
}}
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {P["panel"]}; border-radius: 14px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
}}
div.stButton > button {{ border-radius: 10px; font-weight: 600; }}
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="hero">
  <h1>🚑 Emergency Ambulance Routing</h1>
  <p>Dijkstra vs Floyd–Warshall · live dispatch demo</p>
</div>
""",
    unsafe_allow_html=True,
)
st.caption("Route travel time is in **minutes**. Algorithm execution time is in **milliseconds**.")

# ---------------- sidebar: build the city ----------------
with st.sidebar:
    st.header("1. City")
    V = st.select_slider("Intersections (V)", [20, 50, 100, 200], value=50)
    density = st.radio("Density", ["sparse (E = 4V)", "dense (E = V(V-1)/4)"])
    seed = st.number_input("Seed (same seed = same city)", 0, 9999, 42)
    if st.button("Generate city", type="primary", width="stretch") or "g" not in st.session_state:
        E = sparse_edges(V) if density.startswith("sparse") else dense_edges(V)
        st.session_state.g = generate_city(V, E, seed=int(seed))
        st.session_state.roles = assign_roles(V, seed=int(seed))
        st.session_state.log = []
        st.session_state.floyd = None           # table must be (re)computed

g = st.session_state.g
roles = st.session_state.roles

with st.sidebar:
    st.divider()
    st.header("2. Emergency call")
    inc = st.selectbox("Incident location", roles["incidents"])
    st.divider()
    st.header("3. Traffic updates")
    jam = st.button("🚗 Traffic jam on current route (weight × 4)", width="stretch")
    close = st.button("⛔ Close first road on current route", width="stretch")
    st.caption(f"Stations: {roles['stations']}  \nHospitals: {roles['hospitals']}")

    st.divider()
    st.header("4. Display settings")
    with st.expander("Map and timing options", expanded=False):
        show_edges = st.checkbox("Show road network", value=True)
        show_labels = st.checkbox("Show node numbers", value=True)
        colour_blind = st.checkbox("Colour-blind friendly routes", value=False)
        route_w = st.slider("Route line width", 1.5, 6.0, 3.5, 0.5)
        map_h = st.slider("Map height", 5.0, 9.0, 6.6, 0.2)
        repeats = st.select_slider("Timing repeats (median)", [1, 3, 5, 10], value=5)
    st.caption(f"Theme: **{THEME}** (change it from the ⋮ menu → Settings)")

if colour_blind:                                    # Okabe–Ito safe pair
    P["route1"], P["route2"] = "#0072B2", "#E69F00"
ROUTE_NAMES = ("blue", "orange") if colour_blind else (("purple", "teal"))


def time_ms(fn, repeats=1):
    samples = []
    out = None
    gc_was_on = gc.isenabled()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            out = fn()
            samples.append((time.perf_counter() - t0) * 1000)
    finally:
        if gc_was_on:
            gc.enable()
    return out, statistics.median(samples)


# ---------------- solve with both algorithms ----------------
res_d, t_d = time_ms(lambda: dispatch_dijkstra(g, roles, inc), repeats=repeats)

stale = st.session_state.floyd is None
if stale:
    (D, NXT), t_pre = time_ms(lambda: floyd_warshall(g.n, g.weights), repeats=1)
    st.session_state.floyd = (D, NXT, t_pre)
D, NXT, t_pre = st.session_state.floyd
res_f, t_look = time_ms(lambda: dispatch_floyd(D, NXT, roles, inc), repeats=repeats)

# ---------------- apply updates (then rerun to recompute) ----------------
if (jam or close) and res_d["status"] == "OK":
    route = res_d["route_to_incident"]
    if len(route) > 1:
        u, v = (route[len(route) // 2 - 1], route[len(route) // 2]) if jam else (route[0], route[1])
        if jam:
            old = g.weights[(u, v)]
            g.set_weight(u, v, round(old * 4, 1))
            st.session_state.log.append(f"Traffic jam on road {u}→{v}: {old} → {g.weights[(u, v)]} min")
        else:
            st.session_state.log.append(f"Closed road {u}→{v} (edge removed)")
            g.close_road(u, v)
        st.session_state.floyd = None           # Floyd's table is now STALE
        st.rerun()

# ---------------- display ----------------
c1, c2, c3 = st.columns(3, gap="medium")
c1.metric("Dijkstra (4 runs: 3 stations + 1 from incident)", f"{t_d:.3f} ms", border=True)
c2.metric("Floyd preprocessing" + (" (just recomputed)" if stale else " (cached)"), f"{t_pre:.2f} ms", border=True)
c3.metric("Floyd lookup for this call", f"{t_look:.4f} ms", border=True)

if res_d["status"] != "OK":
    st.error(res_d["status"])
else:
    st.success(
        f"Station **{res_d['station']}** → incident **{inc}** → hospital **{res_d['hospital']}** · "
        f"total travel **{res_d['total_min']:.1f} min** "
        f"(to incident {res_d['to_incident_min']:.1f}, to hospital {res_d['to_hospital_min']:.1f})"
    )
    agree = abs(res_d["total_min"] - res_f["total_min"]) < 1e-9
    st.caption("✅ Both algorithms return the same shortest travel time."
               if agree else "❌ Algorithms disagree!")

left, right = st.columns([3, 2], gap="large")
with left:
    with st.container(border=True):
        fig, ax = plt.subplots(figsize=(8, map_h), dpi=140)
        fig.patch.set_facecolor(P["panel"])
        ax.set_facecolor(P["panel"])
        ax.grid(True, linestyle=":", linewidth=0.6, color=P["grid"], zorder=0)

        edge_alpha = 0.25 if g.m > 500 else 0.7
        edge_lw = 0.45 if g.m > 500 else 0.65
        xs, ys = zip(*g.pos)
        if show_edges:
            for (u, v) in g.weights:
                ax.plot([g.pos[u][0], g.pos[v][0]], [g.pos[u][1], g.pos[v][1]],
                        c=P["edge"], lw=edge_lw, alpha=edge_alpha, zorder=1)
        ax.scatter(xs, ys, s=14, c=P["node"], alpha=0.85, zorder=2)

        if res_d["status"] == "OK":
            for path, col in ((res_d["route_to_incident"], P["route1"]), (res_d["route_to_hospital"], P["route2"])):
                if path:
                    ax.plot([g.pos[p][0] for p in path], [g.pos[p][1] for p in path],
                            c=col, lw=route_w, solid_capstyle="round", zorder=3)

        for nodes, mk, col, lab in ((roles["stations"], "s", P["station"], "Station"),
                                    (roles["hospitals"], "P", P["hospital"], "Hospital"),
                                    (roles["incidents"], "X", P["incident"], "Incident")):
            ax.scatter([g.pos[n][0] for n in nodes], [g.pos[n][1] for n in nodes], marker=mk, s=160,
                       c=col, edgecolors=P["mark_edge"], linewidths=0.9, zorder=4, label=lab)
            if show_labels:
                for n in nodes:
                    ax.annotate(str(n), g.pos[n], xytext=(6, 6), textcoords="offset points",
                                fontsize=9, weight="bold", color=P["text"],
                                bbox=dict(boxstyle="round,pad=0.15", facecolor=P["panel"], edgecolor="none", alpha=0.8))

        ax.set_title(f"V={g.n}, E={g.m}  ({ROUTE_NAMES[0]} = station→incident, {ROUTE_NAMES[1]} = incident→hospital)",
                     fontsize=11, fontweight="bold", color=P["text"], pad=10)
        leg = ax.legend(loc="upper right", frameon=True, facecolor=P["panel"], edgecolor=P["border"], fontsize=9,
                        labelcolor=P["text"])
        leg.get_frame().set_alpha(0.95)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(P["border"])
        plt.tight_layout(pad=0.5)
        st.pyplot(fig, width="stretch")
        plt.close(fig)

with right:
    if res_d["status"] == "OK":
        with st.container(border=True):
            st.subheader("Route")
            st.code(" → ".join(map(str, res_d["route_to_incident"])) + "\n(then to hospital)\n"
                    + " → ".join(map(str, res_d["route_to_hospital"] or [])))

    with st.container(border=True):
        st.subheader("Traffic update log")
        if st.session_state.log:
            for line in st.session_state.log:
                st.write("• " + line)
            st.info("After every update Floyd recomputes the whole V×V table (Θ(V³)), "
                    "while Dijkstra simply runs again (O((V+E) log V)). Compare the timings above.")
        else:
            st.caption("No updates yet.")
