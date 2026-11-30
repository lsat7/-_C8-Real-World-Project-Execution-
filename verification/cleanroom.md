# 跨工作目录复现记录（cleanroom）

> 时间：2026-11-30 ｜ 执行人：**lsa（作者本人）** ｜ 命令在 `/tmp` 下发起，脚本用绝对路径调用

## 实际执行的命令

```bash
cd /tmp
python "C:/Users/Administrator/WorkBuddy/挑战资料包/C8_lsa/lsa_C8_demo.py" pipeline --reset
python "C:/Users/Administrator/WorkBuddy/挑战资料包/C8_lsa/skills/route_test.py"
```

## 结果

| 检查 | 结果 |
|---|---|
| 工作目录 | `/tmp`（**不是**项目根目录） |
| 路径解析 | 通过：`core/common.py` 的 `ROOT = Path(__file__).resolve().parent.parent` 不依赖 cwd |
| 端到端 | `[verify] 16/16 项通过` |
| 路由测试 | `4/4 项通过` |
| 结论 | 交付物**不依赖当前工作目录**，可放任意路径运行 |

## ⚠️ 这不等于 G3 的 30 分钟复现

- 执行人是**作者本人**，不是“第二位同学”；
- 没有记录真实起止时间，因此**没有 30 分钟计时证据**；
- 所以“陌生人 30 分钟复现”这一项**仍未验证**，不作已通过处理。

## 要补的证据

请一位未看过项目的同学按 `SETUP.md` §6 填写计时表，并把卡点写回该文件。
在那之前，本项在 AAR 中保持 ❌ / 未验证状态。
