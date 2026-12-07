import csv
import json
import math


def haversine(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


class Graph:
    def __init__(self, path):
        data = json.load(open(path, encoding="utf-8"))
        self.coords = data["nodes"]
        self.n = len(self.coords)
        self.depot = data["depot"]
        self.bbox = data["bbox"]
        self.adj = [[] for _ in range(self.n)]
        self.geom = {}
        for u, v, w, geom in data["edges"]:
            self.adj[u].append((v, w))
            self.geom[(u, v)] = geom

    def nearest(self, lat, lon):
        return min(range(self.n), key=lambda i: haversine(self.coords[i], (lat, lon)))

    def path_coords(self, path):
        out = [self.coords[path[0]]]
        for u, v in zip(path, path[1:]):
            out.extend(self.geom[(u, v)][1:])
        return out

    def path_length(self, path):
        total = 0
        for u, v in zip(path, path[1:]):
            total += min(w for x, w in self.adj[u] if x == v)
        return total


def restore_path(prev, t):
    if prev[t] == -1:
        return [t]
    path = []
    while t != -1:
        path.append(t)
        t = prev[t]
    return path[::-1]


def load_points(path):
    with open(path, encoding="utf-8") as f:
        return [
            {"id": i, "name": r["name"], "address": r["address"], "lat": float(r["lat"]), "lon": float(r["lon"])}
            for i, r in enumerate(csv.DictReader(f))
        ]
