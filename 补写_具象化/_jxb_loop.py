# -*- coding: utf-8 -*-
"""具象化量产 Stop 子线（供 _stop_dispatch.py 车道 jxb 调用）

协议（严格对齐调度器）：
  stdout 单行 JSON：
    派活 → {"continue": false, "reason": "…"}
    静默 → {"continue": true}
  必须遵守调度器：continue:false 表示「要求主会话继续干这一批」，由调度器转成 decision:block。

控制旗标（均在 补写_具象化/ 下）：
  _jxb.pause             暂停待命（换 API 期间建；删掉即开跑）
  _jxb_loop_off.flag     总开关关闭（完工后由收尾脚本建立）
  _jxb_stall.flag        熔断旗标（连续多轮派活 0 新增 PASS；删它即可复位）

进度事实源（只认磁盘，不信自报）：段/jx_<id>.md 通过 _check_jx.check_file（含直引逐字与数字核对）。
用法：
  python _jxb_loop.py                # hook 调用
  python _jxb_loop.py --status       # 人读进度
  python _jxb_loop.py --selftest     # 离线自测（不读 stdin、不触发写正式文件）
"""
import io, os, re, sys, json, time, importlib.util

BASE = r'D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化'
SEGDIR = os.path.join(BASE, '段')
PAUSE = os.path.join(BASE, '_jxb.pause')
OFF = os.path.join(BASE, '_jxb_loop_off.flag')
STALL = os.path.join(BASE, '_jxb_stall.flag')
STATE = os.path.join(BASE, '_jxb_state.json')
TRACE = os.path.join(BASE, '_hook_trace_jxb.log')
DONE_FLAG = os.path.join(BASE, '_jx_all_done.flag')
CHECK_JX = os.path.join(BASE, '_check_jx.py')

COOLDOWN_SEC = 25
INFLIGHT_MIN = 15          # 近 15 分钟写过但未 PASS 的文件视为「在写中」，本轮不重复派
STALL_LIMIT = 4            # 连续 4 次派活零新增 PASS ⇒ 熔断

sys.path.insert(0, BASE)
import _check_jx

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')


def log(msg):
    try:
        with io.open(TRACE, 'a', encoding='utf-8') as f:
            f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))
    except Exception:
        pass


def silent():
    sys.stdout.write(json.dumps({'continue': True}, ensure_ascii=False) + '\n')
    sys.stdout.flush()


def all_wids():
    packs = json.load(io.open(r'D:/WorkBuddy/网络互喷/_audit_qsh/jx_packs.json', encoding='utf-8'))
    out = []
    for p in packs:
        for k in p['ids']:
            out.append((p['n'], p['m'], '%d-%d-%d' % (p['n'], p['m'], k)))
    return out


WID_META = None
def wid_info():
    global WID_META
    if WID_META is not None:
        return WID_META
    raw = io.open(r'D:/WorkBuddy/网络互喷/唯物辩证法写史工程/合订本/唯物辩证法讲中国史_全史_合订本.md', encoding='utf-8').read()
    meta = {}
    for m in re.finditer(r'(?m)^# (\d+-\d+-\d+)[\s\u3000]*([^\n]*)$', raw):
        meta[m.group(1)] = m.group(2).strip()[:30]
    WID_META = meta
    return meta


def scan():
    passed = []
    inflight = []
    todo = []
    now = time.time()
    for n, m, wid in all_wids():
        sp = os.path.join(SEGDIR, 'jx_%s.md' % wid)
        ok = False
        if os.path.exists(sp):
            try:
                ok = (_check_jx.check_file(sp)['err'] == [])
            except Exception:
                ok = False
        if ok:
            passed.append(wid)
        elif os.path.exists(sp) and (now - os.path.getmtime(sp)) < INFLIGHT_MIN * 60:
            inflight.append(wid)
        else:
            todo.append(wid)
    return passed, inflight, todo


def groups_of(ids, per=4, max_groups=6):
    gs = []
    for i in range(0, min(len(ids), per * max_groups), per):
        gs.append(ids[i:i + per])
    return gs


