import json
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from algorithms.astar import astar
from algorithms.compare import EXACT_LIMIT, run_all
from algorithms.dijkstra import bfs, dijkstra, dijkstra_array
from algorithms.graph import Graph, load_points, restore_path
from algorithms.matrix import air_matrix, road_matrix, tour_geometry

ROOT = Path(__file__).parent.parent
g = Graph(ROOT / "data" / "almaty_graph.json")
depot = g.nearest(*g.depot)
points = load_points(ROOT / "data" / "pharmacies.csv")
for p in points:
    p["node"] = g.nearest(p["lat"], p["lon"])

app = FastAPI(title="Almaty Delivery Routing")


@app.get("/api/graph")
def graph():
    segments = [geom for (u, v), geom in g.geom.items() if u < v or (v, u) not in g.geom]
    return {
        "bbox": g.bbox,
        "depot": {"node": depot, "lat": g.coords[depot][0], "lon": g.coords[depot][1]},
        "nodes": g.coords,
        "segments": segments,
        "stats": {"nodes": g.n, "edges": sum(len(a) for a in g.adj), "points": len(points)},
    }


@app.get("/api/points")
def get_points():
    return points


@app.get("/api/shortest")
def shortest(s: int, t: int):
    if not (0 <= s < g.n and 0 <= t < g.n):
        raise HTTPException(400, "bad node")
    out = {}
    for name, run in (
        ("dijkstra", lambda tr: dijkstra(g, s, t, tr)),
        ("astar", lambda tr: astar(g, s, t, tr)),
    ):
        start = time.perf_counter()
        run(False)
        ms = (time.perf_counter() - start) * 1000
        dist, prev, info = run(True)
        path = restore_path(prev, t)
        out[name] = {"length": dist[t], "ms": ms, "visited": info["visited"], "stale": info["stale"],
                     "path": g.path_coords(path), "steps": info["steps"]}

    start = time.perf_counter()
    prev, info = bfs(g, s, t)
    ms = (time.perf_counter() - start) * 1000
    path = restore_path(prev, t)
    out["bfs"] = {"length": g.path_length(path), "ms": ms, "visited": info["visited"], "edges": len(path) - 1,
                  "path": g.path_coords(path), "steps": info["steps"]}

    start = time.perf_counter()
    dist, _, info = dijkstra_array(g, s, t)
    out["dijkstra_array"] = {"length": dist[t], "ms": (time.perf_counter() - start) * 1000, "visited": info["visited"]}
    return out


class RouteRequest(BaseModel):
    points: list[int]


@app.post("/api/route")
def route(req: RouteRequest):
    if not req.points:
        raise HTTPException(400, "no points")
    nodes = [depot] + req.points
    start = time.perf_counter()
    D, prevs = road_matrix(g, nodes)
    matrix_ms = (time.perf_counter() - start) * 1000
    A = air_matrix(g, nodes)
    results = run_all(D, A)
    for r in results.values():
        r["geometry"] = tour_geometry(g, nodes, prevs, r["tour"])
    pair_paths = {}
    if len(nodes) <= 25:
        for i in range(len(nodes)):
            for j in range(len(nodes)):
                if i != j:
                    pair_paths[f"{i}-{j}"] = g.path_coords(restore_path(prevs[i], nodes[j]))
    return {
        "pair_paths": pair_paths,
        "nodes": nodes,
        "coords": [g.coords[v] for v in nodes],
        "matrix": [[round(x / 1000, 2) for x in row] for row in D],
        "air": [[round(x / 1000, 2) for x in row] for row in A],
        "matrix_ms": matrix_ms,
        "exact_limit": EXACT_LIMIT,
        "results": results,
    }


@app.get("/api/bench")
def bench():
    path = ROOT / "experiments" / "results.json"
    if not path.exists():
        raise HTTPException(404, "run experiments/bench.py first")
    return json.loads(path.read_text())


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
