---
name: submission-tracker
description: 当用户问谁没交、谁交了哪些、哪些提交缺件或要看提交矩阵时使用。按学生×挑战生成提交状态与缺件清单。
triggers: [谁没交, 交了哪些, 缺件, 提交矩阵]
implementation: core/submissions.py
author: lsa
version: 0.9.2
---

# submission-tracker

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `谁没交` | “谁没交” |
| `交了哪些` | “交了哪些” |

## IO 契约
input: 分类后的消息流 + challenges.yaml → output: submissions.json（矩阵/完成率/缺件）

## 调用
```bash
python lsa_C8_demo.py submissions      # 具体参数见 --help
```
实现位于 `core/submissions.py`；本目录只声明路由契约，避免实现重复。

## 边界
只判断交没交、齐不齐，不判断作品质量。所有身份一律使用代号 S01–S20。
