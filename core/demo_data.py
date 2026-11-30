"""core/demo_data.py — 可复现样例群消息生成器；金标由模板指定，与分类器物理隔离。"""

from __future__ import annotations
from .common import (DATA, CFG, VDIR, TZ, DEFAULT_TODAY, now_iso, pdt, short_hash, ensure_dirs, db, set_edge, load_list_yaml, load_map_yaml, FILE_RE, SUBMIT_FILE_RE, CHAL_RE, LEVEL_RE, URL_RE, INTENTS)  # 公共工具集中声明
import json, random
from datetime import datetime

STUDENT_TAGS = ["Yu", "Lin", "Mo", "Ran", "Qi", "An", "Zhou", "He", "Su", "Tan",
                "Bai", "Xu", "Qiao", "Nan", "Xia", "Wen", "Lan", "Fei", "Mu", "Qing"]
MAJORS = ["计算机科学与技术", "数据科学", "软件工程", "信息管理"]

Q_BANK = [
    ("C5", "请问 README 里必须有的许可证字段是哪个？我写的 MIT 可以吗"),
    ("C5", "github 上 fork 之后原仓库更新了，我要怎么同步过来？"),
    ("C2", "论文的参考文献格式用 GB/T 7714 还是 APA，老师有要求吗？"),
    ("C2", "摘要写到 300 字会不会超？"),
    ("C1", "术语表里的“本体”应该翻 ontology 还是 entity？"),
    ("C1", "翻译里人名地名要保留原文吗？"),
    ("C4", "SKILL.md 的 frontmatter 里 description 写多长合适？"),
    ("C4", "技能封装后怎么让别的 agent 自动触发？有没有触发词规范？"),
    ("C6", "部署到线上之后接口 502，本地是好的，这怎么排查？"),
    ("C6", "域名还没备案，能先用临时链接演示吗？"),
    ("C8", "AAR 里的 ΔR 一定要量化吗，还是写文字就行？"),
    ("C8", "真实项目如果客户中途改需求，proposal 要不要重写？"),
    ("C3", "群里的讨论要怎么统计才算有效参与？"),
    ("C7", "公众号文章可以同步到小红书吗，会不会算重复内容？"),
]
A_BANK = [
    "MIT 可以，README 底部要有 LICENSE 段落并指向 LICENSE 文件，别只写在简介里。",
    "加一个 upstream remote：git remote add upstream 原仓库地址，然后 fetch + merge，别直接 fork 里改主干。",
    "课程统一 GB/T 7714，EndNote 里选 Chinese Std 那个样式就行。",
    "中文摘要一般 200-300 字，超一点没关系，但关键词必须 3-5 个。",
    "ontology。entity 是实例层的说法，本体在术语层对应 ontology，术语表里要加一句注释说明。",
    "首次出现保留原文并在括号里给译名，后续统一用译名，术语表里登记。",
    "description 要写“什么时候用我”，不要写“我是什么”，控制在 2 句话内，agent 靠它做路由。",
    "触发词放在 description 里，用“当用户提到 X/Y/Z 时使用”这种句式，实测比单独列 keywords 命中率高。",
    "先看容器日志而不是本地代码，502 多半是上游没起来或者端口没映射，我这边跑通是因为监听在 127.0.0.1 而不是 0.0.0.0。",
    "可以，临时链接用预览域名就行，答辩当天再换成正式域名，别在 PPT 里写死链接。",
    "要量化，至少写完成项数和计划项数，ΔR 用“计划 8 项 / 完成 6 项 / 差 2 项”这种句式。",
    "不用重写，加一节“变更记录”，把变更前后的验收标准并列，客户签字确认变更即可。",
    "按有效发言算：提问、回答、资源分享各算 1 次，纯表情和“收到”不计。",
    "可以同步，但要做平台适配，标题和首图重做，正文别原样搬，否则会被判低质重复。",
]
SUB_DENSITY = [("C1", 16), ("C2", 15), ("C3", 12), ("C4", 10), ("C5", 6),
               ("C6", 1), ("C7", 1), ("C8", 2)]


def build_sub_plan(rng) -> list[tuple[str, str, list[str]]]:
    """按"提交密度"造提交计划：C1/C2 覆盖率高、C6-C8 刚开题，符合 11 月底的真实节奏。"""
    plan = []
    for cid, n in SUB_DENSITY:
        pool = [f"S{i:02d}" for i in range(1, 18)]
        rng.shuffle(pool)
        for sid in pool[:n]:
            ext = "pdf" if cid == "C2" else "md"
            files = [f"{sid}_C8_{cid}_main.{ext}"]
            if rng.random() < 0.78:
                files.append(f"{sid}_C8_{cid}_AI日志.md")
            if cid in ("C1", "C2", "C5", "C8") and rng.random() < 0.60:
                files.append(f"{sid}_C8_{cid}_拿来说明.md")
            plan.append((sid, cid, files))
    return plan


