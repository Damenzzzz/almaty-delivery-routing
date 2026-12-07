const SP = { algo: "dijkstra", i: 0, timer: null, clickNext: "s", visited: new Set(), marks: new Map() };

const SP_NOTES = {
  dijkstra: "куча + lazy deletion, оптимален",
  dijkstra_array: "минимум ищется перебором массива, O(V²), ответ тот же",
  astar: "приоритет g + h, h = расстояние по прямой до финиша",
  bfs: "минимум рёбер, а не метров — путь длиннее",
};
const SP_NAMES = { dijkstra: "Дейкстра (куча)", dijkstra_array: "Дейкстра O(V²)", astar: "A*", bfs: "BFS" };

function initShortest() {
  SP.map = makeMap("map-sp");
  drawRoads(SP.map, "#9fb0bb", 1.4, 0.8);
  SP.layer = L.layerGroup().addTo(SP.map);
  SP.s = GRAPH.depot.node;
  SP.t = nearestNode(43.2245, 76.893);

  SP.map.on("click", (e) => {
    const v = nearestNode(e.latlng.lat, e.latlng.lng);
    if (SP.clickNext === "s") { SP.s = v; SP.clickNext = "t"; } else { SP.t = v; SP.clickNext = "s"; }
    loadShortest();
  });

  document.querySelectorAll("#sp-algo button").forEach((b) => {
    b.onclick = () => {
      document.querySelectorAll("#sp-algo button").forEach((x) => x.setAttribute("aria-pressed", x === b));
      SP.algo = b.dataset.a;
      resetShortest();
    };
  });
  document.getElementById("sp-step").onclick = () => { stopPlay(); stepShortest(1); };
  document.getElementById("sp-play").onclick = togglePlay;
  document.getElementById("sp-end").onclick = () => { stopPlay(); stepShortest(Infinity); };
  document.getElementById("sp-reset").onclick = resetShortest;
  loadShortest();
}

async function loadShortest() {
  stopPlay();
  SP.data = await api(`/api/shortest?s=${SP.s}&t=${SP.t}`);
  resetShortest();
  fillShortestTable();
}

function resetShortest() {
  stopPlay();
  SP.i = 0;
  SP.visited = new Set();
  SP.marks = new Map();
  SP.layer.clearLayers();
  SP.cur = null;
  const [sLat, sLon] = GRAPH.nodes[SP.s];
  const [tLat, tLon] = GRAPH.nodes[SP.t];
  L.circleMarker([sLat, sLon], { radius: 9, color: "#fff", weight: 2, fillColor: "#14202b", fillOpacity: 1 }).bindTooltip("Старт").addTo(SP.layer);
  L.circleMarker([tLat, tLon], { radius: 9, color: "#e2550a", weight: 3, fillColor: "#fff", fillOpacity: 1 }).bindTooltip("Финиш").addTo(SP.layer);
  document.getElementById("sp-heap-title").textContent =
    SP.algo === "astar" ? "Верх кучи (f = g + h, вершина)" : SP.algo === "bfs" ? "Очередь FIFO" : "Верх кучи (dist, вершина)";
  document.getElementById("sp-log").innerHTML = "";
  document.getElementById("sp-res").textContent = "—";
  renderPanel(null);
}

function mark(v, color, radius) {
  let m = SP.marks.get(v);
  if (!m) {
    m = L.circleMarker(GRAPH.nodes[v], { radius, stroke: false, fillColor: color, fillOpacity: 0.9, interactive: false }).addTo(SP.layer);
    SP.marks.set(v, m);
  } else {
    m.setStyle({ fillColor: color });
    m.setRadius(radius);
  }
}

