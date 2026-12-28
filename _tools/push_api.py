#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本仓库已跟踪文件经 GitHub REST API 推成一次提交（单父提交）。

为什么不用 git push：本机到 github.com:443 的 HTTPS 时通时不通（connection reset），
而 api.github.com 经 gh CLI 稳定可用。

前置：`gh auth login`（scopes 含 repo）；本地已 `git add -A && git commit -m ...`。
用法（在本仓库根目录）：
    python _tools/push_api.py                 # 用最近一次 commit 的说明
    python _tools/push_api.py "说明文字"        # 指定说明

★ 2026-12-29 改造（增量）：原版每次把全部文件重传一遍 blob 再一次性建全量树，
  633 个文件时耗时约 20 分钟，且 git/trees 单次 600+ 条目偶发 422「request timed out」。
  现改为：读远端 main 现有树 → 只上传新增／改动的 blob → 以 base_tree 增量建树
  （删除项 sha=null）；若增量建树仍失败，退回自底向上按目录分块建树。
  暂缓规则（部八上线暂缓清单.txt ／ 暂缓上线_目录.txt）不变。
"""
import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER = REPO = None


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


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def apply_hold(files):
    """整树推送前的暂缓过滤 → (剩余 files, 说明行列表)。

    两类暂缓（都是「跳过不推」，防止本地已落盘、但还没到公开时点的件被整树带上 GitHub）：
    1. 精确路径：`中国史写作/_progress/部八上线暂缓清单.txt`（next_publish_babu.py 每次 --publish 重写）
    2. 目录前缀：`中国史写作/_progress/暂缓上线_目录.txt`（手工维护；一行一个前缀，如 `articles/部五_隋唐五代/`）
       —— 2026-12-25 加：部五/部六「只写不推」阶段，整目录暂缓；上线时删对应行即可。
    """
    prog = ROOT / "中国史写作" / "_progress"
    notes = []
    # 逐日上线暂缓清单（部八、部四等，每个文件都是一行一个仓库相对路径）
    for hold in sorted(prog.glob("*上线暂缓清单.txt")):
        held = {l.strip() for l in hold.read_text(encoding="utf-8").splitlines()
                if l.strip() and not l.startswith("#")}
        n = sum(1 for p in files if p in held)
        files = [p for p in files if p not in held]
        if n:
            notes.append("暂缓 %d 件（见 中国史写作/_progress/%s）" % (n, hold.name))
    dhold = prog / "暂缓上线_目录.txt"
    if dhold.exists():
        prefs = [l.strip().replace("\\", "/") for l in dhold.read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]
        prefs = [x if x.endswith("/") else x + "/" for x in prefs]
        n = sum(1 for p in files if any(p.replace("\\", "/").startswith(x) for x in prefs))
        files = [p for p in files if not any(p.replace("\\", "/").startswith(x) for x in prefs)]
        if n:
            notes.append("暂缓目录 %d 件（见 中国史写作/_progress/暂缓上线_目录.txt）" % n)
    return files, notes


def create_tree(entries, base_tree=None):
    payload = {"tree": entries}
    if base_tree:
        payload["base_tree"] = base_tree
    last = None
    for i in range(3):
        try:
            return gh("POST", "repos/%s/%s/git/trees" % (OWNER, REPO), payload)
        except RuntimeError as e:
            last = e
            print("  tree POST 失败（第 %d 次）：%s" % (i + 1, str(e)[:160]))
    raise last


def create_tree_chunked(shas):
    """自底向上按目录分块建树（兜底：单次建树请求过大被 422 时用）。"""
    def build(prefix):
        files_here, dirs_here = [], set()
        for p in shas:
            if not p.startswith(prefix):
                continue
            rest = p[len(prefix):]
            if "/" in rest:
                dirs_here.add(rest.split("/", 1)[0])
            else:
                files_here.append(rest)
        ents = [{"path": f, "mode": "100644", "type": "blob", "sha": shas[prefix + f]}
                for f in sorted(files_here)]
        for d in sorted(dirs_here):
            ents.append({"path": d, "mode": "040000", "type": "tree",
                         "sha": build(prefix + d + "/")})
        return create_tree(ents)["sha"]
    return build("")


def main():
    global OWNER, REPO
    url = run(["git", "-C", str(ROOT), "remote", "get-url", "origin"]).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        print("找不到 GitHub remote（origin）：", url)
        return 2
    owner, repo = m.group(1), m.group(2)
    OWNER, REPO = owner, repo

    message = sys.argv[1] if len(sys.argv) > 1 else \
        run(["git", "-C", str(ROOT), "log", "-1", "--pretty=%B"]).stdout.strip()
    if not message:
        message = "update"

    raw = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout
    files = [p.decode("utf-8") for p in raw.split(b"\0") if p]
    if not files:
        print("没有已跟踪文件")
        return 2

    # 暂缓过滤（部八逐日上线清单 ＋ 部四逐日上线清单 ＋ 目录前缀暂缓）：整树推送跳过这些路径
    all_tracked = list(files)
    files, notes = apply_hold(files)
    held_set = set(all_tracked) - set(files)
    for n in notes:
        print(n)
    if not files:
        print("过滤后无可推送文件")
        return 2

    r = run(["gh", "api", "repos/%s/%s/git/ref/heads/main" % (owner, repo)])
    if r.returncode != 0:
        readme = ROOT / "README.md"
        gh("PUT", "repos/%s/%s/contents/README.md" % (owner, repo),
           {"message": message, "content": b64(readme.read_bytes()), "branch": "main"})
    head = gh("GET", "repos/%s/%s/git/ref/heads/main" % (owner, repo))["object"]["sha"]
    base_commit = gh("GET", "repos/%s/%s/git/commits/%s" % (owner, repo, head))
    base_tree = base_commit["tree"]["sha"]
    rt = gh("GET", "repos/%s/%s/git/trees/%s?recursive=1" % (owner, repo, base_tree))
    remote = {e["path"]: e["sha"] for e in rt["tree"] if e["type"] == "blob"}

    local = {}
    for path in files:
        local[path] = blob_sha((ROOT / path).read_bytes())

    changed = [p for p in files if remote.get(p) != local[p]]
    # 暂缓项只是「本轮不动」，绝不因被过滤而当成删除（否则会把远端已上线的暂缓目录文件删掉）
    deleted = [p for p in remote if p not in local and p not in held_set]
    if not changed and not deleted:
        print("无改动（远端 main 树已与本地跟踪文件一致）｜files %d" % len(files))
        return 0

    entries = []
    for path in changed:
        blob = gh("POST", "repos/%s/%s/git/blobs" % (owner, repo),
                  {"content": b64((ROOT / path).read_bytes()), "encoding": "base64"})
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
    for path in deleted:
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": None})

    try:
        t = create_tree(entries, base_tree=base_tree)
        tree_sha = t["sha"]
    except RuntimeError:
        print("增量建树失败，退回分块全量建树")
        tree_sha = create_tree_chunked(local)

    c = gh("POST", "repos/%s/%s/git/commits" % (owner, repo),
           {"message": message, "tree": tree_sha, "parents": [head]})
    gh("PATCH", "repos/%s/%s/git/refs/heads/main" % (owner, repo), {"sha": c["sha"]})
    print("pushed %s/%s | commit %s | files %d（改动 %d／删除 %d）" % (
        owner, repo, c["sha"], len(files), len(changed), len(deleted)))
    print("https://github.com/%s/%s" % (owner, repo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