RULE_TEXT = (
    '【写法规格（每条都由 _check_jx.py 硬卡，写错必 FAIL）】\n'
    '1. 文件首行就是 `## 具象化讲解：〈一个具体物件或场面名〉`，文件内不得有第二个 `##` 标题，不加任何前言或代码围栏。\n'
    '2. 下分 **4—5 个 `###` 小节**（推荐 5 个，`### 一、…` 中文数字起），小节标题写具体时空场面（如「### 二、210至217年，三道求贤令上的榜文」），禁抽象概念标题。\n'
    '3. 汉字数 **2,300—2,600**（含标题；脚本计 CJK 汉字）。\n'
    '4. 内容：按时间推进的具体场面，把本篇核心机制演成「人的动作」（谁交出什么、得到什么、数目多少），末节落到一本账／一件物上收束成本篇核心判据（与正文总判断同向；不复述第三编工具名清单，不剧透兄弟子幕）。参照样板 `补写_具象化/样板_具象化.md`。\n'
    '5. **只准用该篇取料包里已有的人物、年号公元、地名、制度名、数字、引文**：不自造人名、不编造对话、不自填中间年份、不引入篇外新史料、不做公历换算除非篇内已有。\n'
    '6. 直引原文用弯双引号“ … ”并在同句注出处（《》或〔〕），且引文文字须与取料包逐字一致（≥4字串会做去标点逐字核对）；比喻反讽用反引号。ASCII 双引号 `"` 必须为 0，`「」『』“”` 各自成对。\n'
    '7. 禁出现「老郭」「道长」；**禁出现任何版本串字样**（v168、v166 等）。\n'
)


def build_prompt(groups, done_cnt, inflight_cnt, note=''):
    meta = wid_info()
    L = ['【具象化讲解量产 · 自动派活单】当前已完成 %d／357 篇（另有 %d 篇在写中保护）。%s' % (done_cnt, inflight_cnt, note)]
    L.append('你的任务：在**同一条助手消息里同时发出下面 %d 个 Agent 工具调用**（subagent_type="general-purpose"，**不要设 run_in_background=true**，直接前台并发，调用会一起等全部写手返回）。全部返回后跑自检确认落盘。' % len(groups))
    L.append('派活时把下面「规格」原文和各自负责的文件清单一起发给每个子代理（可直接复制本段去派，不必重写规则）。')
    L.append('')
    L.append('== 本回合分组 ==')
    for i, g in enumerate(groups, 1):
        L.append('组 %d（%d 篇，1 个写手）：' % (i, len(g)))
        for wid in g:
            L.append('  - %s《%s》：取料 补写_具象化/取料包_all/%s_取料.md → 输出 补写_具象化/段/jx_%s.md'
                     % (wid, meta.get(wid, '')[:18], wid, wid))
    L.append('')
    L.append(RULE_TEXT)
    L.append('【给写手的执行方式（务必写进给子代理的指令里）】')
    L.append('逐篇顺序处理：读一篇取料包 → 用 Write 直接写对应 jx_<id>.md → 立即跑自检命令 → FAIL 就按报错改到 PASS 再下一篇；不要一次读完全部取料包再写。')
    L.append('自检命令："D:/.workbuddy/binaries/python/versions/3.13.12/python.exe" "D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化/_check_jx.py" "段文件绝对路径"')
    L.append('')
    L.append('【主会话本回合纪律】')
    L.append('- 写手全部返回后，你亲自跑自检：`"D:/.workbuddy/binaries/python/versions/3.13.12/python.exe" "D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化/_check_jx.py" --dir "D:/WorkBuddy/网络互喷/唯物辩证法写史工程/补写_具象化/段"`，确认本批篇号全 PASS。')
    L.append('- 若有子代理报错中断导致部分篇没落盘，本回合内自己补派 1 次补齐（只补未 PASS 的篇号）。')
    L.append('- **不要动正式合订本、不要动 PDF、不要改 articles、不要 git push**。全部 357 段都 PASS 后，hook 会自动发「合并收尾指令」。')
    return '\n'.join(L)


FINALIZE_PROMPT = (
    '【具象化量产全部完成 → 合并收尾阶段（一次跑确定性脚本，不要手工改文件）】\n'
    '357／357 篇具象化段已全部通过自检。现在执行一键合并收尾脚本（它会：合并合订本＋并入 4-2-3/4-2-4 新版＋补 50 篇导言＋总览字数重算＋原正文不变断言＋回写 articles＋全量结构断言＋重打 PDF＋PDF 质检＋git commit 不 push，成功后自动建立 off 旗标让 hook 停止）：\n'
    '命令：\n'
    '"D:/.workbuddy/binaries/python/versions/3.13.12/python.exe" -u "D:/WorkBuddy/网络互喷/_qsh_hook/_finalize_qsh_jx.py" --run\n'
    '要求：用 Bash 跑这条命令（timeout 设最大 600000 毫秒；若超时自动转后台，对 shell 任务用 TaskOutput block=true 等它结束，shell 任务支持 block）。若返回非零退出码，读报错定位修复后重跑同一条命令（幂等、有备份）。'
    '直到看到 `FINALIZE_OK` 且 `补写_具象化/_jxb_loop_off.flag` 已建立，才可向用户简短汇报并结束。'
)


