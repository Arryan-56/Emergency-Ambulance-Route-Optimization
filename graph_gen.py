"""
graph_gen.py — Reproducible city road-network generator.

Model
-----
* Vertices  = intersections, placed at random (x, y) points in a 100 x 100 km city.
* Edges     = DIRECTED road segments u -> v.
* Weight    = estimated travel time in MINUTES (always > 0, never negative).

Construction (same seed => identical graph, every time)
------------------------------------------------------
1. A "ring road" visits every intersection once in angular order around the
   city centre and returns to the start. This directed cycle guarantees the
   base graph is strongly connected (every node can reach every other node),
   so before any road closure no destination is unreachable.
2. Remaining edges are added to each node's NEAREST neighbours first, the way
   real roads connect nearby junctions, in round-robin order until exactly
   E edges exist.
3. Travel minutes = distance(km) / speed(km/min) x random congestion factor.

Sparse graph : E = 4V              (typical street network, avg out-degree 4)
Dense graph  : E = V(V-1)/4        (25% of all possible directed edges)
"""

import math
import random


class RoadNetwork:
    """Directed weighted graph stored BOTH as adjacency list and edge dict.

    adj[u]       -> list of (v, minutes)    used by Dijkstra   (O(V+E) memory)
    weights      -> {(u, v): minutes}       used to build Floyd's V x V matrix
    """

    def __init__(self, n, pos):
        self.n = n
        self.pos = pos                      # list of (x, y) for drawing only
        self.weights = {}                   # (u, v) -> minutes

    # ---- edge operations -------------------------------------------------
    def add_edge(self, u, v, w):
        assert w >= 0, "Edge weights must be non-negative"
        self.weights[(u, v)] = w

    def set_weight(self, u, v, w):
        assert (u, v) in self.weights, "edge does not exist"
        assert w >= 0, "Edge weights must be non-negative"
        self.weights[(u, v)] = w

    def close_road(self, u, v):
        """Road closure = REMOVE the edge (never a negative/sentinel weight)."""
        del self.weights[(u, v)]

    @property
    def m(self):
        return len(self.weights)

    # ---- representations -------------------------------------------------
    def adjacency_list(self):
        adj = [[] for _ in range(self.n)]
        for (u, v), w in self.weights.items():
            adj[u].append((v, w))
        return adj

    def copy(self):
        g = RoadNetwork(self.n, list(self.pos))
        g.weights = dict(self.weights)
        return g


def sparse_edges(V):
    return 4 * V


def dense_edges(V):
    return V * (V - 1) // 4


def generate_city(V, E, seed=42, speed_km_per_min=0.8):
    """Build a reproducible strongly-connected directed road network."""
    if E < V:
        raise ValueError("Need E >= V for the ring road")
    if E > V * (V - 1):
        raise ValueError("E exceeds the maximum V(V-1) for a simple digraph")

    rng = random.Random(seed)
    pos = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(V)]
    g = RoadNetwork(V, pos)

    def minutes(u, v):
        (x1, y1), (x2, y2) = pos[u], pos[v]
        dist = math.hypot(x1 - x2, y1 - y2)
        congestion = rng.uniform(0.9, 1.6)
        return round(max(0.5, dist / speed_km_per_min * congestion), 1)

    # 1) ring road -> strong connectivity
    order = sorted(range(V), key=lambda i: math.atan2(pos[i][1] - 50, pos[i][0] - 50))
    for i in range(V):
        u, v = order[i], order[(i + 1) % V]
        g.add_edge(u, v, minutes(u, v))

    # 2) nearest-neighbour fill, round robin, until exactly E edges
    neighbours = []
    for u in range(V):
        others = [v for v in range(V) if v != u]
        others.sort(key=lambda v: (pos[u][0] - pos[v][0]) ** 2 + (pos[u][1] - pos[v][1]) ** 2)
        neighbours.append(others)

    rank = 0
    while g.m < E:
        nodes = list(range(V))
        rng.shuffle(nodes)                  # fair order so no node is favoured
        for u in nodes:
            if g.m >= E:
                break
            v = neighbours[u][rank]
            if (u, v) not in g.weights:
                g.add_edge(u, v, minutes(u, v))
        rank += 1

    return g


def assign_roles(V, seed=42, n_stations=3, n_hospitals=2, n_incidents=5):
    """Pick distinct intersections for stations, hospitals and incidents."""
    rng = random.Random(seed + 1000)
    picks = rng.sample(range(V), n_stations + n_hospitals + n_incidents)
    return {
        "stations": picks[:n_stations],
        "hospitals": picks[n_stations:n_stations + n_hospitals],
        "incidents": picks[n_stations + n_hospitals:],
    }


if __name__ == "__main__":
    for V in (20, 50, 100, 200):
        for name, E in (("sparse", sparse_edges(V)), ("dense", dense_edges(V))):
            g = generate_city(V, E, seed=V)
            print(f"V={V:4d} {name:6s} E={g.m:6d}")
