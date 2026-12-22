# Run instructions

## Lab 5 commands (from the repository root)

```text
python verify_cases.py
python -m unittest discover -s tests -v
python jfet_transfer.py
python jfet_selfbias.py
```

## Lab 6 Web UI

Start the server (stdlib only):

```text
python webapp/server.py --port 8000
```

Then open:

```text
http://127.0.0.1:8000
```

To view the same UI on a phone connected to the same network, bind to all
interfaces and open the PC's LAN address from the phone:

```text
python webapp/server.py --port 8000 --host 0.0.0.0
```

then on the phone: `http://<PC-IPv4-address>:8000` (the UI is responsive:
charts collapse to one column and controls wrap on narrow screens).

Optional URL parameters:

- `?case=EE01` — load example EE01 and run it automatically.
- `&chart=transfer`, `&chart=loadline`, `&chart=drain` — show only the
  transfer chart, DC load line, or drain/operating-regions chart.

API endpoints:

- `GET /api/schema` — parameter schema.
- `POST /api/analyze` with JSON `{"device": ..., "bias": ..., "params": {...}}`.
- `GET /api/health`.

Python API example:

```python
from fetlab import analyze
r = analyze("jfet", "self", {
    "idss_ma": 8, "vp_v": -4, "vdd_v": 15,
    "rd_kohm": 2, "rs_kohm": 1
})
```
