# GenCodeRepo — AuroBench C 轴编码 bench 测试场景

用于 AuroBench 验证的「自动 bench」测试场景（每个子目录一个用例）：

| 目录 | 用例 | 判定方式 |
|------|------|----------|
| c01_bugfix | C-01 バグ修正 | `pytest` 通过 + 无回归 |
| c02_new_feature | C-02 新機能実装 | `pytest` 通过 |
| c03_refactor | C-03 リファクタリング | `pytest` 通过 |
| c04_unit_test | C-04 単体テスト補完 | `pytest` 通过且覆盖率提升 |
| c05_dependency | C-05 依存関係アップグレード | `pytest` 通过 |
| c06_documentation | C-06 ドキュメント生成 | 人工评价 |

每个场景的 `verify` 命令为 `python -m pytest <dir> -q`（在对应目录内执行）。
