from algorithms.dijkstra import dijkstra
from algorithms.graph import haversine, restore_path


def road_matrix(g, nodes):
    n = len(nodes)
    D = [[0.0] * n for _ in range(n)]
    prevs = []
    for i, s in enumerate(nodes):
        dist, prev, _ = dijkstra(g, s)
        prevs.append(prev)
        for j, t in enumerate(nodes):
            D[i][j] = dist[t]
    return D, prevs


def air_matrix(g, nodes):
    return [[haversine(g.coords[a], g.coords[b]) for b in nodes] for a in nodes]


def tour_geometry(g, nodes, prevs, tour):
    coords = []
    for a, b in zip(tour, tour[1:] + [tour[0]]):
        path = restore_path(prevs[a], nodes[b])
        coords.extend(g.path_coords(path))
    return coords
