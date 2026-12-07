import itertools
import random
from pathlib import Path

import networkx as nx
import pytest

from algorithms.astar import astar
from algorithms.dijkstra import bfs, dijkstra, dijkstra_array
from algorithms.graph import Graph, restore_path
from algorithms.matrix import road_matrix
from algorithms.tsp import branch_and_bound, held_karp, mst_approx, nearest_neighbor, tour_length, two_opt

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def g():
    return Graph(ROOT / "data" / "almaty_graph.json")


@pytest.fixture(scope="module")
def nxg(g):
    G = nx.DiGraph()
    for u in range(g.n):
        for v, w in g.adj[u]:
            if not G.has_edge(u, v) or G[u][v]["weight"] > w:
                G.add_edge(u, v, weight=w)
    return G


def test_dijkstra_matches_networkx(g, nxg):
    rnd = random.Random(1)
    for _ in range(30):
        s, t = rnd.randrange(g.n), rnd.randrange(g.n)
        dist, prev, _ = dijkstra(g, s, t)
        assert dist[t] == pytest.approx(nx.dijkstra_path_length(nxg, s, t))
        assert g.path_length(restore_path(prev, t)) == pytest.approx(dist[t])


def test_array_and_astar_same_as_heap(g):
    rnd = random.Random(2)
    for _ in range(10):
        s, t = rnd.randrange(g.n), rnd.randrange(g.n)
        d1, _, info1 = dijkstra(g, s, t)
        d2, _, _ = dijkstra_array(g, s, t)
        d3, _, info3 = astar(g, s, t)
        assert d1[t] == pytest.approx(d2[t])
        assert d1[t] == pytest.approx(d3[t])
        assert info3["visited"] <= info1["visited"]


def test_bfs_path_not_shorter(g):
    rnd = random.Random(3)
    for _ in range(10):
        s, t = rnd.randrange(g.n), rnd.randrange(g.n)
        dist, _, _ = dijkstra(g, s, t)
        prev, _ = bfs(g, s, t)
        assert g.path_length(restore_path(prev, t)) >= dist[t] - 1e-6


def brute_force(D):
    n = len(D)
    return min(tour_length(D, [0] + list(p)) for p in itertools.permutations(range(1, n)))


@pytest.fixture(scope="module")
def matrices(g):
    rnd = random.Random(4)
    out = []
    for n in (4, 6, 8):
        nodes = rnd.sample(range(g.n), n)
        out.append(road_matrix(g, nodes)[0])
    return out


def test_exact_algorithms_are_optimal(matrices):
    for D in matrices:
        opt = brute_force(D)
        assert tour_length(D, held_karp(D)[0]) == pytest.approx(opt)
        assert tour_length(D, branch_and_bound(D)[0]) == pytest.approx(opt)


def test_heuristics_return_valid_tours(matrices):
    for D in matrices:
        n = len(D)
        nn = nearest_neighbor(D)
        opt, _ = two_opt(D, nn)
        mst, _ = mst_approx(D)
        for tour in (nn, opt, mst):
            assert tour[0] == 0 and sorted(tour) == list(range(n))
        assert tour_length(D, opt) <= tour_length(D, nn) + 1e-9
