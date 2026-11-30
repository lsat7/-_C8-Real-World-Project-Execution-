# lsa_C8_W2_skills-refactor.md

> **W2 周产出物：Skill 分层重构 + 安装文档 + 路由冲突自检**
> 作者：lsa　｜　执行日：2026-11-30（W2 第 1 天）　｜　类型：可运行系统（重构）+ 文档
> 背景：W1 的 AAR 把“单文件 1234 行、未拆 skills”列为 D3/F1，本周按审计建议优先处理。
> 证据：`verification/run.log`（重构后复跑）、`verification/routing.md`、`verification/cleanroom.md`

---

## 1. 交付了什么

| 项 | W1 状态 | W2 状态 | 证据 |
|---|---|---|---|
| 8 个 `skills/<name>/SKILL.md` | ❌ 0 个 | ✅ 8 个 | `skills/` 目录，每份含 frontmatter `name/description/triggers/implementation` |
| 实现分层 `core/` | ❌ 单文件 1234 行 | ✅ 10 个模块 | `core/common.py` 等，CLI 入口 `lsa_C8_demo.py` 降到 102 行 |
| 路由冲突自检 | ❌ 无 | ✅ 4/4 通过 | `verification/routing.md` |
| `SETUP.md` | ❌ 无 | ✅ 含 7 节 | 安装/命令速查/真实群接入/排障/复现计时表/代码结构 |
| 跨目录复现 | 未测 | ✅ 通过 | `verification/cleanroom.md`（从 `/tmp` 绝对路径调用） |
| 每源 improved 覆盖 | 3/6 | ✅ 6/6 | `lsa_C8_拿来说明.md` 的 R1/R2/R4 补“改造”行 |
| 交付物数字口径 | 2 处错 | ✅ 已修 | 1173→1234 行；PDF 验收“18 条”→“17 条” |

---

## 2. 重构前后

```
重构前：lsa_C8_demo.py（1234 行，全部逻辑在一个文件）

重构后：
lsa_C8_demo.py               102 行  CLI 路由（命令解析 + 分派）
core/common.py               144 行  常量 / 配置 / SQLite 属性图底座
core/bridge.py               128 行  L1 三源通道适配
core/classifier.py           157 行  L2 意图分类 + 挑战关联
core/submissions.py          102 行  L3 提交矩阵 + 缺件
core/qa.py                    65 行  L3 问答提取
core/profile.py               34 行  L3 学生画像
core/reports.py              192 行  L4 预警 / 报告 / NL 查询
core/demo_data.py            207 行  样例生成 + 独立金标
core/verify.py               155 行  16 项自检 + 11 组单测
skills/<8 个>/SKILL.md              路由契约（不重复实现）
skills/route_test.py                触发词冲突自检
```

**关键约束**：重构**不改变任何对外行为**。命令、输出文件名、指标数字全部保持。

---

## 3. 重构后复跑（原文摘自 `verification/run.log`）

```
[demo] 生成 155 条消息 → data/messages.jsonl（类型分布 {'text': 84, 'file': 63, 'link': 4, 'image': 4}）
[classify] 准确率 94.8%（含 submission，n=155） / 90.7%（去 submission）/ macro-R 0.935
[submissions] 检出 63 条提交记录，矩阵已写入 data/submissions.json
[qa] 提取 12 组问答对 → data/qa_pairs.json
[profile] 构建 21 个学生画像
[report] 周报已生成 → data/class_report.md（预警 3 条）
[verify] 16/16 项通过 → verification/acceptance.md
[test] 用例 11 组，失败 0 组
```

路由自检：

```
PASS R-0 子 Skill 数量 = 8 (8)
PASS R-1 frontmatter 四要素齐全 (0 缺失)
PASS R-2 implementation 指向的文件存在 (0 缺失)
PASS R-3 显式触发词两两无冲突 (0 冲突)
```

**没有“重构完就悄悄变慢/变少”**：155/63/12/467/8 类关系与 W1 完全一致。

---

## 4. 路由冲突测试的范围（不夸大）

`route_test.py` 只证明：**8 个 skill 的显式触发词字符串两两不重复**，且实现文件存在。
它**不能**证明语义意图不打架——比如“班级状态如何”既像 `class-report` 又像 `nl-query`，
字符串去重看不出来。

因此 `verification/routing.md` 末尾专门写了“⚠️ 本测试未覆盖”，把语义路由冲突标为**未验证**。
要补的证据是：在真实 agent 环境里用 20 句老师的原话跑一轮路由命中统计。

---

## 5. 仍未完成（延续 W1 的缺口）

| 编号 | 未完成 | 原因 | 状态 |
|---|---|---|---|
| D1 | 真实群导出与接入 | 仍需老师授权；**无法靠写代码解决** | ❌ 未做 |
| D2 | 真实数据金标重测 | 依赖 D1 | ❌ 未做 |
| D5′ | 第二位同学的 30 分钟计时 | 作者自己跨目录复现已过，但**不能冒充他人** | ❌ 未验证 |
| D6′ | Hook 集成 | 查证后发现问题不是“没写”：Claude Code hooks 的事件里**没有 on_message / on_schedule**；要挂消息事件得靠 OpenClaw 或 chatlog webhook | ⚠️ 改为方案待定 |
| — | 老师纠错回流 | W2 计划项，本日优先做审计整改，未实现 | ❌ 未做 |

---

## 6. 验收人 60 秒验证

```bash
cd C8_lsa
python lsa_C8_demo.py pipeline --reset
python skills/route_test.py
ls skills/*/SKILL.md | wc -l      # 应为 8
```

末行分别应出现 `16/16 项通过`、`4/4 项通过`、`8`。
