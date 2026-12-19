#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本仓库已跟踪文件经 GitHub REST API 推成一次提交（单父提交）。

为什么不用 git push：本机到 github.com:443 的 HTTPS 时通时不通（connection reset），
而 api.github.com 经 gh CLI 稳定可用。

前置：`gh auth login`（scopes 含 repo）；本地已 `git add -A && git commit -m ...`。
用法（在本仓库根目录）：
    python _tools/push_api.py                 # 用最近一次 commit 的说明
    python _tools/push_api.py "说明文字"        # 指定说明
"""
import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def gh(method, endpoint, payload=None):
    cmd = ["gh", "api", "--method", method, endpoint]
    if payload is not None:
        f = Path(tempfile.gettempdir()) / "gh_body_tmp.json"
        f.write_bytes(json.dumps(payload, ensure_ascii=True).encode("utf-8"))
        cmd += ["--input", str(f)]
    r = run(cmd)
    if r.returncode != 0:
        raise RuntimeError("%s %s -> %s" % (method, endpoint, r.stderr[:600]))
    out = r.stdout.strip()
    return json.loads(out) if out else None


def b64(b):
    return base64.b64encode(b).decode("ascii")


def main():
    url = run(["git", "-C", str(ROOT), "remote", "get-url", "origin"]).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        print("找不到 GitHub remote（origin）：", url)
        return 2
    owner, repo = m.group(1), m.group(2)

    message = sys.argv[1] if len(sys.argv) > 1 else \
        run(["git", "-C", str(ROOT), "log", "-1", "--pretty=%B"]).stdout.strip()
    if not message:
        message = "update"

    raw = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout
    files = [p.decode("utf-8") for p in raw.split(b"\0") if p]
    if not files:
        print("没有已跟踪文件")
        return 2

    # 暂缓清单：部八逐日上线期间，整树推送跳过《中国史写作/_progress/部八上线暂缓清单.txt》里的路径，
    # 免得把本地已完稿、但还没到日子的部八件一次带上 GitHub（由 next_publish_babu.py 每日单件推送）。
    hold = ROOT / "中国史写作" / "_progress" / "部八上线暂缓清单.txt"
    if hold.exists():
        held = {l.strip() for l in hold.read_text(encoding="utf-8").splitlines()
                if l.strip() and not l.startswith("#")}
        skipped = [p for p in files if p in held]
        files = [p for p in files if p not in held]
        if skipped:
            print("暂缓 %d 件（见 中国史写作/_progress/部八上线暂缓清单.txt）" % len(skipped))

    r = run(["gh", "api", "repos/%s/%s/git/ref/heads/main" % (owner, repo)])
    if r.returncode != 0:
        readme = ROOT / "README.md"
        gh("PUT", "repos/%s/%s/contents/README.md" % (owner, repo),
           {"message": message, "content": b64(readme.read_bytes()), "branch": "main"})
    head = gh("GET", "repos/%s/%s/git/ref/heads/main" % (owner, repo))["object"]["sha"]

    tree = []
    for path in files:
        blob = gh("POST", "repos/%s/%s/git/blobs" % (owner, repo),
                  {"content": b64((ROOT / path).read_bytes()), "encoding": "base64"})
        tree.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    t = gh("POST", "repos/%s/%s/git/trees" % (owner, repo), {"tree": tree})
    c = gh("POST", "repos/%s/%s/git/commits" % (owner, repo),
           {"message": message, "tree": t["sha"], "parents": [head]})
    gh("PATCH", "repos/%s/%s/git/refs/heads/main" % (owner, repo), {"sha": c["sha"]})
    print("pushed %s/%s | commit %s | files %d" % (owner, repo, c["sha"], len(tree)))
    print("https://github.com/%s/%s" % (owner, repo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
