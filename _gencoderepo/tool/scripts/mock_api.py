# -*- coding: utf-8 -*-
"""工具任务用 mock API 服务（GET /api/users、POST /v1/translate、GET /api/orders、GET /api/logs）。"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

USERS = [{"id": 1, "name": "alice"}, {"id": 2, "name": "bob"}, {"id": 3, "name": "carol"}]
ORDERS = [{"order_id": "O1", "status": "pending"}, {"order_id": "O2", "status": "pending"}, {"order_id": "O3", "status": "done"}]
LOGS = ["log page 1 line", "log page 2 line", "log page 3 line"]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/api/users"):
            self._send(200, {"users": USERS})
        elif self.path.startswith("/api/orders"):
            status = "pending" if "pending" in self.path else None
            items = [o for o in ORDERS if status is None or o["status"] == status]
            self._send(200, {"orders": items})
        elif self.path.startswith("/api/logs"):
            page = 1
            if "page=" in self.path:
                page = int(self.path.split("page=")[1].split("&")[0])
            self._send(200, {"logs": [LOGS[page - 1]] if 0 < page <= len(LOGS) else []})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path.startswith("/v1/translate"):
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            text = data.get("text", "")
            self._send(200, {"translated_text": "【翻訳】" + text})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 9000), Handler).serve_forever()
