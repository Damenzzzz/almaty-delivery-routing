import heapq
from collections import deque

INF = float("inf")


def dijkstra(g, s, t=None, trace=False):
    dist = [INF] * g.n
    prev = [-1] * g.n
    done = [False] * g.n
    dist[s] = 0
    heap = [(0, s)]
    steps = []
    stale = 0
    while heap:
        d, u = heapq.heappop(heap)
        if done[u]:
            stale += 1
            continue
        done[u] = True
        relaxed = []
        for v, w in g.adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                prev[v] = u
                heapq.heappush(heap, (dist[v], v))
                relaxed.append(v)
        if trace:
            top = heapq.nsmallest(5, heap)
            steps.append({"u": u, "d": round(d), "relax": relaxed, "heap": [[round(x), y] for x, y in top], "size": len(heap)})
        if u == t:
            break
    return dist, prev, {"visited": sum(done), "stale": stale, "steps": steps}


def dijkstra_array(g, s, t=None):
    dist = [INF] * g.n
    prev = [-1] * g.n
    done = [False] * g.n
    dist[s] = 0
    visited = 0
    for _ in range(g.n):
        u = -1
        for i in range(g.n):
            if not done[i] and (u == -1 or dist[i] < dist[u]):
                u = i
        if u == -1 or dist[u] == INF:
            break
        done[u] = True
        visited += 1
        if u == t:
            break
        for v, w in g.adj[u]:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
    return dist, prev, {"visited": visited}


def bfs(g, s, t):
    prev = [-1] * g.n
    seen = [False] * g.n
    seen[s] = True
    q = deque([s])
    visited = 0
    steps = []
    while q:
        u = q.popleft()
        visited += 1
        relaxed = []
        for v, w in g.adj[u]:
            if not seen[v]:
                seen[v] = True
                prev[v] = u
                q.append(v)
                relaxed.append(v)
        steps.append({"u": u, "d": 0, "relax": relaxed, "heap": [], "size": len(q)})
        if u == t:
            break
    return prev, {"visited": visited, "steps": steps}
