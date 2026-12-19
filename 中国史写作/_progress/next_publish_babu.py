#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部八（当代 · 57 子幕 ＋ 9 幕级件 ＝ 66 件）GitHub 上线（每日一件）：进度、下一件、单件推送。

用法（cwd＝仓库根 唯物辩证法写史工程）：
    python 中国史写作/_progress/next_publish_babu.py              # 只读：JSON（进度＋下一件）
    python 中国史写作/_progress/next_publish_babu.py --sync       # 只读远端，重写进度 md 与暂缓清单
    python 中国史写作/_progress/next_publish_babu.py --rehearse   # 彩排：建 blob/tree/commit，但不移动 main
    python 中国史写作/_progress/next_publish_babu.py --publish    # 正式：把 next 一件推上 GitHub main，再写进度
    python 中国史写作/_progress/next_publish_babu.py --verify <本地稿路径>

规则：
  顺序   ＝ 幕目录 M01…M09；每幕先子幕（Mxx-01…），子幕齐后接幕级件（部八_Mxx_幕级件.md）
  已上线 ＝ GitHub main 的 git 树里存在 `唯物辩证法讲中国史-正文/部八_当代/<幕>/<件>.md`（以远端实况为唯一真相）
  推送   ＝ GitHub Git Data API：以远端现有树为 base_tree，只加这一件成新 commit 并快进 main。
           （不整树覆盖：本地 66 件早已全部完稿并提交，整树推送会把未到期件一次带上去。）
  暂缓   ＝ 每次 --publish 成功后按远端实况重写《部八上线暂缓清单.txt》；
           _tools/push_api.py（整树推送）会跳过清单里的路径——未上线条目、以及部八 README（待全部上线后才放出）。
