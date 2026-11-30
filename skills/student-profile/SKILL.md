---
name: student-profile
description: 当用户问谁最活跃、谁在潜水、要看学生画像或沉默学生名单时使用。基于发言与提交生成能力标签与活跃度。
triggers: [谁最活跃, 谁在潜水, 学生画像, 沉默学生]
implementation: core/profile.py
author: lsa
version: 0.9.2
---

# student-profile

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `谁最活跃` | “谁最活跃” |
| `谁在潜水` | “谁在潜水” |

## IO 契约
input: 消息与提交 → output: student 表（msg_count/活跃天数/技能标签/最后发言）

## 调用
```bash
python lsa_C8_demo.py profiles      # 具体参数见 --help
```
实现位于 `core/profile.py`；本目录只声明路由契约，避免实现重复。

## 边界
只按代号 S01–S20 输出；明细不进群报告。所有身份一律使用代号 S01–S20。
