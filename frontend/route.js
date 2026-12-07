const RT = { selected: [], data: null, algo: null, anim: null, mxKind: "road" };

const RT_EXPLAIN = {
  naive: "Везём в том порядке, в котором пришли заказы. Так часто делают без оптимизации — это базовая линия.",
  nn: "Из текущей точки едем в ближайшую ещё не посещённую. Быстро, но в конце приходится возвращаться через весь город.",
  two_opt: "Берём маршрут NN и пробуем развернуть любой кусок tour[i..j]. Если маршрут стал короче — оставляем. Повторяем, пока есть улучшения.",
  mst: "Строим минимальное остовное дерево (Прим) и обходим его в глубину. Пунктир — рёбра дерева.",
  air: "Тот же NN + 2-opt, но расстояния считаются по прямой, без графа дорог. Длина в таблице — реальная, по дорогам.",
  held_karp: "dp[S][j] — кратчайший путь от склада через множество S с концом в j. Перебирает подмножества, а не перестановки.",
  branch_bound: "Перебор в глубину. Ветка отсекается, если пройденное + минимальные выезды из оставшихся точек уже ≥ лучшего маршрута.",
};

function initRoute() {
  RT.map = makeMap("map-rt");
  drawRoads(RT.map, "#9fb0bb", 1.2, 0.7);
  RT.routeLayer = L.layerGroup().addTo(RT.map);
  RT.markers = new Map();
  POINTS.forEach((p) => {
    const m = L.circleMarker([p.lat, p.lon], { radius: 5, color: "#0e8584", weight: 2, fillColor: "#fff", fillOpacity: 1 })
      .bindTooltip(p.name + (p.address ? " · " + p.address : ""))
      .on("click", () => togglePoint(p.node))
      .addTo(RT.map);
    RT.markers.set(p.node, m);
  });
  depotMarker(RT.map);

  const sel = document.getElementById("rt-n");
  [5, 8, 10, 12, 15, 20, 30, 50].forEach((n) => sel.add(new Option(n, n, n === 10, n === 10)));
  document.getElementById("rt-rand").onclick = () => { randomPoints(+sel.value); runRoute(); };
  document.getElementById("rt-clear").onclick = () => { RT.selected = []; RT.data = null; refreshPoints(); clearRoute(); };
  document.getElementById("rt-run").onclick = runRoute;
  document.getElementById("rt-anim").onclick = animateRoute;
  document.querySelectorAll("#rt-mx-kind button").forEach((b) => {
    b.onclick = () => {
      document.querySelectorAll("#rt-mx-kind button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      RT.mxKind = b.dataset.k;
      renderMatrix();
    };
  });
  randomPoints(10);
  runRoute();
}

function randomPoints(n) {
  const nodes = [...new Set(POINTS.map((p) => p.node))].filter((v) => v !== GRAPH.depot.node);
  for (let i = nodes.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [nodes[i], nodes[j]] = [nodes[j], nodes[i]];
  }
  RT.selected = nodes.slice(0, n - 1);
  refreshPoints();
}

function togglePoint(node) {
  if (node === GRAPH.depot.node) return;
  const i = RT.selected.indexOf(node);
  if (i >= 0) RT.selected.splice(i, 1); else RT.selected.push(node);
  refreshPoints();
  document.getElementById("rt-status").textContent = "точки изменены — нажми «Построить маршрут»";
}

function refreshPoints() {
  RT.markers.forEach((m, node) => {
    const on = RT.selected.includes(node);
    m.setStyle({ fillColor: on ? "#e2550a" : "#fff", color: on ? "#e2550a" : "#0e8584", radius: on ? 7 : 5 });
  });
  const n = RT.selected.length + 1;
  document.getElementById("rt-cnt").textContent = n;
  document.getElementById("rt-perm").textContent = n > 1 ? factorialStr(n - 1) : "—";
}

function clearRoute() {
  stopRouteAnim();
  RT.routeLayer.clearLayers();
  document.querySelector("#rt-table tbody").innerHTML = "";
  document.getElementById("rt-order").innerHTML = "";
  document.getElementById("rt-status").textContent = "";
}

async function runRoute() {
  if (!RT.selected.length) return;
  stopRouteAnim();
  document.getElementById("rt-status").textContent = "считаю…";
  const t0 = performance.now();
  RT.data = await api("/api/route", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ points: RT.selected }),
  });
  document.getElementById("rt-status").textContent = `ответ сервера за ${Math.round(performance.now() - t0)} мс`;
  document.getElementById("rt-mx").textContent = fmt(RT.data.matrix_ms, 1);
  RT.algo = oursKey();
  fillRouteTable();
  showRoute(RT.algo);
  renderMatrix();
}

