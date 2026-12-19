#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库门禁：对 唯物辩证法讲中国史-正文/ 下（部→幕 文件夹内）已落盘的每一篇（子幕＋幕级件）逐一跑 check.py；任何一篇 FAIL 即非零退出。

- 正文目录：仓库根 `唯物辩证法讲中国史-正文/部X_部名/MYY_幕名/`（2026-12-19 建骨架；各级 README.md 跳过）
- 门：子幕 `--min-hanzi 8000`；幕级件（文件名含「幕级件」）`--min-hanzi 0`
- 版本串：v168

用法：
    python _qc/run_all.py
CI：.github/workflows/qc.yml 在 push / PR 时调用。
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent                       # 仓库根（唯物辩证法写史工程/）
CHK = HERE / "check.py"
WEN = BASE / "唯物辩证法讲中国史-正文"
VER = "v168"


def check_one(p, minz):
    r = subprocess.run([sys.executable, str(CHK), str(p), "--min-hanzi", str(minz), "--ver", VER],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in r.stdout.splitlines() if l.startswith("=== 结果")]
    return r.returncode, (tail[-1] if tail else "(无结果行)")


def minz_of(p):
    return 0 if "幕级件" in p.stem else 8000


def main():
    n = 0
    fails = 0
    if WEN.is_dir():
        for p in sorted(WEN.rglob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            code, tail = check_one(p, minz_of(p))
            n += 1
            print("%s  %s  %s" % ("OK  " if code == 0 else "FAIL", p.relative_to(WEN).as_posix(), tail))
            if code != 0:
                fails += 1
    print("checked %d file(s), %d fail" % (n, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
