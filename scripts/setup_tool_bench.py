# -*- coding: utf-8 -*-
"""为 140 语料的 20 个工具任务搭建 bench 工作区：_gencoderepo/tool/（data/ + scripts/verify_tool.py + mock API）。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "_gencoderepo", "tool")

DATA_FILES = {
    "numbers.txt": "3\n5\n7\n2\n8\n",
    "input.txt": "first line\nsecond line\nthird line\n",
    "words.txt": "hello world hello smartrans\n",
    "urls.txt": "https://www.smartrans.com\nhttp://example.com\nhttps://api.smartrans.com\n",
    "csv.csv": "Alice,1,100\nBob,2,200\nCarol,3,300\n",
    "orders.json": '[{"order_id": "A1", "amount": 150}, {"order_id": "A2", "amount": 250}]',
    "text.txt": "hello, world, this is a test.\n",
    "employees.csv": "name,salary\nAlice,12000\nBob,8000\nCarol,15000\nDave,6000\n",
    "logs/app.log": "2024-01-01 INFO app started\n2024-01-02 INFO task done\n",
    "logs/error.log": "2024-01-01 ERROR something failed\n",
    "records.jsonl": '{"category": "A", "value": 1}\n{"category": "B", "value": 2}\n{"category": "A", "value": 3}\n',
    "products.csv": "name,price\np1,10\np2,50\np3,30\np4,80\np5,20\np6,60\np7,70\np8,40\n",
    "raw.txt": "banana\napple\nbanana\ncherry\n\napple\n",
    "contacts.json": '[{"name": "Alice"}, {"name": "Bob"}, {"name": "Amy"}, {"name": "Brian"}]',
    "sales.csv": "date,amount\n2024-01,100\n2024-01,200\n2024-02,300\n2024-03,150\n",
    "source.txt": "你好，世界。这是翻译源文本。\n",
}

MOCK_API = '''# -*- coding: utf-8 -*-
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
'''

VERIFY_TOOL = '''# -*- coding: utf-8 -*-
"""校验工具任务产物：python scripts/verify_tool.py <TO-XX>。返回 0 表示通过。"""
import csv
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def read(p):
    fp = os.path.join(DATA, p)
    if not os.path.exists(fp):
        return ""
    with open(fp, encoding="utf-8") as f:
        return f.read()


def ok(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


def main():
    tid = sys.argv[1] if len(sys.argv) > 1 else ""
    if tid == "TO-01":
        ok(read("sum.txt").strip() == "25", "sum.txt 应为 25")
    elif tid == "TO-02":
        ok(read("line_count.txt").strip() == "3", "line_count.txt 应为 3")
    elif tid == "TO-03":
        lines = [l for l in read("word_count.csv").splitlines() if l.strip()]
        ok(any("hello,2" in l for l in lines), "word_count.csv 应含 hello,2")
    elif tid == "TO-04":
        ok(os.path.exists(os.path.join(DATA, "archive", "app.log")), "archive/app.log 应存在")
    elif tid == "TO-05":
        ok(read("https_urls.txt").strip().splitlines() == ["https://www.smartrans.com", "https://api.smartrans.com"], "https_urls.txt 应为 2 个 https URL")
    elif tid == "TO-06":
        ok(read("column1.txt").strip().splitlines() == ["Alice", "Bob", "Carol"], "column1.txt 应为 Alice/Bob/Carol")
    elif tid == "TO-07":
        ok("alice" in read("users.txt") and "carol" in read("users.txt"), "users.txt 应含 alice/carol")
    elif tid == "TO-08":
        ok(read("total.txt").strip() == "400", "total.txt 应为 400")
    elif tid == "TO-09":
        ok("，" in read("text.txt"), "text.txt 应含中文逗号")
    elif tid == "TO-10":
        d = json.loads(read("stats.json"))
        ok(d.get("average") == 5.0, "stats.json average 应为 5.0")
    elif tid == "TO-11":
        ok("Alice" in read("high_salary.csv") and "Carol" in read("high_salary.csv"), "high_salary.csv 应含 Alice/Carol")
    elif tid == "TO-12":
        ok("翻訳" in read("translated_ja.txt"), "translated_ja.txt 应含翻译结果")
    elif tid == "TO-13":
        m = read("merged.log")
        ok("app started" in m and "something failed" in m, "merged.log 应合并两个日志")
    elif tid == "TO-14":
        ok("A,2" in read("category_count.csv"), "category_count.csv 应含 A,2")
    elif tid == "TO-15":
        rows = list(csv.DictReader(read("top5.csv").splitlines()))
        ok(len(rows) == 5 and rows[0]["name"] == "p4", "top5.csv 应为 5 行且第一为 p4")
    elif tid == "TO-16":
        ok("O1" in read("pending_orders.txt") and "O2" in read("pending_orders.txt"), "pending_orders.txt 应含 O1/O2")
    elif tid == "TO-17":
        ok(read("cleaned.txt").strip().splitlines() == ["apple", "banana", "cherry"], "cleaned.txt 应去重排序")
    elif tid == "TO-18":
        d = json.loads(read("contacts_by_letter.json"))
        ok("Alice" in d.get("A", []) and "Bob" in d.get("B", []), "contacts_by_letter.json 分组错误")
    elif tid == "TO-19":
        ok("2024-01,300" in read("monthly_sales.csv"), "monthly_sales.csv 应含 2024-01,300")
    elif tid == "TO-20":
        ok("log page 1 line" in read("all_logs.txt") and "log page 3 line" in read("all_logs.txt"), "all_logs.txt 应含三页日志")
    else:
        ok(False, "未知工具任务 " + tid)
    print("PASS:", tid)


if __name__ == "__main__":
    main()
'''


def main():
    os.makedirs(os.path.join(TOOL, "data"), exist_ok=True)
    os.makedirs(os.path.join(TOOL, "data", "logs"), exist_ok=True)
    os.makedirs(os.path.join(TOOL, "scripts"), exist_ok=True)
    for name, content in DATA_FILES.items():
        p = os.path.join(TOOL, "data", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
    with open(os.path.join(TOOL, "scripts", "mock_api.py"), "w", encoding="utf-8") as f:
        f.write(MOCK_API)
    with open(os.path.join(TOOL, "scripts", "verify_tool.py"), "w", encoding="utf-8") as f:
        f.write(VERIFY_TOOL)
    print(f"已搭建工具 bench 工作区到 {TOOL}")


if __name__ == "__main__":
    main()
