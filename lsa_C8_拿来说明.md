# lsa_C8_拿来说明.md

> 参考来源清单 + 取舍依据 + **不可验证部分的自白**
> 作者：lsa　｜　日期：2026-11-29　｜　用途：C8 Proposal 附件、G1 提案第 5 项"复用声明"、每周拿来更新的基线

---

## 0. 这份文件为什么长这样

"拿来说明"最容易写成"链接清单"，那样只能拿及格分。所以我按四段写：

1. **怎么找到的**（检索路径，可复现）——证明不是拍脑袋；
2. **读到了什么**（具体到字段/端点/命令）——证明不是只看 star 数；
3. **拿了什么 / 扔了什么 / 改了什么**——证明有判断；
4. **哪些我没能验证**——证明我知道自己的知识边界在哪。

第 4 段是这份文件里我最在意的部分。凡是标注 ⚠️ 的，都是"我读到了但我没跑通"，
交付给下一位维护者时，这些就是他首先要验证的东西。

---

## 1. 检索路径（可复现）

| # | 检索式 | 找到什么 | 用途 |
|---|---|---|---|
| S1 | `wechat local database export CLI json agent` | chatlog、wechat-cli、wechat-exporter、wetrace | 通道层候选池 |
| S2 | `sjzar chatlog wechat HTTP API endpoints` | chatlog README 全文（端点、端口、参数、限制） | 核对字段，避免幻觉 |
| S3 | `freestylefly wechat-cli 命令 json 输出` | wechat-cli 11 个子命令清单 + JSON 默认输出 | 确认 `new-messages` 增量能力 |
| S4 | `agent skills SKILL.md frontmatter description` | Anthropic Agent Skills 规范页 | 技能路由写法 |
| S5 | `model context protocol specification tools` | MCP 规范 | 工具边界声明方式 |
| S6 | `submission matrix LMS design` / `Piazza Q&A ranking` | Gradescope、Piazza 的交互设计 | 提交矩阵 / Q&A 排序形态 |
| S7 | `sqlite fts5 chinese tokenizer trigram` | FTS5 分词限制讨论 | **否掉 FTS5 的依据** |
| S8 | `neo4j vs sqlite property graph small scale` | 图库选型讨论 | 确认 20×8 规模不需要 Neo4j |

> 检索工具：WebSearch + 直接抓 README。**凡是"AI 告诉我的字段名"，一律回到 README 核**。

---

## 2. 采纳的来源（6 个）

### R1 chatlog（通道层 · 主选）

| 项 | 内容 |
|---|---|
| 链接 | https://github.com/sjzar/chatlog |
| 许可 | Apache-2.0 |
| 我读了什么 | README 全文：功能列表、Quick Start、TUI 命令、HTTP API 参数、多媒体 302 机制、webhook 配置、平台差异（macOS 需 `csrutil disable`）、README 的 TODO 段 |
| 采纳 | ① `GET /api/v1/chatlog?time=YYYY-MM-DD~YYYY-MM-DD&talker=&limit=&offset=&format=json` 的参数语义 → 我的 `load_source(source="chatlog")`；② 默认端口 `127.0.0.1:5030`；③ "本地处理、不上传"的隐私姿态 → 我的边界声明；④ webhook 增量回调思路 → Watcher 设计 |
| 不采纳 | TUI 交互（老师不会用）；多账号切换（单班场景不需要）；朋友圈/转账/红包接口（与班级管理无关，接了只是扩大攻击面） |
| 关键情报 | **README 里"聊天数据全文索引"仍在 TODO** → 说明通道层不提供检索能力，我必须自建。这一条直接改变了 L2/L3 的设计（见 §4-②） |
| 改造 | 把 TUI 交互替换为单命令 CLI；把 webhook 作为增量主路径，`checkpoint` 降级为每日兜底校准 |
| ⚠️ 未验证 | 微信 4.0 版本的 DB 结构与 3.x 不同，README 说支持但**我没在 4.0 上跑过**；macOS 关 SIP 的步骤我未实测 |

### R2 wechat-cli（通道层 · 备选）

