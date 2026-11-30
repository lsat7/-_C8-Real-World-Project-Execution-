# C8 交付包 · README

> 项目：C8 / Project C 课程生产体系 —— 微信群 → 班级管理 Agent Skill
> 作者：**lsa**　｜　提交日期：2026-11-29　｜　挑战截止：2026-12-31 23:59
> 一句话：`python lsa_C8_demo.py pipeline --reset` 一条命令从 155 条群消息跑到周报，16/16 项自检通过。

---

## 1. 快速验证（30 秒）

```bash
python lsa_C8_demo.py pipeline --reset      # 造数→入库→分类→提交→QA→画像→报告→自检
python lsa_C8_demo.py ask "C4 还有谁没交？"
python lsa_C8_demo.py test                  # 11 组断言
```
要求：Python 3.9+，**无任何第三方依赖**（`pip list` 为空也能跑）。
末行出现 `[verify] 16/16 项通过` 即交付成立。

---

## 2. 文件索引（与挑战要求的对应）

### 申请阶段（CHALLENGE §10）

| 文件 | 对应要求 | 内容 |
|---|---|---|
| `lsa_C8_proposal.md` | `姓名_C8_proposal.md` | 5 部分（项目选择 / 拿来主义 / KSTAR 执行方案 / 角色 / 早期验证）+ G1 七项映射 + 风险红线 |
| `lsa_C8_demo.py` | `姓名_C8_demo.*` | 可运行垂直切片：四层实现，1234 行，零依赖 |
| `lsa_C8_AI日志.md` | `姓名_C8_AI日志.md` | Proposal 写作期 23 轮会话，含 4 次作废与 prompt 反模式清单 |
| `lsa_C8_拿来说明.md` | `姓名_C8_拿来说明.md` | 6 个来源（逐条 adopted/removed/improved）+ 6 个排除候选 + 5 处 ⚠️ 未验证 |

### 执行阶段 W1（CHALLENGE §10 执行阶段）

| 文件 | 对应要求 | 内容 |
|---|---|---|
| `lsa_C8_W1_wechat-class-manager.md` | `姓名_C8_W周次_产出描述.*` | 交付清单 / 复现命令 / PDF 17 条验收逐条对账 / 未完成项 |
| `lsa_C8_AAR_W1.md` | `姓名_C8_AAR_W周次.md` | R̂ vs R vs ΔR（−1.5）+ 4 条失败分析 + 下周 R̂ 调整 + 时间开销表 |
| `lsa_C8_W1_AI日志.md` | `姓名_C8_W周次_AI日志.md` | 编码期 14 轮，7 个真实 bug 的定位过程 |
| `lsa_C8_W1_拿来更新.md` | `姓名_C8_W周次_拿来更新.md` | 本周 7 个新来源：3 采纳 / 3 否决（含实测）/ 1 无法核实 |
| `lsa_C8_W2_skills-refactor.md` | `姓名_C8_W周次_产出描述.*` | W2 重构产出：8 skill + core 分层 + SETUP + 路由自检 |
| `lsa_C8_AAR_W2.md` | `姓名_C8_AAR_W周次.md` | 第二个 ΔR 数据点（−3.65）与“预测对象错了”的归因 |
| `lsa_C8_W2_AI日志.md` | `姓名_C8_W周次_AI日志.md` | 重构期 9 轮，4 次 import 错误与口径判断 |
| `lsa_C8_W2_拿来更新.md` | `姓名_C8_W周次_拿来更新.md` | hooks 事件清单查证、Wechaty 风险、写回边界强化 |

### 额外（本次要求）

| 文件 | 内容 |
|---|---|
| `AAR.md` | 全项目复盘：任务重定义过程、时间线、6 条关键决策（含 if-redo）、四层问题、8 条改进措施、rubric 五维自评（87/100，含 W2 修订）、AI 协作复盘、可迁移方法论 |

### 系统本体

| 文件 | 内容 |
|---|---|
| `SKILL.md` | Agent Skill 入口（触发词路由 / IO 契约 / 边界 / 隐私） |
| `SETUP.md` | 从零复现（前置条件 / 命令速查 / 真实群接入 / 排障 / 计时表） |
| `skills/<8>/SKILL.md`、`skills/route_test.py` | 8 个子 Skill 契约 + 显式触发词冲突自检（4/4） |
| `core/*.py` | 10 个实现模块；`lsa_C8_demo.py` 仅 102 行 CLI 路由 |
| `config/challenges.yaml` | 8 个挑战定义（关键词 / 扩展名 / 应交材料 / 截止日） |
| `config/group_config.yaml` | 群标识 / 老师 ID / 命名规范 / 预警阈值 / 数据源 |
| `data/*` | 消息流、金标集、属性图、提交矩阵、QA、周报、指标、混淆对 |
| `verification/*` | `run.log`、`acceptance.md`（16/16）、`routing.md`（4/4）、`cleanroom.md`（跨目录复现） |
| `lsa_C8_交付物合集.md` | 上述全部**文档正文**按顺序合并（便于一次性通读/打印） |

---

## 3. 交付物里的三个关键数字

| 指标 | 值 | 说明 |
|---|---|---|
| 分类准确率 | 94.8% / 90.7% / macro-R 0.935 | 三分口径：含 submission / 去 submission / 类别均衡 |
| 提交检出 | 63 件，其中 22 件（35%）标缺件 | 人工核对约 40 分钟，机器 0.2 秒 |
| 属性图 | 20 学生 × 8 挑战，467 边 / 8 类关系 | SQLite 单文件 180KB |

---

## 4. 已知边界（不掩盖）

1. **数据是合成的**：未拿到老师群导出授权，真实消息的"脏"未被验证（AAR_W1 的 F2、AAR_W2 的 F5）；
2. **`skills/` 已拆分**，但语义路由竞争未验证（显式触发词测试 4/4）；
3. **SETUP.md 已有**；缺 Dashboard 与“第二位同学 30 分钟计时”（W3）；
4. **不写回微信、不解密数据库、不做评分**：这三条是硬边界，见 `SKILL.md`。

---

## 5. 隐私说明

所有学生以代号 `S01–S20` 出现，仓库内无真实姓名、无真实 `wxid`、无任何私聊内容。
代号的真实映射由老师本地维护，不进入交付物。
