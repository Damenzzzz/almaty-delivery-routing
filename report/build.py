import json
import random
import subprocess
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

from algorithms.graph import Graph, load_points
from algorithms.matrix import road_matrix, tour_geometry
from algorithms.tsp import held_karp, nearest_neighbor, tour_length

ROOT = Path(__file__).parent.parent
OUT = Path(__file__).parent
FIG = OUT / "fig"
FIG.mkdir(exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

C = {"naive": "#94a3b8", "nn": "#d39e00", "two_opt": "#e2550a", "mst": "#6c55c4", "air": "#3b82f6", "held_karp": "#0e8584", "branch_bound": "#14202b"}
N = {"naive": "Arrival order", "nn": "Nearest Neighbor", "two_opt": "NN + 2-opt", "mst": "MST walk", "air": "2-opt on straight lines", "held_karp": "Held-Karp", "branch_bound": "Branch & Bound"}

plt.rcParams.update({"font.family": "Helvetica", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#9aa5ae", "axes.labelcolor": "#33414d", "xtick.color": "#5a6a77", "ytick.color": "#5a6a77", "axes.grid": True, "grid.color": "#e4e9ec", "grid.linewidth": 0.6, "legend.frameon": False})

g = Graph(ROOT / "data/almaty_graph.json")
points = load_points(ROOT / "data/pharmacies.csv")
B = json.load(open(ROOT / "experiments/results.json"))
raw = json.load(open(ROOT / "data/almaty_graph.json"))


def xy(p):
    return (p[1], p[0])


def fig_map():
    rnd = random.Random(7)
    chosen = rnd.sample(points, 9)
    depot = g.nearest(*g.depot)
    nodes = [depot] + [g.nearest(p["lat"], p["lon"]) for p in chosen]
    D, prevs = road_matrix(g, nodes)
    tour, _ = held_karp(D)
    nn = nearest_neighbor(D)
    line = tour_geometry(g, nodes, prevs, tour)

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    segs = [[xy(p) for p in e[3]] for e in raw["edges"]]
    ax.add_collection(LineCollection(segs, colors="#b9c4cc", linewidths=0.5))
    ax.scatter([p["lon"] for p in points], [p["lat"] for p in points], s=7, c="white", edgecolors="#0e8584", linewidths=0.8, zorder=3)
    ax.plot([p[1] for p in line], [p[0] for p in line], color="#e2550a", lw=2.0, zorder=4, solid_capstyle="round")
    for k, idx in enumerate(tour[1:], 1):
        lat, lon = g.coords[nodes[idx]]
        ax.scatter(lon, lat, s=120, c="white", edgecolors="#e2550a", linewidths=1.5, zorder=5)
        ax.text(lon, lat, str(k), ha="center", va="center", fontsize=7, fontweight="bold", zorder=6)
    ax.scatter(g.depot[1], g.depot[0], s=150, c="#14202b", marker="s", zorder=6)
    b = g.bbox
    ax.set_xlim(b[1], b[3])
    ax.set_ylim(b[0], b[2])
    ax.set_aspect(1 / 0.728)
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("#d3dbe0")
    fig.tight_layout(pad=0.2)
    fig.savefig(FIG / "map.png", dpi=220)
    plt.close(fig)
    return tour_length(D, tour) / 1000, tour_length(D, nn) / 1000


def fig_time():
    rows = B["exact"] + B["large"]
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    for k in ["held_karp", "branch_bound", "two_opt", "mst", "nn"]:
        xs = [r["n"] for r in rows if k in r["algos"]]
        ys = [max(r["algos"][k]["ms"], 0.001) for r in rows if k in r["algos"]]
        ax.plot(xs, ys, marker="o", ms=3, lw=2.2 if k == "two_opt" else 1.4, color=C[k], label=N[k])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([5, 8, 12, 20, 50, 100])
    ax.set_xticklabels(["5", "8", "12", "20", "50", "100"])
    ax.minorticks_off()
    ax.set_xlabel("points incl. depot")
    ax.set_ylabel("time, ms")
    ax.legend(fontsize=6.5, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, handlelength=1.5, columnspacing=0.8)
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / "time.png", dpi=220)
    plt.close(fig)


def fig_gap():
    rows = B["exact"]
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    for k in ["mst", "nn", "air", "two_opt"]:
        ax.plot([r["n"] for r in rows], [r["algos"][k]["gap"] for r in rows], marker="o", ms=3, lw=2.2 if k == "two_opt" else 1.4, color=C[k], label=N[k])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("points incl. depot")
    ax.set_ylabel("% above optimum")
    ax.legend(fontsize=6.5, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, handlelength=1.5, columnspacing=0.8)
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / "gap.png", dpi=220)
    plt.close(fig)


def fig_naive():
    rows = B["exact"] + B["large"]
    ours = lambda r: r["algos"].get("held_karp", r["algos"]["two_opt"])["km"]
    xs = list(range(len(rows)))
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    ax.bar([x - 0.2 for x in xs], [r["algos"]["naive"]["km"] for r in rows], width=0.4, color=C["naive"], label="Arrival order")
    ax.bar([x + 0.2 for x in xs], [ours(r) for r in rows], width=0.4, color=C["two_opt"], label="Our method")
    ax.set_xticks(xs)
    ax.set_xticklabels([r["n"] for r in rows])
    ax.set_xlabel("points incl. depot")
    ax.set_ylabel("tour length, km")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / "naive.png", dpi=220)
    plt.close(fig)


