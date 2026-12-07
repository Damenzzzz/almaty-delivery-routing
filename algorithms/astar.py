import heapq

from algorithms.graph import haversine

INF = float("inf")


def astar(g, s, t, trace=False):
    target = g.coords[t]
    dist = [INF] * g.n
    prev = [-1] * g.n
    done = [False] * g.n
    dist[s] = 0
    heap = [(haversine(g.coords[s], target), s)]
    steps = []
    stale = 0
    while heap:
        f, u = heapq.heappop(heap)
        if done[u]:
            stale += 1
            continue
        done[u] = True
        relaxed = []
        for v, w in g.adj[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
                heapq.heappush(heap, (dist[v] + haversine(g.coords[v], target), v))
                relaxed.append(v)
        if trace:
            top = heapq.nsmallest(5, heap)
            steps.append({"u": u, "d": round(dist[u]), "relax": relaxed, "heap": [[round(x), y] for x, y in top], "size": len(heap)})
        if u == t:
            break
    return dist, prev, {"visited": sum(done), "stale": stale, "steps": steps}
