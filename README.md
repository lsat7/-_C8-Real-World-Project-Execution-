# C8 交付包 · 微信群 → 班级管理 Agent Skill

> 项目：C8 / Project C 课程生产体系 ｜ 仓库：`lsat7/-_C8-Real-World-Project-Execution-`
> 作者：**lsa** ｜ 提交日期：2026-11-29 ｜ README 更新：2026-11-30 ｜ 挑战截止：2026-12-31 23:59
> 一句话：`python lsa_C8_demo.py pipeline --reset` 一条命令，从 155 条合成群消息跑到班级周报，**16/16 项验收自检通过**。

**目录**：[0 这是什么](#0-这是什么) · [1 快速验证](#1-快速验证30-秒) · [2 仓库结构](#2-仓库结构) · [3 命令参考](#3-命令行参考) · [4 文件索引](#4-文件索引与挑战要求的对应) · [5 代码结构](#5-代码结构core-模块职责) · [6 文档导航](#6-文档导航我该读哪一份) · [7 验证证据](#7-验证与证据如何自己复跑) · [8 交付清单](#8-交付物对照清单) · [9 关键数字](#9-三个关键数字与口径) · [10 已知边界](#10-已知边界不掩盖) · [11 隐私](#11-隐私说明) · [12 FAQ](#12-常见问题) · [13 版本与使用范围](#13-版本与使用范围)

---

## 0. 这是什么

把微信群里的班级聊天记录，变成一份老师第二天早上能直接看的**班级状态报告**。

| 层 | 输入 | 输出 |
|---|---|---|
| Layer 1 通道桥接 | 群消息（`replay` / `chatlog` / `wechat_cli` 三种来源） | 统一消息模型 + checkpoint，幂等增量入库 |
| Layer 2 消息理解 | 消息流 | 7 类标签、63 件提交事件、12 组 Q&A、22 条缺件标记 |
| Layer 3 属性图 | 提交 / 问答 / 互动关系 | 20 学生 × 8 挑战，467 条边 / 8 类关系（SQLite 单文件） |
| Layer 4 预警与报告 | 图 + 指标 | 3 类预警、7 节周报、自然语言问答 |

**它不做什么**（硬边界，见 `SKILL.md`）：不写回微信、不解密微信数据库、不给学生打分。

## 1. 快速验证（30 秒）

```bash
git clone https://github.com/lsat7/-_C8-Real-World-Project-Execution-.git c8
cd c8

python lsa_C8_demo.py pipeline --reset      # 造数→入库→分类→提交→QA→画像→报告→自检
python lsa_C8_demo.py ask "C4 还有谁没交？"   # 自然语言查询
python lsa_C8_demo.py test                  # 11 组断言
```

**成功判据**：末行出现 `[verify] 16/16 项通过`，并且 `[test] 用例 11 组，失败 0 组`。

**环境要求**

- Python 3.9 及以上；
- **零第三方依赖**：`pip list` 为空的干净环境也能跑（YAML 由 `core/common.py` 自带解析器读，SQLite 用标准库 `sqlite3`）；
- Windows / macOS / Linux 均可，且**与当前工作目录无关**——脚本按 `__file__` 定位根目录，已在 `/tmp` 下交叉验证（`verification/cleanroom.md`）；
- 若 `git clone` 因网络受限失败，可直接下载仓库 ZIP 解压后运行，命令不变。

**运行会改写哪些文件**：`data/` 下的 `graph.db`、`messages.jsonl`、`submissions.json`、`qa_pairs.json`、`class_report.md`、`metrics.json`、`confusion.json`。这些都是 `pipeline` 的产物，仓库中已保留一份可对照的快照，随时可重新生成。

## 2. 仓库结构

```
.
├── README.md                       本文件：总览 / 命令 / 索引 / 验收结论
├── SKILL.md                        Agent Skill 入口：触发词路由、IO 契约、边界、隐私
├── SETUP.md                        从零复现：前置条件、命令速查、真实群接入、排障、计时表
├── AAR.md                          全项目复盘（任务重定义、决策、四层问题、改进、rubric 自评）
│
├── lsa_C8_demo.py                  CLI 入口（102 行，只做命令路由）
│
├── lsa_C8_proposal.md              申请阶段：项目选择 / 拿来主义 / KSTAR 方案 / 角色 / 早期验证
├── lsa_C8_AI日志.md                Proposal 写作期 AI 协作日志
├── lsa_C8_拿来说明.md              6 个来源逐条取舍 + 排除候选 + 未验证项
│
├── lsa_C8_W1_wechat-class-manager.md   W1 产出描述（交付清单 / 复现命令 / 验收对账）
├── lsa_C8_AAR_W1.md                   W1 复盘（R̂ vs R vs ΔR）
├── lsa_C8_W1_AI日志.md                W1 编码期 AI 日志
├── lsa_C8_W1_拿来更新.md               W1 拿来主义更新
├── lsa_C8_W2_skills-refactor.md       W2 产出描述（8 skill + core 分层 + 路由自检）
├── lsa_C8_AAR_W2.md                   W2 复盘（第二个 ΔR 数据点）
├── lsa_C8_W2_AI日志.md                W2 重构期 AI 日志
├── lsa_C8_W2_拿来更新.md               W2 拿来主义更新
│
├── config/
│   ├── challenges.yaml             8 个挑战定义（关键词 / 扩展名 / 应交材料 / 截止日）
│   └── group_config.yaml           群标识 / 老师 ID / 命名规范 / 预警阈值 / 数据源
│
├── core/                           实现层：9 个模块 + __init__.py
│   ├── common.py                   路径常量、YAML 解析、工具函数
│   ├── bridge.py                   Layer 1：三源接入、统一消息模型、checkpoint 幂等
│   ├── classifier.py               Layer 2-a：7 类消息分类
│   ├── submissions.py              Layer 2-b：提交事件检出 + 缺件判定
│   ├── qa.py                       Layer 2-c：Q&A 对抽取与质量分
│   ├── profile.py                  Layer 3-a：学生画像 / 沉默检测
│   ├── reports.py                  Layer 3-b / 4：属性图、预警引擎、周报、自然语言查询
│   ├── demo_data.py                合成群消息生成器（固定 seed，可复现）
│   └── verify.py                   16 项验收自检 + 11 组断言
│
├── skills/                         8 个子 Skill 契约 + 路由冲突自检
│   ├── wechat-bridge/SKILL.md      → core/bridge.py
│   ├── msg-classifier/SKILL.md     → core/classifier.py
│   ├── submission-tracker/SKILL.md → core/submissions.py
│   ├── qa-sink/SKILL.md            → core/qa.py
│   ├── student-profile/SKILL.md    → core/profile.py
│   ├── alert-engine/SKILL.md       → core/reports.py
│   ├── class-report/SKILL.md       → core/reports.py
│   ├── nl-query/SKILL.md           → core/reports.py
│   └── route_test.py               显式触发词两两冲突自检（4/4）
│
├── data/                           运行产物快照
│   ├── messages.jsonl              155 条群消息（统一模型）
│   ├── labels_gold.jsonl           人工金标集（分类评测用）
│   ├── graph.db                    属性图（SQLite，184,320 字节）
│   ├── submissions.json            提交矩阵（63 件 / 22 件缺件）
│   ├── qa_pairs.json               12 组问答对
│   ├── class_report.md             7 节周报
│   ├── metrics.json                分类指标 + 混淆对
│   └── confusion.json              易混类别对
│
├── verification/                    验收证据
│   ├── acceptance.md               16/16 逐条对账（附 6 类查询实测输出）
│   ├── routing.md                  4/4 路由自检 + 8 个 Skill 触发词登记
│   ├── cleanroom.md                跨工作目录（/tmp）复现记录
│   └── run.log                     pipeline 完整运行日志
│
└── lsa_C8_交付包.zip                （可选）打包副本；文件与上述目录内容一致
```

规模：**51 个文件 / 5 个顶层目录**（`skills/` 下 8 个子技能）。`core/data`、`core/verification` 若显示为空目录，是 Git 不支持提交空目录所致，不影响运行。

## 3. 命令行参考

```bash
python lsa_C8_demo.py <子命令> [--today YYYY-MM-DD] [--reset]
```

| 子命令 | 作用 | 主要产物 |
|---|---|---|
| `pipeline` | 一键跑通全流程（造数→入库→分类→提交→QA→画像→报告→自检） | 下面全部 |
| `demo` | 生成样例群消息（`--seed` 默认 20261129） | `data/messages.jsonl` |
| `ingest` | Layer 1 入库；`--source replay\|chatlog\|wechat_cli`，`--input <文件>` | `data/messages.jsonl` + checkpoint |
| `classify` | 7 类消息分类 | `metrics.json`、`confusion.json` |
| `submissions` | 提交事件检出与缺件判定 | `data/submissions.json` |
| `qa` | 抽取问答对 | `data/qa_pairs.json` |
| `profiles` | 学生画像 / 活跃与沉默检测 | `graph.db` |
| `report` | 生成班级周报 + 预警 | `data/class_report.md` |
| `ask "<问题>"` | 自然语言查询 | 标准输出 |
| `verify` | 16 项验收自检 | `verification/acceptance.md` |
| `test` | 11 组断言 | 标准输出 |

两个全局参数：`--today` 锚定"今天"（默认 `2026-11-29`，用于让预警与周报可复现）；`--reset` 重建 `graph.db`，可写在子命令之前或之后。

`ask` 实测示例（完整输出见 `verification/acceptance.md`）：

```
$ python lsa_C8_demo.py ask "C4 还有谁没交？"
C4 未提交 10/20 人（完成率 50%）：S05、S09、S10、S11、S13、S14、S15、S18、S19、S20
```

---

## 4. 文件索引（与挑战要求的对应）

### 申请阶段（CHALLENGE §10）

| 文件 | 对应要求 | 内容 |
|---|---|---|
| `lsa_C8_proposal.md` | `姓名_C8_proposal.md` | 5 部分（项目选择 / 拿来主义 / KSTAR 执行方案 / 角色 / 早期验证）+ G1 七项映射 + 风险红线 |
| `lsa_C8_demo.py` | `姓名_C8_demo.*` | 可运行垂直切片：102 行 CLI 路由 + `core/` 9 个实现模块（共 1,192 行），零依赖 |
| `lsa_C8_AI日志.md` | `姓名_C8_AI日志.md` | Proposal 写作期 23 轮会话，含 4 次作废与 prompt 反模式清单 |
| `lsa_C8_拿来说明.md` | `姓名_C8_拿来说明.md` | 6 个来源（逐条 adopted / removed / improved）+ 6 个排除候选 + 5 处 ⚠️ 未验证 |

### 执行阶段 W1（CHALLENGE §10 执行阶段）

| 文件 | 对应要求 | 内容 |
|---|---|---|
| `lsa_C8_W1_wechat-class-manager.md` | `姓名_C8_W周次_产出描述.*` | 交付清单 / 复现命令 / PDF 17 条验收逐条对账 / 未完成项 |
| `lsa_C8_AAR_W1.md` | `姓名_C8_AAR_W周次.md` | R̂ vs R vs ΔR（−1.5）+ 4 条失败分析 + 下周 R̂ 调整 + 时间开销表 |
| `lsa_C8_W1_AI日志.md` | `姓名_C8_W周次_AI日志.md` | 编码期 14 轮，7 个真实 bug 的定位过程 |
| `lsa_C8_W1_拿来更新.md` | `姓名_C8_W周次_拿来更新.md` | 本周 7 个新来源：3 采纳 / 3 否决（含实测）/ 1 无法核实 |
| `lsa_C8_W2_skills-refactor.md` | `姓名_C8_W周次_产出描述.*` | W2 重构产出：8 个 skill + core 分层 + SETUP + 路由自检 |
| `lsa_C8_AAR_W2.md` | `姓名_C8_AAR_W周次.md` | 第二个 ΔR 数据点（−3.65）与"预测对象错了"的归因 |
| `lsa_C8_W2_AI日志.md` | `姓名_C8_W周次_AI日志.md` | 重构期 9 轮，4 次 import 错误与口径判断 |
| `lsa_C8_W2_拿来更新.md` | `姓名_C8_W周次_拿来更新.md` | hooks 事件清单查证、Wechaty 风险、写回边界强化 |

### 额外要求

| 文件 | 内容 |
|---|---|
| `AAR.md` | 全项目复盘：任务重定义过程、时间线、6 条关键决策（含 if-redo）、四层问题、8 条改进措施、rubric 五维自评（87/100，含 W2 修订）、AI 协作复盘、可迁移方法论 |

### 系统本体

| 文件 | 内容 |
|---|---|
| `SKILL.md` | Agent Skill 入口（触发词路由 / IO 契约 / 边界 / 隐私） |
| `SETUP.md` | 从零复现（前置条件 / 命令速查 / 真实群接入 / 排障 / 计时表） |
| `skills/<8>/SKILL.md`、`skills/route_test.py` | 8 个子 Skill 契约 + 显式触发词冲突自检（4/4） |
| `core/*.py` | 9 个实现模块 + `__init__.py`；`lsa_C8_demo.py` 仅 102 行 CLI 路由 |
| `config/challenges.yaml` | 8 个挑战定义（关键词 / 扩展名 / 应交材料 / 截止日） |
| `config/group_config.yaml` | 群标识 / 老师 ID / 命名规范 / 预警阈值 / 数据源 |
| `data/*` | 消息流、金标集、属性图、提交矩阵、QA、周报、指标、混淆对 |
| `verification/*` | `run.log`、`acceptance.md`（16/16）、`routing.md`（4/4）、`cleanroom.md`（跨目录复现） |
| `lsa_C8_交付物合集.md` | 上述全部**文档正文**按顺序合并（便于一次性通读 / 打印） |

## 5. 代码结构：`core/` 模块职责

`lsa_C8_demo.py`（102 行）只负责解析参数与路由；真正的实现全部在 `core/`，按四层职责切开，每个模块有唯一入口函数，可单独调用。

| 模块 | 行数 | 职责 | 关键入口 | 对应层 |
|---|---|---|---|---|
| `common.py` | 144 | 路径常量（`ROOT` 按 `__file__` 解析，不依赖 cwd）、轻量 YAML 解析、目录与工具函数 | `ensure_dirs`、`load_map_yaml` | 基础设施 |
| `bridge.py` | 129 | 三源接入（`replay` / `chatlog` / `wechat_cli`）、统一消息模型、checkpoint 幂等 | `cmd_ingest` | Layer 1 |
| `classifier.py` | 157 | 7 类消息分类（规则 + 特征打分），输出指标与混淆对 | `cmd_classify` | Layer 2 |
| `submissions.py` | 104 | 提交事件检出、按挑战应交材料判缺件 | `detect_submissions` | Layer 2 |
| `qa.py` | 66 | 问答对抽取、相似度去重、质量分 | `extract_qa` | Layer 2 |
| `profile.py` | 35 | 学生画像、活跃度与沉默天数 | `build_profiles` | Layer 3 |
| `reports.py` | 193 | 属性图构建、预警引擎（3 类规则）、7 节周报、自然语言查询 | `build_report`、`nl_query` | Layer 3 / 4 |
| `demo_data.py` | 208 | 合成群消息生成器（固定 seed，保证可复现） | `cmd_demo` | 数据 |
| `verify.py` | 155 | 16 项验收自检 + 11 组断言 | `cmd_verify`、`cmd_test` | 验收 |

合计 1,192 行（含 `__init__.py` 1 行）。W1 阶段的单体版 `lsa_C8_demo.py` 为 1,234 行，W2 按职责拆分后逻辑等价、命令不变——这也是 `skills/routing.md` 中"实现指向的文件存在"能 0 缺失通过的原因。

## 6. 文档导航（我该读哪一份）

| 你想知道 | 去读 |
|---|---|
| 怎么最快跑起来、跑不通怎么办 | `SETUP.md` |
| 这系统在 Agent 里怎么被触发、边界在哪 | `SKILL.md` |
| 为什么要做这个、当初怎么规划 | `lsa_C8_proposal.md` |
| 每周具体交付了什么、对哪条验收 | `lsa_C8_W1_wechat-class-manager.md`、`lsa_C8_W2_skills-refactor.md` |
| 做得怎么样、哪里失败了、怎么改 | `AAR.md`（全项目）+ `lsa_C8_AAR_W1.md` / `lsa_C8_AAR_W2.md`（分周） |
| 哪些是拿来主义、哪些自己写 | `lsa_C8_拿来说明.md`、`lsa_C8_W1_拿来更新.md`、`lsa_C8_W2_拿来更新.md` |
| AI 到底帮了什么、哪里帮错了 | `lsa_C8_AI日志.md` + 两份周次 AI 日志 |
| 凭什么说验收通过 | `verification/acceptance.md`、`verification/routing.md` |
| 想一次通读全部文档 | `lsa_C8_交付物合集.md` |

## 7. 验证与证据（如何自己复跑）

三条独立证据链，全部可复跑：

```bash
python lsa_C8_demo.py pipeline --reset      # 端到端 → [verify] 16/16 项通过
python lsa_C8_demo.py verify --today 2026-11-29   # 单独重跑验收 → 覆写 verification/acceptance.md
python skills/route_test.py                 # 路由自检 → 4/4 项通过
```

| 证据文件 | 结论 | 覆盖内容 |
|---|---|---|
| `verification/acceptance.md` | **16/16 PASS** | L1 五项（入库 ≥100 条、统一模型 0 缺字段、4 种消息类型、幂等 0 新增、checkpoint）、L2 五项（准确率 94.8%、63 件提交、12 组 Q&A、107 条消息关联挑战、22 条缺件）、L3 三项（20×8 容量、467 边 / 8 类关系、6 类可答问题）、L4 三项（3 类预警、7 节周报、单命令端到端） |
| `verification/routing.md` | **4/4 PASS** | 子 Skill 数量 = 8、frontmatter 四要素齐全、`implementation` 指向文件存在、显式触发词两两无冲突 |
| `verification/cleanroom.md` | 通过 | 在 `/tmp` 下用绝对路径运行，16/16 与 4/4 均复现，证明不依赖当前工作目录 |
| `verification/run.log` | 可对照 | 完整运行日志，末尾含 16 条 PASS 明细与 11 组断言结果 |

`acceptance.md` 里另附 6 类自然语言查询的真实输出（谁没交 / 某学生交了哪些 / 近 7 天最活跃 / 主题问答检索 / 班级概览 / 谁需要关注），可直接核对数值是否与 `data/` 中的快照一致。

**这张表不掩盖的部分**：`cleanroom.md` 的执行人是作者本人，**没有第三方的 30 分钟计时证据**，所以"陌生人按 SETUP 在 30 分钟内复现"这一项保持**未验证**，不计入上述任何 PASS（详见 §10）。

---

## 8. 交付物对照清单

| 要求项 | 仓库文件 | 状态 |
|---|---|---|
| 申请：`姓名_C8_proposal.md` | `lsa_C8_proposal.md`（25,951 B） | ✅ 已交 |
| 申请：`姓名_C8_demo.*` | `lsa_C8_demo.py` + `core/` + `data/` | ✅ 已交，可运行 |
| 申请：`姓名_C8_AI日志.md` | `lsa_C8_AI日志.md`（10,290 B） | ✅ 已交 |
| 申请：`姓名_C8_拿来说明.md` | `lsa_C8_拿来说明.md`（12,564 B） | ✅ 已交 |
| W1：产出描述 | `lsa_C8_W1_wechat-class-manager.md`（12,050 B） | ✅ 已交 |
| W1：AAR | `lsa_C8_AAR_W1.md`（10,587 B） | ✅ 已交 |
| W1：AI 日志 | `lsa_C8_W1_AI日志.md`（9,737 B） | ✅ 已交 |
| W1：拿来更新 | `lsa_C8_W1_拿来更新.md`（7,760 B） | ✅ 已交 |
| W2：产出描述 | `lsa_C8_W2_skills-refactor.md`（4,795 B） | ✅ 已交 |
| W2：AAR | `lsa_C8_AAR_W2.md`（7,255 B） | ✅ 已交 |
| W2：AI 日志 | `lsa_C8_W2_AI日志.md`（4,752 B） | ✅ 已交 |
| W2：拿来更新 | `lsa_C8_W2_拿来更新.md`（4,597 B） | ✅ 已交 |
| 全项目 AAR | `AAR.md`（17,919 B） | ✅ 已交 |
| Skill 定义 | `SKILL.md` + `skills/` 8 个子技能契约 | ✅ 已交 |
| 复现说明 | `SETUP.md`（5,518 B） | ✅ 已交 |
| 验收证据 | `verification/` 四份（acceptance / routing / cleanroom / run.log） | ✅ 已交，16/16 与 4/4 |

**未完成项（如实列出）**：`G3 陌生人 30 分钟复现`——已有 `cleanroom.md` 证明不依赖工作目录，但执行人是作者本人，**缺第三方计时证据**，状态保持未验证；`Dashboard` 与语义路由竞争测试属 W3 计划，不在本次范围。

## 9. 三个关键数字与口径

| 指标 | 值 | 口径（避免误读） |
|---|---|---|
| 分类准确率 | **94.8%** / 90.7% / macro-R 0.935 | 同一个分类器，三种算法：① 全量 155 条正确率 `0.9484`；② **去掉 submission 类**后的正确率 `0.907`（因提交类几乎靠关键词，容易虚高）；③ 7 类**宏平均召回** `0.9354`。各类召回：announcement 1.000 / submission 1.000 / resource 1.000 / social 0.926 / question 0.882 / discussion 0.882 / answer 0.857 |
| 提交检出 | **63 件**，其中 22 件（35%）标缺件 | "件"= 一次提交事件，不是文件数；缺件判定依据 `config/challenges.yaml` 里每个挑战的应交材料（如 C1 需 sources、需 AI 日志与拿来说明）。人工核对约 40 分钟，机器 0.2 秒 |
| 属性图 | **20 学生 × 8 挑战，467 条边 / 8 类关系** | 关系类型：`SENT`、`SUBMITTED`、`FOR_CHALLENGE`、`ASKED`、`ANSWERED`、`MENTORED`、`ACTIVE_ON`、`TAGGED_WITH`。落库为单个 SQLite 文件 `data/graph.db`，184,320 字节（约 180 KB）。注：`profiles` 步骤会生成 21 条画像记录（含 1 个老师视角），学生节点仍为 20 |

易混类别集中在 social 类（4 组混淆对，各 2 条）：`answer→social`、`question→social`、`discussion→social`、`social→question`，明细见 `data/confusion.json`。

## 10. 已知边界（不掩盖）

1. **数据是合成的**：未拿到老师群导出授权，真实消息的"脏"（错别字、语音转文字、表情混排、多话题并行）未被验证（AAR_W1 的 F2、AAR_W2 的 F5）。合成数据用固定 seed，`--reset` 后完全可复现。
2. **`skills/` 已拆分，但语义路由竞争未验证**：显式触发词测试 4/4 通过，但"班级状态如何"这类同时像 `class-report` 与 `nl-query` 的句子，无法用字符串去重证明不会走错——需在真实 agent 环境用 20 句老师原话做命中测试（W3）。
3. **SETUP.md 已有，但缺两项**：Dashboard 未做；"第二位同学 30 分钟计时复现"未做（见 §8 未完成项）。
4. **不写回微信、不解密数据库、不做评分**：三条硬边界，见 `SKILL.md`。因此本系统是"读多写零"的旁路观察者，出错不会污染群。
5. **`lsa_C8_拿来说明.md` 中 5 处来源标了 ⚠️ 未验证**：这些来源的结论被采纳为设计假设，但没有独立实测，AAR 里按未验证处理，不计入通过项。
6. **仓库里 `skills/demo-data/` 为空目录**（本地存在、Git 不提交空目录）：`demo-data` 的实现是 `core/demo_data.py`，未单独建 SKILL.md，不影响 8 个子技能的路由自检。

## 11. 隐私说明

所有学生以代号 `S01–S20` 出现（另有 `S01·Wen` 这类"代号 · 化名"形式，化名是生成的，不对应真实姓名）。仓库内：

- 无真实姓名、无真实 `wxid`、无手机号、无任何私聊内容；
- 消息内容为合成数据，Q&A 文本由模板 + 参数生成；
- 代号的真实映射由老师本地维护，**不进入交付物**。

真实群接入时（`ingest --source chatlog/wechat_cli`），代码只读导出文件，不做写回、不调用微信协议、不留存原始 `wxid`（入库即替换为代号）。

## 12. 常见问题

**Q：运行报 `ModuleNotFoundError: core`？**
在仓库根目录执行，或用绝对路径执行 `python <仓库路径>/lsa_C8_demo.py`。`core/common.py` 按 `__file__` 定位根目录，不依赖 cwd，但 Python 需要能找到 `core` 包——用绝对路径调用脚本即可满足（`verification/cleanroom.md` 就是这么在 `/tmp` 下跑通的）。

**Q：需要装依赖吗？**
不需要。零第三方依赖，`pip list` 为空也能跑。

**Q：为什么 `--today` 默认是 2026-11-29？**
为了让预警（3 天截止、7 天沉默）与周报在任何时候运行都得到同一结果。想验证"今天"的效果可显式传 `--today 2026-12-01`，预警条数会变。

**Q：`data/` 里的文件是源码还是产物？**
产物。`pipeline` 会重写它们；仓库里保留一份快照，方便不运行也能对照 `acceptance.md` 里的数值。

**Q：既给了散文件又给了 zip，用哪个？**
散文件是主交付（`.md` 可直接在 GitHub 阅读、`.py` 可直接运行）；`lsa_C8_交付包.zip` 只是同一套文件的打包副本，便于一次下载。

**Q：中文文件名显示乱码？**
文件均为 UTF-8（无 BOM），用 UTF-8 打开即可；Windows 记事本若提示编码，选 UTF-8。

**Q：为什么 README 里写 8 个子技能，本地看到 9 个目录？**
`skills/demo-data/` 是本地残留的空目录（无 `SKILL.md`），Git 不追踪空目录，所以仓库里是 8 个；有效性以 `route_test.py` 的 R-0（= 8）为准。

## 13. 版本与使用范围

| 版本 | 日期 | 变更 |
|---|---|---|
| 系统 0.9.2 | 2026-11-30 | W2 重构完成：8 个子技能 + `core/` 分层 + 路由自检 4/4 + 16/16 验收 |
| README v1 | 2026-11-29 | 首版：快速验证、文件索引、三个数字、已知边界、隐私 |
| README v2 | 2026-11-30 | 补充仓库结构、命令行参考、`core/` 模块职责表、文档导航、验证证据复跑方式、交付物对照清单、指标口径、FAQ；修正 `lsa_C8_demo.py` 行数表述矛盾（原同时写 1234 行与 102 行，现明确为 102 行 CLI + `core/` 1,192 行实现）、修正 `core` 模块数（原写 10 个，实为 9 个 + `__init__.py`） |

**使用范围**：本仓库是 C8 课程挑战的交付物，用于教学评审与复现。仓库未附开源许可证文件；如需复用其中的方法、配置或代码到其他项目，请先联系作者 **lsa** 说明用途。

---

> 所有结论都可以自己复跑验证：`python lsa_C8_demo.py pipeline --reset` → `[verify] 16/16 项通过`。
> 发现不符，请以 `verification/` 下的证据文件为准，并欢迎直接指出——这份 README 的目标是可核对，而不是好看。

