# SETUP.md — 从零复现（目标：≤30 分钟）

> 适用对象：助教 / 同学 / 完全没看过本项目的人
> 环境：Windows / macOS / Linux，**Python 3.9+，零第三方依赖**（不需要 `pip install`）
> 维护者：lsa ｜ v0.9.2 ｜ 2026-11-30

---

## 0. 你会得到什么

一条命令，从 155 条群消息跑到 7 维度周报，并输出 16 项自检结果：

```
[verify] 16/16 项通过 → verification/acceptance.md
```

---

## 1. 安装（约 2 分钟）

**只需要 Python 3.9+**，检查：

```bash
python --version        # 或 python3 --version
```

不需要：pip 包、数据库服务、Docker、API Key、微信客户端。
项目不连接任何远端服务，不读取本机微信数据库。

把交付包解压到任意目录（路径含中文也可以），进入该目录：

```bash
cd <解压目录>/C8_lsa
ls                      # 应看到 lsa_C8_demo.py、core/、skills/、config/、data/
```

---

## 2. 最快验证（约 30 秒）

```bash
python lsa_C8_demo.py pipeline --reset
python lsa_C8_demo.py ask "C4 还有谁没交？"
python lsa_C8_demo.py test
python skills/route_test.py
```

预期输出：

| 命令 | 预期末行 |
|---|---|
| `pipeline --reset` | `[verify] 16/16 项通过 → verification/acceptance.md` |
| `ask ...` | `C4 未提交 10/20 人（完成率 50%）：S05、S09、…` |
| `test` | `用例 11 组，失败 0 组` |
| `route_test.py` | `4/4 项通过` |

---

## 3. 命令速查

| 命令 | 作用 |
|---|---|
| `demo` | 生成 155 条可复现样例消息 + 独立金标集 |
| `ingest --source replay\|chatlog\|wechat_cli` | 通道桥接；默认 `--source replay` |
| `classify` | 7 类意图 + 挑战关联，输出置信度与理由 |
| `submissions` | 提交矩阵 + 缺件标记 |
| `qa` | 问答对 + 质量分 |
| `profiles` | 学生画像 |
| `report` | 7 维度周报 + 3 类预警 |
| `ask "<问题>"` | 6 类自然语言查询 |
| `verify` | 16 项验收自检，写 `verification/acceptance.md` |
| `test` | 11 组单元测试 |
| `--today YYYY-MM-DD` | 锚定日期，使预警/报告可复现 |
| `--reset` | 重建 `data/graph.db`（可写在子命令前后） |

**单独跑某一层**：各子命令都读同一个 `data/graph.db`，所以可以先 `pipeline --reset` 初始化，
再任意重跑单层。

---

## 4. 接真实群（可选，需老师授权导出）

项目**不解密微信数据库**，只消费上游工具的输出。三选一：

```bash
# A. 手工导出 JSONL（最稳，无需额外工具）
python lsa_C8_demo.py ingest --source replay --input path/to/export.jsonl --full

# B. chatlog HTTP API（需本地 server 运行在 127.0.0.1:5030）
python lsa_C8_demo.py ingest --source chatlog

# C. wechat-cli（需先按其文档 init）
python lsa_C8_demo.py ingest --source wechat_cli
```

JSONL 每行一条消息，最小字段：

```json
{"msg_id":"m0001","timestamp":"2026-11-20T10:00:00+08:00",
 "sender":{"wechat_id":"S01","nickname":"S01·Yu"},
 "type":"text","content":"提交 C4：S01_C8_C4_main.md","media_ref":"","reply_to":""}
```

**注意**：真实群接入前请把 `config/group_config.yaml` 的 `group_id / teacher_ids` 改成实际值；
姓名/ wxid 一律用代号替换，真实映射表不要放进仓库。

---

## 5. 排障（按现象查）

| 现象 | 原因 | 处理 |
|---|---|---|
| `ModuleNotFoundError: core` | 不在项目根目录执行 | `cd` 到含 `lsa_C8_demo.py` 的目录 |
| `找不到 messages.jsonl` | 没先跑 `demo` | `python lsa_C8_demo.py demo` |
| 二次 `pipeline` 报告条数不涨 | **这是正确行为**（幂等） | 想重来就加 `--reset` |
| 分类准确率与文档不符 | 日期/种子不同 | 固定 `--today 2026-11-29 --seed 20261129` |
| 中文查不到 | 用了 FTS5 | 本项目已改用关键词匹配，勿改回 |
| chatlog 字段对不上 | 版本差异 | `normalize()` 会留空不报错；检查 `data/messages.jsonl` 的必填字段 |
| 预警不触发 | `--today` 不在窗口内 | 用 `--today 2026-11-29` 复现文档中的 3 类预警 |

---

## 6. 复现计时表（请复现人填写，不要替他填）

| 步骤 | 开始 | 结束 | 卡点 |
|---|---|---|---|
| 解压 + 确认 Python | | | |
| `pipeline --reset` | | | |
| `ask` / `test` / `route_test` | | | |
| 读 `verification/acceptance.md` | | | |
| **总计** | | | **目标 ≤30 min** |

> 说明：目前仅有作者本人在**不同工作目录**下的复现记录（见 `verification/cleanroom.md`），
> **尚无第二位同学的计时记录**。这一项按诚实原则标记为“未验证”，不得视为已通过 G3 的 30 分钟复现要求。

---

## 7. 代码结构（W2 拆分后）

```
lsa_C8_demo.py          CLI 路由（102 行）
core/                   公共底座 + 8 个实现模块
  common.py             常量 / 配置解析 / SQLite 属性图
  bridge.py             Layer 1 通道适配
  classifier.py         Layer 2 意图分类 + 挑战关联
  submissions.py        Layer 3 提交矩阵
  qa.py                 Layer 3 问答提取
  profile.py            Layer 3 学生画像
  reports.py            Layer 4 预警 / 周报 / NL 查询
  demo_data.py          可复现样例 + 独立金标
  verify.py             自检 + 单测
skills/<name>/SKILL.md  8 个子 Skill 的路由契约
skills/route_test.py    触发词冲突测试
```

8 个子 Skill：`wechat-bridge`、`msg-classifier`、`submission-tracker`、`qa-sink`、
`student-profile`、`alert-engine`、`class-report`、`nl-query`。
