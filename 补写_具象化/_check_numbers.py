# -*- coding: utf-8 -*-
"""数字核对：段内 ≥3 位的阿拉伯数字须在该篇取料包出现（抓自造数目字）"""
import io, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
BASE = r'D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化'
d = os.path.join(BASE, '段')
for f in sorted(os.listdir(d)):
    if not (f.startswith('jx_') and f.endswith('.md')):
        continue
    sid = f[3:-3]
    seg = io.open(os.path.join(d, f), encoding='utf-8').read()
    pk = io.open(os.path.join(BASE, '取料包', '%s_取料.md' % sid), encoding='utf-8').read()
    ns = set(re.findall(r'\d{3,}', seg))
    miss = [n for n in sorted(ns) if n not in pk]
    print('%s：≥3位数字 %d 个｜取料包未出现 %s' % (sid, len(ns), miss if miss else '0'))
pk7 = io.open(os.path.join(BASE, '取料包', '7-3-1_取料.md'), encoding='utf-8').read()
for kw in ('杀叔', '毋使', '不忍', '加刃'):
    for m in re.finditer(kw, pk7):
        print('  [7-3-1 取料包]', kw, '→', repr(pk7[max(0, m.start() - 20):m.end() + 25]))
        break
