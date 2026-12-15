# -*- coding: utf-8 -*-
"""最新テストケースでの再検証ラウンド実行ラッパー（第N回）。
Round prefix は「再検証第N回」、出力ファイルは *_retest サフィックス付き。
"""
import os
import runpy
import sys

n = sys.argv[1] if len(sys.argv) > 1 else "1"
os.environ["ROUND_PREFIX"] = f"再検証第{n}回"
os.environ["ROUND_TAG"] = "retest"
here = os.path.dirname(os.path.abspath(__file__))
sys.argv = [os.path.join(here, "_run_full_round.py"), n]
runpy.run_path(os.path.join(here, "_run_full_round.py"), run_name="__main__")
