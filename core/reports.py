"""core/reports.py — Layer 4 预警引擎 / 周报引擎 / 自然语言查询路由。"""

from __future__ import annotations
from .submissions import submission_matrix
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, re, sqlite3
from datetime import timedelta

def run_alerts(cfg, today: str) -> list[dict]:
    con = db()
    challenges = load_list_yaml(CFG / "challenges.yaml")
    students = [r["student_id"] for r in con.execute(
        "SELECT student_id FROM student WHERE role='student' ORDER BY student_id")]
    teachers = set(cfg.get("teacher_ids") or [])
    if not students:                     # profile 未建好时的降级路径，同样要排除老师
        students = sorted({r["sender_id"] for r in con.execute("SELECT sender_id FROM msg")}
                          - teachers)
    have = {(r["student_id"], r["challenge_id"]) for r in con.execute("SELECT * FROM submission")}
    t0 = pdt(today + "T00:00:00+08:00")
    alerts = []
    for ch in challenges:
        due = pdt(f"{ch['due']}T23:59:59+08:00")
        left = (due - t0).days
        missing = [s for s in students if (s, ch["id"]) not in have]
        if 0 <= left <= int(cfg.get("deadline_warn_days", 3)) and missing:
            alerts.append({"level": "P1", "rule": "deadline_3d",
                           "subject": ch["id"],
                           "detail": f"{ch['id']}（{ch['name_cn']}）距截止 {left} 天，"
                                     f"{len(missing)} 人未提交：{','.join(missing[:8])}"})
        rate = 1 - len(missing) / len(students) if students else 0
        if rate < float(cfg.get("low_rate", 0.30)) and left >= 0 and left <= 21:
            alerts.append({"level": "P2", "rule": "low_rate",
                           "subject": ch["id"],
                           "detail": f"{ch['id']} 完成率 {rate:.0%}（阈值 {float(cfg['low_rate']):.0%}），"
                                     f"距截止 {left} 天"})
    silent = []
    for r in con.execute("SELECT * FROM student WHERE role!='teacher'"):
        gap = (t0 - pdt(r["last_seen"])).days if r["last_seen"] else 99
        if gap >= int(cfg.get("silent_days", 7)):
            silent.append((r["student_id"], gap))
    if silent:
        alerts.append({"level": "P2", "rule": "silent_7d", "subject": "class",
                       "detail": f"{len(silent)} 人连续 ≥{cfg['silent_days']} 天零发言："
                                 + ",".join(f"{s}({g}d)" for s, g in silent[:8])})
    for a in alerts:
        con.execute("INSERT OR REPLACE INTO alert VALUES(?,?,?,?,?,?)",
                    (short_hash(a["rule"], a["subject"], today), now_iso(), a["level"],
                     a["rule"], a["subject"], a["detail"]))
    con.commit()
    return alerts


