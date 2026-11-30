#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lsa_C8_demo.py — CLI 入口（W2 拆分版）

微信群 → 班级管理 Agent Skill：Layer1 桥接 → Layer2 分类 → Layer3 属性图 → Layer4 预警/报告。
实现已按职责拆到 core/ 与 skills/，本文件只做命令路由；用法不变。

作者：lsa ｜ 版本：0.9.2 ｜ 零第三方依赖
"""
from __future__ import annotations
import argparse
import sys

from core.common import DEFAULT_TODAY, CFG, DATA, ensure_dirs, load_map_yaml
from core.bridge import cmd_ingest
from core.classifier import cmd_classify
from core.submissions import detect_submissions
from core.qa import extract_qa
from core.profile import build_profiles
from core.reports import build_report, nl_query
from core.demo_data import cmd_demo
from core.verify import cmd_verify, cmd_test

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="微信群 → 班级管理 Agent Skill（C8 垂直切片，零依赖）")
    ap.add_argument("--today", default=DEFAULT_TODAY, help="锚定日期 YYYY-MM-DD")
    ap.add_argument("--reset", action="store_true", help="重建 graph.db")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("demo", help="生成样例群消息")
    p.add_argument("--seed", type=int, default=20261129)

    p = sub.add_parser("ingest", help="Layer1 通道桥接入库")
    p.add_argument("--source", default=None, choices=["replay", "chatlog", "wechat_cli"])
    p.add_argument("--input", default=None)
    p.add_argument("--full", action="store_true")

    for name in ("classify", "submissions", "qa", "profiles", "report", "verify", "test"):
        sub.add_parser(name)
    p = sub.add_parser("ask", help="自然语言查询")
    p.add_argument("question")
    p = sub.add_parser("pipeline", help="一键跑通全流程")

    argv = list(sys.argv[1:] if argv is None else argv)
    reset_flag = "--reset" in argv          # 允许写在子命令之后
    if reset_flag:
        argv = [a for a in argv if a != "--reset"]
    args = ap.parse_args(argv)
    args.reset = reset_flag or args.reset
    ensure_dirs()
    cfg = load_map_yaml(CFG / "group_config.yaml")
    if args.source if hasattr(args, "source") else False:
        cfg["preferred_source"] = args.source
    if args.reset and (DATA / "graph.db").exists():
        (DATA / "graph.db").unlink()
        print("[init] graph.db 已重建")

    if args.cmd == "demo":
        return 0 if cmd_demo(args, cfg) else 0
    if args.cmd == "ingest":
        args.source = args.source or cfg.get("preferred_source", "replay")
        cmd_ingest(args, cfg)
        return 0
    if args.cmd == "classify":
        cmd_classify(args, cfg)
        return 0
    if args.cmd == "submissions":
        detect_submissions(cfg)
        return 0
    if args.cmd == "qa":
        extract_qa()
        return 0
    if args.cmd == "profiles":
        build_profiles(cfg)
        return 0
    if args.cmd == "report":
        build_report(cfg, args.today)
        return 0
    if args.cmd == "ask":
        print(nl_query(args.question, cfg, args.today))
        return 0
    if args.cmd == "verify":
        return cmd_verify(args, cfg)
    if args.cmd == "test":
        return cmd_test(args, cfg)
    if args.cmd == "pipeline":
        cmd_demo(args, cfg)
        args.source, args.input, args.full = cfg.get("preferred_source", "replay"), None, True
        cmd_ingest(args, cfg)
        cmd_classify(args, cfg)
        detect_submissions(cfg)
        extract_qa()
        build_profiles(cfg)
        build_report(cfg, args.today)
        return cmd_verify(args, cfg)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
