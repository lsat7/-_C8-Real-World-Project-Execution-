#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8 个子 Skill 的显式触发词冲突测试。

检查项：
  1. 每个 SKILL.md 有 name / description / triggers / implementation；
  2. 任意两个 skill 的 triggers 无重复（显式路由冲突为 0）；
  3. implementation 指向的文件存在。

注意：本测试只证明"显式触发词不重复"，不能证明语义意图不会互相吸引
（例如 “班级状态如何” 同时像 class-report 与 nl-query）。语义冲突仍需真实 agent 环境验证，
已标注为 ⚠️，不作已解决处理。

输出：verification/routing.md
作者：lsa
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
OUT = ROOT / "verification" / "routing.md"


def parse(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: 缺 frontmatter")
    fm = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip()
    if fm.get("triggers", "").startswith("["):
        fm["triggers"] = [x.strip() for x in fm["triggers"].strip("[]").split(",") if x.strip()]
    else:
        fm["triggers"] = []
    return fm


def main() -> int:
    items = []
    for p in sorted(SKILLS.glob("*/SKILL.md")):
        fm = parse(p)
        fm["file"] = p.parent.name
        fm["impl_ok"] = (ROOT / fm.get("implementation", "")).exists()
        items.append(fm)
    checks = []
    checks.append(("R-0", "子 Skill 数量 = 8", "8", len(items), len(items) == 8))
    missing = [i["file"] for i in items if not all(
        i.get(k) for k in ("name", "description", "triggers", "implementation"))]
    checks.append(("R-1", "frontmatter 四要素齐全", "0 缺失", missing or "0 缺失", not missing))
    bad_impl = [i["file"] for i in items if not i["impl_ok"]]
    checks.append(("R-2", "implementation 指向的文件存在", "0 缺失", bad_impl or "0 缺失", not bad_impl))

    conflicts = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            overlap = set(a["triggers"]) & set(b["triggers"])
            if overlap:
                conflicts.append((a["file"], b["file"], sorted(overlap)))
    checks.append(("R-3", "显式触发词两两无冲突", "0 冲突",
                   conflicts or "0 冲突", not conflicts))

    lines = ["# 子 Skill 路由冲突测试", "",
             f"- 生成时间：来自 `python skills/route_test.py`",
             f"- 结果：**{sum(1 for *_, ok in checks if ok)}/{len(checks)} 项通过**", "",
             "| 编号 | 检查项 | 期望 / 实测 | 结论 |", "|---|---|---|---|"]
    for cid, desc, exp, act, ok in checks:
        lines.append(f"| {cid} | {desc} | {exp} / {act} | {'PASS' if ok else 'FAIL'} |")
    lines += ["", "## 触发词登记", "", "| Skill | 触发词 | 实现 |", "|---|---|---|"]
    for i in items:
        lines.append(f"| `{i['file']}` | {', '.join(i['triggers'])} | `{i.get('implementation')}` |")
    lines += ["", "## ⚠️ 本测试未覆盖", "",
              "语义意图相近导致的路由竞争（如“班级状态如何”同时像 `class-report` 与 `nl-query`）"
              "无法用字符串去重证明，需在真实 agent 环境里用 20 句老师原话做路由命中测试。",
              "此项**未验证**，不计入 PASS。"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for cid, desc, exp, act, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {cid} {desc} ({act})")
    print(f"→ {OUT}")
    return 0 if all(ok for *_, ok in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
