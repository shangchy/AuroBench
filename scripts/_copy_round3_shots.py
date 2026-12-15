# -*- coding: utf-8 -*-
import os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
SRC_STATIC = r"docs/report_assets/ui_shots_ja"
DST = r"docs/report_assets/ui_shots_round3"
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC_STATIC):
    if f.endswith(".jpeg") or f.endswith(".png"):
        shutil.copyfile(os.path.join(SRC_STATIC, f), os.path.join(DST, f))
base = r"C:\Users\xunhe\.cache\opencode\browser-exports\53465f33f7868131052652c1ccd94a2ee99190fb23664c5f4dd3efcaa6f4efa0"
paths = {
 "list_all_completed.jpeg": base + r"\aff3d0dc-1f10-428a-9342-d16cff2d0d69\0\screenshot.jpeg",
 "result_75_top.jpeg": base + r"\7ba10e53-1a42-4ddd-8181-4b8715cb67ab\0\screenshot.jpeg",
 "result_75_detail_p1.jpeg": base + r"\35aaff2d-901c-4593-b463-75353792e4aa\0\screenshot.jpeg",
 "result_74_top.jpeg": base + r"\a26807f1-3e49-4ce8-b753-e1a364b04663\0\screenshot.jpeg",
 "result_74_detail_p1.jpeg": base + r"\9abd7efc-f92b-4f95-8086-0e6350cf0f84\0\screenshot.jpeg",
 "result_73_top.jpeg": base + r"\8e9ef44f-8afe-4f06-ba50-53dfea5df8bc\0\screenshot.jpeg",
 "result_73_detail_p1.jpeg": base + r"\176416c0-f274-44ad-8a9a-52346abc3072\0\screenshot.jpeg",
 "result_72_top.jpeg": base + r"\aa1fc27b-9d6e-4f1e-841f-d3f49d096dfa\0\screenshot.jpeg",
 "result_72_detail_p1.jpeg": base + r"\b6809b42-4f45-4b5d-965d-6a40c81205cc\0\screenshot.jpeg",
 "result_71_top.jpeg": base + r"\df89fb73-2257-430b-a8bf-7842a7d33f59\0\screenshot.jpeg",
 "result_71_detail_p1.jpeg": base + r"\b27058c1-1233-4b8c-8167-d568b8ec0601\0\screenshot.jpeg",
 "result_70_top.jpeg": base + r"\990d46c8-3716-4c96-be43-930da8301e41\0\screenshot.jpeg",
 "result_70_detail_p1.jpeg": base + r"\8f68e0da-a8b2-4688-ba84-966ab2059cae\0\screenshot.jpeg",
 "result_69_top.jpeg": base + r"\945bbf3c-9df6-426b-9557-bb04e0dc8c3a\0\screenshot.jpeg",
 "result_69_detail_p1.jpeg": base + r"\930c4a64-7b15-418b-8852-dceb9503dde7\0\screenshot.jpeg",
 "result_68_top.jpeg": base + r"\e4630d50-070d-42d0-9350-dbe0450d1e33\0\screenshot.jpeg",
 "result_68_detail_p1.jpeg": base + r"\7ec5aa0d-70f5-4358-9e1c-03530e583579\0\screenshot.jpeg",
}
for name, src in paths.items():
    if not os.path.exists(src):
        print("MISSING", name, src)
        continue
    dst = os.path.join(DST, name)
    shutil.copyfile(src, dst)
    print("copied", name, os.path.getsize(dst))
print("files in round3 dir:", len(os.listdir(DST)))
