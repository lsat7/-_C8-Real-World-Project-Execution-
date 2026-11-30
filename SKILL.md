---
name: wechat-class-manager
description: 把一个微信群变成可查询、可追踪、可行动的班级管理数据层。当用户提到"群里谁没交""这周班级状态""提取群消息/提交记录/问答沉淀""根据微信群生成周报"时使用；只读本地群数据，不写回微信、不解密数据库。
version: 0.9.1
author: lsa
license: 内部交付（随 C8 项目使用）
---

# wechat-class-manager

## 这个 Skill 解决什么

微信群是中国大学课程的**事实标准管理界面**，但它只是一个消息流：提交埋在聊天里、
考勤靠感觉、好问题被刷走、通知不知道谁看了。本 Skill 在消息流上增加一层结构化的
智能层，把"消息"变成"可查询的状态"，不改动微信本身。

## 什么时候触发

| 用户说法 | 路由到 |
|---|---|
| "C4 还有谁没交" / "谁没提交" | `submission-tracker` |
| "S03 提交了哪些" / "交了什么" | `submission-tracker` |
| "最近一周谁最活跃" / "谁在潜水" | `student-profile` |
| "关于 GitHub 的常见问题" / "FAQ" | `qa-sink` |
| "这周班级状态如何" / "出个周报" | `class-report` |
| "把群消息导出来" / "接入真实群" | `wechat-bridge` |

## 输入 / 输出契约

```
input:
  group:      {group_id | group_name}        # 群标识，见 config/group_config.yaml
  window:     {since: date, until: date}     # 时间窗口，默认近 7 天
  question:   str?                           # 自然语言查询（可选）
output:
  messages:   MessageStream                  # 统一消息模型 JSONL
  state:      PropertyGraph                  # SQLite 节点 + 边（data/graph.db）
  answer:     str | Report                   # 查询结果或 Markdown 周报
  alerts:     [Alert]                        # P1/P2 预警
```

## 快速开始（零依赖）

```bash
python lsa_C8_demo.py pipeline --reset      # 造数→入库→分类→提交→QA→画像→报告→自检
python lsa_C8_demo.py ask "C4 还有谁没交？"
python lsa_C8_demo.py verify                # 16 项验收自检
python lsa_C8_demo.py test                   # 单元测试
```

接真实群（三者择一，下游代码零改动）：
```bash
python lsa_C8_demo.py ingest --source chatlog      # 需本地 chatlog server 在 5030
python lsa_C8_demo.py ingest --source wechat_cli   # 需 wechat-cli 已 init
python lsa_C8_demo.py ingest --source replay --input path/to/export.jsonl
```

## 子 Skill 与实现位置

| 层 | 子 Skill | W1 实现 | 职责 |
|---|---|---|---|
| L1 | `wechat-bridge` | `load_source()` / `normalize()` | 通道适配、统一消息模型、幂等增量 |
| L2 | `msg-classifier` | `classify()` | 7 类意图 + 置信度 + 判定理由 |
| L2 | `challenge-linker` | `link_challenge()` | 消息 → C1–C8 关联 |
| L3 | `submission-tracker` | `detect_submissions()` | 提交矩阵 + 缺件校验 |
| L3 | `qa-sink` | `extract_qa()` | 问答对提取 + 质量分 |
| L3 | `student-profile` | `build_profiles()` | 能力标签 + 活跃度 |
| L4 | `alert-engine` | `run_alerts()` | 3 类预警规则 |
| L4 | `class-report` | `build_report()` | 7 维度周报 |
| L4 | `nl-query` | `nl_query()` | 6 类自然语言查询路由 |

W2 已按上表拆分为 8 个 `skills/<name>/SKILL.md` + `core/` 模块；CLI 入口仅 102 行。显式触发词冲突测试 4/4 通过，语义路由竞争仍未验证（见 `verification/routing.md`）。

## 边界（明确不做）

- **不写回微信**：不自动发消息、不催交、不加好友。写回需要 Wechaty 级方案，另立项。
- **不解密数据库**：密钥提取与 SQLCipher 解密交给 chatlog / wechat-cli，本 Skill 只消费其输出。
- **不做成绩评定**：只做"是否提交 / 材料是否齐 / 活跃度"，不对作品打分（评分是老师的职责）。
- **不外传数据**：所有处理在本地完成，报告只含汇总与代号，不含私聊内容。

## 隐私

学生以代号 `S01–S20` 出现（真实映射在 `config/group_config.yaml`，不进仓库）；
报告默认只发汇总，沉默学生明细建议私发。
