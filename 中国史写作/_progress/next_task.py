#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进度与下一件：实读总表与落盘文件，输出「下一件」和进度。

用法：
    python next_task.py            # 打印 JSON（next + 进度）
    python next_task.py --text     # 人读版
    python next_task.py --write    # 另写 _progress/进度.md

规则：
  只算 部五 / 部六 / 部八（部一—三 沿用 09 成稿；部四 13 已完；部七 14 工程由原线在跑）
  顺序：部五 → 部六 → 部八；部内按总表顺序
  子幕文件：唯物辩证法讲中国史-正文/部X_部名/MYY_幕名/部X_MYY-ZZ_<短标题>.md（部→幕 文件夹，唯物辩证法讲中国史-正文 在仓库根）
  幕级件：  唯物辩证法讲中国史-正文/部X_部名/MYY_幕名/部X_MYY_幕级件.md（与子幕同一幕文件夹，文件名含「幕级件」）
  每幕开写前先出该幕幕级件：若下一子幕所在幕无幕级件 → next.kind = 幕级件
"""
import json
import re
import sys
import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ROOTW = BASE.parents[1]
MASTER = BASE / "01_全史子幕总表_628子幕.md"
REPO = BASE.parent                     # 仓库根（唯物辩证法写史工程/）
SUB_DIR = REPO / "唯物辩证法讲中国史-正文"             # 正文根：部X_部名/MYY_幕名/ 两层（2026-12-19 建骨架）
PROG = BASE / "_progress" / "进度.md"
WANT = ("五", "六", "八")
BU_NAMES = {"五": "隋唐五代", "六": "宋辽夏金元", "八": "当代"}


def load_master():
    subs = []
    mu_meta = {}
    bus = []
    bu = None
    for l in MASTER.read_bytes().decode("utf-8").split("\n"):
        if l.startswith("## 部"):
            m = re.match(r"## 部([一二三四五六七八])", l)
            if m:
                bu = m.group(1)
            if bu in WANT and bu not in bus:
                bus.append(bu)
        elif l.startswith("### M") and bu in WANT:
            m = re.match(r"^### (M\d+)[\s\u3000]*(.+?)｜母口＝(.+)$", l)
            if m:
                mu_meta[(bu, m.group(1))] = {"name": m.group(2).strip(), "kou": m.group(3).strip()}
        elif l.startswith("| M") and l.count("|") == 5 and bu in WANT:
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) == 4:
                subs.append({"bu": bu, "mu": c[0].split("-")[0], "code": c[0],
                             "year": c[1], "title": c[2], "yaohai": c[3]})
    return subs, mu_meta, bus


def short_title(title):
    s = re.split(r"[：:]", title)[0].strip()
    s = re.sub(r'[\\/:*?"<>|]', "", s)
    return s[:14]


def scan():
    done = set()
    mud = set()
    if SUB_DIR.is_dir():
        for p in SUB_DIR.rglob("*.md"):
            if p.name.lower() == "readme.md":
                continue
            m = re.match(r"^部([五六八])_(M\d{2}-\d{2})_", p.name)
            if m:
                done.add((m.group(1), m.group(2)))
                continue
            m = re.match(r"^部([五六八])_(M\d{2})_幕级件\.md$", p.name)
            if m:
                mud.add((m.group(1), m.group(2)))
    return done, mud


def live14():
    """部七（14 工程）实时计数；读不到就返回 None。"""
    d = ROOTW / "分幕深析层" / "14_明清近代工程" / "02_子幕正文"
    try:
        n = sum(1 for p in d.iterdir() if re.match(r"^M\d{2}_\d{2}_", p.name))
        return n
    except Exception:
        return None


def wen_dir(bu, mu):
    """唯物辩证法讲中国史-正文/部X_部名/MYY_幕名 目录；找不到返回 None。"""
    for bd in sorted(SUB_DIR.glob("部%s_*" % bu)):
        for md in sorted(bd.glob(mu + "_*")):
            if md.is_dir():
                return md
    return None


def main():
    subs, mu_meta, bus = load_master()
    done, mud = scan()
    mu_all = sorted(set((s["bu"], s["mu"]) for s in subs))
    missing = [s for s in subs if (s["bu"], s["code"]) not in done]

    per = {}
    for b in bus:
        per[b] = {
            "sub_total": sum(1 for s in subs if s["bu"] == b),
            "sub_done": sum(1 for s in subs if s["bu"] == b and (s["bu"], s["code"]) in done),
            "mu_total": sum(1 for k in mu_all if k[0] == b),
            "mu_done": sum(1 for k in mu_all if k[0] == b and k in mud),
        }

    nxt = {"kind": "done"}
    if missing:
        s = missing[0]
        key = (s["bu"], s["mu"])
        md = wen_dir(s["bu"], s["mu"])
        if md is None:
            raise SystemExit("找不到幕文件夹：唯物辩证法讲中国史-正文/部%s_*/%s_*（先跑 中国史写作/_build_structure.py）" % (s["bu"], s["mu"]))
        rel = md.relative_to(REPO).as_posix()
        if key not in mud:
            nxt = {"kind": "幕级件", "bu": s["bu"], "mu": s["mu"],
                   "mu_title": mu_meta.get(key, {}).get("name", ""),
                   "file": "%s/部%s_%s_幕级件.md" % (rel, s["bu"], s["mu"])}
        else:
            nxt = {"kind": "子幕", "bu": s["bu"], "mu": s["mu"], "code": s["code"],
                   "year": s["year"], "title": s["title"], "yaohai": s["yaohai"],
                   "file": "%s/部%s_%s_%s.md" % (rel, s["bu"], s["code"], short_title(s["title"]))}

    out = {
        "date": datetime.date.today().isoformat(),
        "scope": "部五/六/八",
        "sub_total": len(subs), "sub_done": len(done),
        "mu_total": len(mu_all), "mu_done": len(mud),
        "per_bu": per, "next": nxt,
        "bu7_live_14": live14(),
    }

    if "--write" in sys.argv:
        L = []
        L.append("# 部五 / 部六 / 部八 进度（自动生成）\n")
        L.append("> 生成：%s｜来源：`python _progress/next_task.py --write`（读总表与落盘文件实算）\n" % out["date"])
        L.append("| 部 | 子幕 | 幕级件 |")
        L.append("|---|---:|---:|")
        for b in bus:
            p = per[b]
            L.append("| 部%s %s | %d/%d | %d/%d |" % (b, BU_NAMES[b], p["sub_done"], p["sub_total"], p["mu_done"], p["mu_total"]))
        L.append("| **合计** | **%d/%d** | **%d/%d** |" % (out["sub_done"], out["sub_total"], out["mu_done"], out["mu_total"]))
        L.append("")
        if nxt["kind"] == "done":
            L.append("**下一件**：无（本线 194 子幕已写满）\n")
        elif nxt["kind"] == "幕级件":
            L.append("**下一件**：幕级件 `%s`（部%s · %s %s）← 开新幕先出幕级件\n" % (nxt["file"], nxt["bu"], nxt["mu"], nxt["mu_title"]))
        else:
            L.append("**下一件**：子幕 `%s`（%s · %s）\n" % (nxt["file"], nxt["code"], nxt["title"]))
        n14 = out["bu7_live_14"]
        L.append("> 另（只读）：部一—三 09 成稿 65 篇；部四 13 工程 117 子幕（已完）；部七 14 工程 %s/252（qmj 线在跑，实时读）。\n" % (n14 if n14 is not None else "n/a"))
        PROG.write_bytes("\n".join(L).encode("utf-8"))
        print("已写", PROG)

    if "--text" in sys.argv or "--write" in sys.argv:
        print("部五 子幕 %d/%d 幕级件 %d/%d" % (per["五"]["sub_done"], per["五"]["sub_total"], per["五"]["mu_done"], per["五"]["mu_total"]))
        print("部六 子幕 %d/%d 幕级件 %d/%d" % (per["六"]["sub_done"], per["六"]["sub_total"], per["六"]["mu_done"], per["六"]["mu_total"]))
        print("部八 子幕 %d/%d 幕级件 %d/%d" % (per["八"]["sub_done"], per["八"]["sub_total"], per["八"]["mu_done"], per["八"]["mu_total"]))
        print("下一件:", json.dumps(nxt, ensure_ascii=False))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