DISC_BANK = [
    "我觉得 C4 的 skill 封装最难的是边界，写太小没用，写太大 agent 不知道什么时候调。",
    "同意楼上，我最后是按“一个 skill 只回答一类问题”来切的。",
    "其实分类器用规则就够用了，我们群消息量没那么大，上 LLM 反而慢。",
    "但是规则的维护成本高，每来一个新挑战就要改一次关键词表。",
    "补充一下，关键词表可以从 challenges.yaml 里生成，别硬编码在代码里。",
    "对比了一下 chatlog 和 wechat-cli，chatlog 的 HTTP API 更适合做 watcher。",
    "不过 chatlog 在 macOS 上要关 SIP，这一步对同学来说挺劝退的。",
    "我的看法是本地先跑 replay 数据，等答辩前再接真库，风险更可控。",
    "话说回来，AAR 里那个 ΔR 真的有用，我上周计划 5 项只做了 3 项，一看就知道自己高估了。",
    "同意，ΔR 连续两周都是负数就说明计划本身要改，不是执行问题。",
    "我觉得周报应该直接发群里，老师不用再去翻文件。",
    "但是报告里有沉默学生名单，直接发群会不会有点尴尬，建议只发汇总，明细私发。",
    "补充一个坑：ts 一定要带时区，不然跨天统计会错。",
    "其实 id 用 sha1 前 12 位就够了，没必要上 uuid，复现的时候还方便。",
]
HARD_BANK = [
    ("S04", "C2 的参考文献我按 GB/T 7714 排了，不知道行不行", "question"),
    ("S09", "这个周末之前应该能赶出来吧", "discussion"),
    ("S12", "C4 的 skill 我改了三版，最后还是回到第一版", "discussion"),
    ("S15", "有人知道 wechat-cli 装完要不要先 init 吗", "question"),
    ("S11", "同意，ΔR 那个说法我认", "discussion"),
    ("S14", "老师我明天请假一天", "social"),
    ("S03", "刚看到通知，C4 的提交入口在哪", "question"),
    ("S06", "我先撤了，明天群里见", "social"),
]

SOCIAL_BANK = [
    "收到", "好的谢谢", "哈哈哈哈这个图太真实了", "已阅", "今天教室空调好冷",
    "我先撤了，晚上继续", "打卡", "有同学在图书馆三楼吗，帮我看下充电位",
    "午饭吃什么，求推荐", "刚看到通知，差点错过",
]


