# lsa_C8_W1_wechat-class-manager.md

> **W1 周产出物：微信群 → 班级管理 Agent Skill（垂直切片）**
> 作者：lsa　｜　周期：2026-11-25 → 2026-11-29　｜　类型：可运行系统 + 文档
> 判定："做出来了"——`python lsa_C8_demo.py pipeline --reset` 一条命令从零到周报，16/16 项自检通过。
> 证据：`verification/run.log`（运行日志）、`verification/acceptance.md`（自检报告）、`data/*`（全部中间产物）

---

## 1. 这一周到底交付了什么（一句话版）

**一个零依赖、只读旁路、单命令可复现的四层系统**：把 155 条群消息变成"谁交了什么、谁没交、
谁在潜水、谁问了什么"的可查询状态，并自动产出 7 维度周报与 3 类预警。

不是线框图，不是伪代码，不是"框架搭好了等填内容"。

---

## 2. 交付清单

| 文件 | 行/字节 | 作用 | 状态 |
|---|---|---|---|
| `lsa_C8_demo.py` | 1234 行 | 全部四层实现（桥接/分类/图/预警/报告/查询/自检/测试） | ✅ 可运行 |
| `SKILL.md` | 84 行 | Agent Skill 入口（frontmatter + 触发词 + IO 契约 + 边界） | ✅ 可被识别 |
| `config/challenges.yaml` | 67 行 | 8 个挑战定义（关键词/扩展名/应交材料/截止日） | ✅ 被解析 |
| `config/group_config.yaml` | 17 行 | 群标识、老师 ID、命名规范、预警阈值、数据源 | ✅ 被解析 |
| `data/messages.jsonl` | 44 KB / 155 条 | 统一消息模型（UMF-lite） | ✅ |
| `data/labels_gold.jsonl` | 6.4 KB | 独立金标集（与分类器物理隔离） | ✅ |
| `data/graph.db` | 180 KB | 属性图（6 类节点 / 8 类边 / 467 条边） | ✅ |
| `data/submissions.json` | 4.2 KB | 提交矩阵 + 完成率 | ✅ |
| `data/qa_pairs.json` | 5.4 KB | 12 组问答对（带质量分） | ✅ |
| `data/class_report.md` | 3.7 KB | 7 维度周报 | ✅ 自动生成 |
| `data/metrics.json` | 648 B | 三个口径的评估指标 + 各类召回 | ✅ |
| `data/confusion.json` | 287 B | 混淆对（4 组，共 8 条误判） | ✅ |
| `verification/acceptance.md` | 3.8 KB | 16 项验收自检 + 6 类查询实测 | ✅ 16/16 |
| `verification/run.log` | 3.0 KB | 端到端原始运行记录（含单元测试） | ✅ |

---

## 3. 怎么跑（复现只需 3 条命令）

```bash
cd C8_lsa
python lsa_C8_demo.py pipeline --reset     # 造数→入库→分类→提交→QA→画像→报告→自检
python lsa_C8_demo.py ask "C4 还有谁没交？"  # 自然语言查询
python lsa_C8_demo.py test                 # 单元测试（11 组断言）
```

环境要求：**Python 3.9+，无任何第三方包**。检验方式：`pip list` 为空也能跑通。

真实运行输出（原文摘自 `verification/run.log`）：

```
[init] graph.db 已重建
[demo] 生成 155 条消息 → data/messages.jsonl（类型分布 {'text': 84, 'file': 63, 'link': 4, 'image': 4}）
[bridge] 读入 155 条，新入库 155 条，库内共 155 条（checkpoint=-）
[classify] 155 条已打标，回复链修正 11 条
[classify] 分布：{"submission": 69, "social": 31, "question": 17, "discussion": 15, "answer": 12, "resource": 6, "announcement": 5}
[classify] 准确率 94.8%（含 submission，n=155） / 90.7%（去 submission）/ macro-R 0.935
[classify] 各类召回：{"announcement": 1.0, "social": 0.926, "submission": 1.0, "question": 0.882, "answer": 0.857, "resource": 1.0, "discussion": 0.882}
[submissions] 检出 63 条提交记录，矩阵已写入 data/submissions.json
[qa] 提取 12 组问答对 → data/qa_pairs.json
[profile] 构建 21 个学生画像
[report] 周报已生成 → data/class_report.md（预警 3 条）
[verify] 16/16 项通过 → verification/acceptance.md
[test] 用例 11 组，失败 0 组
```

---

## 4. 对照 PDF 的四级验收标准（逐条，含未达标项）

> 这一节是给验收人看的：**达标就写达标，没做就写没做**，不打包成"基本完成"。

### Level 1（Bronze · 数据桥接）

