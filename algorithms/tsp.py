INF = float("inf")


def tour_length(D, tour):
    return sum(D[a][b] for a, b in zip(tour, tour[1:] + [tour[0]]))


def nearest_neighbor(D):
    n = len(D)
    tour = [0]
    used = [False] * n
    used[0] = True
    for _ in range(n - 1):
        u = tour[-1]
        v = min((j for j in range(n) if not used[j]), key=lambda j: D[u][j])
        used[v] = True
        tour.append(v)
    return tour


def two_opt(D, tour):
    tour = tour[:]
    best = tour_length(D, tour)
    history = [{"tour": tour[:], "length": best}]
    improved = True
    while improved:
        improved = False
        for i in range(1, len(tour) - 1):
            for j in range(i + 1, len(tour)):
                new = tour[:i] + tour[i:j + 1][::-1] + tour[j + 1:]
                length = tour_length(D, new)
                if length < best - 1e-9:
                    tour, best = new, length
                    history.append({"tour": tour[:], "length": best, "i": i, "j": j})
                    improved = True
    return tour, history


def mst_approx(D):
    n = len(D)
    S = [[min(D[i][j], D[j][i]) for j in range(n)] for i in range(n)]
    in_tree = [False] * n
    key = [INF] * n
    parent = [-1] * n
    key[0] = 0
    children = [[] for _ in range(n)]
    for _ in range(n):
        u = min((i for i in range(n) if not in_tree[i]), key=lambda i: key[i])
        in_tree[u] = True
        if parent[u] != -1:
            children[parent[u]].append(u)
        for v in range(n):
            if not in_tree[v] and S[u][v] < key[v]:
                key[v] = S[u][v]
                parent[v] = u
    tour = []
    stack = [0]
    while stack:
        u = stack.pop()
        tour.append(u)
        stack.extend(sorted(children[u], key=lambda v: -S[u][v]))
    edges = [[parent[v], v] for v in range(1, n)]
    return tour, edges


def held_karp(D):
    n = len(D)
    if n <= 2:
        return list(range(n)), 0
    m = n - 1
    full = (1 << m) - 1
    dp = [[INF] * n for _ in range(full + 1)]
    par = [[-1] * n for _ in range(full + 1)]
    for j in range(1, n):
        dp[1 << (j - 1)][j] = D[0][j]
    for mask in range(1, full + 1):
        for j in range(1, n):
            if not mask & (1 << (j - 1)) or dp[mask][j] == INF:
                continue
            for k in range(1, n):
                if mask & (1 << (k - 1)):
                    continue
                nm = mask | (1 << (k - 1))
                cost = dp[mask][j] + D[j][k]
                if cost < dp[nm][k]:
                    dp[nm][k] = cost
                    par[nm][k] = j
    last = min(range(1, n), key=lambda j: dp[full][j] + D[j][0])
    tour = []
    mask, j = full, last
    while j != -1:
        tour.append(j)
        pj = par[mask][j]
        mask ^= 1 << (j - 1)
        j = pj
    tour.append(0)
    return tour[::-1], (full + 1) * m


def branch_and_bound(D, start_tour=None):
    n = len(D)
    if n <= 2:
        return list(range(n)), {"nodes": 1, "pruned": 0}
    min_out = [min(D[i][j] for j in range(n) if j != i) for i in range(n)]
    best_tour = start_tour[:] if start_tour else nearest_neighbor(D)
    best = tour_length(D, best_tour)
    stats = {"nodes": 0, "pruned": 0}
    visited = [False] * n
    visited[0] = True
    path = [0]

    def go(cost, rest):
        nonlocal best, best_tour
        stats["nodes"] += 1
        u = path[-1]
        if len(path) == n:
            if cost + D[u][0] < best:
                best = cost + D[u][0]
                best_tour = path[:]
            return
        for v in sorted(range(n), key=lambda v: D[u][v]):
            if visited[v]:
                continue
            new_cost = cost + D[u][v]
            if new_cost + rest >= best:
                stats["pruned"] += 1
                continue
            visited[v] = True
            path.append(v)
            go(new_cost, rest - min_out[v])
            path.pop()
            visited[v] = False

    go(0, sum(min_out[1:]))
    return best_tour, stats