| 项 | 内容 |
|---|---|
| 链接 | https://github.com/freestylefly/wechat-cli |
| 许可 | Apache-2.0 |
| 我读了什么 | 11 个子命令清单（init / sessions / history / search / contacts / members / stats / export / favorites / unread / new-messages）、`--format json|text` 的默认值与降级行为、输出字段样例（`id.talker`、`time_iso`、`sender_wxid`、`kind`、`images[].path`） |
| 采纳 | ① **默认输出 JSON** 的设计哲学 → 本项目所有中间产物统一 JSONL；② `new-messages` 的增量语义 → 我的 `checkpoint(last_ts)` 与之同构，可无痛切换；③ 消息字段形状 → `normalize()` 的兼容分支 |
| 不采纳 | `stats`（它给的是通用活跃度，我要的是"按挑战维度的参与度"，口径不同）；`export` 成 Markdown（我要结构化数据，不要人读格式） |
| 为什么不当主选 | 它偏"给人看的查询工具"，chatlog 偏"给程序看的服务"。我要做的是长期运行的 Watcher，服务形态更合适 |
| 改造 | 不直接调用 `stats`；把 `new-messages` 的增量语义改写成 `--since + checkpoint`，与具体工具解耦 |
| ⚠️ 未验证 | 群昵称与 `wxid` 的映射在改备注后是否稳定——**这会影响学生身份归并**，是真实接入时第一个要压测的点 |

### R3 Anthropic Agent Skills / SKILL.md（封装规范）

| 项 | 内容 |
|---|---|
| 链接 | https://docs.claude.com/en/docs/agents-and-tools/agent-skills |
| 我读了什么 | `name` + `description` 的 frontmatter 约定；"description 决定何时被调用"的路由机制；正文按需加载（渐进披露） |
| 采纳 | ① `description` 写**"什么时候用我"**而不是"我是什么"（我的 SKILL.md 第一句就是触发场景）；② 正文只放"路由表 + IO 契约 + 命令"，细节留在 `references/`；③ 一个 skill 只回答一类问题 → 我拆成 8 个子 skill |
| 改造 | 规范里的示例偏"通用助手"，我改成**教学场景的触发词表**（"谁没交""班级状态""出个周报"），把同学的真实说法写进去 |
| ⚠️ 未验证 | 8 个子 skill 的 description 之间是否互相抢路由（例如"谁没交"同时命中 submission-tracker 与 class-report）——W2 已做显式触发词冲突测试（`verification/routing.md` 4/4），**语义竞争仍未验证** |

### R4 MCP（工具边界）

| 项 | 内容 |
|---|---|
| 链接 | https://modelcontextprotocol.io/specification |
| 我读了什么 | 工具声明（name / description / inputSchema）、"工具应由模型自主选择而非硬编码调用"的设计意图 |
| 采纳 | 边界必须**显式写出来**给 agent 看：我的 SKILL.md 有独立"边界（明确不做）"一节，写死"不写回/不解密/不评分/不外传" |
| 不采纳 | 完整 MCP server 实现（W1 不做，属于 W6 的"双向通道"范畴）。理由：先把"读"做对，再谈"写" |
| 改造 | 不实现 MCP server；把协议要求的“工具边界”显式写进 `SKILL.md` 的“边界（明确不做）”一节，让 agent 看得见 |
| ⚠️ 未验证 | 未在本机起过 MCP server，只是按 schema 写契约 |

### R5 Gradescope / Piazza（产品对标 · 只借交互不借实现）

| 项 | 内容 |
|---|---|
| 链接 | gradescope.com、piazza.com |
| 许可 | 商业产品，**仅借鉴交互形态，不使用任何代码/数据** |
| 我读了什么 | 公开的产品说明与截图：Gradescope 的 submission 列表（学生 × 作业，状态色块）、Piazza 的问答排序（学生标记 + 教师 endorsed + 浏览数） |
| 采纳 | ① 提交矩阵的**二维表**形态（我的周报 §2 就是这张表）；② Q&A 的**质量分排序**（我的 `quality` 是它的轻量近似：长度 / 含代码或链接 / 换人回答 / 被致谢，四项加权） |
| 改造 | Gradescope 有"评分"维度，我**故意不做**——评分是老师职责，机器只判断"交没交、齐不齐"。这是边界，也是降低误判风险 |
| ⚠️ 未验证 | 无（产品形态是公开信息，不涉及运行） |

### R6 KSTAR 认知循环（NEOLAF 课程内部）

| 项 | 内容 |
|---|---|
| 来源 | 课程内部文档 / CHALLENGE.md 的 KSTAR 结构 |
| 采纳 | ① 每条消息落库时带 `intent + confidence + why`，等于把 **A（行动）与 R（结果）留痕**；② 每个 Skill 的 IO 用 K→S→T→Â→R̂ 的语义命名（输入是 S，输出是 R）；③ AAR 的 ΔR 就是 R̂ − R |
| 改造 | 原 KSTAR 是"人的认知循环"，我把它降维成"一次消息处理 = 一个 Episode"，这样它才能被 SQL 存储和聚合 |
| ⚠️ 未验证 | Episode 的长期价值（能否支撑"学生画像"的因果解释）目前只是假设，W5 才能用真实数据检验 |

