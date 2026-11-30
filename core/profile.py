"""core/profile.py — Layer 3 学生画像与能力标签。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, sqlite3

def build_profiles(cfg) -> int:
    con = db()
    rows = [dict(r) for r in con.execute("SELECT * FROM msg ORDER BY ts")]
    stu: dict[str, dict] = {}
    for r in rows:
        s = stu.setdefault(r["sender_id"], {"n": 0, "first": r["ts"], "last": r["ts"],
                                            "days": set(), "tags": set()})
        s["n"] += 1
        s["last"] = max(s["last"], r["ts"])
        s["days"].add(r["ts"][:10])
        if r["intent"] == "submission" and r["challenge_ref"]:
            s["tags"].add(r["challenge_ref"])
    for q in con.execute("SELECT * FROM qa"):
        if q["answerer"] in stu:
            stu[q["answerer"]]["tags"].add("tutor")
    for sid, s in stu.items():
        name = next((r["sender_name"] for r in rows if r["sender_id"] == sid), sid)
        role = "teacher" if sid in (cfg.get("teacher_ids") or []) else "student"
        con.execute("INSERT OR REPLACE INTO student VALUES(?,?,?,?,?,?,?,?,?)",
                    (sid, name, role, "", "", json.dumps(sorted(s["tags"]), ensure_ascii=False),
                     s["n"], s["first"], s["last"]))
        set_edge(con, f"student:{sid}", "ACTIVE_ON", f"date:{s['last'][:10]}",
                 days=len(s["days"]))
    con.commit()
    print(f"[profile] 构建 {len(stu)} 个学生画像")
    return len(stu)


# ------------------------------------------------ Layer 4：预警 / 报告 / 查询
