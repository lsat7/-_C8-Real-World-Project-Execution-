---
name: nl-query
description: 当用户用一句自然语言查询班级数据（提交率、活跃度、问答、沉默名单、班级概览）时使用。路由到对应图查询并格式化回答。
triggers: [一句话查询班级, 自然语言查询, 查一下班级数据]
implementation: core/reports.py
author: lsa
version: 0.9.2
---

# nl-query

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `一句话查询班级` | “一句话查询班级” |
| `自然语言查询` | “自然语言查询” |

## IO 契约
input: question 字符串 → output: 中文回答（6 类问法：缺交/明细/活跃/FAQ/概览/关注）

## 调用
```bash
python lsa_C8_demo.py ask      # 具体参数见 --help
```
实现位于 `core/reports.py`；本目录只声明路由契约，避免实现重复。

## 边界
不回答评分类问题；不给未授权的个人信息。所有身份一律使用代号 S01–S20。
