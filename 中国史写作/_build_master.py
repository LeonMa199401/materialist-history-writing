#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并八部子幕总表 → 01_全史子幕总表_628子幕.md

来源（全部实读，不手填）：
  部一—部三 ← ROOT/中国古代史_分幕深析工程_二级细纲_全十九幕.md（09 工程；取幕一—幕九，65 条）
  部四      ← ROOT/分幕深析层/13_魏晋南北朝工程/01_子幕总表_117子幕.md
  部五、六、八 ← 本目录 01_子幕总表/部五…、部六…、部八…（新拟，70+68+56）
  部七      ← ROOT/分幕深析层/14_明清近代工程/01_子幕总表_252子幕.md

用法：python 中国史写作/_build_master.py
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # 中国史写作
ROOT = HERE.parents[1]                           # 网络互喷
SUB = HERE / "01_子幕总表"
OUT = HERE / "01_全史子幕总表_628子幕.md"

CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
      "十": 10, "十一": 11, "十二": 12, "十三": 13, "十四": 14, "十五": 15, "十六": 16,
      "十七": 17, "十八": 18, "十九": 19}


def rows_of(t):
    out = []
    for l in t.split("\n"):
        if l.startswith("| M") and l.count("|") >= 5:
            cells = [c.strip() for c in l.strip("|").split("|")]
            if len(cells) == 4:
                out.append(cells)
    return out


def parse_std(path):
    """解析 13/14/新部 的总表：幕头（M号｜名｜母口）＋行。"""
    t = path.read_bytes().decode("utf-8")
    blocks = []
    cur = None
    for l in t.split("\n"):
        if l.startswith("### M"):
            m = re.match(r"^### (M\d+)[\s\u3000]*(.+)$", l)
            if not m:
                continue
            code, rest = m.group(1), m.group(2).strip()
            parts = rest.split("｜")
            name = parts[0].strip()
            kou = ""
            for p in parts[1:]:
                p = p.strip()
                if p.startswith("母口＝"):
                    kou = p[len("母口＝"):].strip()
            cur = {"code": code, "name": name, "kou": kou, "rows": []}
            blocks.append(cur)
        elif l.startswith("| M") and cur is not None:
            cells = [c.strip() for c in l.strip("|").split("|")]
            if len(cells) == 4 and cells[0].startswith("M"):
                cur["rows"].append(cells)
    return blocks


def parse_09():
    """解析 09 二级细纲全十九幕 → 前九幕（幕一—幕九）65 条 → 部一—部三。"""
    p = ROOT / "中国古代史_分幕深析工程_二级细纲_全十九幕.md"
    t = p.read_bytes().decode("utf-8")
    parts = re.split(r"^### ", t, flags=re.M)[1:]
    got = []
    for p1 in parts:
        first = p1.split("\n", 1)[0]
        m = re.match(r"^([〇一二三四五六七八九十]+)·(\d+)[\s\u3000]*(.+?)（(.+?)）\s*$", first)
        if not m:
            continue
        mn = CN[m.group(1)]
        k = int(m.group(2))
        title, years = m.group(3).strip(), m.group(4).strip()
        gm = re.search(r"\*\*总纲\*\*[：:]\s*(.+)", p1)
        gang = gm.group(1).strip() if gm else ""
        got.append({"mu": mn, "k": k, "title": title, "years": years, "gang": gang})
    return got


