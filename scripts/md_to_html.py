# -*- coding: utf-8 -*-
"""Markdown → 自包含 HTML（图片内嵌 base64）。用法：python md_to_html.py <md文件> <html文件> [标题]"""
import base64
import os
import re
import sys

import markdown

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")

md_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DOCS, "12_测试用例实施报告.md")
html_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DOCS, "12_测试用例实施报告.html")
title = sys.argv[3] if len(sys.argv) > 3 else "测试用例实施报告"

md_text = open(md_path, encoding="utf-8").read()

body = markdown.markdown(
    md_text,
    extensions=["tables", "fenced_code", "sane_lists", "attr_list"],
)

base_dir = os.path.dirname(os.path.abspath(md_path))


def embed(m):
    src = m.group(1)
    path = os.path.join(base_dir, src)
    if os.path.exists(path):
        ext = os.path.splitext(src)[1].lower().lstrip(".")
        mime = "image/png" if ext == "png" else "image/jpeg"
        data = base64.b64encode(open(path, "rb").read()).decode()
        return f'src="data:{mime};base64,{data}"'
    return m.group(0)


body = re.sub(r'src="([^"]+\.png)"', embed, body)

html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root { --primary:#4F46E5; --border:#e5e7eb; --bg:#f9fafb; }
* { box-sizing: border-box; }
body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "Hiragino Sans", "Noto Sans JP", sans-serif; color:#1f2937; margin:0; background:var(--bg); line-height:1.7; }
.container { max-width: 1080px; margin:0 auto; padding:32px 24px 64px; }
h1 { font-size:28px; border-bottom:3px solid var(--primary); padding-bottom:12px; color:#111827; }
h2 { font-size:21px; margin-top:36px; padding:10px 14px; background:linear-gradient(90deg,#EEF2FF,#fff); border-left:4px solid var(--primary); color:#312e81; }
h3 { font-size:17px; color:#3730a3; margin-top:24px; }
blockquote { margin:16px 0; padding:10px 16px; background:#F5F3FF; border-left:4px solid #8B5CF6; color:#4b5563; }
table { border-collapse:collapse; width:100%; margin:16px 0; background:#fff; box-shadow:0 1px 3px rgba(0,0,0,.06); }
th, td { border:1px solid var(--border); padding:8px 12px; text-align:left; font-size:14px; }
th { background:#EEF2FF; color:#312e81; font-weight:600; }
tr:nth-child(even) td { background:#fafafa; }
code { background:#F3F4F6; padding:2px 6px; border-radius:4px; font-family:Consolas,Monaco,monospace; font-size:13px; }
img { max-width:100%; border:1px solid var(--border); border-radius:8px; box-shadow:0 4px 12px rgba(0,0,0,.08); margin:8px 0; display:block; }
hr { border:none; border-top:1px solid var(--border); margin:32px 0; }
</style>
</head>
<body>
<div class="container">
__BODY__
</div>
</body>
</html>
""".replace("__TITLE__", title).replace("__BODY__", body)

open(html_path, "w", encoding="utf-8").write(html)
print("已生成:", html_path, os.path.getsize(html_path), "bytes")
