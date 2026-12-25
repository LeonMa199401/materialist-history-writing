#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""二期重拆：只重建 部一—部三 的「部 → 幕」目录骨架与 README（读 01b 总表 v2）。

只写 README（部总览＋幕页），不动任何正文；其他五部不碰。
用法（仓库根）：python 中国史写作/_build_structure_v2.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
MASTER = HERE / "01b_全史子幕总表_v2_重拆.md"
WEN = REPO / "articles"
WANT = ("一", "二", "三")
NOTE = "**二期重拆 v2** · 47 幕 / 295 子幕 ＋ 47 幕级件，待写（幕级件先行→子幕；hook 线自动续写；只写不推）"


def safe_label(s):
    return (s.replace("：", "·").replace(":", "·")
             .replace("/", "／").replace("\\", "＼").strip())


def bu_dir(b):
    return "部%s_%s" % (b["num"], b["name"])


def mu_dir(m):
    return "%s_%s" % (m["mu"], safe_label(m["name"]))


def parse():
    L = MASTER.read_bytes().decode("utf-8").split("\n")
    bus, cur_bu, cur_mu = [], None, None
    for l in L:
        if l.startswith("## 部"):
            m = re.match(r"^## 部([一二三四五六七八])[\u3000\s]+(.+?)（(.+?)）｜(.+)$", l)
            assert m, "部标题解析失败：" + l[:60]
            cur_bu = {"num": m.group(1), "name": m.group(2).strip(),
                      "period": m.group(3).strip(), "meta": m.group(4).strip(),
                      "src": "", "mus": []}
            bus.append(cur_bu)
            cur_mu = None
        elif l.startswith("## "):
            cur_bu = None
            cur_mu = None
        elif cur_bu is None or cur_bu["num"] not in WANT:
            continue
        elif l.startswith("### M"):
            m = re.match(r"^### (M\d+)[\u3000\s]+(.+)$", l)
            assert m, "幕标题解析失败：" + l[:60]
            parts = m.group(2).split("｜")
            m2 = re.match(r"^(.+)（([^（）]+)）$", parts[0])
            assert m2, "幕名/时段解析失败：" + l[:60]
            kou = ""
            for p in parts[1:]:
                if p.startswith("母口＝"):
                    kou = p[len("母口＝"):]
            cur_mu = {"mu": m.group(1), "name": m2.group(1).strip(),
                      "period": m2.group(2).strip(), "kou": kou, "rows": []}
            cur_bu["mus"].append(cur_mu)
        elif l.startswith("> 来源") and cur_mu is None and not cur_bu["src"]:
            cur_bu["src"] = l.strip()
        elif l.startswith("| M") and cur_mu is not None:
            cells = [c.strip() for c in l.strip("|").split("|")]
            if len(cells) == 4 and "-" in cells[0]:
                cur_mu["rows"].append(cells)
    return [b for b in bus if b["num"] in WANT]


def bu_readme(b):
    L = []
    L.append("# 部%s · %s（%s）\n" % (b["num"], b["name"], b["period"]))
    L.append("> %d 幕 / %d 子幕（全史八部之%s）" % (len(b["mus"]), sum(len(m["rows"]) for m in b["mus"]), b["num"]))
    if b["src"]:
        L.append(b["src"] if b["src"].startswith(">") else "> " + b["src"])
    L.append("")
    L.append("**本部状态**：%s\n" % NOTE)
    L.append("## 幕结构（%d 幕）\n" % len(b["mus"]))
    L.append("| 幕 | 幕名 | 时段 | 子幕 | 母口 |")
    L.append("|---|---|---|---:|---|")
    for m in b["mus"]:
        L.append("| [%s](%s/) | %s | %s | %d | %s |" % (
            m["mu"], mu_dir(m), m["name"], m["period"], len(m["rows"]), m["kou"]))
    L.append("")
    L.append("> 每个幕文件夹内有该幕 **README**（列出该幕全部子幕：子幕号｜年份｜标题｜结构要害）与**正文**")
    L.append("> （子幕 `部%s_MYY-ZZ_短标题.md`、幕级件 `部%s_MYY_幕级件.md`）。子幕号照总表，一经定号不改。" % (b["num"], b["num"]))
    L.append("> 目录骨架由 `python 中国史写作/_build_structure_v2.py` 生成／重生成；结构母本：[`01b_全史子幕总表_v2_重拆.md`](../../中国史写作/01b_全史子幕总表_v2_重拆.md)。")
    L.append("")
    return "\n".join(L)


def mu_readme(b, m):
    L = []
    L.append("# 部%s · %s %s（%s）\n" % (b["num"], m["mu"], m["name"], m["period"]))
    L.append("> 部%s %s（%s）｜%s｜母口＝%s｜子幕 %d 件" % (
        b["num"], b["name"], b["period"], m["mu"], m["kou"], len(m["rows"])))
    L.append("")
    L.append("**本幕状态**：%s\n" % NOTE)
    L.append("## 本幕子幕（照 01b 总表 v2 · 子幕号不改）\n")
    L.append("| 子幕号 | 年份 | 标题 | 结构要害 |")
    L.append("|---|---|---|---|")
    for r in m["rows"]:
        L.append("| %s | %s | %s | %s |" % (r[0], r[1], r[2], r[3]))
    L.append("")
    L.append("> 已写篇目＝本目录下 `.md` 正文文件；`README.md` 是本页。")
    L.append("> 读法见 [`articles/README.md`](../../README.md) 与 [`部%s` 总览](../README.md)；母表：[`01b_全史子幕总表_v2_重拆.md`](../../../中国史写作/01b_全史子幕总表_v2_重拆.md)。" % b["num"])
    L.append("")
    return "\n".join(L)


def main():
    bus = parse()
    n_mu = sum(len(b["mus"]) for b in bus)
    n_row = sum(len(m["rows"]) for b in bus for m in b["mus"])
    assert len(bus) == 3, "部数 %d ≠ 3" % len(bus)
    assert n_mu == 47, "幕数 %d ≠ 47" % n_mu
    assert n_row == 295, "子幕数 %d ≠ 295" % n_row
    WEN.mkdir(exist_ok=True)
    for b in bus:
        d = WEN / bu_dir(b)
        d.mkdir(exist_ok=True)
        (d / "README.md").write_bytes((bu_readme(b) + "\n").encode("utf-8"))
        for m in b["mus"]:
            md = d / mu_dir(m)
            md.mkdir(exist_ok=True)
            (md / "README.md").write_bytes((mu_readme(b, m) + "\n").encode("utf-8"))
    print("structure v2 OK: %d 部 / %d 幕 / %d 子幕 -> %s" % (len(bus), n_mu, n_row, WEN))


if __name__ == "__main__":
    main()
