# -*- coding: utf-8 -*-
import os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
SRC_STATIC = r"docs/report_assets/ui_shots_ja"
DST = r"docs/report_assets/ui_shots_round1"
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC_STATIC):
    if f.endswith(".jpeg") or f.endswith(".png"):
        shutil.copyfile(os.path.join(SRC_STATIC, f), os.path.join(DST, f))
# overwrite round1 screenshots
base = r"C:\Users\xunhe\.cache\opencode\browser-exports\53465f33f7868131052652c1ccd94a2ee99190fb23664c5f4dd3efcaa6f4efa0"
paths = {
 "list_all_completed.jpeg": base + r"\e9cc39f1-fbdd-447f-905f-e5cae345421d\0\screenshot.jpeg",
 "result_59_top.jpeg": base + r"\9c8b939b-757f-48f9-9daf-11ad97dd514f\0\screenshot.jpeg",
 "result_59_detail_p1.jpeg": base + r"\e16f40fc-de1b-40e1-a5bd-fea0bea5e2f0\0\screenshot.jpeg",
 "result_58_top.jpeg": base + r"\cd99f2d3-8968-487c-acfd-70a3fcd5aeea\0\screenshot.jpeg",
 "result_58_detail_p1.jpeg": base + r"\7e817d81-c43d-4d85-9046-2cdae9ff6cc1\0\screenshot.jpeg",
 "result_57_top.jpeg": base + r"\942e4f39-a807-4d3a-8175-de2e56166328\0\screenshot.jpeg",
 "result_57_detail_p1.jpeg": base + r"\c82a2018-e806-44c2-b0bd-4b62ff56c228\0\screenshot.jpeg",
 "result_56_top.jpeg": base + r"\1fa1a941-b6d9-4b80-8c8c-1087301ca966\0\screenshot.jpeg",
 "result_56_detail_p1.jpeg": base + r"\767512ff-1075-443b-b6e6-3b3cd6cc2bb3\0\screenshot.jpeg",
 "result_55_top.jpeg": base + r"\93fd640a-051c-4830-943e-9cc4d84a4f38\0\screenshot.jpeg",
 "result_55_detail_p1.jpeg": base + r"\a05b9d93-3f0f-41b6-9b96-0461613d263d\0\screenshot.jpeg",
 "result_54_top.jpeg": base + r"\bca35dd6-30ef-4fcd-8742-d94fb5e142e9\0\screenshot.jpeg",
 "result_54_detail_p1.jpeg": base + r"\dd992823-d6cb-49fb-a85a-be08b7de8896\0\screenshot.jpeg",
 "result_53_top.jpeg": base + r"\b35de582-f74c-4848-9a9b-3aaed56b0a91\0\screenshot.jpeg",
 "result_53_detail_p1.jpeg": base + r"\c840dfa5-7433-4ac8-9c28-a783a2448b7f\0\screenshot.jpeg",
 "result_52_top.jpeg": base + r"\c6540283-5896-45b7-b82e-2637760404be\0\screenshot.jpeg",
 "result_52_detail_p1.jpeg": base + r"\46a487ff-7605-4e29-a8d7-17de2a13bec6\0\screenshot.jpeg",
}
for name, src in paths.items():
    if not os.path.exists(src):
        print("MISSING", name, src)
        continue
    dst = os.path.join(DST, name)
    shutil.copyfile(src, dst)
    print("copied", name, os.path.getsize(dst))
print("files in round1 dir:", len(os.listdir(DST)))