def build_report(cfg, today: str) -> Path:
    con = db()
    m = submission_matrix(con, cfg)
    challenges = {c["id"]: c for c in load_list_yaml(CFG / "challenges.yaml")}
    alerts = run_alerts(cfg, today)
    win_start = (pdt(today + "T00:00:00+08:00") - timedelta(days=7)).isoformat()
    n_msg = con.execute("SELECT COUNT(*) c FROM msg WHERE ts>=?", (win_start,)).fetchone()["c"]
    top = con.execute(
        "SELECT s.student_id, s.name, COUNT(*) c FROM msg m JOIN student s "
        "ON s.student_id=m.sender_id WHERE m.ts>=? AND m.mtype!='system' "
        "GROUP BY s.student_id ORDER BY c DESC LIMIT ?",
        (win_start, int(cfg.get("top_n", 5)))).fetchall()
    qa_top = con.execute("SELECT * FROM qa ORDER BY quality DESC, LENGTH(answer) DESC LIMIT 3")
    silent = [a for a in alerts if a["rule"] == "silent_7d"]
    subs_week = con.execute("SELECT COUNT(*) c FROM submission WHERE ts>=?",
                            (win_start,)).fetchone()["c"]
    L = [f"# 班级周报 · {today}", "",
         f"- 群：{cfg.get('group_name')}", f"- 数据窗口：{win_start[:10]} → {today}",
         f"- 本周消息：{n_msg} 条 ｜ 本周新增提交：{subs_week} 件 ｜ "
         f"累计提交：{m['total_submissions']} 件", ""]
    L += ["## 1. 各挑战完成率", "", "| 挑战 | 名称 | 截止 | 完成率 | 未提交人数 |",
          "|---|---|---|---|---|"]
    for cid in m["challenges"]:
        rate = m["rates"][cid]
        miss = sum(1 for v in m["matrix"][cid].values() if v != "✓")
        L.append(f"| {cid} | {challenges[cid]['name_cn']} | {challenges[cid]['due']} | "
                 f"{rate:.0%} | {miss} |")
    L += ["", "## 2. 提交矩阵（✓ 已交 · 未交）", "",
          "| 学生 | " + " | ".join(m["challenges"]) + " |",
          "|---" * (len(m["challenges"]) + 1) + "|"]
    for sid in m["students"]:
        L.append(f"| {sid} | " + " | ".join(m["matrix"][c][sid] for c in m["challenges"]) + " |")
    L += ["", "## 3. 活跃度 Top 5（近 7 天消息量）", "", "| 排名 | 学生 | 消息数 |", "|---|---|---|"]
    for i, r in enumerate(top, 1):
        L.append(f"| {i} | {r['name']} | {r['c']} |")
    L += ["", "## 4. 高质量 Q&A Top 3", ""]
    for i, q in enumerate(qa_top, 1):
        L += [f"**Q{i}（质量 {q['quality']:.2f} · {q['asker']} → {q['answerer']}）**",
              f"> 问：{q['question']}", f"> 答：{q['answer'][:220]}", ""]
    L += ["## 5. 沉默学生", ""]
    L += [f"- {a['detail']}" for a in silent] or ["- 无（本周全员有发言）"]
    L += ["", "## 6. 预警", ""]
    L += [f"- **{a['level']}｜{a['rule']}**：{a['detail']}" for a in alerts] or ["- 无"]
    L += ["", "## 7. 下周建议", ""]
    nxt = [c for c in challenges.values()
           if 0 <= (pdt(f"{c['due']}T23:59:59+08:00") - pdt(today + "T00:00:00+08:00")).days <= 10]
    for c in nxt:
        L.append(f"- {c['id']}（{c['name_cn']}，{c['due']} 截止）：完成率 "
                 f"{m['rates'][c['id']]:.0%}，建议在周三加油站做一次集中答疑。")
    if silent:
        L.append("- 对沉默学生做一次一对一回访，确认是退课、卡点还是通知未触达。")
    L += ["", "---", f"由 lsa_C8_demo.py 自动生成 · {now_iso()}",
          "数据只读自本地群消息，不含任何私聊内容。"]
    out = DATA / "class_report.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"[report] 周报已生成 → {out}（预警 {len(alerts)} 条）")
    return out