function stepShortest(count) {
  const res = SP.data[SP.algo];
  const steps = res.steps;
  let last = null;
  for (let k = 0; k < count && SP.i < steps.length; k++) {
    const st = steps[SP.i++];
    SP.visited.add(st.u);
    mark(st.u, "#0e8584", 3);
    st.relax.forEach((v) => { if (!SP.visited.has(v)) mark(v, "#d39e00", 3); });
    last = st;
    if (count < 50 || SP.i % 40 === 0) addLog(st, steps.length);
  }
  if (last) {
    if (!SP.cur) SP.cur = L.circleMarker(GRAPH.nodes[last.u], { radius: 7, color: "#fff", weight: 2, fillColor: "#e2550a", fillOpacity: 1 }).addTo(SP.layer);
    SP.cur.setLatLng(GRAPH.nodes[last.u]);
    SP.cur.bringToFront();
  }
  renderPanel(last);
  if (SP.i >= steps.length) finishShortest();
}

function addLog(st, total) {
  const log = document.getElementById("sp-log");
  const verb = SP.algo === "bfs" ? `достали #${st.u} из очереди, добавили ${st.relax.length}` :
    `извлекли #${st.u} (${SP.algo === "astar" ? "g" : "d"}=${st.d} м), релаксация: ${st.relax.length}`;
  const div = document.createElement("div");
  div.textContent = `${SP.i}/${total} · ${verb}`;
  log.appendChild(div);
  while (log.children.length > 6) log.removeChild(log.firstChild);
}

function renderPanel(st) {
  document.getElementById("sp-i").textContent = SP.i;
  document.getElementById("sp-vis").textContent = SP.visited.size;
  document.getElementById("sp-size").textContent = st ? st.size : 0;
  document.getElementById("sp-cur").textContent = st ? `#${st.u} · ${SP.algo === "bfs" ? "" : st.d + " м"}` : "—";
  const heap = document.getElementById("sp-heap");
  if (SP.algo === "bfs") {
    heap.innerHTML = `<div>очередь: ${st ? st.size : 0} вершин</div>`;
    return;
  }
  const seen = new Set();
  heap.innerHTML = (st ? st.heap : []).map(([d, v]) => {
    const stale = SP.visited.has(v) || seen.has(v);
    seen.add(v);
    return `<div class="${stale ? "stale" : ""}"><span>${d} м</span><span>#${v}</span></div>`;
  }).join("") || "<div>пусто</div>";
}

function finishShortest() {
  stopPlay();
  const res = SP.data[SP.algo];
  L.polyline(res.path, { color: "#e2550a", weight: 5, opacity: 0.95 }).addTo(SP.layer);
  document.getElementById("sp-res").textContent = `${km(res.length)} · ${res.visited} верш.`;
}

function togglePlay() {
  if (SP.timer) return stopPlay();
  if (SP.i >= SP.data[SP.algo].steps.length) resetShortest();
  document.getElementById("sp-play").textContent = "❚❚ Пауза";
  const speed = () => +document.getElementById("sp-speed").value;
  const tick = () => {
    stepShortest(speed());
    if (SP.timer) SP.timer = requestAnimationFrame(tick);
  };
  SP.timer = requestAnimationFrame(tick);
}

function stopPlay() {
  if (SP.timer) cancelAnimationFrame(SP.timer);
  SP.timer = null;
  document.getElementById("sp-play").textContent = "▶ Анимация";
}

function fillShortestTable() {
  const d = SP.data;
  const best = d.dijkstra.length;
  document.querySelector("#sp-table tbody").innerHTML = ["dijkstra", "dijkstra_array", "astar", "bfs"].map((k) => {
    const r = d[k];
    const extra = r.length > best + 1 ? ` <span class="muted">(+${fmt((r.length / best - 1) * 100)}%)</span>` : "";
    const note = k === "bfs" ? `${SP_NOTES[k]} · рёбер: ${r.edges}` : SP_NOTES[k];
    return `<tr><td>${SP_NAMES[k]}</td><td class="r">${km(r.length)}${extra}</td><td class="r">${r.visited}</td><td class="r">${fmt(r.ms, 2)}</td><td class="muted">${note}</td></tr>`;
  }).join("");
}
