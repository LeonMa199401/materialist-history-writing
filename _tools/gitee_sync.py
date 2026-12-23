#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 GitHub main 的已上线内容同步到 Gitee 镜像仓（增量：缺的补、变了的更新）。

用法:
    python _tools/gitee_sync.py            # 增量同步（幂等）
    python _tools/gitee_sync.py --dry-run  # 只列要同步的文件，不写
    python _tools/gitee_sync.py --limit 5  # 最多同步 5 个文件（调试用）

原理:
    - GitHub: `gh api repos/{GH_OWNER}/{GH_REPO}/git/trees/main?recursive=1` → 每个 blob 的 git sha
    - Gitee : `GET /repos/{GITEE_OWNER}/{GITEE_REPO}/git/trees/main?recursive=1` → 同一套 git sha（空仓视为空）
    - 对每个 GitHub blob：Gitee 没有 / sha 不同 → 取 GitHub blob（base64）→ Gitee contents POST/PUT
    - 只增改、不删除（GitHub 删文件的情况本工程不发生）；输出最后一行 JSON 供自动化读取
    - Gitee token 在 D:/WorkBuddy/网络互喷/_开源/.gitee_token（脚本自读，不打印、不改）
"""
import argparse
import base64
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GH_OWNER = "LeonMa199401"
GH_REPO = "materialist-history-writing"
GITEE_OWNER = "leonma19940126"
GITEE_REPO = "materialist-history-writing"
GITEE_API = "https://gitee.com/api/v5"
TOKEN_FILE = Path(r"D:/WorkBuddy/网络互喷/_开源/.gitee_token")
BRANCH = "main"
UA = {"User-Agent": "mhw-gitee-sync"}


def gitee_call(method, path, body=None, timeout=45):
    data = urllib.parse.urlencode(body).encode() if body else None
    req = urllib.request.Request(GITEE_API + path, data=data, method=method, headers=UA)
    if data:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(txt) if txt.strip() else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]


def gh_api(endpoint, timeout=120):
    p = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[:300])
    return json.loads(p.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    out = {"ok": False, "repo": "https://gitee.com/%s/%s" % (GITEE_OWNER, GITEE_REPO),
           "gh_files": 0, "gitee_files": 0, "added": [], "updated": [], "failed": [], "error": None}

    try:
        token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    except Exception as e:
        out["error"] = "token unreadable: %s" % e
        print(json.dumps(out, ensure_ascii=False))
        return

    # 1) GitHub 树（递归）
    try:
        gh_tree = gh_api(f"repos/{GH_OWNER}/{GH_REPO}/git/trees/{BRANCH}?recursive=1")
    except Exception as e:
        out["error"] = "gh tree failed: %s" % e
        print(json.dumps(out, ensure_ascii=False))
        return
    gh_blobs = {n["path"]: n["sha"] for n in gh_tree.get("tree", []) if n.get("type") == "blob"}
    out["gh_files"] = len(gh_blobs)

    # 2) Gitee 树（空仓/无 main 时视为空）
    st, d = gitee_call("GET", f"/repos/{GITEE_OWNER}/{GITEE_REPO}/git/trees/{BRANCH}?recursive=1&access_token={token}")
    gitee_blobs = {}
    if st == 200 and isinstance(d, dict):
        gitee_blobs = {n["path"]: n["sha"] for n in d.get("tree", []) if n.get("type") == "blob"}
    elif st not in (404, 409):
        # 其他错误不致命：当作空，靠逐个 PUT/POST 自愈
        pass
    out["gitee_files"] = len(gitee_blobs)

    # 3) 差异
    todo = [(p, s) for p, s in gh_blobs.items() if gitee_blobs.get(p) != s]
    if args.limit:
        todo = todo[: args.limit]
    if args.dry_run:
        out["todo"] = [p for p, _ in todo]
        out["ok"] = True
        print(json.dumps(out, ensure_ascii=False))
        return

    # 4) 同步：取 GitHub blob → 写 Gitee
    for path, sha in todo:
        try:
            blob = gh_api(f"repos/{GH_OWNER}/{GH_REPO}/git/blobs/{sha}")
            raw = base64.b64decode(blob["content"])
        except Exception as e:
            out["failed"].append("%s (gh blob: %s)" % (path, str(e)[:80]))
            continue
        q = urllib.parse.quote(path, safe="/")
        body = {"access_token": token, "content": base64.b64encode(raw).decode("ascii"),
                "message": "同步：%s（来自 GitHub main）" % path, "branch": BRANCH}
        cur = gitee_blobs.get(path)
        if cur:
            body["sha"] = cur
            st, d = gitee_call("PUT", f"/repos/{GITEE_OWNER}/{GITEE_REPO}/contents/{q}", body)
            bucket = "updated"
        else:
            st, d = gitee_call("POST", f"/repos/{GITEE_OWNER}/{GITEE_REPO}/contents/{q}", body)
            bucket = "added"
        if st in (200, 201):
            out[bucket].append(path)
        else:
            out["failed"].append("%s (HTTP %s %s)" % (path, st, str(d)[:120]))

    out["ok"] = len(out["failed"]) == 0
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
