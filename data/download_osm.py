import csv
import json
import math
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from pathlib import Path

SOUTH, WEST, NORTH, EAST = 43.215, 76.88, 43.265, 76.96
DEPOT = (43.2556, 76.9445)
MIRRORS = ["https://overpass-api.de/api/interpreter", "https://lz4.overpass-api.de/api/interpreter", "https://z.overpass-api.de/api/interpreter"]
HERE = Path(__file__).parent

ROADS = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link"


def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    for url in MIRRORS:
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "algos-course-project"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception as e:
            print(url, "failed:", e)
    raise RuntimeError("overpass unavailable")


def haversine(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def download_roads():
    bbox = f"{SOUTH},{WEST},{NORTH},{EAST}"
    q = f'[out:json][timeout:180];way["highway"~"^({ROADS})$"]({bbox});out body;>;out skel qt;'
    res = overpass(q)
    coords = {}
    ways = []
    for e in res["elements"]:
        if e["type"] == "node":
            coords[e["id"]] = (e["lat"], e["lon"])
        elif e["type"] == "way":
            ways.append(e)
    return coords, ways


def build_graph(coords, ways):
    used = defaultdict(int)
    for w in ways:
        for i, n in enumerate(w["nodes"]):
            used[n] += 1
            if i == 0 or i == len(w["nodes"]) - 1:
                used[n] += 1

    edges = {}
    for w in ways:
        tags = w.get("tags", {})
        oneway = tags.get("oneway", "no")
        if tags.get("junction") == "roundabout" and oneway == "no":
            oneway = "yes"
        nodes = [n for n in w["nodes"] if n in coords]
        if oneway == "-1":
            nodes = nodes[::-1]
            oneway = "yes"
        seg = [nodes[0]]
        for n in nodes[1:]:
            seg.append(n)
            if used[n] >= 2:
                geom = [coords[x] for x in seg]
                length = sum(haversine(geom[i], geom[i + 1]) for i in range(len(geom) - 1))
                u, v = seg[0], seg[-1]
                if u != v:
                    if (u, v) not in edges or edges[(u, v)][0] > length:
                        edges[(u, v)] = (length, geom)
                    if oneway not in ("yes", "true", "1"):
                        if (v, u) not in edges or edges[(v, u)][0] > length:
                            edges[(v, u)] = (length, geom[::-1])
                seg = [n]
    return edges


def strongly_connected_part(edges, coords):
    fwd = defaultdict(list)
    back = defaultdict(list)
    for u, v in edges:
        fwd[u].append(v)
        back[v].append(u)
    center = ((SOUTH + NORTH) / 2, (WEST + EAST) / 2)
    start = min(fwd, key=lambda n: haversine(coords[n], center))

    def bfs(adj):
        seen = {start}
        q = deque([start])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return seen

    return bfs(fwd) & bfs(back)


def download_pharmacies():
    bbox = f"{SOUTH},{WEST},{NORTH},{EAST}"
    q = f'[out:json][timeout:60];(node["amenity"="pharmacy"]({bbox});way["amenity"="pharmacy"]({bbox}););out center tags;'
    res = overpass(q)
    rows = []
    for e in res["elements"]:
        lat = e.get("lat") or e["center"]["lat"]
        lon = e.get("lon") or e["center"]["lon"]
        tags = e.get("tags", {})
        name = tags.get("name") or tags.get("brand") or "Аптека"
        street = tags.get("addr:street", "")
        house = tags.get("addr:housenumber", "")
        rows.append({"osm_id": e["id"], "name": name, "address": f"{street} {house}".strip(), "lat": lat, "lon": lon})
    return rows


def main():
    coords, ways = download_roads()
    edges = build_graph(coords, ways)
    keep = strongly_connected_part(edges, coords)
    ids = {n: i for i, n in enumerate(sorted(keep))}
    nodes = [[round(coords[n][0], 6), round(coords[n][1], 6)] for n in sorted(keep)]
    out_edges = []
    for (u, v), (length, geom) in edges.items():
        if u in keep and v in keep:
            out_edges.append([ids[u], ids[v], round(length, 1), [[round(a, 6), round(b, 6)] for a, b in geom]])
    graph = {"bbox": [SOUTH, WEST, NORTH, EAST], "depot": DEPOT, "nodes": nodes, "edges": out_edges}
    (HERE / "almaty_graph.json").write_text(json.dumps(graph, separators=(",", ":")))
    print("ways:", len(ways), "nodes:", len(nodes), "edges:", len(out_edges))

    rows = download_pharmacies()
    with open(HERE / "pharmacies.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["osm_id", "name", "address", "lat", "lon"])
        w.writeheader()
        w.writerows(rows)
    print("pharmacies:", len(rows))


if __name__ == "__main__":
    main()