---

## 3. 明确排除的候选（写出来是为了证明我看过，而不是没找到）

| 候选 | 为什么不用 |
|---|---|
| **PyWxDump** / 自写解密脚本 | 与"不解密数据库"的边界冲突。解密的风险（法务、版本适配、稳定性）应由成熟工具承担，我只消费其输出 |
| **afumu/wetrace**（取证级） | 定位是"取证"，输出为证据链格式，对班级管理过重；且维护活跃度低于 chatlog |
| **JettChenT/wechat-exporter** | 一次性导出，无增量、无服务形态 → 做不了 Watcher |
| **Neo4j / Memgraph** | 20 学生 × 8 挑战 = 160 个状态，SQLite 的 3 张表 + 1 张 edge 表足矣。上原生图库是**为了技术而技术**（这是 AI 第一版方案里最典型的过度设计） |
| **jieba / THULAC 分词** | 需要 pip，违反零依赖约束；而我的检索需求只是"关键词命中 + 话题映射"，不需要分词 |
| **SQLite FTS5** | 见 §4-①，实测中文不可用 |
| **双向写回（Wechaty）** | 硬边界，W8 前不做 |

---

## 4. 两处"我做了实测才敢下结论"的地方

### ① FTS5 对中文无效（否掉了一个"标准答案"）

FTS5 是全文检索的标准答案，AI 也推荐它。我实测：

```sql
CREATE VIRTUAL TABLE t USING fts5(body);           -- 默认 unicode61 分词
INSERT INTO t VALUES('本周部署到线上之后接口 502，怎么排查');
SELECT * FROM t WHERE t MATCH '部署';               -- 命中 0 行
SELECT * FROM t WHERE t MATCH '本周部署到线上之后接口';  -- 命中 1 行（整句当 token）
```

**结论**：`unicode61` 把连续汉字当一个 token，中文子串检索完全失效。
可选解是 `tokenize='trigram'`，但会让索引体积翻数倍，而我的语料只有 155 条消息 / 12 组 QA——
**用 60 行关键词匹配 + "话题→挑战"映射就够了**。最终："关于 GitHub 的常见问题"能命中 2 组
（直接命中 1 组 + 通过 GitHub→C5 映射补 1 组）。

这是一次"拒绝标准答案"的决定，依据是可测量的（命中率 0 → 2），不是偏好。

### ② 通道层不给检索，所以要自建索引

chatlog 的 README 里"聊天数据全文索引"仍是 TODO。这意味着：
即使我接了 chatlog，也只能按"群 + 时间段"拉全量消息，然后自己过滤。
**这直接决定了 L2 分类器必须在本地跑全量**，而不是"先检索再分类"。
如果当时我假设"通道层能搜"，整个架构会建在一个不存在的功能上。

---

## 5. 复用声明（对齐 G1 第 5 项）

| 复用对象 | 复用方式 | 许可合规 |
|---|---|---|
| chatlog | 不复制代码，仅按其 **API 契约**对接（HTTP GET + 固定参数） | Apache-2.0，接口调用不构成衍生作品 |
| wechat-cli | 不复制代码，仅按其 **CLI 输出格式**对接 | 同上 |
| SKILL.md 规范 | 遵循格式约定，非代码复用 | 规范文档 |
| MCP 规范 | 遵循协议约定 | 开放规范 |
| Gradescope / Piazza | **仅借鉴交互形态**，无代码、无数据 | 商业产品，形态不受版权保护 |
| 本文档所有代码 | 100% 自写（含 AI 辅助生成后人工修改） | 随项目交付 |

---

## 6. 下一位维护者请先验证这 5 件事

1. ⚠️ chatlog 在**微信 4.0** 上的消息字段是否与 3.x 一致（`normalize()` 会静默留空，不报错——这是特性也是坑）；
2. ⚠️ 群昵称改动后 `wxid` 是否稳定（影响学生身份归并，错了会把一个人拆成两个）；
3. ⚠️ 8 个子 skill 的 description 是否互相抢路由（W2 拆分后必须做冲突测试）；
4. ⚠️ 真实群的消息量级（我按 155 条/周设计，若真实是 1500 条/周，分类器要改成流式）；
5. ⚠️ 导出授权范围（老师个人微信的群数据，导出与留存必须有其书面同意）。

---

**一句话总结**：我拿了 6 个来源的"接口形态"和"交互形态"，扔掉了它们的"实现方式"和"技术偏好"，
补上了它们都没有的"主动发现"层。所有 ⚠️ 都是我没跑通但已读到的部分，交给下一位去证伪。
