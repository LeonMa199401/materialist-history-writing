#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库门禁（触发冒烟）：对已落盘的子幕与幕级件逐一跑 check.py；任何一篇 FAIL 即非零退出。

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
SUB = BASE / "中国史写作" / "02_子幕正文"
MU = BASE / "中国史写作" / "03_幕级件"
VER = "v168"


def check_one(p, minz):
    r = subprocess.run([sys.executable, str(CHK), str(p), "--min-hanzi", str(minz), "--ver", VER],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in r.stdout.splitlines() if l.startswith("=== 结果")]
    return r.returncode, (tail[-1] if tail else "(无结果行)")


def main():
    n = 0
    fails = 0
    for d, minz in ((SUB, 8000), (MU, 0)):
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.md")):
            if p.name.lower() == "readme.md":
                continue
            code, tail = check_one(p, minz)
            n += 1
            print("%s  %s  %s" % ("OK  " if code == 0 else "FAIL", p.name, tail))
            if code != 0:
                fails += 1
    print("checked %d file(s), %d fail" % (n, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