| PDF 验收标准 | 状态 | 证据 |
|---|---|---|
| 提取至少 100 条群消息 | ✅ 155 条 | L1-1 |
| 输出符合 JSON schema | ✅ 0 条缺字段 | L1-2 |
| 能区分文本/文件/图片等类型 | ✅ 4 类 | L1-3 |
| CLI 可重复运行，支持时间范围参数 | ✅ 二次 ingest 0 新增；`checkpoint` 落库 | L1-4 / L1-5 |
| 交付 `wechat_bridge.py` | ⚠️ 合并进单文件 `load_source()/normalize()` | 见 §6-D3 |
| 交付 `SETUP.md` | ❌ 未单独出（W2） | 安装步骤暂写在 `SKILL.md` |

### Level 2（Silver · 分类与信号）

| PDF 验收标准 | 状态 | 证据 |
|---|---|---|
| 分类准确率 > 70% | ✅ 94.8%（去 submission 90.7%） | L2-1 |
| 正确检测至少 5 个提交事件 | ✅ 63 件 | L2-2 |
| 提取至少 10 个有意义 Q&A | ✅ 12 组 | L2-3 |
| 所有模块可独立运行，也可 pipeline 组合 | ✅ `classify`/`submissions`/`qa` 均可单跑 | 子命令 |
| 交付 `classifier.py` / `submission_detector.py` / `qa_extractor.py` | ⚠️ 三合一 | 见 §6-D3 |
| 交付 `challenge_linker.py` | ⚠️ 同上（`link_challenge()`） | 107 条消息已关联（L2-4） |

### Level 3（Gold · Skill 封装）

| PDF 验收标准 | 状态 | 证据 |
|---|---|---|
| 每个 Skill 可被 agent 通过 SKILL.md 识别调用 | ⚠️ 顶层 `SKILL.md` 可用；8 个子 skill 未拆分 | D3 |
| 属性图能存 20 学生 × 8 挑战 | ✅ 20×8，467 边 / 8 类关系 | L3-1 / L3-2 |
| 自然语言查询能回答 ≥5 种问题 | ✅ 6 类（缺交/提交明细/活跃/FAQ/概览/关注） | L3-3 |
| 代码有测试，测试能通过 | ✅ 11 组断言全通过 | `test` |
| 至少 3 个可演示的查询场景 | ✅ 实际 6 个（见 acceptance.md §自然语言查询实测） | L3-3 |
| Hook 集成（on_message / on_schedule / on_query） | ❌ 未做（W3，需真实运行环境） | D6 |

### Level 4（Platinum · 闭环）

| PDF 验收标准 | 状态 | 证据 |
|---|---|---|
| Watcher 增量处理，不重复处理 | ✅ 幂等已验证（L1-4），checkpoint 机制就位 | L1-4 |
| Alert 能正确触发 ≥3 种预警 | ✅ 3 类：`deadline_3d` / `low_rate` / `silent_7d` | L4-1 |
| Report 能自动生成结构完整周报 | ✅ 7 维度（要求 5） | L4-2 |
| Dashboard 展示 ≥5 维数据 | ❌ 未做（W3） | D4 |
| 系统端到端可运行，有部署文档 | ⚠️ 端到端 ✅；部署文档 ❌ | L4-3 |
| 至少运行 1 周真实数据 | ❌ 当前为合成数据 | D1 |

**合计**：PDF 的验收标准实为 **17 条**（L1 4 + L2 4 + L3 4 + L4 5），**14 条完全达标、2 条部分达标、1 条未做**（Dashboard）。另有 4 项交付物/文档要求（`SETUP.md`、`skills/` 分层目录、部署文档、真实运行 1 周）未达成，已计入 §6。W1 的定位就是"垂直切片"，
所以 L1/L2 全绿、L3/L4 各完成"数据面"未完成"界面与集成面"——这个分布是有意的，不是失控。

---

## 5. 关键产物长什么样（不是描述，是原文）

**一条消息（统一消息模型）**
```json
{"msg_id": "m0001", "timestamp": "2026-11-16T09:05:00+08:00", "talker": "45678901234@chatroom",
 "sender": {"wechat_id": "T01-Mentor", "nickname": "T01-Mentor"}, "type": "text",
 "content": "【公告】C1 截止 11-12 已过，未交的同学今天内找我补交；C2 开放提交，截止 11-20。@所有人",
 "media_ref": "", "reply_to": ""}
```

**一条提交记录（含缺件判定）**
```
S03 共提交 4 项：
  - C1 @ 2026-11-17（2 个文件，完整度 67% 缺：sources）
  - C4 @ 2026-11-20（2 个文件，完整度 100% 材料齐全）
```
> 这条比"交了"有用得多：S03 交了 main + AI 日志但没交"拿来说明"，一行字就指出来了。
> 全库 63 份提交中，22 份（35%）被标缺件——这是人工核对要花 40 分钟的事。

