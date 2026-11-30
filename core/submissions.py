"""core/submissions.py — Layer 3 提交矩阵与缺件校验。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, re, sqlite3
from datetime import timedelta
from .classifier import Ctx

ARTIFACT_MARK = {
    "ai_log": ("ai日志", "ai_log", "ailog", "日志"),
    "sources": ("拿来", "sources", "来源", "reference"),
}


def detect_submissions(cfg) -> int:
    con = db()
    ctx = Ctx(load_list_yaml(CFG / "challenges.yaml"), cfg)
    rows = con.execute(
        "SELECT * FROM msg WHERE intent='submission' OR mtype='file' ORDER BY ts").fetchall()
    batches: dict[tuple[str, str], dict] = {}
    for r in rows:
        blob = f"{r['content']} {r['media_ref']}"
        files = sorted(set(FILE_RE.findall(blob)))
        sid = ""
        pat = cfg.get("naming_pattern")
        for f in files:
            try:
                mt = re.match(pat, f) if pat else None
            except re.error:
                mt = None
            if mt and mt.group("sid"):
                sid = mt.group("sid")
                break
        sid = sid or r["sender_id"]
        cid = ""
        for f in files:
            m2 = CHAL_RE.search(f)
            if m2:
                cid = "C" + m2.group(1)
                break
        cid = cid or r["challenge_ref"] or ""
        if not cid:
            continue
        key = (sid, cid)
        b = batches.setdefault(key, {"sid": sid, "cid": cid, "ts": r["ts"],
                                     "files": [], "msg_id": r["msg_id"]})
        if pdt(r["ts"]) - pdt(b["ts"]) > timedelta(hours=6):   # 同一批次窗口
            b["ts"] = r["ts"]
        b["files"] = sorted(set(b["files"]) | set(files))
    for (sid, cid), b in batches.items():
        ch = ctx.by_id.get(cid, {})
        need = ch.get("expected") or ["main"]
        got = {}
        for art in need:
            if art == "main":
                got[art] = any(not any(m in f.lower() for m in
                                      sum(ARTIFACT_MARK.values(), ())) for f in b["files"]) or bool(b["files"])
            else:
                marks = ARTIFACT_MARK.get(art, (art,))
                got[art] = any(any(mk in f.lower() for mk in marks) for f in b["files"])
        lvl = ""
        lm = LEVEL_RE.search(" ".join(b["files"]) + " " + (ch.get("id", "")))
        if lm:
            lvl = lm.group(1) or ("L" + lm.group(2) if lm.group(2) else "")
        sub_id = short_hash(sid, cid, b["ts"][:10])
        comp = {"items": got, "score": round(sum(got.values()) / len(got), 3),
                "missing": [k for k, v in got.items() if not v]}
        con.execute(
            "INSERT OR REPLACE INTO submission VALUES(?,?,?,?,?,?,?,?,?)",
            (sub_id, sid, cid, b["ts"], json.dumps(b["files"], ensure_ascii=False),
             lvl, "received", json.dumps(comp, ensure_ascii=False), b["msg_id"]))
        set_edge(con, f"student:{sid}", "SUBMITTED", f"submission:{sub_id}", challenge=cid)
        set_edge(con, f"submission:{sub_id}", "FOR_CHALLENGE", f"challenge:{cid}")
        if lvl:
            set_edge(con, f"student:{sid}", "PROGRESSED_TO", f"challenge:{cid}.{lvl}")
    con.commit()
    n = con.execute("SELECT COUNT(*) c FROM submission").fetchone()["c"]
    (DATA / "submissions.json").write_text(json.dumps(submission_matrix(con, cfg),
                                                     ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[submissions] 检出 {n} 条提交记录，矩阵已写入 data/submissions.json")
    return n


def submission_matrix(con, cfg) -> dict:
    challenges = [c["id"] for c in load_list_yaml(CFG / "challenges.yaml")]
    students = [r["student_id"] for r in con.execute(
        "SELECT student_id FROM student WHERE role!='teacher' ORDER BY student_id")]
    teachers = set(cfg.get("teacher_ids") or [])
    if not students:                     # profile 未建好时的降级路径，同样要排除老师
        students = sorted({r["sender_id"] for r in con.execute("SELECT sender_id FROM msg")}
                          - teachers)
    have = {(r["student_id"], r["challenge_id"]) for r in con.execute("SELECT * FROM submission")}
    matrix, rates = {}, {}
    for cid in challenges:
        row = {}
        for sid in students:
            row[sid] = "✓" if (sid, cid) in have else "·"
        matrix[cid] = row
        done = sum(1 for sid in students if (sid, cid) in have)
        rates[cid] = round(done / len(students), 3) if students else 0.0
    return {"students": students, "challenges": challenges,
            "matrix": matrix, "rates": rates, "total_submissions": len(have)}


