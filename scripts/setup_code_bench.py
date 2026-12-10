# -*- coding: utf-8 -*-
"""把 140 语料中的 20 个代码任务物化到 _gencoderepo/code/{tid}/（solution.py + test_solution.py）。"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "_gencoderepo")

spec = importlib.util.spec_from_file_location("grc", os.path.join(HERE, "gen_real_corpus.py"))
grc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grc)


def test_file(fname: str, test: str, tid: str) -> str:
    if tid == "num_lru":
        return "from solution import LRUCache\n\n\ndef test_lru():\n    cache = LRUCache(2)\n    cache.put(1, 1)\n    assert cache.get(1) == 1\n"
    if tid == "num_bst":
        return (
            "from solution import is_bst\n\n\n"
            "class Node:\n"
            "    def __init__(self, val, left=None, right=None):\n"
            "        self.val = val\n"
            "        self.left = left\n"
            "        self.right = right\n\n\n"
            "def test_is_bst():\n"
            "    assert is_bst(None)\n"
            "    assert is_bst(Node(2, Node(1), Node(3)))\n"
            "    assert not is_bst(Node(2, Node(3), Node(1)))\n"
        )
    return f"from solution import {fname}\n\n\ndef test_{fname}():\n    {test}\n"


def main():
    n = 0
    for tid, fname, desc, diff, buggy_code, test in grc.CODE_TASKS:
        d = os.path.join(REPO, "code", tid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "solution.py"), "w", encoding="utf-8") as f:
            f.write(buggy_code + "\n")
        with open(os.path.join(d, "test_solution.py"), "w", encoding="utf-8") as f:
            f.write(test_file(fname, test, tid))
        n += 1
    print(f"已生成 {n} 个代码 bench 场景到 {os.path.join(REPO, 'code')}")


if __name__ == "__main__":
    main()
