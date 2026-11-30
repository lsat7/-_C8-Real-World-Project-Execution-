---
name: wechat-bridge
description: 当用户要求把微信群消息导出、接入真实群、同步群消息或按时间范围拉数据时使用。只读通道适配，输出统一消息模型 JSONL。
triggers: [导出群消息, 接入真实群, 同步群消息, 按时间范围拉数据]
implementation: core/bridge.py
author: lsa
version: 0.9.2
---

# wechat-bridge

## 何时触发
| 触发词 | 老师可能这样说 |
|---|---|
| `导出群消息` | “导出群消息” |
| `接入真实群` | “接入真实群” |

## IO 契约
input: group + time window + source(replay|chatlog|wechat_cli) → output: messages.jsonl + graph.db（幂等）

## 调用
```bash
python lsa_C8_demo.py ingest      # 具体参数见 --help
```
实现位于 `core/bridge.py`；本目录只声明路由契约，避免实现重复。

## 边界
不解密数据库；不写回微信；不接触私聊。所有身份一律使用代号 S01–S20。