def cmd_demo(args, cfg) -> int:
    """生成可复现的群聊样例（112+ 条，11-16 → 11-28），金标由模板指定而非分类器回填。"""
    rng = random.Random(getattr(args, "seed", 20261129))
    events: list[dict] = []
    teacher = (cfg.get("teacher_ids") or ["T01-Mentor"])[0]

    def add(day, hh, mm, sender, mtype, content, gold, files=None, key=None, ref=None):
        events.append({"ts": datetime(2026, 11, day, hh, mm, tzinfo=TZ), "sender": sender,
                       "type": mtype, "content": content, "gold": gold,
                       "files": files or [], "key": key, "ref": ref})

    add(16, 9, 5, teacher, "text", "【公告】C1 截止 11-12 已过，未交的同学今天内找我补交；"
        "C2 开放提交，截止 11-20。@所有人", "announcement")
    add(20, 21, 10, teacher, "text", "【提醒】C2 今晚 24:00 截止，还没提交的 @所有人 请尽快，"
        "逾期按延后一周处理。", "announcement")
    add(23, 10, 0, teacher, "text", "【公告】C3/C4 评分标准已上传群文件。C4 截止 12-02，"
        "要求有可运行 demo，不接受只有文档。", "announcement")
    add(26, 20, 0, teacher, "text", "【提醒】距 C4 截止还有 3 天，目前提交率不到 30%，请抓紧。",
        "announcement")
    add(28, 19, 30, teacher, "text", "【周会】本周三 20:00 周会，议题：C4 进度 + C5 开题，"
        "每人准备 2 分钟汇报。", "announcement")

    plan = build_sub_plan(rng)
    for i, (sid, cid, files) in enumerate(plan):
        day = 16 + (i % 11)
        add(day, 19 + (i % 4), 5 + (i * 7) % 50, sid, "file",
            f"提交 {cid}：" + " ".join(files), "submission", files, key=f"sub{i}")
    for i, (sid, cid, files) in enumerate(plan[:6]):            # 部分同学补交/重交
        add(24 + (i % 4), 21, 12 + i * 6, sid, "text",
            f"{cid} 补一份修改版：" + files[0], "submission", files)

    for i, (cid, q) in enumerate(Q_BANK):
        day = 17 + (i % 11)
        add(day, 20, 3 + (i * 11) % 55, f"S{(i % 17) + 1:02d}", "text", q, "question",
            key=f"q{i}")
        a = A_BANK[i]
        ans_sid = f"S{((i + 5) % 17) + 1:02d}"
        if i % 7 == 6:                                         # 靠时间窗而非回复链配对
            add(day, 20, 9 + (i * 11) % 55, ans_sid, "text", a, "answer")
        else:
            add(day, 20, 8 + (i * 11) % 55, ans_sid, "text", a, "answer", ref=f"q{i}")
        if i % 3 == 0:
            add(day, 20, 14 + (i * 11) % 55, f"S{(i % 17) + 1:02d}", "text",
                "谢谢，明白了", "social")

    add(18, 15, 20, "S03", "link",
        "分享一个 chatlog 的仓库，本地起 HTTP 服务就能读群记录 https://github.com/sjzar/chatlog",
        "resource")
    add(20, 14, 40, "S08", "link",
        "wechat-cli 也能用，默认输出 JSON，agent 可以直接吃 https://github.com/freestylefly/wechat-cli",
        "resource")
    add(22, 11, 10, "S12", "link", "文档在这：MCP 规范 https://modelcontextprotocol.io/specification",
        "resource")
    add(24, 16, 35, "S05", "text", "推荐看一下 Gradescope 的 submission matrix 设计，做提交看板可以参考", "resource")
    add(26, 22, 5, "S17", "link",
        "SKILL.md 规范参考 https://docs.claude.com/en/docs/agents-and-tools/agent-skills", "resource")
    add(27, 10, 15, "S07", "text", "分享个坑：SQLite FTS5 默认分词对中文无效，得用 trigram，不然搜不到", "resource")

    for i, d in enumerate(DISC_BANK):
        add(18 + (i % 10), 21, 2 + (i * 13) % 56, f"S{((i * 3) % 17) + 1:02d}", "text", d, "discussion")
    for i, s in enumerate(SOCIAL_BANK):
        add(17 + (i % 11), 12 + (i % 8), 7 + (i * 9) % 50, f"S{((i * 5) % 17) + 1:02d}", "text", s, "social")
    add(19, 16, 2, "S09", "image", "[图片] 我的 dashboard 草稿长这样", "social")
    add(21, 16, 22, "S11", "image", "[图片] 提交截图", "social")
    add(25, 17, 8, "S14", "image", "[图片] 报错截图", "social")
    add(27, 17, 45, "S16", "image", "[图片]", "social")
    for i, (sid, txt, gold) in enumerate(HARD_BANK):            # 真实语境里的模糊表达
        add(19 + (i % 9), 22, 5 + (i * 8) % 50, sid, "text", txt, gold)
    for sid in ("S18", "S19", "S20"):                          # 提前沉默的学生
        add(16, 18, 30, sid, "text", "收到", "social")
        add(17, 9, 45, sid, "text", "打卡", "social")

    q_anchor = {e["key"]: e for e in events if e["key"] and isinstance(e["key"], str)
                and e["key"].startswith("q")}
    filler = 0
    while len(events) < 112:
        bank = DISC_BANK if filler % 2 == 0 else SOCIAL_BANK
        txt = bank[filler % len(bank)]
        add(18 + (filler % 10), 23, (filler * 7) % 55, f"S{(filler % 17) + 1:02d}", "text",
            txt, "discussion" if filler % 2 == 0 else "social")
        filler += 1

    events.sort(key=lambda e: e["ts"])
    id_of: dict[str, str] = {}
    lines, golds = [], []
    for idx, e in enumerate(events, 1):
        mid = f"m{idx:04d}"
        if e["key"]:
            id_of[e["key"]] = mid
        reply = id_of.get(e["ref"], "") if e["ref"] else ""
        nick = e["sender"] if not e["sender"].startswith("S") else \
            f"{e['sender']}·{STUDENT_TAGS[int(e['sender'][1:]) - 1]}"
        lines.append(json.dumps({
            "msg_id": mid, "timestamp": e["ts"].isoformat(), "talker": cfg.get("group_id"),
            "sender": {"wechat_id": e["sender"], "nickname": nick},
            "type": e["type"], "content": e["content"],
            "media_ref": e["files"][0] if e["files"] else "",
            "reply_to": reply}, ensure_ascii=False))
        golds.append(json.dumps({"msg_id": mid, "gold": e["gold"]}, ensure_ascii=False))
    ensure_dirs()
    (DATA / "messages.jsonl").write_text("\n".join(lines), encoding="utf-8")
    (DATA / "labels_gold.jsonl").write_text("\n".join(golds), encoding="utf-8")
    types: dict[str, int] = {}
    for e in events:
        types[e["type"]] = types.get(e["type"], 0) + 1
    print(f"[demo] 生成 {len(events)} 条消息 → data/messages.jsonl（类型分布 {types}）")
    return len(events)


# --------------------------------------------------------------- 验收与测试
