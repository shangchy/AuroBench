# -*- coding: utf-8 -*-
import os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
SRC_STATIC = r"docs/report_assets/ui_shots_ja"
DST = r"docs/report_assets/ui_shots_round1_retest"
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC_STATIC):
    if f.endswith(".jpeg") or f.endswith(".png"):
        shutil.copyfile(os.path.join(SRC_STATIC, f), os.path.join(DST, f))
base = r"C:\Users\xunhe\.cache\opencode\browser-exports\53465f33f7868131052652c1ccd94a2ee99190fb23664c5f4dd3efcaa6f4efa0"
paths = {
 "list_all_completed.jpeg": base + r"\8a09c087-24d6-440f-bc4a-b0e309e88af0\0\screenshot.jpeg",
 "result_83_top.jpeg": base + r"\35e1594a-188d-428d-94c9-4aa83dae8421\0\screenshot.jpeg",
 "result_83_detail_p1.jpeg": base + r"\4ad451ac-8a2a-484e-aea2-0c671f44fd5c\0\screenshot.jpeg",
 "result_82_top.jpeg": base + r"\37fbdba9-9b75-42e1-8c28-e28abb017baf\0\screenshot.jpeg",
 "result_82_detail_p1.jpeg": base + r"\b01683f8-3d79-4207-8362-6d5aec8dd54a\0\screenshot.jpeg",
 "result_81_top.jpeg": base + r"\664f3d9a-6d76-4085-970b-8e35dff03605\0\screenshot.jpeg",
 "result_81_detail_p1.jpeg": base + r"\1addb228-77c0-4328-a745-21753b1de161\0\screenshot.jpeg",
 "result_80_top.jpeg": base + r"\55ab94ac-d532-431a-8229-b7e9436faa1c\0\screenshot.jpeg",
 "result_80_detail_p1.jpeg": base + r"\68816216-07bf-4bd0-870c-0c1df7bc0c0d\0\screenshot.jpeg",
 "result_79_top.jpeg": base + r"\787ee906-e55a-40c0-95ec-0ae2293e8d36\0\screenshot.jpeg",
 "result_79_detail_p1.jpeg": base + r"\442f6b35-2ef5-4e35-b2fb-7fcfde367a63\0\screenshot.jpeg",
 "result_78_top.jpeg": base + r"\070cb58c-cb07-47ea-b963-0e84f98b1f02\0\screenshot.jpeg",
 "result_78_detail_p1.jpeg": base + r"\2dddbf85-2fc4-4292-8972-e7ac14eb4e8d\0\screenshot.jpeg",
 "result_77_top.jpeg": base + r"\8d0714a3-aa34-4f13-8376-d3daadd3f061\0\screenshot.jpeg",
 "result_77_detail_p1.jpeg": base + r"\09958771-0a50-4325-9a4c-f61f106d111b\0\screenshot.jpeg",
 "result_76_top.jpeg": base + r"\86f1ac22-a43d-4929-99a0-b568d1cde6c6\0\screenshot.jpeg",
 "result_76_detail_p1.jpeg": base + r"\1b36feb9-20a6-4f8e-80d0-1070aa5ef083\0\screenshot.jpeg",
 "context_insights_token.jpeg": base + r"\e130f233-ba5d-48e7-8954-61a342e9392a\0\screenshot.jpeg",
 "context_insights_duration.jpeg": base + r"\28a633e6-2521-4e5c-9c49-200cefcf27f1\0\screenshot.jpeg",
}
for name, src in paths.items():
    if not os.path.exists(src):
        print("MISSING", name, src)
        continue
    dst = os.path.join(DST, name)
    shutil.copyfile(src, dst)
    print("copied", name, os.path.getsize(dst))
print("files in dir:", len(os.listdir(DST)))