function oursKey() {
  return RT.data.results.held_karp ? "held_karp" : "two_opt";
}

function fillRouteTable() {
  const res = RT.data.results;
  const ours = oursKey();
  const order = ["naive", "nn", "mst", "air", "two_opt", "branch_bound", "held_karp"].filter((k) => res[k]);
  const exact = !!res.held_karp;
  document.querySelector("#rt-table tbody").innerHTML = order.map((k) => {
    const r = res[k];
    const a = ALGOS[k];
    const gap = r.gap < 0.05 ? "оптимум" : "+" + fmt(r.gap) + "%";
    let extra = "";
    if (k === "held_karp") extra = ` · ${r.states.toLocaleString("ru-RU")} состояний`;
    if (k === "branch_bound") extra = ` · узлов ${r.nodes.toLocaleString("ru-RU")}, отсечено ${r.pruned.toLocaleString("ru-RU")}`;
    if (k === "two_opt") extra = ` · улучшений: ${r.history.length - 1}`;
    const star = k === ours ? " ★ наш" : "";
    return `<tr class="click ${k === RT.algo ? "sel" : ""} ${k === ours ? "ours" : ""}" data-k="${k}">
      <td><span class="sw" style="background:${a.color}"></span>${a.name}${star}</td><td>${a.type}</td>
      <td class="r">${fmt(r.length / 1000, 2)}</td><td class="r">${exact || k !== "two_opt" ? gap : "лучший"}</td>
      <td class="r">${fmt(r.ms, 2)}</td><td class="muted">${a.cx}${extra}</td></tr>`;
  }).join("") + (exact ? "" : `<tr><td colspan="6" class="muted">Точек больше ${RT.data.exact_limit - 1}: Held-Karp и B&B не запускаются (2ⁿ и n! слишком много), отклонение считается от лучшего найденного.</td></tr>`);
  document.querySelectorAll("#rt-table tr.click").forEach((tr) => {
    tr.onclick = () => { stopRouteAnim(); RT.algo = tr.dataset.k; fillRouteTable(); showRoute(RT.algo); };
  });
}

function pairPath(i, j) {
  return RT.data.pair_paths[`${i}-${j}`] || [RT.data.coords[i], RT.data.coords[j]];
}

function drawNumbers(tour) {
  tour.forEach((idx, pos) => {
    const icon = L.divIcon({ className: "num-icon" + (idx === 0 ? " depot" : ""), html: idx === 0 ? "С" : pos, iconSize: [22, 22] });
    L.marker(RT.data.coords[idx], { icon, interactive: false }).addTo(RT.routeLayer);
  });
}

function drawTour(tour, color, closed = true) {
  const segs = [];
  for (let k = 0; k < tour.length - (closed ? 0 : 1); k++) segs.push(pairPath(tour[k], tour[(k + 1) % tour.length]));
  L.polyline(segs, { color, weight: 4.5, opacity: 0.9 }).addTo(RT.routeLayer);
}

function showRoute(k) {
  const r = RT.data.results[k];
  RT.routeLayer.clearLayers();
  L.polyline(r.geometry, { color: ALGOS[k].color, weight: 4.5, opacity: 0.9 }).addTo(RT.routeLayer);
  drawNumbers(r.tour);
  showRouteInfo(k, r.tour, r.length);
  document.getElementById("rt-explain").textContent = RT_EXPLAIN[k];
}

function showRouteInfo(k, tour, length) {
  document.getElementById("rt-sel").textContent = ALGOS[k].name;
  document.getElementById("rt-len").textContent = isNaN(length) ? "строится…" : km(length);
  const names = new Map(POINTS.map((p) => [p.node, p.name]));
  document.getElementById("rt-order").innerHTML = tour.concat([0]).map((idx, pos) => {
    const node = RT.data.nodes[idx];
    return `<div><em>${idx === 0 ? "С" : pos}</em>${idx === 0 ? "Склад" : (names.get(node) || "#" + node)}</div>`;
  }).join("");
}

function tourLen(tour) {
  const D = RT.data.matrix;
  return tour.reduce((s, a, k) => s + D[a][tour[(k + 1) % tour.length]], 0) * 1000;
}

function stopRouteAnim() {
  if (RT.anim) clearInterval(RT.anim);
  RT.anim = null;
}

