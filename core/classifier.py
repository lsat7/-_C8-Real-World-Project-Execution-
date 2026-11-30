"""core/classifier.py — Layer 2 意图分类 + 挑战关联（规则优先按信号强度排序）。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, re, sqlite3

class Ctx:
    def __init__(self, challenges: list[dict], cfg: dict):
        self.challenges = challenges
        self.cfg = cfg
        self.teachers = set(cfg.get("teacher_ids") or [])
        self.by_id = {c["id"]: c for c in challenges}


def classify(m: dict, ctx: Ctx) -> tuple[str, float, str]:
    c = (m.get("content") or "").strip()
    mt = m.get("type") or "text"
    is_teacher = m.get("sender_id") in ctx.teachers or m.get("sender_name") in ctx.teachers
    files = FILE_RE.findall(c)
    has_code = bool(CHAL_RE.search(c))

    # 1) 老师播报优先（@全体/截止/deadline 是强信号）
    if is_teacher and (mt == "system" or any(k in c for k in
                       ("@所有人", "@全体", "公告", "截止", "deadline", "周会", "提醒"))):
        return "announcement", 0.95, "teacher+播报词"
    # 2) 提交：附件、或符合命名规范的提交文件、或"提交"+文件
    if mt == "file":
        return "submission", 0.94, "附件消息"
    if SUBMIT_FILE_RE.search(c):
        return "submission", 0.93, "命名规范命中"
    if files and any(k in c for k in ("提交", "已交", "作业", "交一下", "上传")):
        return "submission", 0.85, "提交动词+文件"
    # 3) 任意人的公告特征
    if any(k in c for k in ("@所有人", "@全体", "公告", "截止时间", "deadline", "周会")):
        return "announcement", 0.88, "播报词"
    # 4) 回答（措辞层，回复链在第二遍修正）
    if c.startswith(("答：", "答:")) or any(k in c for k in
            ("我试过", "可以这样", "楼上说得对", "建议你", "原因是", "是因为", "我这边跑通了")):
        return "answer", 0.82, "回答措辞"
    # 5) 提问
    if c.endswith(("?", "？")) or any(k in c for k in
            ("请问", "怎么", "为什么", "如何", "能不能", "有没有", "是不是", "哪里", "求", "吗", "？")):
        return "question", 0.87, "疑问标记"
    # 6) 资源
    if URL_RE.search(c) or any(k in c for k in ("分享", "推荐", "链接在这", "github.com", "文档在这")):
        return "resource", 0.80, "链接/分享词"
    # 7) 讨论
    if any(k in c for k in ("我觉得", "同意", "其实", "补充", "对比", "但是", "不过", "我的看法", "话说")):
        return "discussion", 0.74, "讨论措辞"
    return "social", 0.62, "兜底"


def link_challenge(m: dict, ctx: Ctx) -> str:
    blob = f"{m.get('content','')} {m.get('media_ref','')}"
    low = blob.lower()
    best, best_score = "", 0.0
    for ch in ctx.challenges:
        score = 0.0
        for kw in ch["keywords"]:
            if str(kw).lower() in low:
                score += 1.0
        if score > best_score:
            best, best_score = ch["id"], score
    for mt in CHAL_RE.finditer(blob):           # 显式编号权重最高
        cid = "C" + mt.group(1)
        if cid in ctx.by_id:
            return cid
    return best if best_score >= 1 else ""


def cmd_classify(args, cfg) -> tuple[int, float]:
    con = db()
    ctx = Ctx(load_list_yaml(CFG / "challenges.yaml"), cfg)
    rows = con.execute("SELECT * FROM msg ORDER BY ts").fetchall()
    labeled = []
    for r in rows:
        m = dict(r)
        intent, conf, why = classify(m, ctx)
        labeled.append((intent, conf, why, m))
    # 第二遍：回复链修正（回复的是一条 question → 判定为 answer）
    qids = {m["msg_id"] for i, _, _, m in labeled if i == "question"}
    fixed = 0
    for idx, (intent, conf, why, m) in enumerate(labeled):
        if m["reply_to"] and m["reply_to"] in qids and intent != "answer":
            labeled[idx] = ("answer", 0.90, "回复链指向提问", m)
            fixed += 1
    for intent, conf, why, m in labeled:
        cid = link_challenge(m, ctx)
        con.execute("UPDATE msg SET intent=?,confidence=?,why=?,challenge_ref=? WHERE msg_id=?",
                    (intent, conf, why, cid, m["msg_id"]))
        if cid:
            set_edge(con, f"msg:{m['msg_id']}", "TAGGED_WITH", f"challenge:{cid}")
        if intent in ("question", "answer") and cid:
            rel = "ASKED" if intent == "question" else "ANSWERED"
            set_edge(con, f"student:{m['sender_id']}", rel, f"challenge:{cid}")
        con.execute("INSERT OR REPLACE INTO edge VALUES(?,?,?,?)",
                    (f"student:{m['sender_id']}", "SENT", f"msg:{m['msg_id']}", "{}"))
    con.commit()
    # 评估（若有金标）：整体准确率对 submission 类过于友好，因此同时给出 macro 口径
    acc = acc_nosub = None
    n = 0
    metrics = {}
    gold = DATA / "labels_gold.jsonl"
    if gold.exists():
        g = {json.loads(l)["msg_id"]: json.loads(l)["gold"]
             for l in gold.read_text(encoding="utf-8").splitlines() if l.strip()}
        hit = tot = nosub_hit = nosub_tot = 0
        per: dict[str, dict[str, int]] = {}
        conf_map: dict[tuple[str, str], int] = {}
        for intent, _, _, m in labeled:
            gd = g.get(m["msg_id"])
            if gd is None:
                continue
            tot += 1
            ok = intent == gd
            hit += ok
            if gd != "submission":
                nosub_tot += 1
                nosub_hit += ok
            d = per.setdefault(gd, {"tp": 0, "n": 0})
            d["n"] += 1
            d["tp"] += ok
            if not ok:
                k = (gd, intent)
                conf_map[k] = conf_map.get(k, 0) + 1
        for intent, _, _, m in labeled:                      # 各类的 predicted 数（算召回）
            gd = g.get(m["msg_id"])
            if gd is not None and intent != gd:
                per.setdefault(intent, {"tp": 0, "n": 0})["fp"] = \
                    per.setdefault(intent, {"tp": 0, "n": 0}).get("fp", 0) + 1
        acc = hit / tot if tot else None
        acc_nosub = nosub_hit / nosub_tot if nosub_tot else None
        n = tot
        recalls = {k: v["tp"] / v["n"] for k, v in per.items() if v["n"]}
        macro = sum(recalls.values()) / len(recalls) if recalls else 0
        metrics = {"n": n, "accuracy": round(acc, 4),
                   "accuracy_excl_submission": round(acc_nosub, 4),
                   "macro_recall": round(macro, 4),
                   "per_class_recall": {k: round(v, 3) for k, v in recalls.items()},
                   "confusions": [{"gold": k[0], "pred": k[1], "n": v}
                                  for k, v in sorted(conf_map.items(), key=lambda x: -x[1])]}
        (DATA / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
        (DATA / "confusion.json").write_text(
            json.dumps(metrics["confusions"], ensure_ascii=False, indent=2), encoding="utf-8")
    dist = {r["intent"]: r["c"] for r in con.execute(
        "SELECT intent, COUNT(*) c FROM msg GROUP BY intent ORDER BY c DESC")}
    print(f"[classify] {len(labeled)} 条已打标，回复链修正 {fixed} 条")
    print(f"[classify] 分布：{json.dumps(dist, ensure_ascii=False)}")
    if acc is not None:
        print(f"[classify] 准确率 {acc:.1%}（含 submission，n={n}） / "
              f"{acc_nosub:.1%}（去 submission）/ macro-R {metrics['macro_recall']:.3f}")
        print(f"[classify] 各类召回：{json.dumps(metrics['per_class_recall'], ensure_ascii=False)}")
    return len(labeled), acc if acc is not None else 0.0


# --------------------------------------------- Layer 3：提交矩阵 / Q&A / 画像
