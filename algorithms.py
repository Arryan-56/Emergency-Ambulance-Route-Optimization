"""
algorithms.py — Dijkstra (greedy) and Floyd–Warshall (dynamic programming).

Unreachable rule (used everywhere in this project)
--------------------------------------------------
* Distance to an unreachable vertex is math.inf and its path is None.
* The dispatcher never sends an ambulance on an INF route: it chooses the
  nearest station / hospital that IS reachable; if none is, the call is
  reported as "UNREACHABLE" so a human dispatcher can intervene.
"""

import heapq
import math

INF = math.inf


# =============================================================================
# DIJKSTRA — adjacency list + binary min-heap (Python heapq), lazy deletion
# =============================================================================
#
# Pseudocode
# ----------
# DIJKSTRA(G, s):
#   for each v in V: dist[v] = INF; prev[v] = NIL          # O(V)
#   dist[s] = 0; PUSH(H, (0, s))
#   while H not empty:                                     # <= E+1 pops total
#       (d, u) = POP-MIN(H)                                # O(log V) each
#       if d > dist[u]: continue                           # stale entry, skip
#       for each (v, w) in Adj[u]:                         # each edge once: E total
#           if dist[u] + w < dist[v]:                      # RELAX
#               dist[v] = dist[u] + w; prev[v] = u
#               PUSH(H, (dist[v], v))                      # O(log V) each
#   return dist, prev
#
# Heap holds at most E+1 entries, and log(E) <= log(V^2) = 2 log V, so each
# heap op is O(log V). Total = O(V + E) work + O(E) pushes/pops * O(log V)
#                           = O((V + E) log V).

def dijkstra(adj, src, target=None):
    """Single-source shortest paths. Returns (dist, prev).

    If `target` is given the search stops as soon as target is settled
    (early exit — an optimisation; worst case is unchanged).
    """
    n = len(adj)
    dist = [INF] * n
    prev = [-1] * n
    dist[src] = 0.0
    heap = [(0.0, src)]
    pop, push = heapq.heappop, heapq.heappush
    while heap:
        d, u = pop(heap)
        if d > dist[u]:
            continue                        # outdated heap entry
        if u == target:
            break
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                push(heap, (nd, v))
    return dist, prev


def dijkstra_counted(adj, src):
    """Same algorithm, but counts basic operations (for theory vs practice)."""
    n = len(adj)
    dist = [INF] * n
    dist[src] = 0.0
    heap = [(0.0, src)]
    ops = {"pushes": 1, "pops": 0, "edge_scans": 0, "relaxations": 0}
    while heap:
        d, u = heapq.heappop(heap)
        ops["pops"] += 1
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            ops["edge_scans"] += 1
            if d + w < dist[v]:
                dist[v] = d + w
                ops["relaxations"] += 1
                ops["pushes"] += 1
                heapq.heappush(heap, (dist[v], v))
    return ops


def path_from_prev(prev, src, dst, dist):
    """Walk predecessor links back from dst. O(path length)."""
    if dist[dst] == INF:
        return None
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    path.reverse()
    return path


# =============================================================================
# FLOYD–WARSHALL — V x V matrix, dynamic programming over intermediate vertices
# =============================================================================
#
# Recurrence:  D_k[i][j] = min( D_{k-1}[i][j],  D_{k-1}[i][k] + D_{k-1}[k][j] )
#   "best i->j path using only intermediates {0..k}"
#
# Pseudocode
# ----------
# FLOYD(W):
#   D = W  (D[i][i] = 0, D[i][j] = w(i,j) or INF);  NEXT[i][j] = j if edge  # O(V^2)
#   for k = 0 .. V-1:                         # V iterations
#       for i = 0 .. V-1:                     # V iterations
#           for j = 0 .. V-1:                 # V iterations
#               if D[i][k] + D[k][j] < D[i][j]:          # O(1)
#                   D[i][j] = D[i][k] + D[k][j]
#                   NEXT[i][j] = NEXT[i][k]
#   return D, NEXT
#
# The innermost statement runs exactly V * V * V times regardless of E
# => Theta(V^3) time, Theta(V^2) space.

def build_matrix(n, weights):
    D = [[INF] * n for _ in range(n)]
    NXT = [[-1] * n for _ in range(n)]
    for i in range(n):
        D[i][i] = 0.0
        NXT[i][i] = i
    for (u, v), w in weights.items():
        if w < D[u][v]:
            D[u][v] = w
            NXT[u][v] = v
    return D, NXT


