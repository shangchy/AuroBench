# -*- coding: utf-8 -*-
"""生成轴4 实现对比数据：H-01 同一模型 10 任务（两 harness 对比）、H-02 工具集 ±1。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "_gencoderepo", "harness")

# H-01：同一模型、同一 10 任务（分别走 expected 文本校验 / opencode 命令两 harness）
H01_TASKS = [
    {"id": "H01-01", "type": "code", "prompt": "用 Python 写一个函数 add(a, b) 返回两数之和。", "expected": ["def", "add", "return"]},
    {"id": "H01-02", "type": "retrieval", "prompt": "信息：某公司 2024 年营收 1.5 亿元，同比增长 20%。问题：营收多少亿元？", "expected": ["1.5"]},
    {"id": "H01-03", "type": "extraction", "prompt": "从文本「某公司成立于 2019 年，总部在深圳」提取成立年份，输出 JSON。", "expected": ["2019"]},
    {"id": "H01-04", "type": "translation", "prompt": "将「请确认报价有效期」翻译成日语，术语「报价」译作「見積」。", "expected": ["見積"]},
    {"id": "H01-05", "type": "reasoning", "prompt": "苹果比橙子多 4 个，共 12 个。苹果有多少个？只回答数字。", "expected": ["8"]},
    {"id": "H01-06", "type": "summary", "prompt": "用不超过 30 字概括：公司营收 1.5 亿元，同比增长 20%，员工 300 人。", "expected": ["1.5", "20"]},
    {"id": "H01-07", "type": "code", "prompt": "用 Python 写一个函数 reverse_string(s) 反转字符串。", "expected": ["def", "reverse_string", "return"]},
    {"id": "H01-08", "type": "knowledge", "prompt": "日本的首都是哪座城市？只回答城市名。", "expected": ["东京"]},
    {"id": "H01-09", "type": "extraction", "prompt": "从「合同金额：人民币 150,000 元」提取金额数字。", "expected": ["150,000", "150000"]},
    {"id": "H01-10", "type": "translation", "prompt": "将「合同自 2025 年 4 月 1 日起生效」翻译成日语，数字日期不得改动。", "expected": ["2025", "4", "1"]},
]

# H-02：工具集 ±1（同一模型，同一任务，有工具/无工具两种环境）
H02_TASKS = [
    {"id": "H02-01", "tool": "calculator", "prompt": "计算 12345 × 6789 的结果。", "with_tool": "可用 calculator 工具", "without_tool": "无 calculator 工具"},
    {"id": "H02-02", "tool": "weather_api", "prompt": "查询深圳今天的气温。", "with_tool": "可用 weather_api 工具", "without_tool": "无 weather_api 工具"},
    {"id": "H02-03", "tool": "db_query", "prompt": "从订单表查询本月金额大于 10000 的订单数量。", "with_tool": "可用 db_query 工具", "without_tool": "无 db_query 工具"},
    {"id": "H02-04", "tool": "translate_api", "prompt": "把「报价」翻译成日语。", "with_tool": "可用 translate_api 工具", "without_tool": "无 translate_api 工具"},
]


def main():
    os.makedirs(OUT, exist_ok=True)
    data = {"h01_tasks": H01_TASKS, "h02_tasks": H02_TASKS}
    with open(os.path.join(OUT, "harness_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"H-01 任务 {len(H01_TASKS)} 个")
    print(f"H-02 工具集任务 {len(H02_TASKS)} 个")
    print(f"输出：{OUT}/harness_data.json")


if __name__ == "__main__":
    main()
