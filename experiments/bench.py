import json
import random
import time
from pathlib import Path
from statistics import mean

from algorithms.astar import astar
from algorithms.compare import run_all
from algorithms.dijkstra import bfs, dijkstra, dijkstra_array
from algorithms.graph import Graph, load_points, restore_path
from algorithms.matrix import air_matrix, road_matrix

ROOT = Path(__file__).parent.parent
rnd = random.Random(42)


def ms(fn, *args):
    start = time.perf_counter()
    result = fn(*args)
    return result, (time.perf_counter() - start) * 1000


def bench_shortest(g, pairs=40):
    rows = {k: {"ms": [], "visited": []} for k in ("dijkstra", "dijkstra_array", "astar", "bfs")}
    bfs_extra = []
    for _ in range(pairs):
        s, t = rnd.randrange(g.n), rnd.randrange(g.n)
        (dist, _, info), t1 = ms(dijkstra, g, s, t)
        rows["dijkstra"]["ms"].append(t1)
        rows["dijkstra"]["visited"].append(info["visited"])
        (_, _, info), t2 = ms(dijkstra_array, g, s, t)
        rows["dijkstra_array"]["ms"].append(t2)
        rows["dijkstra_array"]["visited"].append(info["visited"])
        (_, _, info), t3 = ms(astar, g, s, t)
        rows["astar"]["ms"].append(t3)
        rows["astar"]["visited"].append(info["visited"])
        (prev, info), t4 = ms(bfs, g, s, t)
        rows["bfs"]["ms"].append(t4)
        rows["bfs"]["visited"].append(info["visited"])
        if dist[t] > 0:
            bfs_extra.append((g.path_length(restore_path(prev, t)) / dist[t] - 1) * 100)
    out = {k: {"ms": mean(v["ms"]), "visited": mean(v["visited"])} for k, v in rows.items()}
    out["bfs"]["extra_pct"] = mean(bfs_extra)
    return out


def bench_tsp(g, depot, point_nodes, sizes, trials, extra=None):
    out = []
    for n in sizes:
        agg = {}
        for _ in range(trials):
            nodes = [depot] + rnd.sample(point_nodes, n - 1)
            D, _ = road_matrix(g, nodes)
            A = air_matrix(g, nodes)
            res = run_all(D, A)
            if extra is not None:
                for i in range(n):
                    for j in range(n):
                        if i != j and A[i][j] > 50:
                            extra["detour"].append(D[i][j] / A[i][j])
                            extra["asym"].append(abs(D[i][j] - D[j][i]) > 50)
            for name, r in res.items():
                a = agg.setdefault(name, {"ms": [], "gap": [], "km": []})
                a["ms"].append(r["ms"])
                a["gap"].append(r["gap"])
                a["km"].append(r["length"] / 1000)
        out.append({"n": n, "algos": {k: {"ms": mean(v["ms"]), "gap": mean(v["gap"]), "km": mean(v["km"])} for k, v in agg.items()}})
        print("n =", n, {k: round(v["gap"], 1) for k, v in out[-1]["algos"].items()})
    return out


def main():
    g = Graph(ROOT / "data" / "almaty_graph.json")
    depot = g.nearest(*g.depot)
    point_nodes = sorted({g.nearest(p["lat"], p["lon"]) for p in load_points(ROOT / "data" / "pharmacies.csv")} - {depot})

    results = {"graph": {"nodes": g.n, "edges": sum(len(a) for a in g.adj), "points": len(point_nodes)}}
    results["shortest"] = bench_shortest(g)
    print("shortest:", results["shortest"])
    extra = {"detour": [], "asym": []}
    results["exact"] = bench_tsp(g, depot, point_nodes, range(5, 13), 10, extra)
    results["large"] = bench_tsp(g, depot, point_nodes, [20, 50, 100], 8)
    results["roads"] = {"detour": mean(extra["detour"]), "asym_pct": mean(extra["asym"]) * 100}
    print("roads:", results["roads"])
    (ROOT / "experiments" / "results.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