def main():
    # ---------- 部一—部三（09） ----------
    d09 = parse_09()
    first9 = [x for x in d09 if x["mu"] <= 9]
    assert len(first9) == 65, len(first9)

    # 09 幕级元数据（照 09 批0 §五 主表；幕九截 184）
    MU09 = {
        1: ("部一", "M01", "聚落与口传", "约前 8000—约前 2070", "生产型·氏族共有土地", "09 原第一幕"),
        2: ("部一", "M02", "二里头与「夏」", "约前 2070—约前 1600", "生产型·王畿土地＋贡纳（雏形）", "09 原第二幕"),
        3: ("部一", "M03", "王畿与方国", "约前 1600—前 1046", "生产型·王畿土地＋贡纳", "09 原第三幕"),
        4: ("部一", "M04", "封建与宗法", "前 1046—前 771", "生产型·封地＋宗法分配", "09 原第四幕"),
        5: ("部二", "M01", "铁器与霸权", "前 770—前 453", "生产型·私田＋霸权贡纳", "09 原第五幕"),
        6: ("部二", "M02", "变法与首功", "前 475—前 221", "生产型·军功授田", "09 原第六幕"),
        7: ("部三", "M01", "编户齐民", "前 221—前 206", "生产型·编户授田", "09 原第七幕"),
        8: ("部三", "M02", "黄老与豪族", "前 206—公元 8", "生产型·编户＋豪族庄园", "09 原第八幕"),
        9: ("部三", "M03", "庄园与士族", "25—184", "生产型·庄园", "09 原第九幕（原 25—220；184 后归部四）"),
    }

    def sec_09(bu_title, mu_list):
        out = []
        for mn in mu_list:
            bu, code, name, span, kou, orig = MU09[mn]
            sub_rows = [x for x in first9 if x["mu"] == mn]
            out.append("### %s　%s（%s）｜母口＝%s｜%s\n" % (code, name, span, kou, orig))
            out.append("| 子幕 | 年份 | 标题 | 结构要害 |\n|---|---|---|---|")
            for x in sub_rows:
                out.append("| %s-%02d | %s | %s | %s |" % (code, x["k"], x["years"], x["title"], x["gang"]))
            out.append("")
        return "\n".join(out)

    # ---------- 部四（13） ----------
    b13 = parse_std(ROOT / "分幕深析层/13_魏晋南北朝工程/01_子幕总表_117子幕.md")
    # ---------- 部七（14） ----------
    b14 = parse_std(ROOT / "分幕深析层/14_明清近代工程/01_子幕总表_252子幕.md")
    # ---------- 部五、六、八（新） ----------
    b5 = parse_std(SUB / "部五_隋唐五代_70子幕.md")
    b6 = parse_std(SUB / "部六_宋辽夏金元_68子幕.md")
    b8 = parse_std(SUB / "部八_当代_56子幕.md")

    n13 = sum(len(b["rows"]) for b in b13)
    n14 = sum(len(b["rows"]) for b in b14)
    n5 = sum(len(b["rows"]) for b in b5)
    n6 = sum(len(b["rows"]) for b in b6)
    n8 = sum(len(b["rows"]) for b in b8)

    # 部七（14 工程）实时进度：读目录实算，避免总表写成死数
    d14 = ROOT / "分幕深析层" / "14_明清近代工程"
    done14 = sum(1 for p in (d14 / "02_子幕正文").iterdir() if re.match(r"^M\d{2}_\d{2}_", p.name))
    mu14 = sum(1 for p in (d14 / "01_幕级件").iterdir() if p.suffix == ".md")
    done_total = 65 + n13 + done14
    todo_total = 628 - done_total
    assert (len(b13), n13) == (13, 117), (len(b13), n13)
    assert (len(b14), n14) == (40, 252), (len(b14), n14)
    assert (len(b5), n5) == (10, 70), (len(b5), n5)
    assert (len(b6), n6) == (11, 68), (len(b6), n6)
    assert (len(b8), n8) == (9, 56), (len(b8), n8)
    assert n13 + n14 + n5 + n6 + n8 + 65 == 628
    assert len(b13) + len(b14) + len(b5) + len(b6) + len(b8) + 9 == 92

    def sec_std(blocks, note=None):
        out = []
        for b in blocks:
            out.append("### %s　%s｜母口＝%s\n" % (b["code"], b["name"], b["kou"]))
            out.append("| 子幕 | 年份 | 标题 | 结构要害 |\n|---|---|---|---|")
            for r in b["rows"]:
                out.append("| " + " | ".join(r) + " |")
            out.append("")
        return "\n".join(out)

    L = []
    L.append("# 唯物辩证法中国史写作 · 全史子幕总表（八部 92 幕 / 628 子幕）\n")
    L.append("> 配套：`00_批0_全史分幕框架_v0.1.md`｜本表是全史写作工单的总母表；分部子幕表见 `01_子幕总表/`（八部各一张，与本表同文）。")
    L.append("> 用法：每条四栏——子幕号｜年份｜标题｜结构要害。「结构要害」是该子幕的**唯一论证靶标**，写作时不得偏离，不得写成事件流水。")
    L.append("> 纪律：**子幕号一经确定不改**（增补只追加「Mxx-xx·补」，不得插号）；**时段以本表为准**，幕级件与子幕正文不得自行改期。")
    L.append("> 口径：主干谱系 1.0–6.0／编号维 1.0–5.42／版本串 v168（2026-12-13 源文档实读）。")
    L.append("> 来源：部一—三 ← 09_中国古代史工程 二级细纲（65 篇）；部四 ← 13_魏晋南北朝工程（117）；部五、部六、部八 ← 新拟（194）；部七 ← 14_明清近代工程（252）。")
    L.append("> 引用格式：子幕号在部内唯一，跨部引用须冠部名，如「部五·M03-02」。\n")
    L.append("---\n")
    L.append("## 总目\n")
    L.append("| 部 | 部名 | 时段 | 幕 | 子幕 | 来源 | 状态 |")
    L.append("|---|---|---|---:|---:|---|---|")
    L.append("| 一 | 史前与三代 | 约前 8000—前 771 | 4 | 28 | 09 幕 1—4 | 成稿·09 |")
    L.append("| 二 | 春秋战国 | 前 770—前 221 | 2 | 16 | 09 幕 5—6 | 成稿·09 |")
    L.append("| 三 | 秦汉 | 前 221—184 | 3 | 21 | 09 幕 7—9 | 成稿·09 |")
    L.append("| 四 | 魏晋南北朝 | 184—589 | 13 | 117 | 13 工程 | 已完 |")
    L.append("| 五 | 隋唐五代 | 589—960 | 10 | 70 | 新拟 | 待建 |")
    L.append("| 六 | 宋辽夏金元 | 960—1351 | 11 | 68 | 新拟 | 待建 |")
    L.append("| 七 | 明清近代 | 1351—1949 | 40 | 252 | 14 工程 | 在建 %d/252 |" % done14)
    L.append("| 八 | 当代 | 1949—今 | 9 | 56 | 新拟 | 待建 |")
    L.append("| **合计** | | | **92** | **628** | | **成稿/在建 %d；待写 %d** |" % (done_total, todo_total))
    L.append("")
    L.append("---\n")

    # 部一—三
    L.append("## 部一　史前与三代（约前 8000—前 771）｜4 幕 / 28 子幕\n")
    L.append("> 来源：09_中国古代史工程 二级细纲（原第一—第四幕，28 篇）。体例为 09 原体（六线）；D2 已定「先行沿用、重拆立为二期」。\n")
    L.append(sec_09("部一", [1, 2, 3, 4]))
    L.append("---\n")
    L.append("## 部二　春秋战国（前 770—前 221）｜2 幕 / 16 子幕\n")
    L.append("> 来源：09_中国古代史工程 二级细纲（原第五—第六幕，16 篇）。\n")
    L.append(sec_09("部二", [5, 6]))
    L.append("---\n")
    L.append("## 部三　秦汉（前 221—184）｜3 幕 / 21 子幕\n")
    L.append("> 来源：09_中国古代史工程 二级细纲（原第七—第九幕，21 篇）。幕九截到 184；184—220 归部四 M01—M02。\n")
    L.append(sec_09("部三", [7, 8, 9]))
    L.append("---\n")
    L.append("## 部四　魏晋南北朝（184—589）｜13 幕 / 117 子幕\n")
    L.append("> 来源：13_魏晋南北朝工程 `01_子幕总表_117子幕.md`（原号照录，未改一字；原「卷」分组从略）。已完：117 子幕＋13 幕级件＋4 附论。\n")
    L.append(sec_std(b13))
    L.append("---\n")
    L.append("## 部五　隋唐五代（589—960）｜10 幕 / 70 子幕\n")
    L.append("> 来源：本工程新拟（`01_子幕总表/部五_隋唐五代_70子幕.md`，D3 通过）。\n")
    L.append(sec_std(b5))
    L.append("---\n")
    L.append("## 部六　宋辽夏金元（960—1351）｜11 幕 / 68 子幕\n")
    L.append("> 来源：本工程新拟（`01_子幕总表/部六_宋辽夏金元_68子幕.md`，D3 通过）。宋辽夏金并列，时段交叠为体例所许。\n")
    L.append(sec_std(b6))
    L.append("---\n")
    L.append("## 部七　明清近代（1351—1949）｜40 幕 / 252 子幕\n")
    L.append("> 来源：14_明清近代工程 `01_子幕总表_252子幕.md`（原号照录，未改一字；原十三个「卷」分组从略）。在建：子幕 %d/252、幕级件 %d/40（生成日实读）。\n" % (done14, mu14))
    L.append(sec_std(b14))
    L.append("---\n")
    L.append("## 部八　当代（1949—今）｜9 幕 / 56 子幕\n")
    L.append("> 来源：本工程新拟（`01_子幕总表/部八_当代_56子幕.md`，D3 通过）。口径按 D4：公开史料＋官方定调，只作制度史与结构分析，不作人物功过评断。\n")
    L.append(sec_std(b8))

    L.append("---\n")
    L.append("## 参考信息\n")
    L.append("### 【参考文献】\n")
    L.append("[1] 唯物辩证法写史工程. 00_批0_全史分幕框架_v0.1[Z]. 2026-12-19.\n")
    L.append("[2] 唯物辩证法写史工程. 09_中国古代史工程：二级细纲（全十九幕）[Z]. 2026-11.\n")
    L.append("[3] 唯物辩证法写史工程. 13_魏晋南北朝工程：01_子幕总表_117子幕[Z]. 2026-12.\n")
    L.append("[4] 唯物辩证法写史工程. 14_明清近代工程：01_子幕总表_252子幕[Z]. 2026-12.\n")
    L.append("[5] 唯物辩证法写史工程. 01_子幕总表/部五_隋唐五代_70子幕[Z]. 2026-12-19.\n")
    L.append("[6] 唯物辩证法写史工程. 01_子幕总表/部六_宋辽夏金元_68子幕[Z]. 2026-12-19.\n")
    L.append("[7] 唯物辩证法写史工程. 01_子幕总表/部八_当代_56子幕[Z]. 2026-12-19.\n")
    L.append("### 【相关案例】\n")
    L.append("- 部四 117 子幕（13 工程，已完）：本表「四栏＋结构要害」体例的来源，机检 0 FAIL。")
    L.append("- 部七 252 子幕（14 工程，生成日在建 %d/252）：同一体例向 598 年长时段的外推。\n" % done14)
    L.append("### 【数据与政策来源】\n")
    L.append("- 628 条实读：部一—三 65（09 二级细纲 141 条取幕一—九）＋ 部四 117 ＋ 部五 70 ＋ 部六 68 ＋ 部七 252 ＋ 部八 56 ＝ 628；92 幕 ＝ 4＋2＋3＋13＋10＋11＋40＋9。")
    L.append("- 部一—三的「总纲」照录 09 二级细纲原文；部四、部七照录 13/14 原表；部五、六、八为 2026-12-19 新拟。")
    L.append("- 进度数为生成日实读（部七实时读 14 工程目录）。\n")
    L.append("### 【说明】\n")
    L.append("一、本表由 `python 中国史写作/_build_master.py` 合并生成（来源为四个既有文件＋三张新拟分表），数字与条数实读，不手填。")
    L.append("二、部一—部三的幕号为部内重记（部一 M01—M04、部二 M01—M02、部三 M01—M03），对应 09 原第一—第九幕；09 原号（一·1 等）见 09 二级细纲。部四沿用 13 原号，部七沿用 14 原号，部五、六、八为部内新编。")
    L.append("三、子幕号在部内唯一，跨部引用须冠部名（如「部五·M03-02」）；不得在部内插号。")
    L.append("四、部一—三体例为 09 原体（六线，非三编体）；D2 已定先行沿用、重拆立为二期。部五、六、八为 2026-12-19 新拟，待写作时按三编体展开。")
    L.append("五、口径串：主干谱系 1.0–6.0／编号维 1.0–5.42／版本串 v168（2026-12-13 源文档实读）。")
    L.append("六、分部子幕表见 `01_子幕总表/`（八部各一张）：部五、六、八为新拟原件（本表读它们）；部一—四、七为从本表导出的分表（`python 中国史写作/_build_subtables.py` 生成，与本表同文）。\n")

    OUT.write_bytes("\n".join(L).encode("utf-8"))
    print("written:", OUT, "| bytes:", OUT.stat().st_size)
    print("幕:", len(b13) + len(b14) + len(b5) + len(b6) + len(b8) + 9,
          "子幕:", n13 + n14 + n5 + n6 + n8 + len(first9))
    print("per-bu 子幕:", 28, 16, 21, n13, n5, n6, n14, n8)


if __name__ == "__main__":
    sys.exit(main())