function animateRoute() {
  if (!RT.data) return;
  stopRouteAnim();
  const k = RT.algo;
  const r = RT.data.results[k];
  const explain = document.getElementById("rt-explain");
  let frames = [];

  if (k === "two_opt") {
    const nn = RT.data.results.nn.tour;
    for (let i = 2; i <= nn.length; i++) frames.push({ tour: nn.slice(0, i), closed: false, text: `Шаг 1: жадный NN, точка ${i - 1} из ${nn.length - 1}`, color: ALGOS.nn.color });
    frames.push({ tour: nn, closed: true, text: `NN готов: ${km(tourLen(nn))}. Дальше 2-opt.`, color: ALGOS.nn.color });
    r.history.slice(1).forEach((h, n) => frames.push({ tour: h.tour, closed: true, color: ALGOS.two_opt.color,
      text: `2-opt, улучшение ${n + 1}/${r.history.length - 1}: развернули позиции ${h.i}..${h.j} → ${km(h.length)}` }));
  } else if (k === "mst") {
    frames.push({ mst: true, text: "Шаг 1: минимальное остовное дерево по матрице (Прим)" });
    for (let i = 2; i <= r.tour.length; i++) frames.push({ mst: true, tour: r.tour.slice(0, i), closed: false, color: ALGOS.mst.color, text: `Шаг 2: обход дерева в глубину, точка ${i - 1}` });
    frames.push({ tour: r.tour, closed: true, color: ALGOS.mst.color, text: `Готово: ${km(r.length)}` });
  } else {
    for (let i = 2; i <= r.tour.length; i++) frames.push({ tour: r.tour.slice(0, i), closed: false, color: ALGOS[k].color, text: `${ALGOS[k].name}: точка ${i - 1} из ${r.tour.length - 1}` });
    frames.push({ tour: r.tour, closed: true, color: ALGOS[k].color, text: k === "held_karp" ? `Оптимум: ${km(r.length)} — проверено ${r.states.toLocaleString("ru-RU")} состояний dp` : k === "branch_bound" ? `Оптимум: ${km(r.length)} — посещено ${r.nodes.toLocaleString("ru-RU")} узлов дерева, отсечено ${r.pruned.toLocaleString("ru-RU")}` : `Готово: ${km(r.length)}` });
  }

  let f = 0;
  const play = () => {
    const fr = frames[f++];
    RT.routeLayer.clearLayers();
    if (fr.mst) {
      r.edges.forEach(([a, b]) => L.polyline([RT.data.coords[a], RT.data.coords[b]], { color: ALGOS.mst.color, weight: 2, dashArray: "6 6" }).addTo(RT.routeLayer));
    }
    if (fr.tour) drawTour(fr.tour, fr.color, fr.closed);
    drawNumbers(fr.tour || [0]);
    explain.textContent = fr.text;
    if (fr.tour) showRouteInfo(k, fr.tour, fr.closed ? tourLen(fr.tour) : NaN);
    if (f >= frames.length) {
      stopRouteAnim();
      setTimeout(() => { if (!RT.anim) { showRoute(k); explain.textContent = fr.text; } }, 1200);
    }
  };
  play();
  RT.anim = setInterval(play, k === "two_opt" ? 450 : 350);
}

function renderMatrix() {
  const tbl = document.getElementById("rt-matrix");
  const box = document.getElementById("rt-mx-box");
  if (!RT.data || RT.data.matrix.length > 13) {
    box.style.display = RT.data ? "none" : "";
    return;
  }
  box.style.display = "";
  const M = RT.mxKind === "road" ? RT.data.matrix : RT.data.air;
  const D = RT.data.matrix;
  const max = Math.max(...M.flat());
  const head = "<tr><th></th>" + M.map((_, j) => `<th>${j === 0 ? "С" : j}</th>`).join("") + "</tr>";
  const rows = M.map((row, i) => `<tr><th>${i === 0 ? "С" : i}</th>` + row.map((x, j) => {
    const a = i === j ? 0 : 0.08 + 0.5 * (x / max);
    const asym = RT.mxKind === "road" && Math.abs(D[i][j] - D[j][i]) > 0.05;
    return `<td style="background:rgba(226,85,10,${a});${asym ? "font-weight:600" : ""}" title="${asym ? "туда ≠ обратно" : ""}">${i === j ? "·" : x.toFixed(2)}</td>`;
  }).join("") + "</tr>").join("");
  tbl.innerHTML = head + rows;
}
