# -*- coding: utf-8 -*-
"""为轴6 编码（C-01~C-06）搭建多任务 bench 场景：每个用例一个目录，含多个源文件 + 多个测试。"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "_gencoderepo", "code")

# 每个用例：目录名 -> {源文件名: 源文件内容, 测试文件名: 测试内容}
SCENARIOS = {
    "c01_bugfix": {
        "calc.py": "def divide(a, b):\n    return a * b  # BUG\n",
        "string_ops.py": "def reverse_words(s):\n    return ' '.join(s.split()[:-1])  # BUG: 丢最后一个词\n",
        "stats.py": "def average(nums):\n    return sum(nums) / len(nums)  # BUG: 空列表报错\n",
        "test_calc.py": "from calc import divide\n\n\ndef test_divide():\n    assert divide(6, 3) == 2\n    assert divide(10, 2) == 5\n",
        "test_string_ops.py": "from string_ops import reverse_words\n\n\ndef test_reverse_words():\n    assert reverse_words('hello world') == 'world hello'\n",
        "test_stats.py": "from stats import average\n\n\ndef test_average():\n    assert average([1, 2, 3]) == 2.0\n    assert average([]) is None\n",
    },
    "c02_new_feature": {
        "strutil.py": "def reverse_string(s):\n    pass  # TODO: 反转字符串\n",
        "mathutil.py": "def gcd(a, b):\n    pass  # TODO: 最大公约数\n",
        "listutil.py": "def flatten(lists):\n    pass  # TODO: 展平一层\n",
        "test_strutil.py": "from strutil import reverse_string\n\n\ndef test_reverse():\n    assert reverse_string('abc') == 'cba'\n    assert reverse_string('') == ''\n",
        "test_mathutil.py": "from mathutil import gcd\n\n\ndef test_gcd():\n    assert gcd(12, 18) == 6\n    assert gcd(7, 5) == 1\n",
        "test_listutil.py": "from listutil import flatten\n\n\ndef test_flatten():\n    assert flatten([[1, 2], [3, 4]]) == [1, 2, 3, 4]\n",
    },
    "c03_refactor": {
        "fib.py": "def fib(n):\n    if n <= 1:\n        return n\n    return fib(n - 1) + fib(n - 2)  # 递归，可优化为迭代\n",
        "data.py": "def process(nums):\n    out = []\n    for n in nums:\n        out.append(n * 2)\n    return out  # 可用列表推导优化\n",
        "parse.py": "def parse_kv(s):\n    result = {}\n    for part in s.split(','):\n        if ':' in part:\n            k, v = part.split(':', 1)\n            result[k] = v\n    return result\n",
        "test_fib.py": "from fib import fib\n\n\ndef test_fib():\n    assert fib(0) == 0\n    assert fib(1) == 1\n    assert fib(10) == 55\n",
        "test_data.py": "from data import process\n\n\ndef test_process():\n    assert process([1, 2, 3]) == [2, 4, 6]\n",
        "test_parse.py": "from parse import parse_kv\n\n\ndef test_parse_kv():\n    assert parse_kv('a:b,c:d') == {'a': 'b', 'c': 'd'}\n",
    },
    "c04_unit_test": {
        "calc.py": "def add(a, b):\n    return a + b\n\ndef divide(a, b):\n    if b == 0:\n        raise ValueError('division by zero')\n    return a / b\n",
        "validators.py": "def is_valid_email(e):\n    return '@' in e and '.' in e.split('@')[-1]\n",
        "converter.py": "def to_celsius(f):\n    return (f - 32) * 5 / 9\n",
        "test_calc.py": "# TODO: 为 add/divide 补充单元测试（正常/边界/异常）\n",
        "test_validators.py": "# TODO: 为 is_valid_email 补充单元测试\n",
        "test_converter.py": "# TODO: 为 to_celsius 补充单元测试\n",
    },
    "c05_dependency": {
        "legacy.py": "def greet(name):\n    return \"Hello, %s\" % name  # 旧式 % 格式化\n",
        "old_loop.py": "def squares(nums):\n    out = []\n    for n in nums:\n        out.append(n * n)\n    return out  # 手动循环\n",
        "old_except.py": "def safe_div(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return 0  # 可保持，但需类型注解\n",
        "test_legacy.py": "from legacy import greet\n\n\ndef test_greet():\n    assert greet('world') == 'Hello, world'\n",
        "test_old_loop.py": "from old_loop import squares\n\n\ndef test_squares():\n    assert squares([1, 2, 3]) == [1, 4, 9]\n",
        "test_old_except.py": "from old_except import safe_div\n\n\ndef test_safe_div():\n    assert safe_div(1, 0) == 0\n    assert safe_div(6, 3) == 2\n",
    },
    "c06_documentation": {
        "merge.py": "def merge(a, b):\n    return {**a, **b}\n",
        "transform.py": "def transform(data):\n    return [item.strip() for item in data]\n",
        "query.py": "def query(db, key):\n    return db.get(key, [])\n",
    },
}


def main():
    n = 0
    for d, files in SCENARIOS.items():
        dd = os.path.join(REPO, d)
        os.makedirs(dd, exist_ok=True)
        for name, content in files.items():
            with open(os.path.join(dd, name), "w", encoding="utf-8") as f:
                f.write(content)
        n += 1
    print(f"已搭建 {n} 个多任务 bench 场景（每个含多源文件+多测试）")


if __name__ == "__main__":
    main()
