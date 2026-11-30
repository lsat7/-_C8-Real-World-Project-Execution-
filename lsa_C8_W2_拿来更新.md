# lsa_C8_W2_拿来更新.md

> W2 拿来主义持续执行记录　｜　作者：lsa　｜　日期：2026-11-30
> W1 基线见 `lsa_C8_W1_拿来更新.md`。本周重点不是找新通道，而是**查清 Hook 集成到底卡在哪**。

---

## ⭐ 本周最重要的一条

> **本周我评估了 Claude Code hooks 文档与 OpenClaw 的 hook 模型，
> 结论是“现有方案（在 Claude Code 里挂 on_message）根本不成立”，因为**：
> Claude Code 的 hook 事件只有 SessionStart / Setup / UserPromptSubmit / PreToolUse /
> PostToolUse / Stop 等**会话与工具生命周期事件**，没有 `on_message` / `on_schedule`。
> “收到一条群消息”是外部事件，不在它的事件模型里。
>
> 所以 W1 里把 D6 记成“没时间做 Hook 集成”是**归因错误**。
> 真实缺口是：**Watcher 的 runtime 还没选**。可选路径只有两条：
> ① OpenClaw 这类带消息 hook 的 runtime；② chatlog 的 webhook（本地回调约 13s）。
> 本周不改代码，先把选型理由写清楚——**在错误的 runtime 上写 hook 是纯浪费**。

---

## 1. 本周评估的来源

### N4｜Claude Code Hooks 官方文档

| 项 | 内容 |
|---|---|
| 链接 | https://docs.anthropic.com/zh-CN/docs/claude-code/hooks-guide |
| 读到什么 | 事件清单：SessionStart、Setup、UserPromptSubmit、UserPromptExpansion、PreSkillShellCommand、PreToolUse、PermissionRequest、PostToolUse、Stop 等；hook 通过 stdin/stdout/stderr + 退出码通信；多个 hook 并行执行、结果合并；命令 hook 超时默认 10 分钟 |
| 判断 | **否决“Claude Code 做消息入口”**：没有 `on_message`，也没有定时事件。它适合做“agent 内部行为的拦截与观测”，不适合做“外部消息流的接收入口” |
| 采纳 | 把“结果合并、不互相阻塞”的思路用于我的 Alert Engine：多个规则并行判定，不做“一个拒绝阻断另一个” |
| ⚠️ 未验证 | 未在本机实际配置过 hook；结论基于文档事件清单，不是运行实测 |

### N5｜Wechaty 官方 FAQ + 微信机器人风险资料

| 项 | 内容 |
|---|---|
| 链接 | https://wechaty.gitbook.io/wechaty/zh/faq ； https://cloud.tencent.com/developer/article/2730298 |
| 读到什么 | Wechaty FAQ：web 版 puppet 自 2017 年起大概率限制登录，`Contact.id` 取不到微信号，能否拿到取决于 puppet 且通常需好友关系；风险资料：官方不允许机器人操控个人微信/企业微信账号收发消息，**群聊自动回复属高风险操作**；协议方案需付费 token 且有风控风险 |
| 判断 | **否决“双向写回”进入 W2–W8**：这不是技术偏好，是账号风险与合规边界 |
| 采纳 | 强化了 `SKILL.md` 里“不写回微信”的硬边界，并把它写进 AAR_W2 的意外发现 |
| 影响 | 写回方案从“高阶选做”降为“不在本项目范围”，不再占用排期 |

### N6｜Piazza 的 endorsed answer 机制（对照，未采纳）

| 项 | 内容 |
|---|---|
| 状态 | **本周只列了评估方向，未找到可引用的公开机制细节** → 按诚实原则标为**无法判断** |
| 处理 | 不写结论，不据此改代码。等找到可核实来源再评估 |

---

## 2. 本周替换记录

| # | 旧认知/旧方案 | 新结论 | 依据 |
|---|---|---|---|
| 1 | “W2 在 Claude Code 上做 on_message / on_schedule hook” | “先选 Watcher runtime：OpenClaw 或 chatlog webhook” | Claude Code 事件清单里没有这两个事件 |
| 2 | “写回是高阶选做，未来可加” | “写回不在本项目范围” | 官方不允许机器人操控账号；群聊自动回复高风险 |
| 3 | “route_test 4/4 = 路由问题解决” | “只证明了显式触发词不重复；语义竞争未验证” | 测试覆盖范围自述 |

---

## 3. 下周要评估的

| 候选 | 想解决什么 |
|---|---|
| OpenClaw 的 hook 文档（若能找到公开版） | 确认它是否真有消息事件，以及 checkpoint 如何与它配合 |
| chatlog webhook 的 `keyword` 过滤实测 | 确认能否在通道层就滤掉闲聊，降低 L2 压力 |
| 老师原话 20 句的路由样本 | 验证语义竞争，而不是字符串冲突 |

---

## 4. 一条方法论

**上周我学到“否决也要有证据”；本周我学到“先确认问题属于哪一层”。**
Hook 集成卡住，看起来是执行问题，实际是**运行时选型问题**；
真实数据没接入，看起来是技术任务，实际是**授权推进问题**。
在错误的层次上努力，只会让 ΔR 变大。
