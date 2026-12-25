# -*- coding: utf-8 -*-
"""把 b123 线的落盘实算进度回写进《部一_部二_部三_二期重拆_进度看板.html》。
用法: python _tools/kanban_b123.py [--dry]
数据源: D:/WorkBuddy/网络互喷/_b123_hook/_b123_loop.py 的 parse_table()/scan()（与 hook 判定同源）
改写项: ① const PROG 表 ② 顶部 stat 已成稿件数/% ③ 总进度 tag ④ 前置工序第 6 格
        ⑤ 页脚快照日期与「当前 N/342」 ⑥ 全部「待写」徽标由 JS 按 PROG 渲染（HTML 不再手写）
"""
import io, json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r"D:/WorkBuddy/网络互喷/_b123_hook")
import _b123_loop as L

HTML = os.path.join(ROOT, "部一_部二_部三_二期重拆_进度看板.html")


def compute():
    subs, mus, dsub, dmu, partial = L.scan()
    prog = {}
    for m in mus:
        k = m["bu"] + "|" + m["sid"]
        mine = [s for s in subs if s["bu"] == m["bu"] and s["mu"] == m["sid"]]
        tot = len(mine)
        mu_d = 1 if (m["bu"] + "_" + m["sid"]) in dmu else 0
        s_d = sum(1 for s in mine if (s["bu"] + "_" + s["sid"]) in dsub)
        prog[k] = [mu_d, s_d, tot]
    # 顺序：部一→部二→部三，幕序
    order = {"一": 0, "二": 1, "三": 2}
    prog = dict(sorted(prog.items(), key=lambda kv: (order.get(kv[0].split("|")[0], 9), kv[0])))
    return prog, subs, mus, dsub, dmu, partial


def main():
    dry = "--dry" in sys.argv
    prog, subs, mus, dsub, dmu, partial = compute()
    n_mu = sum(v[0] for v in prog.values())
    n_sub = sum(v[1] for v in prog.values())
    n_sub_all = sum(v[2] for v in prog.values())
    done = n_mu + n_sub
    total = len(mus) + n_sub_all
    pct = done / total * 100 if total else 0

    # 当前幕 / 下一件
    cur = None
    for m in mus:
        k = m["bu"] + "|" + m["sid"]
        v = prog[k]
        if not v[0] or v[1] < v[2]:
            cur = (m, v)
            break
    # 已全幕齐的最后几幕（用于 tag 文案）
    full_mus = [k for k, v in prog.items() if v[0] == 1 and v[1] == v[2]]
    last_full = full_mus[-1].replace("|", " ") if full_mus else "—"
    if cur:
        m, v = cur
        cur_txt = "部%s %s（%s）" % (m["bu"], m["sid"], L.safe_title(m["title"]) if hasattr(L, "safe_title") else m["title"])
        if v[0] == 0:
            cur_state = "幕级件待写"
        elif v[1] < v[2]:
            cur_state = "已落幕级件，子幕 %d/%d" % (v[1], v[2])
        else:
            cur_state = "本幕齐"
    else:
        cur_txt, cur_state = "全部完成", "342/342"

    s = io.open(HTML, encoding="utf-8").read()
    orig = s

    # ① PROG
    prog_js = "const PROG = " + json.dumps(prog, ensure_ascii=False, separators=(",", ":")) + ";"
    s2, n = re.subn(r"^const PROG = .*$", lambda _m: prog_js, s, count=1, flags=re.M)
    if n != 1:
        print("[ERR] 未找到 const PROG 行（应为 1 行）"); sys.exit(2)
    s = s2

    # ② 顶部 stat
    s2, n = re.subn(r'<div class="v">\d+ <small>/ 342</small></div><div class="k">已成稿件数（[\d.]+%）</div>',
                    lambda _m: '<div class="v">%d <small>/ 342</small></div><div class="k">已成稿件数（%.1f%%）</div>' % (done, pct),
                    s, count=1)
    if n != 1: print("[WARN] stat 项未命中")
    s = s2

    # ③ 总进度 tag
    tag = "按件数：295 子幕 ＋ 47 幕级件；当前 %d 件落盘（幕级件 %d ＋ 子幕 %d；上一全幕齐 %s；在写 %s · %s）" % (
        done, n_mu, n_sub, last_full, cur_txt, cur_state)
    s2, n = re.subn(r'(<div class="sec-h"><h2>总进度</h2><span class="tag">)[^<]*(</span></div>)',
                    lambda _m: _m.group(1) + tag + _m.group(2), s, count=1)
    if n != 1: print("[WARN] 总进度 tag 未命中")
    s = s2

    # ④ STEPS[6]
    step6 = '["6","写 342 件（幕级件先→子代理写子幕）","%s","%d/%d（%.1f%%）：幕级件 %d/47、子幕 %d/%d；在写 %s · %s"]' % (
        "run" if done < total else "done", done, total, pct, n_mu, n_sub, n_sub_all, cur_txt.replace("（", " ").replace("）", ""), cur_state)
    s2, n = re.subn(r'^ \["6",.*$', lambda _m: " " + step6, s, count=1, flags=re.M)
    if n != 1: print("[WARN] STEPS[6] 未命中")
    s = s2

    # ⑤ 页脚快照
    today = datetime.date.today().isoformat()
    s2, n = re.subn(r"数据快照：[\d\-]+｜", lambda _m: "数据快照：%s｜" % today, s, count=1)
    if n != 1: print("[WARN] 快照日期未命中")
    s = s2
    s2, n = re.subn(r"正文进度按落盘实算（当前 [\d]+/342）", lambda _m: "正文进度按落盘实算（当前 %d/342）" % done, s, count=1)
    if n != 1: print("[WARN] 页脚 当前 N/342 未命中")
    s = s2
    s2, n = re.subn(r"注：本看板为静态骨架版；[^<]*",
                    lambda _m: "注：进度数由 <code>_tools/kanban_b123.py</code> 按落盘实算回写（与 b123 hook 判定同源）；每写完一批，重跑一次本脚本即可刷新。",
                    s, count=1)
    s = s2

    print("实算：%d/%d（%.1f%%） 幕级件 %d/47 ｜ 子幕 %d/%d ｜ 在写 %s · %s" % (done, total, pct, n_mu, n_sub, n_sub_all, cur_txt, cur_state))
    if dry:
        print("[dry] 不写盘"); return
    if s != orig:
        io.open(HTML, "w", encoding="utf-8", newline="\n").write(s)
        print("已回写：", HTML)
    else:
        print("无变化")


if __name__ == "__main__":
    main()
