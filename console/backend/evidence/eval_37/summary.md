# 评测结果摘要

- 模式：task

## 成功率排名
| 模型 | 成功率 | 95% CI | 复现率 | 成功/总数 |
|------|--------|--------|--------|-----------|
| deepseek-v4-pro | 80.0% | [70.6%, 87.0%] | 100.0% | 72/90 |

## 失败模式
- intent_misunderstanding: 8
- format_error: 10

## 需补充人工评审（自动判定置信度低）
> 本轮所有任务均使用自动判定。以下任务缺少可靠的自动判定条件，或原设计为人工评审，自动结果仅供参考，建议补充人工复核。
- T-02-01（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-02（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-03（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-04（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-05（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-06（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-07（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-08（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-09（1 个模型）：无 expected/verify，采用弱自动判定
- T-02-10（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-01（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-02（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-03（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-04（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-05（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-06（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-07（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-08（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-09（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-10（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-11（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-12（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-13（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-14（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-15（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-16（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-17（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-18（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-19（1 个模型）：无 expected/verify，采用弱自动判定
- T-04-20（1 个模型）：无 expected/verify，采用弱自动判定

## 难度分层
- easy: 3/10 = 30.0%
- medium: 49/50 = 98.0%
- hard: 20/30 = 66.7%
- 加权成功率: 68.2%

## 判定结论：go（最佳模型 deepseek-v4-pro，成功率 80.0%）

## 性能与成本
| 模型 | 平均延迟(ms) | tokens_in | tokens_out | 成本 |
|------|-------------|-----------|------------|------|
| deepseek-v4-pro | 37212 | 70132 | 207146 | 0.0 |