**一条预警**
```
P1｜deadline_3d：C4（技能分享）距截止 3 天，10 人未提交：S05,S09,S10,S11,S13,S14,S15,S18
P2｜low_rate：C6 完成率 5%（阈值 30%），距截止 17 天
P2｜silent_7d：3 人连续 ≥7 天零发言：S18(11d),S19(11d),S20(11d)
```

**周报结构（7 维度）**：① 各挑战完成率 ② 提交矩阵 ③ 活跃度 Top5 ④ 高质量 Q&A Top3
⑤ 沉默学生 ⑥ 预警 ⑦ 下周建议。

---

## 6. 未完成项与原因（ΔR 的原始素材，不美化）

| 编号 | 未完成 | 原因（真话） | 计划 |
|---|---|---|---|
| D1 | 真实群数据接入 | **没有拿到老师的导出授权**。合成数据能验证管线，但验证不了"真实消息的脏"（表情包、语音、转发卡片、@ 格式差异） | W3 前拿到授权；拿不到就退化为"老师手工导出 JSONL" |
| D2 | 分类器在真实数据上的表现未知 | 合成数据的信号比真实消息干净得多（模板化、标点规范）。我预判真实会掉到 70–80% | W3 用真实数据重跑金标，重写 `HARD_BANK` |
| D3 | 单文件 → 8 个 `skills/*/SKILL.md` | 时间优先给了"跑通"而不是"分层"。单文件 1234 行已经到维护上限，再堆会烂 | W2 第一件事拆分，拆完做路由冲突测试 |
| D4 | Dashboard | 依赖拆分后的数据结构，先做会返工 | W3 |
| D5 | 部署文档 | 现在只有 `SKILL.md` 里的 3 行命令，不足以让陌生人 30 分钟复现 | W3 写 `SETUP.md` + 请同学实测计时 |
| D6 | Hook 集成（on_message/on_schedule） | 没有真实运行环境，写了也是空壳 | W3 与 D1 一起做 |
| D7 | `level_claimed` 字段留空 | **故意留空**：C8 的 L1–L4 定级是答辩评审给的，机器不该猜 | 保持人工 |

---

## 7. 这一周学到的三件事（与 AAR 呼应）

1. **优先级要按信号强度排，不按业务重要性排**。分类器第一版把"通知"放最前，误判率明显更高；
   改成"老师+播报词"双信号在前、结构信号（附件/命名）次之之后，submission 召回从 0.91 → 1.0。
2. **评估方案比模型更容易出错**。AI 给的"分类器自己打标再自己比"能跑，但结论是 100% 的假话。
   金标必须和被测系统物理隔离，且必须给出"去送分题"的口径。
3. **中文检索不能用标准答案**。FTS5 是教科书答案，实测查"部署"命中 0 行；
   60 行关键词匹配反而能用。**能测的东西不要靠信**。

---

## 8. 下一步（W2 的 R̂，已写进 AAR）

1. 拆分为 8 个 `skills/*/SKILL.md` + 独立 `*.py`，并做**路由冲突测试**（8 个 description 互相抢不抢）；
2. 写 `SETUP.md`，请 1 位同学在干净环境计时复现（目标 ≤30 分钟）；
3. 拿真实群导出（哪怕 7 天），重跑金标，把真实准确率测出来（预计低于 90%）；
4. 分类器加"老师一键纠错 → 回流成新金标"的最小闭环。

---

## 9. W2 修订追记（2026-11-30，不改变 W1 历史记录）

W1 之后按 AAR 的 D3 / D5 与审计建议做了 4 项修正，以下缺口已在 W2 关闭或推进：

| W1 条目 | W2 状态 | 证据 |
|---|---|---|
| D3 单文件未拆分 | ✅ 已拆：8 个 `skills/*/SKILL.md` + `core/` 10 模块，CLI 102 行 | `lsa_C8_W2_skills-refactor.md` |
| D5 无 SETUP.md | ✅ 已补 `SETUP.md`（7 节），跨目录复现通过 | `SETUP.md`、`verification/cleanroom.md` |
| 拿来说明 improved 3/6 | ✅ 6/6 | `lsa_C8_拿来说明.md` R1/R2/R4 |
| 数字口径 2 处错 | ✅ 已修（1234 行 / 17 条验收） | 本文档 §4 合计行 |
| 路由冲突未测 | ⚠️ 显式触发词 4/4 通过；**语义竞争仍未验证** | `verification/routing.md` |
| D1 真实群数据 | ❌ 仍未拿到授权 | `lsa_C8_AAR_W2.md` F5 |

**验收人可执行的最小验证**（30 秒）：
```bash
python lsa_C8_demo.py pipeline --reset && python lsa_C8_demo.py ask "这周班级状态如何？"
```
若末行出现 `[verify] 16/16 项通过`，则本交付物成立。