def nl_query(q: str, cfg, today: str) -> str:
    """自然语言查询路由：把老师的一句话路由到 5 类图查询之一。"""
    con = db()
    ctx_challenges = load_list_yaml(CFG / "challenges.yaml")
    ch_ids = [c["id"] for c in ctx_challenges]
    cid = next((c for c in ch_ids if c in q.upper()), "")
    stu = re.search(r"\bS\d{2}\b", q.upper())
    sid = stu.group(0) if stu else ""
    name_map = {r["name"]: r["student_id"] for r in con.execute("SELECT * FROM student")}
    if not sid:
        for nm, s in name_map.items():
            if nm and nm in q:
                sid = s
                break

    if any(k in q for k in ("没交", "未提交", "还没", "缺交", "谁没")) and cid:
        m = submission_matrix(con, cfg)
        miss = [s for s, v in m["matrix"][cid].items() if v != "✓"]
        return (f"{cid} 未提交 {len(miss)}/{len(m['students'])} 人（完成率 {m['rates'][cid]:.0%}）：\n  "
                + "、".join(miss))
    if any(k in q for k in ("提交了", "交了哪些", "交了什么", "提交情况")) and sid:
        rows = con.execute("SELECT challenge_id, ts, files, completeness FROM submission "
                           "WHERE student_id=? ORDER BY ts", (sid,)).fetchall()
        if not rows:
            return f"{sid} 暂无提交记录。"
        out = [f"{sid} 共提交 {len(rows)} 项："]
        for r in rows:
            comp = json.loads(r["completeness"])
            miss = f" 缺：{','.join(comp['missing'])}" if comp["missing"] else " 材料齐全"
            out.append(f"  - {r['challenge_id']} @ {r['ts'][:10]}（{len(json.loads(r['files']))} 个文件，"
                       f"完整度 {comp['score']:.0%}{miss}）")
        return "\n".join(out)
    if any(k in q for k in ("最活跃", "活跃", "发言最多")):
        t = (pdt(today + "T00:00:00+08:00") - timedelta(days=7)).isoformat()
        rows = con.execute(
            "SELECT s.student_id, s.name, COUNT(*) c, COUNT(DISTINCT substr(m.ts,1,10)) d "
            "FROM msg m JOIN student s ON s.student_id=m.sender_id WHERE m.ts>=? "
            "AND s.role!='teacher' GROUP BY s.student_id ORDER BY c DESC LIMIT 5", (t,)).fetchall()
        return "近 7 天最活跃：\n" + "\n".join(
            f"  {i}. {r['name']}：{r['c']} 条 / {r['d']} 天"
            for i, r in enumerate(rows, 1))
    if any(k in q for k in ("常见问题", "FAQ", "faq", "问题有哪些", "提问")) or \
            (("关于" in q or "有关" in q) and "问题" in q):
        kw = q
        for junk in ("关于", "有关", "的常见问题有哪些", "常见问题有哪些", "有哪些", "？", "?"):
            kw = kw.replace(junk, " ")
        kw = kw.strip() or "C"
        rows = con.execute("SELECT * FROM qa ORDER BY quality DESC").fetchall()
        hit = [r for r in rows if kw.lower() in (r["question"] + r["answer"] + r["tags"]).lower()]
        if len(hit) < 2:            # 关键词直配不足时，退化为"话题→挑战"映射（GitHub ⇒ C5）
            for c in ctx_challenges:
                kws = [str(k).lower() for k in c["keywords"]]
                if any(k in kw.lower() or kw.lower() in k for k in kws if len(k) > 2):
                    extra = [r for r in rows if c["id"] in r["tags"]]
                    hit = hit + [r for r in extra if r not in hit]
                    break
        if not hit:
            hit = [r for r in rows if any(k.lower() in (r["question"] + r["tags"]).lower()
                                          for k in kw.split())][:3]
        if not hit:
            return f"未找到与“{kw}”相关的问答，共 {len(rows)} 组已沉淀 Q&A。"
        return (f"与“{kw}”相关 {len(hit)} 组（按质量排序）：\n"
                + "\n".join(f"  - Q: {r['question']}\n    A: {r['answer'][:100]}"
                            f"（{r['answerer']}，q={r['quality']:.2f}）" for r in hit[:4]))
    if any(k in q for k in ("沉默", "需要关注", "关怀", "掉队")):
        alerts = run_alerts(cfg, today)
        s = [a for a in alerts if a["rule"] == "silent_7d"]
        return s[0]["detail"] if s else "本期无沉默学生。"
    # 兜底：班级概览
    m = submission_matrix(con, cfg)
    alerts = run_alerts(cfg, today)
    n_msg = con.execute("SELECT COUNT(*) c FROM msg").fetchone()["c"]
    n_qa = con.execute("SELECT COUNT(*) c FROM qa").fetchone()["c"]
    return (f"班级概览（截至 {today}）\n"
            f"  - 消息 {n_msg} 条，学生 {len(m['students'])} 人，挑战 {len(m['challenges'])} 个\n"
            f"  - 提交 {m['total_submissions']} 件，整体完成率 "
            f"{sum(m['rates'].values()) / len(m['rates']):.0%}\n"
            f"  - Q&A 沉淀 {n_qa} 组，预警 {len(alerts)} 条"
            + ("：" + "；".join(a["rule"] for a in alerts) if alerts else ""))


# ------------------------------------------------------- 造数（可复现样例）
