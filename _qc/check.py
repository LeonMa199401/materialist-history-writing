#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分幕深析工程 · 交付前机检验收器（public edition）

用法：
    python check.py <目标md文件> [--min-hanzi 8000] [--ver v166] [--decl-gate]

判据（与 METHOD.md §5 一一对应）：
  1. 四段式 4/4（【参考文献】【相关案例】【数据与政策来源】【说明】）
  2. 粗体成对：全文 '**' 计数为偶数；按空行分段定位奇数段
  3. 起草痕迹：待办／TODO／FIXME／占位符／（略）／待补 等 = 0（「」内字串不计）
  4. 专名一致：人工核对（脚本给出高频专名清单）
  5. 接口论口径：主干谱系 1.0–6.0 与现行版本串在位；
     旧谱系段号（1.0–5.9 等）与已废概念为 0（禁用声明句内除外，逐行打印供人工判）
  6. 篇幅：正文汉字（'## 参考信息' 之前）≥ 门槛；该标题全文只出现 1 次
  7. 引文成对：〔原文〕与〔译文〕计数相等；【原文…】与【译文…】计数相等
  8. ASCII 引号 0；中文弯引号成对；CRLF 0
 10. 条目数自报核对（▸ ** 实读数与文内自报数比对）
 11. 段级粗体检查（按空行分段，防全文奇偶互补掩盖）
 12. 声明面机器闸（--decl-gate；只抽面、不判 FAIL）
 13. 标题—目录—文件编号一致：H1「第N幕·第M子幕·」对目录 Mxx_、文件名 Mxx-yy（幕级件查幕号）
 14. 直角引号「」『』配对：左右计数相等、无未闭合、无孤儿收尾

