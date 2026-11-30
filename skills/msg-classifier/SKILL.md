---
name: msg-classifier
description: 当需要判断一条群消息属于哪种意图、给消息打标签或识别提交与提问时使用。输出意图、置信度和判定理由。
triggers: [判断消息类型, 给消息打标签, 识别提交与提问, 分类准确率]
implementation: core/classifier.py
author: lsa
version: 0.9.2
---

# msg-classifier

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `判断消息类型` | “判断消息类型” |
| `给消息打标签` | “给消息打标签” |

## IO 契约
input: MessageStream → output: intent/confidence/why/challenge_ref，附回复链二遍修正

## 调用
```bash
python lsa_C8_demo.py classify      # 具体参数见 --help
```
实现位于 `core/classifier.py`；本目录只声明路由契约，避免实现重复。

## 边界
不做评分；不把老师计入学生标签体系。所有身份一律使用代号 S01–S20。
