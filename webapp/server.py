"""Lab 06 Web server (stdlib only: http.server + json + fetlab core).

Run from the repository root:
    python webapp/server.py [port]

Endpoints:
    GET  /            -> index.html (single-page Web UI)
    GET  /api/schema  -> parameter schema per device/bias
    POST /api/analyze -> JSON {device, bias, params} -> analysis result
    GET  /api/health -> {"ok": true}
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from fetlab.models import ALLOWED_PAIRS, BIAS_LABELS, DEVICE_LABELS, DEVICE_PARAM_KEYS, CIRCUIT_PARAM_KEYS

with open(os.path.join(_HERE, "index.html"), "r", encoding="utf-8") as _f:
    INDEX_HTML = _f.read()


def schema():
    """Build the input schema: device params + required circuit params per pair."""
    out = {}
    for dev in DEVICE_LABELS:
        out[dev] = {
            "device_params": list(DEVICE_PARAM_KEYS[dev]),
            "biases": [],
            "circuit_params": {},
        }
    for (dev, bias) in ALLOWED_PAIRS:
        circ = set(CIRCUIT_PARAM_KEYS[(dev, bias)])
        out[dev]["biases"].append(bias)
        out[dev]["circuit_params"][bias] = sorted(circ)
    canonical = ["fixed", "self", "divider", "feedback"]
    for dev in out:
        present = set(out[dev]["biases"])
        out[dev]["biases"] = [b for b in canonical if b in present]
    return out


SCHEMA = schema()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[web] " + (fmt % args) + "\n")

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8")

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/api/schema":
            self._send_json(200, SCHEMA)
        elif path == "/api/health":
            self._send_json(200, {"ok": True, "service": "jfet-lab06"})
        else:
            self._send(404, b'{"error":"not found"}', "application/json; charset=utf-8")

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/analyze":
            self._send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as exc:
            self._send_json(400, {"error": f"invalid JSON body: {exc}"})
            return
        try:
            from fetlab import analyze
            from fetlab.validation import ValidationError
            device = payload.get("device")
            bias = payload.get("bias")
            params = payload.get("params", {})
            result = analyze(device, bias, params)
            self._send_json(200, {"result": result})
        except ValidationError as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": f"internal error: {exc}"})


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1",
                    help="bind address; use 0.0.0.0 to allow phones on the same network")
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    shown = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    sys.stderr.write(f"[web] Lab 06 Web UI running at http://{shown}:{args.port} (bind {args.host})\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