"""
import base64
import datetime
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = Path(__file__).resolve().parent          # 中国史写作/_progress
CHINA = HERE.parent                              # 中国史写作
WROOT = CHINA.parent                             # 唯物辩证法写史工程
OUT_DIR = WROOT / "唯物辩证法讲中国史-正文" / "部八_当代"
PROG = HERE / "部八上线进度.md"
HOLD = HERE / "部八上线暂缓清单.txt"
CHK = WROOT / "_qc" / "check.py"
REPO_PREFIX = "唯物辩证法讲中国史-正文/部八_当代/"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def gh(method, endpoint, payload=None):
    cmd = ["gh", "api", "--method", method, endpoint]
    if payload is not None:
        f = Path(tempfile.gettempdir()) / "gh_body_babu.json"
        f.write_bytes(json.dumps(payload, ensure_ascii=True).encode("utf-8"))
        cmd += ["--input", str(f)]
    r = run(cmd)
    if r.returncode != 0:
        raise RuntimeError("%s %s -> %s" % (method, endpoint, r.stderr.strip()[:600]))
    out = r.stdout.strip()
    return json.loads(out) if out else None


def owner_repo():
    url = run(["git", "-C", str(WROOT), "remote", "get-url", "origin"]).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        raise SystemExit("找不到 GitHub remote（origin）：%s" % url)
    return m.group(1), m.group(2)


def b64(b):
    return base64.b64encode(b).decode("ascii")


def local_items():
    """本地 66 件，按「幕 → 子幕序 → 幕级件」排好。"""
    items = []
    for d in sorted(p for p in OUT_DIR.iterdir() if p.is_dir() and re.match(r"M\d\d_", p.name)):
        mu_code = d.name[:3]                 # M01
        mu_name = d.name[4:]                 # 建国与巩固
        subs, mu = [], None
        for f in sorted(d.glob("*.md")):
            if f.name == "README.md":
                continue
            m = re.match(r"部八_(M\d\d)-(\d\d)_(.+)\.md$", f.name)
            rp = REPO_PREFIX + d.name + "/" + f.name
            if m:
                subs.append((int(m.group(2)), dict(
                    kind="子幕", code="%s-%s" % (m.group(1), m.group(2)), title=m.group(3),
                    mu=d.name, mu_code=mu_code, file=f.name, repo_path=rp,
                    min_hanzi=8000)))
            elif f.name == "部八_%s_幕级件.md" % mu_code:
                mu = dict(kind="幕级件", code=mu_code, title=mu_name,
                          mu=d.name, mu_code=mu_code, file=f.name, repo_path=rp,
                          min_hanzi=0)
        subs.sort(key=lambda x: x[0])
        seq = [x[1] for x in subs] + ([mu] if mu else [])
        for it in seq:
            h1 = (WROOT / it["repo_path"]).read_text(encoding="utf-8").split("\n")[0].lstrip("# ").strip()
            it["h1"] = h1
            items.append(it)
    return items


def remote_state():
    owner, repo = owner_repo()
    d = gh("GET", "repos/%s/%s/git/trees/main?recursive=1" % (owner, repo))
    if d.get("truncated"):
        raise SystemExit("远端 git 树被截断（truncated）")
    tree = {x["path"]: x for x in d.get("tree", []) if x.get("type") == "blob"}
    return owner, repo, tree


def snapshot():
    owner, repo, tree = remote_state()
    items = local_items()
    pub = [it for it in items if it["repo_path"] in tree]
    nxt = next((it for it in items if it["repo_path"] not in tree), None)
    return owner, repo, tree, items, pub, nxt


def readme_paths(items):
    dirs = sorted({it["mu"] for it in items})
    return [REPO_PREFIX + "README.md"] + [REPO_PREFIX + d + "/README.md" for d in dirs]


def hold_list(items, tree, nxt):
    held = [it["repo_path"] for it in items if it["repo_path"] not in tree]
    if nxt is not None:
        held += readme_paths(items)
    return held


def write_state(owner, repo, tree, items, pub, nxt):
    today = datetime.date.today().isoformat()
    held = hold_list(items, tree, nxt)
    L = ["# 部八上线暂缓清单（自动生成：中国史写作/_progress/next_publish_babu.py）",
         "# 作用：整树推送（_tools/push_api.py）跳过本清单列出的路径，避免把尚未到期的部八件一次带上 GitHub。",
         "# 刷新：每次 --publish 成功后按远端实况重写；全部上线后只剩注释行（＝不再暂缓）。",
         "# 生成：%s ｜ 暂缓 %d 项" % (today, len(held))] + held
    HOLD.write_bytes(("\n".join(L) + "\n").encode("utf-8"))

    subs = [it for it in items if it["kind"] == "子幕"]
    mus = [it for it in items if it["kind"] == "幕级件"]
    ps = sum(1 for it in subs if it["repo_path"] in tree)
    pm = sum(1 for it in mus if it["repo_path"] in tree)
    P = ["# 部八 当代 · GitHub 上线进度（自动生成）\n",
         "> 生成：%s｜命令：`python 中国史写作/_progress/next_publish_babu.py --publish`\n" % today,
         "- 已上线 **%d / %d**（子幕 %d / %d ｜ 幕级件 %d / %d）" % (len(pub), len(items), ps, len(subs), pm, len(mus))]
    if nxt:
        P.append("- **下一件**：`%s`（%s · %s · %s）" % (nxt["file"], nxt["kind"], nxt["code"], nxt["title"]))
        P.append("  - 远端路径：`%s`" % nxt["repo_path"])
        P.append("  - 本地稿：`%s`" % nxt["repo_path"])
        eta = (datetime.date.today() + datetime.timedelta(days=len(items) - len(pub))).isoformat()
        P.append("- 剩余 **%d** 件；按每日一件，预计 **%s** 全部上线。" % (len(items) - len(pub), eta))
    else:
        P.append("- 全部 %d 件已上线（部八 收官）。" % len(items))
    PROG.write_bytes(("\n".join(P) + "\n").encode("utf-8"))
    return held


def verify(p):
    p = Path(p)
    if not p.is_absolute():
        p = (WROOT / p).resolve()
    min_h = 0 if "幕级件" in p.name else 8000
    r = subprocess.run([sys.executable, str(CHK), str(p), "--min-hanzi", str(min_h), "--ver", "v168"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in r.stdout.splitlines() if l.startswith("=== 结果")]
    print(tail[-1] if tail else "(no check result)")
    ok = r.returncode == 0
    print("VERIFY:", "OK" if ok else "FAIL")
    return 0 if ok else 1


def main():
    args = sys.argv[1:]
    if args and args[0] == "--verify":
        return verify(args[1])

    if "--publish" in args or "--rehearse" in args:
        last = None
        for attempt in range(1, 4):
            try:
                owner, repo, tree, items, pub, nxt = snapshot()
                if nxt is None:
                    write_state(owner, repo, tree, items, pub, nxt)
                    print("ALL PUBLISHED %d/%d" % (len(pub), len(items)))
                    return 0
                head = gh("GET", "repos/%s/%s/git/ref/heads/main" % (owner, repo))["object"]["sha"]
                base_tree = gh("GET", "repos/%s/%s/git/commits/%s" % (owner, repo, head))["tree"]["sha"]
                content = (WROOT / nxt["repo_path"]).read_bytes()
                blob = gh("POST", "repos/%s/%s/git/blobs" % (owner, repo),
                          {"content": b64(content), "encoding": "base64"})
                t = gh("POST", "repos/%s/%s/git/trees" % (owner, repo),
                       {"base_tree": base_tree, "tree": [{"path": nxt["repo_path"], "mode": "100644",
                                                          "type": "blob", "sha": blob["sha"]}]})
                if nxt["kind"] == "幕级件":
                    msg = "部八 %s 幕级件 上线：%s" % (nxt["code"], nxt["title"])
                else:
                    msg = "部八 %s 上线：%s" % (nxt["code"], nxt["title"])
                c = gh("POST", "repos/%s/%s/git/commits" % (owner, repo),
                       {"message": msg, "tree": t["sha"], "parents": [head]})
                if "--rehearse" in args:
                    print("REHEARSED %s | %s | 新 commit %s（main 未动，仍为 %s）| 文件 %d 字节"
                          % (nxt["code"], msg, c["sha"][:10], head[:10], len(content)))
                    return 0
                gh("PATCH", "repos/%s/%s/git/refs/heads/main" % (owner, repo), {"sha": c["sha"]})
                owner, repo, tree2, items, pub2, nxt2 = snapshot()
                write_state(owner, repo, tree2, items, pub2, nxt2)
                print("PUBLISHED %s | %s | commit %s | progress %d/%d | remaining %d"
                      % (nxt["code"], nxt["title"], c["sha"][:10], len(pub2), len(items), len(items) - len(pub2)))
                if nxt2:
                    print("NEXT %s (%s)" % (nxt2["code"], nxt2["title"]))
                else:
                    print("NEXT (done)")
                return 0
            except Exception as e:  # noqa
                last = e
                print("RETRY %d/3: %s" % (attempt, str(e)[:240]), file=sys.stderr)
                time.sleep(2)
        print("PUBLISH FAIL:", last)
        return 1

    owner, repo, tree, items, pub, nxt = snapshot()
    if "--sync" in args:
        write_state(owner, repo, tree, items, pub, nxt)
    out = {"date": datetime.date.today().isoformat(), "published": len(pub), "total": len(items),
           "remaining": len(items) - len(pub), "next": None}
    if nxt is None:
        out["next"] = {"done": True}
    else:
        out["next"] = {"done": False, "kind": nxt["kind"], "code": nxt["code"], "title": nxt["title"],
                       "mu": nxt["mu"], "file": nxt["file"], "repo_path": nxt["repo_path"],
                       "local_path": str(WROOT / nxt["repo_path"]), "min_hanzi": nxt["min_hanzi"],
                       "h1": nxt["h1"]}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
