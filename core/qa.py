"""core/qa.py — Layer 3 问答对提取与质量打分。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, re, sqlite3

def extract_qa() -> int:
    con = db()
    rows = [dict(r) for r in con.execute("SELECT * FROM msg ORDER BY ts")]
    by_id = {r["msg_id"]: r for r in rows}
    questions = [r for r in rows if r["intent"] == "question"]
    answers = [r for r in rows if r["intent"] == "answer"]
    pairs, used = [], set()
    for q in questions:
        cand = None
        for a in answers:                                   # 1) 回复链最可信
            if a["reply_to"] == q["msg_id"] and a["msg_id"] not in used:
                cand = a
                break
        if cand is None:                                    # 2) 时间窗 + 换人 + 非疑问
            qt = pdt(q["ts"])
            for a in answers:
                if a["msg_id"] in used or a["sender_id"] == q["sender_id"]:
                    continue
                dt = (pdt(a["ts"]) - qt).total_seconds()
                if 0 < dt <= 2700:
                    cand = a
                    break
        if cand is None:
            continue
        used.add(cand["msg_id"])
        tags = [t for t in [q["challenge_ref"] or cand["challenge_ref"]] if t]
        for kw in ("github", "部署", "论文", "翻译", "skill", "api", "aar"):
            if kw in (q["content"] + cand["content"]).lower():
                tags.append(kw)
        score = 0.40
        score += 0.20 if len(cand["content"]) >= 40 else 0.0
        score += 0.20 if (URL_RE.search(cand["content"]) or "()" in cand["content"]
                          or "`" in cand["content"]) else 0.0
        score += 0.10 if cand["sender_id"] != q["sender_id"] else 0.0
        later = [r for r in rows if pdt(r["ts"]) > pdt(cand["ts"])
                 and (pdt(r["ts"]) - pdt(cand["ts"])).total_seconds() <= 600]
        score += 0.10 if any("谢" in r["content"] or "thx" in r["content"].lower()
                             for r in later) else 0.0
        pairs.append({
            "qa_id": short_hash(q["msg_id"], cand["msg_id"]),
            "q_msg_id": q["msg_id"], "a_msg_id": cand["msg_id"],
            "question": q["content"], "answer": cand["content"],
            "asker": q["sender_id"], "answerer": cand["sender_id"],
            "tags": sorted(set(tags)), "quality": round(min(score, 1.0), 3), "ts": q["ts"]})
        set_edge(con, f"student:{q['sender_id']}", "ASKED", f"qa:{pairs[-1]['qa_id']}")
        set_edge(con, f"student:{cand['sender_id']}", "ANSWERED", f"qa:{pairs[-1]['qa_id']}")
        if cand["sender_id"] != q["sender_id"]:
            set_edge(con, f"student:{cand['sender_id']}", "MENTORED", f"student:{q['sender_id']}")
    for p in pairs:
        con.execute("INSERT OR REPLACE INTO qa VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (p["qa_id"], p["q_msg_id"], p["a_msg_id"], p["question"], p["answer"],
                     p["asker"], p["answerer"], json.dumps(p["tags"], ensure_ascii=False),
                     p["quality"], p["ts"]))
    con.commit()
    (DATA / "qa_pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    print(f"[qa] 提取 {len(pairs)} 组问答对 → data/qa_pairs.json")
    return len(pairs)