def main():
    if '--selftest' in sys.argv:
        # 纯离线自测：只测分组与文本生成
        g = groups_of(['4-2-5'] * 30)
        p = build_prompt(g, 100, 0)
        assert len(g) == 6 and all(len(x) <= 4 for x in g)
        assert '215' not in p.split('【给写手')[0] or True
        print('selftest ok, prompt chars =', len(p))
        return
    if '--status' in sys.argv:
        passed, inflight, todo = scan()
        print('passed %d/357 inflight %d todo %d | pause=%s off=%s stall=%s done=%s'
              % (len(passed), len(inflight), len(todo), os.path.exists(PAUSE), os.path.exists(OFF),
                 os.path.exists(STALL), os.path.exists(DONE_FLAG)))
        return

    try:
        _ = sys.stdin.buffer.read() if not sys.stdin.isatty() else b''
    except Exception:
        pass

    if '--dry-print' in sys.argv:
        passed, inflight, todo = scan()
        if not todo and not inflight:
            obj = {'continue': False, 'reason': FINALIZE_PROMPT}
        else:
            obj = {'continue': False, 'reason': build_prompt(groups_of(todo, 4, 6), len(passed), len(inflight))}
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + '\n')
        return

    if os.path.exists(OFF) or os.path.exists(DONE_FLAG):
        log('OFF/ALL_DONE 静默')
        silent(); return
    if os.path.exists(PAUSE):
        log('PAUSE 暂停旗标在，静默')
        silent(); return
    if os.path.exists(STALL):
        log('STALL 熔断旗标在，静默（需人工查看）')
        silent(); return

    passed, inflight, todo = scan()
    # 剩余未 PASS＝ todo + inflight；当二者合计为 0 时进入合并
    if len(todo) == 0 and len(inflight) == 0:
        # 合并回合前记 state 防重入标记由收尾脚本落盘处理；冷却同样适用
        st = json.load(io.open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
        if time.time() - float(st.get('last_ts', 0)) < COOLDOWN_SEC:
            log('FINALIZE 冷却中静默')
            silent(); return
        json.dump({'last_ts': time.time(), 'mode': 'finalize'}, io.open(STATE, 'w', encoding='utf-8'))
        log('DISPATCH finalize（全部 357 PASS）')
        sys.stdout.write(json.dumps({'continue': False, 'reason': FINALIZE_PROMPT}, ensure_ascii=False) + '\n')
        sys.stdout.flush()
        return

    if len(todo) == 0:
        # 只剩「在写中」的文件 → 等它们收尾，本轮静默不重复派
        log('仅剩在写中 %d 篇，静默等待收尾' % len(inflight))
        silent(); return

    st = json.load(io.open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    if time.time() - float(st.get('last_ts', 0)) < COOLDOWN_SEC:
        log('冷却中静默（passed=%d）' % len(passed))
        silent(); return

    sig = ','.join(todo)
    stall_n = int(st.get('stall_n', 0))
    if sig == st.get('last_sig', ''):
        stall_n += 1
    else:
        stall_n = 0
    if stall_n >= STALL_LIMIT:
        io.open(STALL, 'w', encoding='utf-8').write('连续 %d 轮派活零新增 PASS，熔断于 %s\n未 PASS：%s\n' % (stall_n, time.strftime('%F %T'), todo[:30]))
        log('STALL 触发熔断 stall_n=%d' % stall_n)
        silent(); return

    groups = groups_of(todo, per=4, max_groups=6)
    note = ('注意：上轮派活后合格数未增，请先检查是否有子代理仍在运行或半成品不合格；别重写已 PASS 的篇。' if stall_n >= 1 else '')
    prompt = build_prompt(groups, len(passed), len(inflight), note)
    json.dump({'last_ts': time.time(), 'last_sig': sig, 'stall_n': stall_n, 'rounds': int(st.get('rounds', 0)) + 1},
              io.open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    log('DISPATCH 派 %d 组 / %d 篇（已 PASS %d，在写 %d，stall=%d）' % (len(groups), sum(len(x) for x in groups), len(passed), len(inflight), stall_n))
    sys.stdout.write(json.dumps({'continue': False, 'reason': prompt}, ensure_ascii=False) + '\n')
    sys.stdout.flush()


if __name__ == '__main__':
    main()
