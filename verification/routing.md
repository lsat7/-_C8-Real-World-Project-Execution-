# 子 Skill 路由冲突测试

- 生成时间：来自 `python skills/route_test.py`
- 结果：**4/4 项通过**

| 编号 | 检查项 | 期望 / 实测 | 结论 |
|---|---|---|---|
| R-0 | 子 Skill 数量 = 8 | 8 / 8 | PASS |
| R-1 | frontmatter 四要素齐全 | 0 缺失 / 0 缺失 | PASS |
| R-2 | implementation 指向的文件存在 | 0 缺失 / 0 缺失 | PASS |
| R-3 | 显式触发词两两无冲突 | 0 冲突 / 0 冲突 | PASS |

## 触发词登记

| Skill | 触发词 | 实现 |
|---|---|---|
| `alert-engine` | 预警, 风险, 截止提醒, 异常检测 | `core/reports.py` |
| `class-report` | 出周报, 生成汇总报告, 班级周报, 写一份班级汇总 | `core/reports.py` |
| `msg-classifier` | 判断消息类型, 给消息打标签, 识别提交与提问, 分类准确率 | `core/classifier.py` |
| `nl-query` | 一句话查询班级, 自然语言查询, 查一下班级数据 | `core/reports.py` |
| `qa-sink` | 常见问题, FAQ, 问答沉淀, 以前问过吗 | `core/qa.py` |
| `student-profile` | 谁最活跃, 谁在潜水, 学生画像, 沉默学生 | `core/profile.py` |
| `submission-tracker` | 谁没交, 交了哪些, 缺件, 提交矩阵 | `core/submissions.py` |
| `wechat-bridge` | 导出群消息, 接入真实群, 同步群消息, 按时间范围拉数据 | `core/bridge.py` |

## ⚠️ 本测试未覆盖

语义意图相近导致的路由竞争（如“班级状态如何”同时像 `class-report` 与 `nl-query`）无法用字符串去重证明，需在真实 agent 环境里用 20 句老师原话做路由命中测试。
此项**未验证**，不计入 PASS。