退出码：0 ＝ 0 FAIL；1 ＝ 有 FAIL。
本脚本刻意不把被检字串按原样写进任何说明文本，避免自指命中。
"""
import re
import os
import sys
import collections

DASHDASH = "## 参考信息"
FAILS = []


def _is_bound(p):
    """合订本自动识别：文件名含「合订本」即启用（无需手动加 --bound）"""
    return "合订本" in os.path.basename(p)


IS_BOUND = False   # 运行时按目标文件判定（见 main）


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    global IS_BOUND
    IS_BOUND = _is_bound(path)
    min_hz = 8000
    ver = "v166"
    if "--min-hanzi" in sys.argv:
        min_hz = int(sys.argv[sys.argv.index("--min-hanzi") + 1])
    if "--ver" in sys.argv:
        ver = sys.argv[sys.argv.index("--ver") + 1]

    raw = open(path, "rb").read()
    t = raw.decode("utf-8")
    lines = t.split("\n")
    hz = lambda s: len(re.findall(r"[\u4e00-\u9fff]", s))

    def ok(cond):
        if not cond:
            FAILS.append(1)
        return "OK" if cond else "**FAIL**"

    print("文件:", path)
    print("字节(原始 rb):", len(raw))
    print("字符数:", len(t), "| 行数:", len(lines))
    print("CRLF:", raw.count(b"\r\n"), ok(raw.count(b"\r\n") == 0))
    print()

    print("--- 1. 四段式 ---")
    heads = ["【参考文献】", "【相关案例】", "【数据与政策来源】", "【说明】"]
    n4 = sum(1 for k in heads if k in t)
    for k in heads:
        print("  ", k, ok(k in t))
    print("   四段式:", n4, "/4", ok(n4 == 4))

    print("--- 2. 粗体成对 ---")
    tot = t.count("**")
    print("   成对记号总数:", tot, ok(tot % 2 == 0))
    if tot % 2:
        blk, start = [], 1
        for i, l in enumerate(lines):
            if l.strip() == "":
                if blk:
                    txt = "\n".join(blk)
                    if txt.count("**") % 2:
                        print("   !! 奇数段 起始行", start, "** 数", txt.count("**"))
                        for x in blk:
                            if "**" in x:
                                print("      ", x[:220])
                blk, start = [], i + 2
            else:
                blk.append(l)
        if blk and "\n".join(blk).count("**") % 2:
            print("   !! 末段奇数 起始行", start)

    print("--- 3. 起草痕迹 ---")
    # 自检表区块不计入（表内复述判据字串会造成自指假命中）：认「任何 # 开头且含『自检表』的标题行」，
    # 取最早一处截断。
    _mz = re.search(r"^#{1,6}[^\n]*自检表", t, re.M)
    _i = _mz.start() if _mz else -1
    _scan = t[:_i] if _i > 0 else t
    # 关键词精确化：内容用词「待办事项」「登记为待办」不算起草痕迹。
    bad = [("待办", r"(?<!登记为)待办(?!事项|项|清单)"), ("TODO", r"TODO"), ("FIXME", r"FIXME"),
           ("占位符", r"占位符"), ("XXX", r"XXX"), ("TBD", r"TBD"),
           ("（略）", r"（略）"), ("待补", r"待补"), ("此处略", r"此处略")]
    # 直角引号内的字串属被引内容，不是起草痕迹。
    _scan = re.sub(r"「[^「」]*」", "", _scan)
    hits = {k: len(re.findall(p, _scan)) for k, p in bad}
    hits = {k: v for k, v in hits.items() if v}
    print("   命中:", hits if hits else "无", ok(not hits))

    print("--- 5. 接口论口径 ---")
    print("   1.0–6.0:", t.count("1.0\u20136.0"), ok(t.count("1.0\u20136.0") > 0))
    print("   现行版本串", ver, ":", t.count(ver), ok(t.count(ver) > 0))
    stale = ["1.0\u20135.9", "1.0\u20135.10", "1.0\u20135.11"]
    for s in stale:
        c = t.count(s)
        print("   旧谱系段号", s, ":", c, "OK" if c == 0 else "须人工过目")
    # 已废概念词：不取「交汇点」等同形合法词。
    def _stale_concept(s):
        return re.search(r"(?<![交集汇])汇点", s) is not None
    if any(t.count(s) for s in stale) or _stale_concept(t):
        print("   !! 以下行含旧口径／已废概念，须逐行确认是否为禁用/历史声明句：")
        for l in lines:
            if any(s in l for s in stale) or _stale_concept(l):
                print("      ", l[:220])

    print("--- 6. 篇幅 ---")
    if DASHDASH in t:
        nref = t.count(DASHDASH)
        body = t.split(DASHDASH)[0]
        print("   '", DASHDASH, "' 出现次数:", nref,
              ok(nref == 1) if not (IS_BOUND or "--bound" in sys.argv)
              else "（合订本：各幕参考信息合计，判据不适用）")
    else:
        body = t
        print("   !! 未找到参考信息章标题（若为方案稿可忽略）")
    bh = hz(body)
    print("   正文汉字:", bh, ok(bh >= min_hz) if min_hz else "")
    print("   全文汉字:", hz(t))

    print("--- 7. 引文成对 ---")
    # 〔原文〕〔译文〕按精确串计数；【原文…】【译文…】按栏名前缀计数（语种写在栏名括号之内是合法写法），
    # 并排除体例说明行（含「栏在上」者，只描述体例、不是引文栏本身）。
    def _cnt(pref, skip_body):
        n = 0
        for l in t.split("\n"):
            if skip_body and "栏在上" in l:
                continue
            n += l.count(pref)
        return n
    for a, b, pref_mode in [("〔原文〕", "〔译文〕", False), ("【原文", "【译文", True)]:
        ca, cb = _cnt(a, pref_mode), _cnt(b, pref_mode)
        if ca or cb:
            print("  ", a, ca, "/", b, cb, ok(ca == cb))

    print("--- 8. 引号与换行 ---")
    print("   ASCII 双引号:", t.count('"'), ok(t.count('"') == 0))
    print("   ASCII 单引号:", t.count("'"), ok(t.count("'") == 0))
    lq, rq = t.count("\u201c"), t.count("\u201d")
    print("   弯双引号 左/右:", lq, "/", rq, ok(lq == rq))

    def paircheck(s, o, c_):
        """词内撇号直接跳过；其余按栈配对；栈空时的收尾符须紧跟拉丁字母（所有格／缩写）"""
        st, lok, lbad, badpos = 0, 0, 0, []
        L = len(s)
        for i, ch in enumerate(s):
            if ch == o:
                st += 1
            elif ch == c_:
                prev = s[i - 1] if i else ""
                nxt = s[i + 1] if i + 1 < L else ""
                if re.match(r"[A-Za-z]", prev) and re.match(r"[A-Za-z]", nxt):
                    continue                      # 词内撇号：don’t 之类
                if st:
                    st -= 1
                elif re.match(r"[A-Za-z]", prev) or re.match(r"[A-Za-z]", nxt):
                    lok += 1          # 词尾所有格 / 词首省略
                else:
                    lbad += 1         # 前非字母、后非字母 —— 硬孤
                    badpos.append(i)
        return st, lok, lbad, badpos

    for nm, o, c_ in [("弯单引号", "\u2018", "\u2019")]:
        st, lok, lbad, badpos = paircheck(t, o, c_)
        print("   %s: 未闭合 %d / 合法孤立撇号 %d / 硬孤立 %d" % (nm, st, lok, lbad),
              ok(st == 0 and lbad == 0))
        for i in badpos[:10]:
            print("      !! …" + t[max(0, i - 60):i + 60].replace("\n", " ") + "…")

    print("--- 13. 标题—目录—文件编号一致 ---")
    # 只在「H1 为第N幕·第M子幕式」且「文件名/目录为本工程部?_Mxx-yy 式」时比对；两不齐全则跳过（不判 FAIL）。
    _bname = os.path.basename(path)
    _dname = os.path.basename(os.path.dirname(os.path.abspath(path)))
    _md = re.match(r"^M(\d+)_", _dname)
    _mh = re.match(r"^# 第(\d+)幕·第(\d+)子幕·", lines[0] if lines else "")
    _mb = re.match(r"^部[^_]*_M(\d+)-(\d+)_", _bname)
    _mm = re.match(r"^部[^_]*_M(\d+)_幕级件\.md$", _bname)
    if _mh and _mb and _md:
        _hmu, _hmz = int(_mh.group(1)), int(_mh.group(2))
        _bmu, _bmz = int(_mb.group(1)), int(_mb.group(2))
        _dmu = int(_md.group(1))
        print("   H1 第%d幕·第%d子幕｜目录 M%02d｜文件 M%02d-%02d" % (_hmu, _hmz, _dmu, _bmu, _bmz))
        print("     幕号 H1=目录:", ok(_hmu == _dmu))
        print("     子幕号 H1=文件名:", ok(_bmz == _hmz))
        print("     幕号 文件名=目录:", ok(_bmu == _dmu))
    elif _mm and _md:
        _hm = re.match(r"^# [^·\n]*·第(\d+)幕·", lines[0] if lines else "")
        _dmu = int(_md.group(1))
        if _hm:
            print("   幕级件 H1 第%d幕｜目录 M%02d" % (int(_hm.group(1)), _dmu), ok(int(_hm.group(1)) == _dmu))
        else:
            print("   （幕级件标题非「部…·第N幕·」式，跳过）OK")
    else:
        print("   （标题／文件名／目录非本工程标准式样，跳过）OK")

    print("--- 14. 直角引号「」『』配对 ---")
    for _nm, _o, _c in [("「」", "\u300c", "\u300d"), ("『』", "\u300e", "\u300f")]:
        _co, _cc = t.count(_o), t.count(_c)
        if _co == 0 and _cc == 0:
            print("   %s: 0 / 0 OK" % _nm)
            continue
        _st, _orphan, _first = 0, 0, -1
        for _i, _ch in enumerate(t):
            if _ch == _o:
                _st += 1
            elif _ch == _c:
                if _st:
                    _st -= 1
                else:
                    _orphan += 1
                    if _first < 0:
                        _first = _i
        print("   %s 左/右: %d / %d ｜ 未闭合 %d ｜ 孤儿收尾 %d %s"
              % (_nm, _co, _cc, _st, _orphan, ok(_co == _cc and _st == 0 and _orphan == 0)))
        if _first >= 0:
            print("      !! 首个孤儿收尾近: …" + t[max(0, _first - 50):_first + 30].replace("\n", " ") + "…")

    print("--- 附：高频专名（供人工核对写法一致性）---")
    names = collections.Counter(re.findall(r"[\u4e00-\u9fff]{3,6}", t))
    for n, c in names.most_common(25):
        print("   ", n, c)
    check_item_count(t)
    check_bold_by_block(t)
    if "--decl-gate" in sys.argv:
        check_decl_gate(t)

    nf = len(FAILS)
    print()
    print("=== 结果:", "OK（0 FAIL）" if nf == 0 else "FAIL（%d 项）" % nf, "===")
    return 0 if nf == 0 else 1


def check_item_count(text):
    """把 ▸ 条目实读数与文件头／【说明】中的自报数比对。"""
    real = text.count("\u25b8 **")
    claims = set()
    for m in re.finditer(r"已入库\s*(\d+)\s*条", text):
        claims.add(int(m.group(1)))
    for m in re.finditer(r"\*\*(\d+)\s*/\s*20\s*条", text):
        claims.add(int(m.group(1)))
    for m in re.finditer(r"本卷(\d+)\s*条均已取得原文", text):
        claims.add(int(m.group(1)))
    print("--- 10. 条目数自报核对 ---")
    if real == 0:
        print("   （本篇为非条目型文档，如总目／方案稿，跳过）OK")
        return True
    bad = [c for c in claims if c != real]
    print("   ▸ 实读条目数:", real, "| 文内自报数:", sorted(claims) or "（未找到）")
    if bad:
        FAILS.append(1)
        print("   !! 自报数与实读不符:", bad, "(应为", real, ") **FAIL**")
        return False
    print("   一致 OK")
    return True


def check_bold_by_block(text):
    """段级粗体检查：全文奇偶可能被两处错位互补掩盖，必须逐段（按空行分段）检查。"""
    bad = [i for i, b in enumerate(text.split("\n\n")) if b.count("**") % 2 != 0]
    print("--- 11. 段级粗体检查 ---")
    if bad:
        FAILS.append(1)
        print("   !! 奇数段:", bad, "（全文奇偶可能被互补掩盖）**FAIL**")
        return False
    print("   全部段落偶数 OK")
    return True


def check_decl_gate(text):
    """声明面机器闸（--decl-gate 启用；默认不跑）
    做法：抽三类有明确被约束串的句式，把「声明」与「该串在其余正文的实见数」并置；
    声明句本身遮去后统计。本项只抽面、不判 FAIL。
    """
    print("--- 12. 声明面机器闸 ---")
    ban_pats = [
        r"不简作[「『]([^」』\n]{1,14})[」』]",
        r"不得(?:简作|写作|作|用)[「『]([^」』\n]{1,14})[」』]",
        r"禁用[「『]([^」』\n]{1,14})[」』]",
    ]
    must_pats = [
        r"(?:一律|均|统一)(?:写作|作)[「『]([^」』\n]{1,14})[」』]",
    ]
    hits = []          # (类型, 串, 声明次数)
    spans = []
    for p in ban_pats:
        for m in re.finditer(p, text):
            hits.append(("禁", m.group(1)))
            spans.append(m.span())
    for p in must_pats:
        for m in re.finditer(p, text):
            hits.append(("用", m.group(1)))
            spans.append(m.span())
    if not hits:
        print("   未抽到可机检的声明串（本件无边式「不简作／不得作／一律作」）OK")
        return True
    masked = list(text)
    for a, b in spans:
        for k in range(a, b):
            masked[k] = "\u0000"
    masked = "".join(masked)
    agg = {}
    for kind, s in hits:
        key = (kind, s)
        agg[key] = agg.get(key, 0) + 1
    need = 0
    print("   抽得 %d 串（本项只抽面，不判 FAIL）" % len(agg))
    for (kind, s), n in sorted(agg.items()):
        c = masked.count(s)
        if kind == "禁":
            flag = "OK" if c == 0 else "← 须核（声明禁此写法，正文另有 %d 次）" % c
        else:
            flag = "OK" if c else "← 须核（声明一律用此写法，正文实见 0 次）"
        if flag != "OK":
            need += 1
        print("      %s「%s」声明 %d 处｜其余正文实见 %d 次  %s" % (kind, s, n, c, flag))
    print("   须核 %d 条（本项不判 FAIL，人工过目即可）" % need)
    return True


if __name__ == "__main__":
    sys.exit(main())
