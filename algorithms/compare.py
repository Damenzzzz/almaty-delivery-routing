import time

from algorithms.tsp import branch_and_bound, held_karp, mst_approx, nearest_neighbor, tour_length, two_opt

EXACT_LIMIT = 13


def timed(fn, *args):
    start = time.perf_counter()
    result = fn(*args)
    return result, (time.perf_counter() - start) * 1000


def run_all(D, A):
    n = len(D)
    res = {}
    res["naive"] = {"tour": list(range(n)), "ms": 0.0}

    nn, ms_nn = timed(nearest_neighbor, D)
    res["nn"] = {"tour": nn, "ms": ms_nn}

    (opt, history), ms = timed(two_opt, D, nn)
    res["two_opt"] = {"tour": opt, "ms": ms_nn + ms, "history": history}

    (mst, edges), ms = timed(mst_approx, D)
    res["mst"] = {"tour": mst, "ms": ms, "edges": edges}

    start = time.perf_counter()
    air_tour, _ = two_opt(A, nearest_neighbor(A))
    res["air"] = {"tour": air_tour, "ms": (time.perf_counter() - start) * 1000}

    if n <= EXACT_LIMIT:
        (hk, states), ms = timed(held_karp, D)
        res["held_karp"] = {"tour": hk, "ms": ms, "states": states}
        (bb, stats), ms = timed(branch_and_bound, D, nn)
        res["branch_bound"] = {"tour": bb, "ms": ms, **stats}

    for r in res.values():
        r["length"] = tour_length(D, r["tour"])
    best = res["held_karp"]["length"] if "held_karp" in res else min(r["length"] for r in res.values())
    for r in res.values():
        r["gap"] = (r["length"] / best - 1) * 100 if best > 0 else 0.0
    return res
