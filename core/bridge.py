"""core/bridge.py — Layer 1 通道适配：replay / chatlog / wechat_cli 三源可插拔。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, sqlite3
from datetime import datetime
from pathlib import Path

def normalize(raw: dict, talker: str) -> dict:
    """把任意数据源的一条原始消息规整成统一消息模型（UMF-lite）。

    兼容三种形状：本项目 JSONL / chatlog HTTP API / wechat-cli 输出。
    chatlog 字段名随版本漂移，因此这里做的是"尽力而为 + 显式留空"，不做魔法猜测。
    """
    if "sender" in raw and isinstance(raw["sender"], dict):        # 已规整
        sender = raw["sender"]
        return {
            "msg_id": str(raw.get("msg_id")),
            "timestamp": raw.get("timestamp"),
            "talker": raw.get("talker", talker),
            "sender_id": sender.get("wechat_id") or sender.get("id") or "",
            "sender_name": sender.get("nickname") or sender.get("name") or "",
            "type": raw.get("type", "text"),
            "content": raw.get("content", "") or "",
            "media_ref": raw.get("media_ref") or "",
            "reply_to": raw.get("reply_to") or "",
        }
    # chatlog / wechat-cli 风格
    ts = raw.get("time_iso") or raw.get("time") or raw.get("timestamp") or ""
    if isinstance(ts, (int, float)):
        ts = datetime.fromtimestamp(ts, TZ).isoformat()
    kind = str(raw.get("kind") or raw.get("type") or "text").lower()
    tmap = {"1": "text", "3": "image", "34": "voice", "42": "card",
            "47": "image", "48": "link", "49": "file", "10000": "system"}
    mtype = tmap.get(kind, kind if kind in
                     ("text", "image", "file", "voice", "link", "system") else "text")
    media = ""
    for key in ("images", "files", "videos"):
        v = raw.get(key)
        if isinstance(v, list) and v:
            first = v[0]
            media = first.get("path") or first.get("url") or "" if isinstance(first, dict) else str(first)
            break
    mid = ""
    for key in ("msg_id", "id", "server_id_str", "localId"):   # 优先稳定字符串 id，localId 会变
        v = raw.get(key)
        if isinstance(v, (str, int)) and str(v).strip():
            mid = str(v)
            break
    return {
        "msg_id": mid,
        "timestamp": ts,
        "talker": raw.get("talker", talker),
        "sender_id": raw.get("sender_wxid") or raw.get("sender") or raw.get("from") or "",
        "sender_name": raw.get("sender_name") or raw.get("senderName") or raw.get("sender") or "",
        "type": mtype,
        "content": raw.get("text") or raw.get("content") or "",
        "media_ref": media,
        "reply_to": str(raw.get("reply_to") or raw.get("quoteId") or ""),
    }


def load_source(src: str, path: Path | None, cfg: dict, since: str | None) -> list[dict]:
    if src == "replay":
        p = path or DATA / "messages.jsonl"
        if not p.exists():
            raise SystemExit(f"[bridge] 找不到 {p}，先跑：python lsa_C8_demo.py demo")
        talker = cfg.get("group_id", "unknown")
        out = []
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            m = normalize(json.loads(line), talker)
            if since and m["timestamp"] and m["timestamp"] <= since:
                continue
            out.append(m)
        return out
    if src == "chatlog":
        import urllib.parse, urllib.request
        ep = cfg.get("chatlog_endpoint", "http://127.0.0.1:5030/api/v1/chatlog")
        q = {"talker": cfg.get("group_id", ""), "format": "json", "limit": 1000}
        if since:
            q["time"] = since[:10] + "~" + DEFAULT_TODAY
        url = ep + "?" + urllib.parse.urlencode(q)
        with urllib.request.urlopen(url, timeout=20) as r:      # 只读，不改本地库
            payload = json.loads(r.read().decode("utf-8"))
        rows = payload.get("messages", payload) if isinstance(payload, dict) else payload
        return [normalize(x, q["talker"]) for x in rows]
    if src == "wechat_cli":
        import subprocess
        bin_ = cfg.get("wechat_cli_bin", "wechat-cli")
        args = [bin_, "history", cfg.get("group_name", ""), "--limit", "1000", "--format", "json"]
        res = subprocess.run(args, capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            raise SystemExit(f"[bridge] wechat-cli 退出码 {res.returncode}: {res.stderr[:200]}")
        rows = json.loads(res.stdout)
        rows = rows.get("messages", rows) if isinstance(rows, dict) else rows
        return [normalize(x, cfg.get("group_id", "")) for x in rows]
    raise SystemExit(f"[bridge] 未知数据源 {src}")


def cmd_ingest(args, cfg) -> int:
    con = db()
    row = con.execute("SELECT v FROM checkpoint WHERE k='last_ts'").fetchone()
    since = row["v"] if row and not args.full else None
    msgs = load_source(args.source, Path(args.input) if args.input else None, cfg, since)
    ins = 0
    for m in msgs:
        if not m["msg_id"]:
            continue
        cur = con.execute(
            "INSERT OR IGNORE INTO msg(msg_id,ts,talker,sender_id,sender_name,mtype,"
            "content,media_ref,reply_to,ingested_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (m["msg_id"], m["timestamp"], m["talker"], m["sender_id"], m["sender_name"],
             m["type"], m["content"], m["media_ref"], m["reply_to"], now_iso()))
        ins += cur.rowcount
        con.execute("INSERT OR REPLACE INTO edge VALUES(?,?,?,?)",
                    (f"student:{m['sender_id']}", "SENT", f"msg:{m['msg_id']}",
                     json.dumps({"ts": m["timestamp"]}, ensure_ascii=False)))
    if msgs:
        last = max(m["timestamp"] for m in msgs if m["timestamp"])
        con.execute("INSERT OR REPLACE INTO checkpoint VALUES('last_ts',?)", (last,))
    con.commit()
    total = con.execute("SELECT COUNT(*) c FROM msg").fetchone()["c"]
    print(f"[bridge] 读入 {len(msgs)} 条，新入库 {ins} 条，库内共 {total} 条（checkpoint={since or '-'}）")
    return ins


# ------------------------------------------------- Layer 2：分类与信号提取
