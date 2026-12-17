# -*- coding: utf-8 -*-
"""Tiny HTTP server for the KGQA-Hybrid demo (standard library only)."""
import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kgqa.pipeline import HybridQA  # noqa: E402

WEB_DIR = os.path.join(ROOT, "web")
QA = None
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "KGQAHybrid/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._json(200, {"status": "ok"})
            return
        if parsed.path == "/api/stats":
            self._json(
                200,
                {
                    "kb": QA.kb_stats if QA else {},
                    "model": QA.meta if QA else {},
                    "intents": len(QA.intents) if QA else 0,
                },
            )
            return
        path = parsed.path
        if path == "/":
            path = "/index.html"
        safe = os.path.normpath(os.path.join(WEB_DIR, path.lstrip("/")))
        if not safe.startswith(WEB_DIR) or not os.path.isfile(safe):
            self._send(404, "Not found", "text/plain; charset=utf-8")
            return
        ext = os.path.splitext(safe)[1].lower()
        with open(safe, "rb") as f:
            data = f.read()
        self._send(200, data, STATIC_TYPES.get(ext, "application/octet-stream"))

    def do_POST(self):
        if urlparse(self.path).path != "/api/query":
            self._json(404, {"ok": False, "error": "unknown endpoint"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            question = (payload.get("question") or "").strip()
            if not question:
                self._json(400, {"ok": False, "error": "问题不能为空"})
                return
            top_k = int(payload.get("top_k", 3))
            self._json(200, QA.query(question, top_k=max(1, min(top_k, 5))))
        except Exception as exc:  # noqa: BLE001
            self._json(500, {"ok": False, "error": repr(exc)})


def main():
    global QA
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--kb", default=os.path.join(ROOT, "data", "kb.txt"))
    ap.add_argument("--model", default=os.path.join(ROOT, "artifacts", "model_full.json"))
    args = ap.parse_args()
    print("loading KB and model ...", flush=True)
    QA = HybridQA(args.kb, args.model)
    print(
        "KB: %d entities, %d triples, %d relations; %d intents"
        % (
            QA.kb_stats["entities"],
            QA.kb_stats["triples"],
            QA.kb_stats["relations"],
            len(QA.intents),
        ),
        flush=True,
    )
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("KGQA-Hybrid demo: http://%s:%d" % (args.host, args.port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
