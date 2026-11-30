"""core/common.py — 公共常量、配置解析、SQLite 属性图底座。零第三方依赖。"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import random
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parent.parent   # core/ 的上一级即项目根
DATA = ROOT / "data"
CFG = ROOT / "config"
VDIR = ROOT / "verification"

# 锚定"今天"，让所有预警与报告可复现（真实运行时由 --today 或系统时钟覆盖）
DEFAULT_TODAY = "2026-11-29"

INTENTS = ["submission", "question", "answer", "discussion",
           "announcement", "resource", "social"]

URL_RE = re.compile(r"https?://[^\s，。；）)]+")
FILE_RE = re.compile(r"[\w\-\.\u4e00-\u9fa5]+\.(?:md|py|zip|pdf|docx|xlsx|ipynb|json|txt|mp4|pptx)", re.I)
SUBMIT_FILE_RE = re.compile(r"\b[A-Za-z0-9]+_C8_[A-Za-z0-9_\-]+\.(?:md|py|zip|pdf|docx)", re.I)
CHAL_RE = re.compile(r"\bC([1-8])([A-D])?\b")
LEVEL_RE = re.compile(r"\bC[1-8]([A-D])\b|\bL([1-4])\b")


# ---------------------------------------------------------------- 工具函数
def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def pdt(s: str) -> datetime:
    s = s.replace("Z", "+00:00")
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=TZ)


def short_hash(*parts: str, n: int = 12) -> str:
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:n]


def ensure_dirs() -> None:
    for d in (DATA, VDIR):
        d.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------- 配置加载（严格子集 YAML）
def _scalar(v: str):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [] if not inner else [_scalar(x) for x in inner.split(",")]
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    low = v.lower()
    if low in ("true", "false"):
        return low == "true"
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return v


def load_list_yaml(path: Path) -> list[dict]:
    """解析 '顶层为 mapping 列表' 的 YAML 子集。只支持本项目用到的写法，不追求通用。"""
    items: list[dict] = []
    cur: dict | None = None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("- "):
            if cur is not None:
                items.append(cur)
            cur = {}
            k, _, v = s[2:].strip().partition(":")
            cur[k.strip()] = _scalar(v)
        elif cur is not None and ":" in s:
            k, _, v = s.partition(":")
            cur[k.strip()] = _scalar(v)
    if cur is not None:
        items.append(cur)
    return items


def load_map_yaml(path: Path) -> dict:
    out: dict = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, _, v = s.partition(":")
        out[k.strip()] = _scalar(v)
    return out


# ------------------------------------------------------------ 存储层（属性图）
DDL = """
CREATE TABLE IF NOT EXISTS msg(
  msg_id TEXT PRIMARY KEY, ts TEXT NOT NULL, talker TEXT, sender_id TEXT,
  sender_name TEXT, mtype TEXT, content TEXT, media_ref TEXT, reply_to TEXT,
  intent TEXT, confidence REAL, why TEXT, challenge_ref TEXT, ingested_at TEXT);
CREATE INDEX IF NOT EXISTS idx_msg_ts ON msg(ts);
CREATE INDEX IF NOT EXISTS idx_msg_sender ON msg(sender_id);
CREATE INDEX IF NOT EXISTS idx_msg_intent ON msg(intent);
CREATE TABLE IF NOT EXISTS student(
  student_id TEXT PRIMARY KEY, name TEXT, role TEXT, major TEXT,
  enroll_date TEXT, skill_tags TEXT, msg_count INTEGER, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS submission(
  sub_id TEXT PRIMARY KEY, student_id TEXT, challenge_id TEXT, ts TEXT,
  files TEXT, level_claimed TEXT, status TEXT, completeness TEXT, msg_id TEXT);
CREATE TABLE IF NOT EXISTS qa(
  qa_id TEXT PRIMARY KEY, q_msg_id TEXT, a_msg_id TEXT, question TEXT, answer TEXT,
  asker TEXT, answerer TEXT, tags TEXT, quality REAL, ts TEXT);
CREATE TABLE IF NOT EXISTS edge(
  src TEXT, rel TEXT, dst TEXT, props TEXT, PRIMARY KEY(src, rel, dst));
CREATE TABLE IF NOT EXISTS alert(
  alert_id TEXT PRIMARY KEY, ts TEXT, level TEXT, rule TEXT, subject TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS checkpoint(k TEXT PRIMARY KEY, v TEXT);
"""


def db(path: Path | None = None) -> sqlite3.Connection:
    ensure_dirs()
    con = sqlite3.connect(path or DATA / "graph.db")
    con.row_factory = sqlite3.Row
    con.executescript(DDL)
    return con


def set_edge(con, src, rel, dst, **props) -> None:
    con.execute("INSERT OR REPLACE INTO edge VALUES(?,?,?,?)",
                (src, rel, dst, json.dumps(props, ensure_ascii=False)))


# ------------------------------------------------------- Layer 1：通道桥接
