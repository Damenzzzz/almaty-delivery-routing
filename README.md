# Маршрутизация доставки по улицам Алматы

```
data/          download_osm.py → almaty_graph.json, pharmacies.csv (OpenStreetMap, Overpass API)
algorithms/    graph, dijkstra (+ O(V²), BFS), astar, matrix, tsp, compare
backend/       main.py — FastAPI
frontend/      сайт-презентация (Leaflet + Chart.js)
experiments/   bench.py → results.json
report/        build.py → report.pdf (отчёт на английском)
tests/         сверка с networkx и полным перебором
```

Запуск:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/uvicorn backend.main:app --port 8000
```

Открыть http://localhost:8000

Пересобрать данные и эксперименты (необязательно, всё уже лежит в репо):

```bash
.venv/bin/python data/download_osm.py
PYTHONPATH=. .venv/bin/python experiments/bench.py
.venv/bin/python -m pytest -q
PYTHONPATH=. .venv/bin/python report/build.py
```
