#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 01_全史子幕总表_628子幕.md 导出「部级分表」到 01_子幕总表/（补齐部一—四、部七）。

现状：01_子幕总表/ 原有部五、部六、部八三张（新拟原件，总表反向读它们）；本脚本把
部一、部二、部三、部四、部七这五张从总表里同文导出，使该目录「八部各一张」。
已有分表不覆盖（部五/六/八 原件保留）；缺失才写。

用法：python 中国史写作/_build_subtables.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent          # 中国史写作
MASTER = HERE / "01_全史子幕总表_628子幕.md"
OUTDIR = HERE / "01_子幕总表"

# 部号 → (文件名, 参考条目, 相关案例句)
SPEC = {
    "一": ("部一_史前与三代_28子幕.md",
         "[2] 唯物辩证法写史工程. 09_中国古代史工程：二级细纲（全十九幕）[Z]. 2026-11.",
         "- 部一 28 子幕：09 原第一—第四幕，六线体成稿（D2：先行沿用，重拆列二期）。"),
    "二": ("部二_春秋战国_16子幕.md",
         "[2] 唯物辩证法写史工程. 09_中国古代史工程：二级细纲（全十九幕）[Z]. 2026-11.",
         "- 部二 16 子幕：09 原第五—第六幕，六线体成稿（D2）。"),
    "三": ("部三_秦汉_21子幕.md",
         "[2] 唯物辩证法写史工程. 09_中国古代史工程：二级细纲（全十九幕）[Z]. 2026-11.",
         "- 部三 21 子幕：09 原第七—第九幕，六线体成稿（D2）；幕九截到 184，184—220 归部四 M01—M02。"),
    "四": ("部四_魏晋南北朝_117子幕.md",
         "[2] 唯物辩证法写史工程. 13_魏晋南北朝工程：01_子幕总表_117子幕[Z]. 2026-12.",
         "- 部四 117 子幕（13 工程，已完）：本库「四栏＋结构要害」体例的母本；上线进度见 `../_progress/部四上线进度.md`。"),
    "七": ("部七_明清近代_252子幕.md",
         "[2] 唯物辩证法写史工程. 14_明清近代工程：01_子幕总表_252子幕[Z]. 2026-12.",
         "- 部七 252 子幕（14 工程，在建）：同一体例向长时段的外推；实时进度见 `../_progress/进度.md`。"),
}


def parse_master():
    L = MASTER.read_bytes().decode("utf-8").split("\n")
    sec = {}
    cur = None
    for l in L:
        m = re.match(r"^## 部([一二三四五六七八])　(.+?)（(.+?)）｜(\d+) 幕 / (\d+) 子幕\s*$", l)
        if m:
            cur = m.group(1)
            sec[cur] = {"name": m.group(2), "period": m.group(3),
                        "nmu": int(m.group(4)), "nsub": int(m.group(5)),
                        "src": "", "block": [], "inblock": False}
            continue
        if cur is None:
            continue
        if l.startswith("## "):
            cur = None
            continue
        s = sec[cur]
        if l.startswith("### M"):
            s["inblock"] = True
        if s["inblock"]:
            if l.strip() == "---":
                s["inblock"] = False
                continue
            s["block"].append(l)
        elif l.startswith("> 来源") and not s["src"]:
            s["src"] = l[2:].strip()
    for k, s in sec.items():
        while s["block"] and not s["block"][-1].strip():
            s["block"].pop()
    return sec


def render(num, s, fname, ref, case):
    name, period, nmu, nsub = s["name"], s["period"], s["nmu"], s["nsub"]
    L = []
    L.append("# 部%s　%s（%s）· 子幕总表（%d 幕 / %d 子幕）\n" % (num, name, period, nmu, nsub))
    L.append("> 配套：`../00_批0_全史分幕框架_v0.1.md`｜用途：部%s写作工单母表" % num)
    L.append("> 口径：主干谱系 1.0–6.0／编号维 1.0–5.42／版本串 v168（2026-12-13 源文档实读）\n")
    L.append("---\n")
    L.extend(s["block"])
    L.append("")
    L.append("## 参考信息\n")
    L.append("### 【参考文献】\n")
    L.append("[1] 唯物辩证法写史工程. 00_批0_全史分幕框架_v0.1[Z]. 2026-12-19.\n")
    L.append(ref + "\n")
    L.append("### 【相关案例】\n")
    L.append(case + "\n")
    L.append("### 【数据与政策来源】\n")
    if s["src"]:
        L.append("- " + s["src"])
    L.append("- 本表与 `../01_全史子幕总表_628子幕.md` 的「部%s」节同文（2026-12-19 导出）；本表未列引文，〔原文〕〔译文〕计数不适用。\n" % num)
    L.append("### 【说明】\n")
    L.append("一、本表为部%s（%s，%s）子幕总表：%d 幕 / %d 子幕；四栏＝子幕号｜年份｜标题｜结构要害。\n" % (num, name, period, nmu, nsub))
    L.append("二、结构要害为该子幕唯一论证靶标，写作时不得偏离，不得写成事件流水。\n")
    L.append("三、子幕号一经确定不改；增补只能追加为「Mxx-xx·补」，不得插号；时段以本表为准。\n")
    L.append("四、口径串：主干谱系 1.0–6.0／编号维 1.0–5.42／版本串 v168（2026-12-13 源文档实读）。\n")
    return "\n".join(L), fname


def main():
    sec = parse_master()
    assert len(sec) == 8, "总表部数 %d ≠ 8" % len(sec)
    OUTDIR.mkdir(exist_ok=True)
    made, kept = [], []
    for num, (fname, ref, case) in SPEC.items():
        p = OUTDIR / fname
        if p.exists():
            kept.append(p.name)
            continue
        txt, _ = render(num, sec[num], fname, ref, case)
        p.write_bytes(txt.encode("utf-8"))
        made.append(p.name)
    print("new:", made)
    print("kept existing:", kept)
    have = sorted(x.name for x in OUTDIR.glob("*.md"))
    print("01_子幕总表 共 %d 张：%s" % (len(have), "、".join(have)))


if __name__ == "__main__":
    main()
