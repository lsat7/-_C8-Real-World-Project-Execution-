---
name: class-report
description: 当用户要出周报、看班级状态如何、生成汇总报告时使用。自动生成 7 维度 Markdown 周报并写入 data/。
triggers: [出周报, 生成汇总报告, 班级周报, 写一份班级汇总]
implementation: core/reports.py
author: lsa
version: 0.9.2
---

# class-report

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `出周报` | “出周报” |
| `生成汇总报告` | “生成汇总报告” |

## IO 契约
input: 图状态 + today → output: data/class_report.md（完成率/矩阵/活跃/Q&A/沉默/预警/建议）

## 调用
```bash
python lsa_C8_demo.py report      # 具体参数见 --help
```
实现位于 `core/reports.py`；本目录只声明路由契约，避免实现重复。

## 边界
默认只含汇总与代号；不含个人明细与私聊内容。所有身份一律使用代号 S01–S20。
