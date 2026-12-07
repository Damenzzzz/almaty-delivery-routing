const ALGOS = {
  naive: { name: "Как пришли заказы", type: "baseline", color: "#94a3b8", cx: "—" },
  nn: { name: "Жадный (Nearest Neighbor)", type: "жадный", color: "#d39e00", cx: "O(n²)" },
  two_opt: { name: "NN + 2-opt", type: "локальный поиск", color: "#e2550a", cx: "O(n³) за проход" },
  mst: { name: "MST-обход (Прим + DFS)", type: "приближённый", color: "#6c55c4", cx: "O(n²)" },
  air: { name: "2-opt по прямой", type: "без графа дорог", color: "#3b82f6", cx: "O(n³) за проход" },
  held_karp: { name: "Held-Karp (DP)", type: "точный", color: "#0e8584", cx: "O(n²·2ⁿ)" },
  branch_bound: { name: "Branch & Bound", type: "точный", color: "#14202b", cx: "O(n!) в худшем" },
};

let GRAPH = null;
let POINTS = null;
let BENCH = null;

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

function makeMap(id, interactive = true) {
  const map = L.map(id, {
    preferCanvas: true,
    scrollWheelZoom: false,
    zoomControl: interactive,
    dragging: interactive,
    doubleClickZoom: false,
    attributionControl: true,
  });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(map);
  const b = GRAPH.bbox;
  map.fitBounds([[b[0], b[1]], [b[2], b[3]]]);
  return map;
}

function drawRoads(map, color = "#7d8d99", weight = 1.3, opacity = 0.7) {
  return L.polyline(GRAPH.segments, { color, weight, opacity, interactive: false }).addTo(map);
}

function depotMarker(map) {
  return L.circleMarker([GRAPH.depot.lat, GRAPH.depot.lon], {
    radius: 8, color: "#fff", weight: 2, fillColor: "#14202b", fillOpacity: 1,
  }).bindTooltip("Склад").addTo(map);
}

function nearestNode(lat, lng) {
  let best = 0, bestD = Infinity;
  GRAPH.nodes.forEach(([a, b], i) => {
    const d = (a - lat) ** 2 + ((b - lng) * Math.cos(lat * Math.PI / 180)) ** 2;
    if (d < bestD) { bestD = d; best = i; }
  });
  return best;
}

const km = (m) => (m / 1000).toFixed(2) + " км";
const fmt = (x, d = 1) => Number(x).toLocaleString("ru-RU", { maximumFractionDigits: d, minimumFractionDigits: d });

function factorialStr(n) {
  let f = 1;
  for (let i = 2; i <= n; i++) f *= i;
  if (f < 1e7) return f.toLocaleString("ru-RU");
  const e = Math.floor(Math.log10(f));
  return (f / 10 ** e).toFixed(1) + " · 10^" + e;
}

function setupSlides() {
  const slides = [...document.querySelectorAll(".slide")];
  const dots = document.getElementById("dots");
  const counter = document.getElementById("counter");
  let current = 0;
  slides.forEach((s, i) => {
    const b = document.createElement("button");
    b.title = s.dataset.title;
    b.onclick = () => slides[i].scrollIntoView();
    dots.appendChild(b);
  });
  const obs = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) {
        current = slides.indexOf(e.target);
        [...dots.children].forEach((d, i) => d.classList.toggle("on", i === current));
        counter.textContent = `${current + 1} / ${slides.length}`;
      }
    });
  }, { threshold: 0.5 });
  slides.forEach((s) => obs.observe(s));
  document.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
    if (e.key === "ArrowRight" || e.key === "PageDown") { e.preventDefault(); slides[Math.min(current + 1, slides.length - 1)].scrollIntoView(); }
    if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); slides[Math.max(current - 1, 0)].scrollIntoView(); }
  });
}

function initIntroSlides() {
  const s = GRAPH.stats;
  for (const [id, v] of [["st-nodes", s.nodes], ["st-edges", s.edges], ["st-points", s.points], ["d-nodes", s.nodes], ["d-edges", s.edges], ["d-points", s.points]]) {
    document.getElementById(id).textContent = v.toLocaleString("ru-RU");
  }

  const m1 = makeMap("map-title", false);
  drawRoads(m1, "#e2550a", 1.1, 0.55);
  depotMarker(m1);

  const m2 = makeMap("map-data");
  drawRoads(m2);
  POINTS.forEach((p) => {
    L.circleMarker([p.lat, p.lon], { radius: 4, color: "#0e8584", weight: 2, fillColor: "#fff", fillOpacity: 1 })
      .bindTooltip(`${p.name}${p.address ? " · " + p.address : ""}`).addTo(m2);
  });
  depotMarker(m2);
}

async function main() {
  setupSlides();
  [GRAPH, POINTS] = await Promise.all([api("/api/graph"), api("/api/points")]);
  initIntroSlides();
  initShortest();
  initRoute();
  try {
    BENCH = await api("/api/bench");
    initExperiments();
  } catch (e) {
    console.warn("bench missing", e);
  }
}

main();
