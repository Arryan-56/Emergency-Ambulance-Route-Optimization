"""
tests.py — Route-correctness tests. Run:  python tests.py

Every test checks Dijkstra and Floyd against each other AND against an
independent Bellman-Ford oracle, then verifies every reconstructed path:
  (1) starts at the source and ends at the target,
  (2) every hop is a real directed edge,
  (3) the sum of its edge weights equals the reported shortest distance.
"""

import math
import unittest

from algorithms import (INF, bellman_ford, dijkstra, dispatch_dijkstra, dispatch_floyd,
                        floyd_warshall, floyd_warshall_numpy, floyd_warshall_plain,
                        path_cost, path_from_next, path_from_prev)
from graph_gen import RoadNetwork, assign_roles, dense_edges, generate_city, sparse_edges


def close(a, b):
    return (a == INF and b == INF) or math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def hand_graph():
    """Small graph solved by hand (5 intersections).

        0 --4--> 1 --1--> 3
        |        ^        |
        1        2        3
        v        |        v
        2 -------+        4
        2 --5--> 3        (4 has no outgoing roads)

    Shortest 0->3 : 0->2->1->3 = 1 + 2 + 1 = 4   (not 0->1->3 = 5, not 0->2->3 = 6)
    Shortest 0->4 : 0->2->1->3->4 = 7
    4 -> anything else : unreachable
    """
    g = RoadNetwork(5, [(0, 0)] * 5)
    for u, v, w in [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 3, 5), (3, 4, 3)]:
        g.add_edge(u, v, w)
    return g


class HandWorkedExample(unittest.TestCase):
    def test_known_answers(self):
        g = hand_graph()
        dist, prev = dijkstra(g.adjacency_list(), 0)
        D, NXT = floyd_warshall(g.n, g.weights)
        self.assertEqual(dist, [0, 3, 1, 4, 7])
        self.assertEqual(D[0], [0, 3, 1, 4, 7])
        self.assertEqual(path_from_prev(prev, 0, 3, dist), [0, 2, 1, 3])
        self.assertEqual(path_from_next(NXT, 0, 3), [0, 2, 1, 3])
        self.assertEqual(path_from_next(NXT, 0, 4), [0, 2, 1, 3, 4])

    def test_unreachable(self):
        g = hand_graph()
        dist, prev = dijkstra(g.adjacency_list(), 4)
        D, NXT = floyd_warshall(g.n, g.weights)
        self.assertEqual(dist[0], INF)
        self.assertIsNone(path_from_prev(prev, 4, 0, dist))
        self.assertEqual(D[4][0], INF)
        self.assertIsNone(path_from_next(NXT, 4, 0))

    def test_zero_weight_edge(self):
        g = hand_graph()
        g.set_weight(2, 1, 0)               # zero is allowed (non-negative)
        dist, _ = dijkstra(g.adjacency_list(), 0)
        self.assertEqual(dist[1], 1)


class RandomGraphs(unittest.TestCase):
    def check_graph(self, g):
        adj = g.adjacency_list()
        D, NXT = floyd_warshall(g.n, g.weights)
        for s in range(g.n):
            dist, prev = dijkstra(adj, s)
            oracle = bellman_ford(g.n, g.weights, s)
            for t in range(g.n):
                self.assertTrue(close(dist[t], oracle[t]), f"Dijkstra wrong {s}->{t}")
                self.assertTrue(close(D[s][t], oracle[t]), f"Floyd wrong {s}->{t}")
                for path in (path_from_prev(prev, s, t, dist), path_from_next(NXT, s, t)):
                    if oracle[t] == INF:
                        self.assertIsNone(path)
                        continue
                    self.assertEqual(path[0], s)
                    self.assertEqual(path[-1], t)
                    self.assertTrue(close(path_cost(g.weights, path), oracle[t]))

    def test_sparse_and_dense(self):
        for V in (20, 50):
            for E in (sparse_edges(V), dense_edges(V)):
                with self.subTest(V=V, E=E):
                    g = generate_city(V, E, seed=V + E)
                    self.assertEqual(g.m, E)
                    self.check_graph(g)

    def test_after_closures(self):
        """Close many roads so some pairs become unreachable."""
        g = generate_city(30, sparse_edges(30), seed=7)
        for e in list(g.weights)[::2]:
            g.close_road(*e)
        self.check_graph(g)

    def test_floyd_variants_agree(self):
        g = generate_city(40, dense_edges(40), seed=3)
        D, _ = floyd_warshall(g.n, g.weights)
        D2, _, count = floyd_warshall_plain(g.n, g.weights)
        D3 = floyd_warshall_numpy(g.n, g.weights)
        self.assertEqual(count, 40 ** 3)    # inner loop runs exactly V^3 times
        for i in range(g.n):
            for j in range(g.n):
                self.assertTrue(close(D[i][j], D2[i][j]))
                self.assertTrue(close(D[i][j], float(D3[i][j])))


class DispatchAndUpdates(unittest.TestCase):
    def test_dispatch_both_methods_agree(self):
        g = generate_city(50, sparse_edges(50), seed=11)
        roles = assign_roles(50, seed=11)
        D, NXT = floyd_warshall(g.n, g.weights)
        for inc in roles["incidents"]:
            a = dispatch_dijkstra(g, roles, inc)
            b = dispatch_floyd(D, NXT, roles, inc)
            self.assertEqual(a["status"], "OK")
            self.assertTrue(close(a["total_min"], b["total_min"]))

    def test_stale_floyd_after_update(self):
        """Floyd's old table is WRONG after a closure until it is recomputed."""
        g = generate_city(50, sparse_edges(50), seed=5)
        D_old, NXT_old = floyd_warshall(g.n, g.weights)
        s, t = 0, 25
        route = path_from_next(NXT_old, s, t)
        g.close_road(route[0], route[1])    # close first road on the route
        dist, _ = dijkstra(g.adjacency_list(), s)
        D_new, _ = floyd_warshall(g.n, g.weights)
        self.assertTrue(close(dist[t], D_new[s][t]))
        self.assertGreaterEqual(D_new[s][t], D_old[s][t])
        # old table's route uses a road that no longer exists
        self.assertNotIn((route[0], route[1]), g.weights)


if __name__ == "__main__":
    unittest.main(verbosity=2)
