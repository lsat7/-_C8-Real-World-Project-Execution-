---
name: qa-sink
description: 当用户问常见问题、FAQ、某个话题以前问过吗，或要把群聊沉淀成问答库时使用。输出带质量分的问答对。
triggers: [常见问题, FAQ, 问答沉淀, 以前问过吗]
implementation: core/qa.py
author: lsa
version: 0.9.2
---

# qa-sink

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `常见问题` | “常见问题” |
| `FAQ` | “FAQ” |

## IO 契约
input: question/answer 消息 → output: qa_pairs.json（问题/答案/提问人/回答人/标签/质量分）

## 调用
```bash
python lsa_C8_demo.py qa      # 具体参数见 --help
```
实现位于 `core/qa.py`；本目录只声明路由契约，避免实现重复。

## 边界
不自动把回答发回群；不生成未经老师确认的 FAQ 对外发布。所有身份一律使用代号 S01–S20。
