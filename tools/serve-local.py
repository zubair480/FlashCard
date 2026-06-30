#!/usr/bin/env python3
"""Local dev server for the frontend — serves static files AND proxies the
backend call, so the browser sees a single origin and CORS never enters the
picture.

    python3 tools/serve-local.py [BACKEND_URL] [PORT]

Defaults: BACKEND_URL=http://localhost:8000, PORT=8042

Serves frontend/ at http://localhost:PORT and forwards
POST /generate-card  ->  BACKEND_URL/generate-card

Use this when the frontend (PORT) and orchestrator (BACKEND_URL) are on
different ports and you don't want to add CORS to the orchestrator. Set the
frontend to same-origin mode first:

    bash tools/set-backend.sh --proxy

stdlib only — no pip install.
"""
import json
import sys
import urllib.error
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BACKEND = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8042
FRONTEND_DIR = str((Path(__file__).resolve().parent.parent / "frontend"))


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path.rstrip("/") != "/generate-card":
            self.send_error(404, "Only /generate-card is proxied")
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        target = BACKEND + "/generate-card"
        req = urllib.request.Request(
            target, data=body, method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                payload = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            self.send_header("Content-Type", e.headers.get("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            msg = json.dumps({"error": f"backend unreachable at {target}: {e}"}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def end_headers(self):
        # No caching during dev so config.js / edits always take effect.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    handler = partial(Handler, directory=FRONTEND_DIR)
    print(f"Frontend:  http://localhost:{PORT}/  (serving {FRONTEND_DIR})")
    print(f"Proxying:  POST /generate-card -> {BACKEND}/generate-card")
    print("Set the frontend to same-origin mode:  bash tools/set-backend.sh --proxy")
    ThreadingHTTPServer(("0.0.0.0", PORT), handler).serve_forever()
