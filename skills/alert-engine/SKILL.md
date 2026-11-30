---
name: alert-engine
description: 当用户要看预警、风险、截止提醒或异常时使用。按 deadline、完成率、沉默天数三类规则触发 P1/P2 预警。
triggers: [预警, 风险, 截止提醒, 异常检测]
implementation: core/reports.py
author: lsa
version: 0.9.2
---

# alert-engine

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `预警` | “预警” |
| `风险` | “风险” |

## IO 契约
input: 属性图 + today + 阈值 → output: alert 表 + 周报第 6 节

## 调用
```bash
python lsa_C8_demo.py report      # 具体参数见 --help
```
实现位于 `core/reports.py`；本目录只声明路由契约，避免实现重复。

## 边界
只生成提醒草稿；不自动私信或催交。所有身份一律使用代号 S01–S20。
