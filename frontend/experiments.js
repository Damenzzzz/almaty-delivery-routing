function initExperiments() {
  Chart.defaults.font.family = "IBM Plex Sans";
  Chart.defaults.color = "#5a6a77";
  const all = BENCH.exact.concat(BENCH.large);
  const labels = all.map((r) => r.n);
  const ours = (r) => r.algos.held_karp || r.algos.two_opt;
  const avg = (rows, f) => rows.reduce((s, r) => s + f(r), 0) / rows.length;
  const at = (n) => all.find((r) => r.n === n);
  const sp = BENCH.shortest;

  const line = (key, rows, field) => ({
    label: ALGOS[key].name,
    data: rows.map((r) => (r.algos[key] ? Math.max(r.algos[key][field], 0.001) : null)),
    borderColor: ALGOS[key].color,
    backgroundColor: ALGOS[key].color,
    borderWidth: key === "two_opt" ? 3 : 2,
    pointRadius: 3,
    spanGaps: false,
  });

  new Chart(document.getElementById("ch-time"), {
    type: "line",
    data: { labels, datasets: ["held_karp", "branch_bound", "two_opt", "mst", "nn"].map((k) => line(k, all, "ms")) },
    options: { scales: { y: { type: "logarithmic", title: { display: true, text: "мс" } }, x: { title: { display: true, text: "точек вместе со складом" } } }, plugins: { legend: { labels: { boxWidth: 12 } } } },
  });

  new Chart(document.getElementById("ch-gap"), {
    type: "line",
    data: { labels: BENCH.exact.map((r) => r.n), datasets: ["nn", "mst", "air", "two_opt"].map((k) => line(k, BENCH.exact, "gap")) },
    options: { scales: { y: { min: 0, title: { display: true, text: "% от оптимума" } }, x: { title: { display: true, text: "точек вместе со складом" } } }, plugins: { legend: { labels: { boxWidth: 12 } } } },
  });

  new Chart(document.getElementById("ch-naive"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Как пришли заказы", data: all.map((r) => r.algos.naive.km), backgroundColor: ALGOS.naive.color },
        { label: "Наш подход", data: all.map((r) => ours(r).km), backgroundColor: ALGOS.two_opt.color },
      ],
    },
    options: { scales: { y: { title: { display: true, text: "км" } } }, plugins: { legend: { labels: { boxWidth: 12 } } } },
  });

  const spKeys = ["dijkstra", "dijkstra_array", "astar", "bfs"];
  new Chart(document.getElementById("ch-sp"), {
    data: {
      labels: spKeys.map((k) => SP_NAMES[k]),
      datasets: [
        { type: "bar", label: "посещено вершин", data: spKeys.map((k) => sp[k].visited), backgroundColor: ["#0e8584", "#0e8584", "#e2550a", "#94a3b8"], yAxisID: "y" },
        { type: "line", label: "время, мс (лог.)", data: spKeys.map((k) => sp[k].ms), borderColor: "#14202b", backgroundColor: "#14202b", yAxisID: "y1" },
      ],
    },
    options: { scales: { y: { position: "left" }, y1: { type: "logarithmic", position: "right", grid: { drawOnChartArea: false } } }, plugins: { legend: { labels: { boxWidth: 12 } } } },
  });

  const e = BENCH.exact;
  const hkGrowth = Math.pow(e[e.length - 1].algos.held_karp.ms / e[0].algos.held_karp.ms, 1 / (e.length - 1));
  const nnGap = avg(e, (r) => r.algos.nn.gap);
  const mstGap = avg(e, (r) => r.algos.mst.gap);
  const airGap = avg(e, (r) => r.algos.air.gap);
  const optGap = avg(e, (r) => r.algos.two_opt.gap);
  const optGapLarge = avg(BENCH.large, (r) => r.algos.two_opt.gap);
  const saveVsNN = avg(all, (r) => 1 - ours(r).km / r.algos.nn.km) * 100;
  const saveVsMst = avg(all, (r) => 1 - ours(r).km / r.algos.mst.km) * 100;
  const n20 = at(20), n100 = at(100), n12 = at(12);
  const naiveX20 = n20.algos.naive.km / ours(n20).km;
  const naiveX100 = n100.algos.naive.km / ours(n100).km;
  const heapX = sp.dijkstra_array.ms / sp.dijkstra.ms;
  const astarX = sp.dijkstra.visited / sp.astar.visited;

  const V = {
    naiveX20: fmt(naiveX20), nnGap: fmt(nnGap) + "%", ourGapLarge: "+" + fmt(optGapLarge) + "%", mstGap: fmt(mstGap) + "%",
    hkGrowth: fmt(hkGrowth), opt100: fmt(n100.algos.two_opt.ms, 0) + " мс", detour: fmt(BENCH.roads.detour, 2),
    asym: fmt(BENCH.roads.asym_pct, 0) + "%", heapX: fmt(heapX, 0), astarX: fmt(astarX), bfsExtra: fmt(sp.bfs.extra_pct) + "%",
  };
  document.querySelectorAll("[data-v]").forEach((el) => { el.textContent = V[el.dataset.v]; });

  document.getElementById("d-asym").textContent = V.asym;
  document.getElementById("d-detour").textContent = V.detour + " раза";
  document.getElementById("w-naive").textContent = "×" + fmt(naiveX20);
  document.getElementById("w-nn").textContent = "−" + fmt(saveVsNN) + "%";
  document.getElementById("w-mst").textContent = "−" + fmt(saveVsMst) + "%";
  document.getElementById("w-hk").textContent = "×" + fmt(hkGrowth);
  document.getElementById("w-air").textContent = "×" + fmt(BENCH.roads.detour, 2);
  document.getElementById("w-sp").textContent = "×" + fmt(heapX, 0);

  document.getElementById("tk-time").textContent =
    `Held-Karp: ${fmt(e[0].algos.held_karp.ms, 2)} мс на 5 точках и ${fmt(n12.algos.held_karp.ms, 1)} мс на 12 — примерно ×${fmt(hkGrowth)} за каждую точку. ` +
    `B&B на 12 точках уже ${fmt(n12.algos.branch_bound.ms, 0)} мс. 2-opt даже на 100 точках укладывается в ${fmt(n100.algos.two_opt.ms, 0)} мс.`;
  document.getElementById("tk-gap").textContent =
    `В среднем по n = 5…12: жадный +${fmt(nnGap)}%, MST +${fmt(mstGap)}%, 2-opt по прямой +${fmt(airGap)}%, наш 2-opt +${fmt(optGap)}%. ` +
    `На 12 точках мы и так берём точный Held-Karp, поэтому наш ответ там = оптимум.`;
  document.getElementById("tk-naive").textContent =
    `На 20 точках «как пришли» — ${fmt(n20.algos.naive.km)} км, у нас ${fmt(ours(n20).km)} км (×${fmt(naiveX20)}). На 100 точках разница уже ×${fmt(naiveX100)}: каждый новый адрес в случайном порядке добавляет поездку через центр.`;
  document.getElementById("tk-sp").textContent =
    `A* в среднем посещает ${fmt(sp.astar.visited, 0)} вершин против ${fmt(sp.dijkstra.visited, 0)} у Дейкстры (×${fmt(astarX)} меньше). ` +
    `Куча быстрее версии O(V²) в ${fmt(heapX, 0)} раз. BFS находит путь на ${fmt(sp.bfs.extra_pct)}% длиннее.`;

  document.getElementById("c-pct").value = Math.round(saveVsNN);
  document.getElementById("c-note").textContent =
    `По экспериментам: наш маршрут в среднем на ${fmt(saveVsNN)}% короче жадного «к ближайшему» и в ${fmt(naiveX20)} раза короче порядка «как пришли» (20 точек). Остальные параметры — допущения, их можно менять.`;
  ["c-cour", "c-km", "c-cost", "c-pct"].forEach((id) => document.getElementById(id).addEventListener("input", calc));
  calc();
}

function calc() {
  const v = (id) => +document.getElementById(id).value || 0;
  const kmSaved = v("c-cour") * v("c-km") * 26 * v("c-pct") / 100;
  document.getElementById("c-kmout").textContent = Math.round(kmSaved).toLocaleString("ru-RU") + " км";
  document.getElementById("c-money").textContent = Math.round(kmSaved * v("c-cost")).toLocaleString("ru-RU") + " ₸";
}
