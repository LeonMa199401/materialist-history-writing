# -*- coding: utf-8 -*-
"""直引核对：段内 “…” 直引串去空白后须在对应取料包原文中出现（抓编引／记错字）
用法：python _check_quotes.py --dir <段目录>
"""
import io, os, re, sys, json
sys.stdout.reconfigure(encoding='utf-8')

BASE = r'D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化'


def norm(s):
    return re.sub(r'[\s，。、；：？！—…·（）《》〈〉「」『』“”\[\]〔〕,.;:?!()\-\u3000]+', '', s)


def main():
    d = sys.argv[sys.argv.index('--dir') + 1] if '--dir' in sys.argv else os.path.join(BASE, '段')
    files = sorted(f for f in os.listdir(d) if f.startswith('jx_') and f.endswith('.md'))
    total_q = 0; bad_all = []
    for f in files:
        sid = f[3:-3]
        seg = io.open(os.path.join(d, f), encoding='utf-8').read()
        pk = io.open(os.path.join(BASE, '取料包', '%s_取料.md' % sid), encoding='utf-8').read()
        npk = norm(pk)
        qs = re.findall(r'“([^”]{4,})”', seg)
        bad = []
        for q in qs:
            # 拆「／」或省略号分段核
            parts = [x for x in re.split(r'…+|……+', q) if len(norm(x)) >= 4]
            for part in parts:
                if norm(part) not in npk:
                    bad.append(part[:40])
        total_q += len(qs)
        if bad:
            bad_all.append((sid, len(bad), bad))
        print('%s：直引串 %d 条｜未在取料包逐字命中 %d %s' % (sid, len(qs), len(bad), ('→ ' + str(bad[:4])) if bad else ''))
    print('合计直引串 %d，未逐字命中篇 %d' % (total_q, len(bad_all)))


if __name__ == '__main__':
    main()
