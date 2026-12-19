#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部四（魏晋南北朝 · 13 工程 117 子幕）GitHub 上线：进度、下一件、单篇质检。

用法（在 中国史写作/ 目录下）：
    python _progress/next_publish.py            # JSON：下一件 + 进度
    python _progress/next_publish.py --write    # 另写 _progress/部四上线进度.md
    python _progress/next_publish.py --verify ../唯物辩证法讲中国史-正文/部四_魏晋南北朝/M01_汉末州郡化/部四_M01-01_太平道与黄巾.md

规则：
  顺序   = 13 工程 01_子幕总表_117子幕.md 的行序
  已上线 = 唯物辩证法讲中国史-正文/部四_魏晋南北朝/MYY_<幕名>/部四_<code>_*.md 存在（部→幕 文件夹，见 中国史写作/_build_structure.py）
  源稿   = 分幕深析层/13_魏晋南北朝工程/02_子幕正文/<M01_01_...>.md
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # 中国史写作/_progress
CHINA = HERE.parent                              # 中国史写作
WROOT = CHINA.parent                             # 唯物辩证法写史工程
WS = WROOT.parent                                # 网络互喷
SRC_DIR = WS / "分幕深析层" / "13_魏晋南北朝工程" / "02_子幕正文"
ZB = WS / "分幕深析层" / "13_魏晋南北朝工程" / "01_子幕总表_117子幕.md"
OUT_DIR = WROOT / "唯物辩证法讲中国史-正文"       # 仓库根 唯物辩证法讲中国史-正文（部 → 幕 两层文件夹；2026-12-19 建骨架）
BU_DIR = OUT_DIR / "部四_魏晋南北朝"
PROG = HERE / "部四上线进度.md"
CHK = WROOT / "_qc" / "check.py"
BAD = ("\u8001\u90ed", "\u9053\u957f", "民间讲者", "星雨", "锐哥", "面包人", "皮卡玖", "sswww", "风起地")  # 前两项为原稿两处个人称谓（转义写出，公开仓库不显式出现）


def read_zb():
    t = ZB.read_bytes().decode("utf-8")
    rows = []
    for l in t.split("\n"):
        if l.startswith("| M") and l.count("|") == 5:
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) == 4 and "-" in c[0]:
                rows.append({"code": c[0], "year": c[1], "title": c[2], "yaohai": c[3]})
    return rows


def src_of(code):
    pat = code.replace("-", "_") + "_*.md"
    m = sorted(SRC_DIR.glob(pat))
    return m[0] if m else None


def short_of(src):
    stem = src.stem                      # M01_01_太平道与黄巾
    parts = stem.split("_", 2)
    return parts[2] if len(parts) == 3 else stem


def published_of(code):
    return sorted(OUT_DIR.glob("部四_*/*/部四_%s_*.md" % code))


def mu_dir_of(code):
    """该子幕所在幕的文件夹（M01_汉末州郡化 之类）。"""
    mu = code.split("-")[0]
    cands = sorted(BU_DIR.glob(mu + "_*"))
    if not cands:
        raise SystemExit("找不到幕文件夹：%s/%s_*（先跑 中国史写作/_build_structure.py）" % (BU_DIR, mu))
    return cands[0]


def verify(p):
    p = Path(p)
    ok = True
    r = subprocess.run([sys.executable, str(CHK), str(p), "--min-hanzi", "8000", "--ver", "v168"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in r.stdout.splitlines() if l.startswith("=== 结果")]
    print("check.py:", tail[-1] if tail else "(no result)")
    if r.returncode != 0:
        ok = False
    t = p.read_bytes().decode("utf-8")

    m = re.search(r"^## 具象化讲解[^\n]*$", t, re.M)
    i0 = t.find("## 第〇步")
    if not m:
        print("FAIL: 缺少 `## 具象化讲解` 一节")
        ok = False
    elif not (i0 > m.start()):
        print("FAIL: `## 具象化讲解` 不在 `## 第〇步` 之前")
        ok = False
    else:
        sec = t[m.start():i0]
        n = len(re.findall(r"[\u4e00-\u9fff]", sec))
        print("具象化讲解: 位置 OK（第〇步之前）｜ 汉字 %d（要求 2,300—5,000）" % n)
        if not (2300 <= n <= 5000):
            ok = False
    if len(re.findall(r"^## 具象化讲解", t, re.M)) != 1:
        print("FAIL: `## 具象化讲解` 标题数 ≠ 1")
        ok = False

    bad = [w for w in BAD if w in t]
    print("私人称谓残留:", bad if bad else "无")
    if bad:
        ok = False

    need = ["## 第〇步", "## 导言", "## 第一编", "## 第二编", "## 第三编",
            "## 参考信息", "【参考文献】", "【相关案例】", "【数据与政策来源】", "【说明】"]
    miss = [x for x in need if x not in t]
    print("必备区块缺项:", miss if miss else "无")
    if miss:
        ok = False

    print("VERIFY:", "OK" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--verify" in sys.argv:
        return verify(sys.argv[sys.argv.index("--verify") + 1])

    rows = read_zb()
    pub = 0
    nxt = None
    for r in rows:
        hit = published_of(r["code"])
        if hit:
            pub += 1
        elif nxt is None:
            s = src_of(r["code"])
            nxt = dict(r)
            nxt["src"] = str(s) if s else ""
            nxt["short"] = short_of(s) if s else r["title"]
            nxt["dst"] = str(mu_dir_of(r["code"]) / ("部四_%s_%s.md" % (r["code"], nxt["short"])))
    out = {"date": datetime.date.today().isoformat(), "total": len(rows), "published": pub,
           "next": nxt if nxt else {"done": True}}
    print(json.dumps(out, ensure_ascii=False, indent=1))

    if "--write" in sys.argv:
        L = ["# 部四 魏晋南北朝 · GitHub 上线进度（自动生成）\n",
             "> 生成：%s｜命令：`python _progress/next_publish.py --write`\n" % out["date"],
             "- 已上线 **%d / %d**" % (pub, len(rows))]
        if nxt:
            L.append("- **下一件**：`部四_%s_%s.md`（%s · %s · %s）" % (nxt["code"], nxt["short"], nxt["code"], nxt["year"], nxt["title"]))
            L.append("  - 源稿：`%s`" % nxt["src"])
        else:
            L.append("- 全部 117 篇已上线。")
        PROG.write_bytes(("\n".join(L) + "\n").encode("utf-8"))
        print("已写", PROG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
