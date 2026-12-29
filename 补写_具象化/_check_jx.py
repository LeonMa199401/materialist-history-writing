# -*- coding: utf-8 -*-
"""具象化补写段自检器（硬断言）"""
import io, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')


def hz(s):
    return sum(1 for c in s if '\u4e00' <= c <= '\u9fff')


def check_file(p):
    t = io.open(p, encoding='utf-8').read().strip()
    errs = []
    h2 = re.findall(r'(?m)^##\s+(.+)$', t)
    if len(h2) != 1 or not h2[0].startswith('具象化讲解'):
        errs.append('必须恰有 1 个 ## 标题且以「具象化讲解」开头（现 %s）' % h2[:3])
    if not t.startswith('## 具象化讲解'):
        errs.append('首行必须是 ## 具象化讲解 标题，前面不得有其他内容')
    h3 = re.findall(r'(?m)^###\s+(.+)$', t)
    if not (4 <= len(h3) <= 5):
        errs.append('### 小节数须 4—5（现 %d）' % len(h3))
    n = hz(t)
    if not (2300 <= n <= 2600):
        errs.append('汉字数须 2300—2600（现 %d）' % n)
    if '"' in t:
        errs.append('含 ASCII 双引号 %d 个' % t.count('"'))
    for a, b, nm in (('「', '」', '「」'), ('『', '』', '『』'), ('“', '”', '“”')):
        if t.count(a) != t.count(b):
            errs.append('%s 不成对（%d/%d）' % (nm, t.count(a), t.count(b)))
    for bad in ('老郭', '道长'):
        if bad in t:
            errs.append('含禁用词 %s' % bad)
    vs = re.findall(r'v\d{3}', t)
    if vs:
        errs.append('含版本串字样 %s' % vs)
    soft = []
    for l in t.split('\n'):
        if '“' in l and '”' in l and '《' not in l and '〔' not in l and '（' not in l:
            soft.append(l[:40])
    # 直引与数字出处核对（对 jx_<id>.md 命名自动查对应取料包）
    bn = os.path.basename(p)
    mfn = re.match(r'^jx_(\d+-\d+-\d+)\.md$', bn)
    if mfn:
        hdir = os.path.join(os.path.dirname(os.path.abspath(p)), '..')
        pkp = None
        for _sub in ('取料包', '取料包_all'):
            _c = os.path.normpath(os.path.join(hdir, _sub, mfn.group(1) + '_取料.md'))
            if os.path.exists(_c):
                pkp = _c
                break
        if not pkp:
            errs.append('找不到对应取料包（直引与数字核对无法执行）：%s' % mfn.group(1))
        else:
            pk = io.open(pkp, encoding='utf-8').read()
            def _nrm(s):
                return re.sub(r'[\s，。、；：？！—…·（）《》〈〉「」『』“”\[\]〔〕,.;:?!()\-\u3000*`_]+', '', s)
            npk = _nrm(pk)
            for q in re.findall(r'“([^”]{4,})”', t):
                for part in [x for x in re.split(r'…+|……+', q) if len(_nrm(x)) >= 4]:
                    if _nrm(part) not in npk:
                        errs.append('直引未在原文取料包逐字命中：%r' % part[:30])
            for nn in set(re.findall(r'\d{3,}', t)):
                if nn not in pk:
                    errs.append('数字在取料包未出现：%s' % nn)
    return {'file': os.path.basename(p), 'hz': n, 'h3': len(h3), 'err': errs, 'soft_quote': soft}


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--dir':
        d = args[1]
        files = sorted(os.path.join(d, f) for f in os.listdir(d) if f.startswith('jx_') and f.endswith('.md'))
    else:
        files = args
    ok = 0
    for p in files:
        r = check_file(p)
        if not r['err']:
            ok += 1
            print('[PASS] %s 汉字%d 节%d 软提示%d' % (r['file'], r['hz'], r['h3'], len(r['soft_quote'])))
        else:
            print('[FAIL] %s 汉字%d 节%d → %s' % (r['file'], r['hz'], r['h3'], r['err']))
            for s in r['soft_quote'][:2]:
                print('       软提示(引号出处):', s)
    print('通过 %d／%d' % (ok, len(files)))
    sys.exit(0 if ok == len(files) else 1)