def fig_sp():
    sp = B["shortest"]
    keys = ["dijkstra", "dijkstra_array", "astar", "bfs"]
    names = ["Dijkstra\n(heap)", "Dijkstra\n(array)", "A*", "BFS"]
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    ax.bar(names, [sp[k]["visited"] for k in keys], color=["#0e8584", "#0e8584", "#e2550a", "#94a3b8"], width=0.6)
    for i, k in enumerate(keys):
        ax.text(i, sp[k]["visited"] + 25, f'{sp[k]["visited"]:.0f}', ha="center", fontsize=7.5)
    ax.set_ylabel("nodes settled per query")
    ax.grid(axis="x", visible=False)
    fig.tight_layout(pad=0.3)
    fig.savefig(FIG / "sp.png", dpi=220)
    plt.close(fig)


def numbers(map_opt, map_nn):
    e, L, sp = B["exact"], B["large"], B["shortest"]
    allr = e + L
    ours = lambda r: r["algos"].get("held_karp", r["algos"]["two_opt"])["km"]
    at = lambda n: next(r for r in allr if r["n"] == n)
    hk0, hk12 = e[0]["algos"]["held_karp"]["ms"], e[-1]["algos"]["held_karp"]["ms"]
    return {
        "nodes": f'{B["graph"]["nodes"]:,}', "edges": f'{B["graph"]["edges"]:,}', "points": B["graph"]["points"],
        "dij": f'{sp["dijkstra"]["ms"]:.2f}', "arr": f'{sp["dijkstra_array"]["ms"]:.1f}', "ast": f'{sp["astar"]["ms"]:.2f}', "bfs": f'{sp["bfs"]["ms"]:.2f}',
        "vdij": f'{sp["dijkstra"]["visited"]:.0f}', "vast": f'{sp["astar"]["visited"]:.0f}', "vbfs": f'{sp["bfs"]["visited"]:.0f}',
        "heapx": f'{sp["dijkstra_array"]["ms"] / sp["dijkstra"]["ms"]:.0f}', "astx": f'{sp["dijkstra"]["visited"] / sp["astar"]["visited"]:.1f}', "bfsx": f'{sp["bfs"]["extra_pct"]:.1f}',
        "detour": f'{B["roads"]["detour"]:.2f}', "detpct": f'{(B["roads"]["detour"] - 1) * 100:.0f}', "asym": f'{B["roads"]["asym_pct"]:.0f}',
        "g_nn": f'{mean(r["algos"]["nn"]["gap"] for r in e):.1f}', "g_mst": f'{mean(r["algos"]["mst"]["gap"] for r in e):.1f}',
        "g_air": f'{mean(r["algos"]["air"]["gap"] for r in e):.1f}', "g_2opt": f'{mean(r["algos"]["two_opt"]["gap"] for r in e):.1f}',
        "hkgrow": f'{(hk12 / hk0) ** (1 / (len(e) - 1)):.1f}', "hk12": f'{hk12:.1f}', "bb12": f'{e[-1]["algos"]["branch_bound"]["ms"]:.0f}',
        "bbx": f'{e[-1]["algos"]["branch_bound"]["ms"] / hk12:.0f}', "opt100": f'{at(100)["algos"]["two_opt"]["ms"]:.0f}',
        "nv20": f'{at(20)["algos"]["naive"]["km"]:.1f}', "our20": f'{ours(at(20)):.1f}', "x20": f'{at(20)["algos"]["naive"]["km"] / ours(at(20)):.1f}',
        "x100": f'{at(100)["algos"]["naive"]["km"] / ours(at(100)):.1f}',
        "sv_nn": f'{mean(1 - ours(r) / r["algos"]["nn"]["km"] for r in allr) * 100:.1f}', "sv_mst": f'{mean(1 - ours(r) / r["algos"]["mst"]["km"] for r in allr) * 100:.1f}',
        "o50": f'{at(50)["algos"]["two_opt"]["gap"]:.1f}', "a50": f'{at(50)["algos"]["air"]["gap"]:.1f}',
        "o100": f'{at(100)["algos"]["two_opt"]["gap"]:.1f}', "a100": f'{at(100)["algos"]["air"]["gap"]:.1f}',
        "biz_km": f'{round(20800 * mean(1 - ours(r) / r["algos"]["nn"]["km"] for r in allr), -2):,.0f}',
        "biz_money": f'{round(20800 * mean(1 - ours(r) / r["algos"]["nn"]["km"] for r in allr) * 45, -3):,.0f}',
        "map_opt": f"{map_opt:.2f}", "map_nn": f"{map_nn:.2f}", "map_pct": f"{(1 - map_opt / map_nn) * 100:.1f}",
    }


def gap_table():
    rows = B["exact"] + B["large"]
    keys = ["naive", "nn", "mst", "air", "two_opt", "held_karp", "branch_bound"]
    head = "<tr><th>n</th>" + "".join(f"<th>{N[k]}</th>" for k in keys) + "</tr>"
    body = ""
    for r in rows:
        cells = ""
        for k in keys:
            a = r["algos"].get(k)
            cells += f'<td>{a["km"]:.1f} <span>{a["ms"]:.2f}</span></td>' if a else "<td>—</td>"
        body += f"<tr><td>{r['n']}</td>{cells}</tr>"
    return f"<table class='num'>{head}{body}</table>"


def main():
    map_opt, map_nn = fig_map()
    fig_time()
    fig_gap()
    fig_naive()
    fig_sp()
    v = numbers(map_opt, map_nn)
    html = (OUT / "template.html").read_text(encoding="utf-8")
    for k, val in v.items():
        html = html.replace("{{" + k + "}}", str(val))
    html = html.replace("{{gap_table}}", gap_table())
    (OUT / "report.html").write_text(html, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={OUT / 'report.pdf'}", (OUT / "report.html").as_uri()], check=True, capture_output=True)
    print("ok", OUT / "report.pdf")


main()