def floyd_warshall(n, weights):
    """All-pairs shortest paths. Returns (D, NEXT) matrices."""
    D, NXT = build_matrix(n, weights)
    for k in range(n):
        Dk = D[k]
        for i in range(n):
            Di = D[i]
            dik = Di[k]
            if dik == INF:
                continue                    # no i->k path: row i cannot improve
            Ni = NXT[i]
            nik = Ni[k]
            for j in range(n):
                nd = dik + Dk[j]
                if nd < Di[j]:
                    Di[j] = nd
                    Ni[j] = nik
    return D, NXT


def floyd_warshall_plain(n, weights):
    """Textbook triple loop with NO shortcuts (used to show the exact V^3 count)."""
    D, NXT = build_matrix(n, weights)
    count = 0
    for k in range(n):
        for i in range(n):
            for j in range(n):
                count += 1
                if D[i][k] + D[k][j] < D[i][j]:
                    D[i][j] = D[i][k] + D[k][j]
                    NXT[i][j] = NXT[i][k]
    return D, NXT, count


def floyd_warshall_numpy(n, weights):
    """Vectorised Floyd (same Theta(V^3) arithmetic, run in compiled C code).

    Used only to explain why measured time can disagree with pure-Python timing.
    """
    import numpy as np
    D = np.full((n, n), np.inf)
    np.fill_diagonal(D, 0.0)
    for (u, v), w in weights.items():
        D[u, v] = min(D[u, v], w)
    for k in range(n):
        D = np.minimum(D, D[:, k:k + 1] + D[k:k + 1, :])
    return D


def path_from_next(NXT, src, dst):
    """Rebuild route from Floyd's NEXT matrix. O(path length)."""
    if NXT[src][dst] == -1:
        return None
    path = [src]
    while path[-1] != dst:
        path.append(NXT[path[-1]][dst])
    return path


# =============================================================================
# Helpers
# =============================================================================

def path_cost(weights, path):
    """Sum of edge weights along a path; raises if an edge does not exist."""
    return sum(weights[(path[i], path[i + 1])] for i in range(len(path) - 1))


def bellman_ford(n, weights, src):
    """Independent O(VE) oracle used ONLY in tests to check both algorithms."""
    dist = [INF] * n
    dist[src] = 0.0
    edges = list(weights.items())
    for _ in range(n - 1):
        changed = False
        for (u, v), w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                changed = True
        if not changed:
            break
    return dist


# =============================================================================
# Dispatch workflow: station -> incident -> hospital
# =============================================================================

def dispatch_dijkstra(g, roles, incident):
    """Answer one emergency call using Dijkstra only.

    Station choice needs dist(station -> incident) for every station, so we run
    Dijkstra once per station (3 runs) plus once from the incident to reach the
    hospitals (1 run) => 4 runs of O((V+E) log V).
    """
    adj = g.adjacency_list()
    best_s, best_sd, best_sp = None, INF, None
    for s in roles["stations"]:
        dist, prev = dijkstra(adj, s, target=incident)
        if dist[incident] < best_sd:
            best_s, best_sd = s, dist[incident]
            best_sp = path_from_prev(prev, s, incident, dist)
    dist, prev = dijkstra(adj, incident)
    best_h, best_hd, best_hp = None, INF, None
    for h in roles["hospitals"]:
        if dist[h] < best_hd:
            best_h, best_hd = h, dist[h]
            best_hp = path_from_prev(prev, incident, h, dist)
    return _dispatch_result(best_s, best_sd, best_sp, best_h, best_hd, best_hp)


def dispatch_floyd(D, NXT, roles, incident):
    """Answer one emergency call from a precomputed Floyd table (O(1) lookups)."""
    best_s = min(roles["stations"], key=lambda s: D[s][incident])
    best_h = min(roles["hospitals"], key=lambda h: D[incident][h])
    return _dispatch_result(
        best_s, D[best_s][incident], path_from_next(NXT, best_s, incident),
        best_h, D[incident][best_h], path_from_next(NXT, incident, best_h))


def _dispatch_result(s, sd, sp, h, hd, hp):
    if sd == INF:
        return {"status": "UNREACHABLE: no station can reach the incident"}
    res = {"status": "OK", "station": s, "to_incident_min": sd, "route_to_incident": sp,
           "hospital": None, "to_hospital_min": INF, "route_to_hospital": None}
    if hd == INF:
        res["status"] = "PARTIAL: incident reachable, but no hospital reachable from it"
    else:
        res.update(hospital=h, to_hospital_min=hd, route_to_hospital=hp)
    res["total_min"] = sd + hd
    return res
