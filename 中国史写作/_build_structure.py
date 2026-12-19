#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 唯物辩证法讲中国史-正文/ 的「部 → 幕」目录骨架与各级 README（结构展示）。

读 `01_全史子幕总表_628子幕.md` →
  唯物辩证法讲中国史-正文/部X_部名/README.md            部总览（幕表：幕号｜幕名｜时段｜子幕数｜母口）
  唯物辩证法讲中国史-正文/部X_部名/MYY_幕名/README.md     幕页（本幕子幕表：子幕号｜年份｜标题｜结构要害）

可重复运行：只写各级 README，不动任何正文文件（.md 正文按子幕号命名，人写好后放同目录即可）。
用法（仓库根）：python 中国史写作/_build_structure.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent            # 中国史写作/
REPO = HERE.parent                                # 仓库根
MASTER = HERE / "01_全史子幕总表_628子幕.md"
WEN = REPO / "唯物辩证法讲中国史-正文"

NOTE = {
    "一": "成稿 · 09 工程（沿用 09 原体·六线；正文不在本仓库——D2：先沿用、重拆列二期）",
    "二": "成稿 · 09 工程（沿用 09 原体·六线；正文不在本仓库——D2：先沿用、重拆列二期）",
    "三": "成稿 · 09 工程（沿用 09 原体·六线；正文不在本仓库——D2：先沿用、重拆列二期）",
    "四": "**上线中** · 13 工程 117 子幕逐日上线（每日 09:00 ＋1 篇；进度：`中国史写作/_progress/部四上线进度.md`）",
    "五": "待写（每日一子幕线；下一件由 `中国史写作/_progress/next_task.py` 计算；进度：`中国史写作/_progress/进度.md`）",
    "六": "待写（每日一子幕线；下一件由 `中国史写作/_progress/next_task.py` 计算；进度：`中国史写作/_progress/进度.md`）",
    "七": "在建 · 14 工程（40 幕 252 子幕；正文在 14 工程本地，本仓库暂无）",
    "八": "待写（每日一子幕线；口径按 D4：公开史料＋官方定调，只作制度史与结构分析，不作人物功过评断）",
}


def safe_label(s):
    """幕名作文件夹名：全角冒号换间隔号；路径非法字符换全角。"""
    return (s.replace("：", "·").replace(":", "·")
             .replace("/", "／").replace("\\", "＼").strip())


def bu_dir(b):
    return "部%s_%s" % (b["num"], b["name"])


def mu_dir(m):
    return "%s_%s" % (m["mu"], safe_label(m["name"]))


def parse():
    L = MASTER.read_bytes().decode("utf-8").split("\n")
    bus = []
    cur_bu = None
    cur_mu = None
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
        elif cur_bu is None:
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
    return bus


def bu_readme(b):
    L = []
    L.append("# 部%s · %s（%s）\n" % (b["num"], b["name"], b["period"]))
    L.append("> %d 幕 / %d 子幕（全史八部之%s）" % (len(b["mus"]), sum(len(m["rows"]) for m in b["mus"]), b["num"]))
    if b["src"]:
        L.append(b["src"] if b["src"].startswith(">") else "> " + b["src"])
    L.append("")
    L.append("**本部状态**：%s\n" % NOTE[b["num"]])
    L.append("## 幕结构（%d 幕）\n" % len(b["mus"]))
    L.append("| 幕 | 幕名 | 时段 | 子幕 | 母口 |")
    L.append("|---|---|---|---:|---|")
    for m in b["mus"]:
        L.append("| [%s](%s/) | %s | %s | %d | %s |" % (
            m["mu"], mu_dir(m), m["name"], m["period"], len(m["rows"]), m["kou"]))
    L.append("")
    L.append("> 每个幕文件夹内有该幕 **README**（列出该幕全部子幕：子幕号｜年份｜标题｜结构要害）与**子幕正文**")
    L.append("> （`部%s_MYY-ZZ_短标题.md`）；幕级件（如有）为 `部%s_MYY_幕级件.md`。子幕号照总表，一经定号不改。" % (b["num"], b["num"]))
    L.append("> 目录骨架由 `python 中国史写作/_build_structure.py` 生成／重生成；结构母本：[`01_全史子幕总表_628子幕.md`](../../中国史写作/01_全史子幕总表_628子幕.md)。")
    L.append("")
    return "\n".join(L)


def mu_readme(b, m):
    L = []
    L.append("# 部%s · %s %s（%s）\n" % (b["num"], m["mu"], m["name"], m["period"]))
    L.append("> 部%s %s（%s）｜%s｜母口＝%s｜子幕 %d 件" % (
        b["num"], b["name"], b["period"], m["mu"], m["kou"], len(m["rows"])))
    L.append("")
    L.append("**本部状态**：%s\n" % NOTE[b["num"]])
    L.append("## 本幕子幕（照全史子幕总表 · 子幕号不改）\n")
    L.append("| 子幕号 | 年份 | 标题 | 结构要害 |")
    L.append("|---|---|---|---|")
    for r in m["rows"]:
        L.append("| %s | %s | %s | %s |" % (r[0], r[1], r[2], r[3]))
    L.append("")
    L.append("> 已上线 / 已写的篇章＝本目录下的 `.md` 正文文件（如 `部%s_%s-01_…md`）；`README.md` 是本页。" % (b["num"], m["mu"]))
    L.append("> 读法见 [`唯物辩证法讲中国史-正文/README.md`](../../README.md) 与 [`部%s` 总览](../README.md)；母表：[`01_全史子幕总表_628子幕.md`](../../../中国史写作/01_全史子幕总表_628子幕.md)。" % b["num"])
    L.append("")
    return "\n".join(L)


def main():
    bus = parse()
    n_mu = sum(len(b["mus"]) for b in bus)
    n_row = sum(len(m["rows"]) for b in bus for m in b["mus"])
    assert len(bus) == 8, "部数 %d ≠ 8" % len(bus)
    assert n_mu == 92, "幕数 %d ≠ 92" % n_mu
    assert n_row == 628, "子幕数 %d ≠ 628" % n_row
    WEN.mkdir(exist_ok=True)
    for b in bus:
        d = WEN / bu_dir(b)
        d.mkdir(exist_ok=True)
        (d / "README.md").write_bytes((bu_readme(b) + "\n").encode("utf-8"))
        for m in b["mus"]:
            md = d / mu_dir(m)
            md.mkdir(exist_ok=True)
            (md / "README.md").write_bytes((mu_readme(b, m) + "\n").encode("utf-8"))
    print("structure OK: %d 部 / %d 幕 / %d 子幕 -> %s" % (len(bus), n_mu, n_row, WEN))


if __name__ == "__main__":
    main()
