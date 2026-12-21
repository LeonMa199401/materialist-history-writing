#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读者区（与《操这个世界》同式布局）的索引与连载进度。

用法（cwd＝仓库根 唯物辩证法写史工程）：
    python _tools/reading_state.py --build-index   # 生成 data/index.json（部四 130 ＋ 部八 66 ＝ 196 条，静态）
    python _tools/reading_state.py --sync          # 读 GitHub 远端 main 树 → 重写 data/progress.json、PROGRESS.md、README.md 的连载进度块
    python _tools/reading_state.py --status        # 只看远端实况与本地索引差多少（不写文件）

约定：
  - 已上线 ＝ 远端 main 的 git 树里存在该条目的 path（articles/...）
  - README.md 里的进度块夹在 <!-- BEGIN PROGRESS --> 与 <!-- END PROGRESS --> 之间，--sync 只替换这两行标记之间的内容
  - data/index.json 是静态篇目表（196 条）；data/progress.json 是动态上线台账（updated / published[] / total）
"""
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = Path(__file__).resolve().parent          # _tools
WROOT = HERE.parent                              # 仓库根
DATA = WROOT / "data"
INDEX = DATA / "index.json"
PROGJSON = DATA / "progress.json"
PROGMD = WROOT / "PROGRESS.md"
README = WROOT / "README.md"
ART = WROOT / "articles"
CHINA = WROOT / "中国史写作"
ZB8 = CHINA / "01_子幕总表" / "部八_当代_56子幕.md"
BEGIN, END = "<!-- BEGIN PROGRESS -->", "<!-- END PROGRESS -->"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def hanzi(p):
    if not Path(p).exists():
        return 0
    t = Path(p).read_text(encoding="utf-8")
    return len(re.findall(r"[\u4e00-\u9fff]", t))


def gh_json(endpoint):
    r = run(["gh", "api", endpoint])
    if r.returncode != 0:
        raise RuntimeError("gh api %s -> %s" % (endpoint, r.stderr.strip()[:300]))
    return json.loads(r.stdout)


def owner_repo():
    url = run(["git", "-C", str(WROOT), "remote", "get-url", "origin"]).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        raise SystemExit("找不到 GitHub remote（origin）：%s" % url)
    return m.group(1), m.group(2)


def remote_tree():
    owner, repo = owner_repo()
    d = gh_json("repos/%s/%s/git/trees/main?recursive=1" % (owner, repo))
    if d.get("truncated"):
        raise SystemExit("远端 git 树被截断（truncated）")
    return {x["path"]: x for x in d.get("tree", []) if x.get("type") == "blob"}


# ---------------------------------------------------------------- index

def bu4_items():
    sys.path.insert(0, str(CHINA / "_progress"))
    import next_publish as NP  # noqa
    seq = NP.read_seq()
    out = []
    for it in seq:
        NP.fill_paths(it)
        p = Path(it["dst"])
        rel = p.relative_to(WROOT).as_posix()
        mu_code = it["mu"]
        mu_dir = next((d.name for d in sorted((ART / "部四_魏晋南北朝").glob(mu_code + "_*")) if d.is_dir()), mu_code)
        t = it["title"]
        if it["kind"] == "子幕":
            t = t.split("：")[0] if False else t
        out.append({
            "bu": "部四", "bu_name": "魏晋南北朝", "bu_dir": "部四_魏晋南北朝",
            "mu": mu_code, "mu_name": mu_dir.split("_", 1)[1] if "_" in mu_dir else mu_dir,
            "code": it["code"], "kind": it["kind"], "year": it["year"], "title": t,
            "yaohai": it["yaohai"], "path": rel, "han": hanzi(p),
        })
    return out


def bu8_items():
    rows = []
    txt = ZB8.read_text(encoding="utf-8")
    for l in txt.split("\n"):
        if re.match(r"^\| M\d\d-\d\d \|", l):
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) >= 4:
                rows.append({"code": c[0], "year": c[1], "title": c[2], "yaohai": c[3]})
    base = ART / "部八_当代"
    dirs = {}
    for d in sorted(p for p in base.iterdir() if p.is_dir() and re.match(r"M\d\d_", p.name)):
        dirs[d.name[:3]] = d
    out = []
    by_mu = {}
    for r in rows:
        by_mu.setdefault(r["code"][:3], []).append(r)
    for mu in sorted(dirs):
        d = dirs[mu]
        mu_name = d.name[4:]
        for r in sorted(by_mu.get(mu, []), key=lambda x: x["code"]):
            f = next((x for x in d.glob("部八_%s_*.md" % r["code"]) if "幕级件" not in x.name), None)
            if not f:
                continue
            p = f.relative_to(WROOT).as_posix()
            out.append({"bu": "部八", "bu_name": "当代", "bu_dir": "部八_当代",
                        "mu": mu, "mu_name": mu_name, "code": r["code"], "kind": "子幕",
                        "year": r["year"], "title": r["title"], "yaohai": r["yaohai"],
                        "path": p, "han": hanzi(f)})
        mf = d / ("部八_%s_幕级件.md" % mu)
        if mf.exists():
            p = mf.relative_to(WROOT).as_posix()
            out.append({"bu": "部八", "bu_name": "当代", "bu_dir": "部八_当代",
                        "mu": mu, "mu_name": mu_name, "code": mu, "kind": "幕级件",
                        "year": "", "title": "幕级件：" + mu_name, "yaohai": "",
                        "path": p, "han": hanzi(mf)})
    return out


def build_index():
    items = bu4_items() + bu8_items()
    doc = {"book": "唯物辩证史观写史 · 中国史", "generated": datetime.now().strftime("%Y-%m-%d"),
           "total": len(items),
           "counts": {"部四": sum(1 for x in items if x["bu"] == "部四"),
                      "部八": sum(1 for x in items if x["bu"] == "部八")},
           "items": items}
    DATA.mkdir(exist_ok=True)
    INDEX.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("INDEX written: %d items (%s)" % (len(items), doc["counts"]))
    return doc


def load_index():
    if not INDEX.exists():
        return build_index()
    return json.loads(INDEX.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- progress sync

def progress_block(doc, pub, today):
    total = doc["total"]
    c4 = sum(1 for x in pub if x["bu"] == "部四")
    c8 = sum(1 for x in pub if x["bu"] == "部八")
    t4 = doc["counts"]["部四"]
    t8 = doc["counts"]["部八"]
    lines = ["## 连载进度", "",
             "**已上线 %d / %d**（部四 魏晋南北朝 %d / %d ｜ 部八 当代 %d / %d）。每天 09:00 两部各推一件，按幕序走。"
             % (len(pub), total, c4, t4, c8, t8), ""]
    recent = pub[-14:][::-1]
    if recent:
        lines.append("| 日期 | 编号 | 篇目 | 部 · 幕 | 汉字 |")
        lines.append("|---|---|---|---|---:|")
        for x in recent:
            short = x["title"].replace("|", "／")
            lines.append("| %s | %s | [%s](%s) | %s %s · %s | %s |"
                         % (x.get("date") or "—", x["code"], short, x["path"], x["bu"], x["bu_name"],
                            x["mu_name"], format(x["han"], ",")))
    lines.append("")
    lines.append("最近 14 条列在上面；完整台账（196 条逐条日期）见 [PROGRESS.md](PROGRESS.md)，篇目索引见 [data/index.json](data/index.json)。")
    return "\n".join(lines) + "\n"


def progress_md(doc, pub, today):
    total = doc["total"]
    c4 = sum(1 for x in pub if x["bu"] == "部四")
    c8 = sum(1 for x in pub if x["bu"] == "部八")
    lines = ["# 每日连载台账", "",
             "更新时间：%s　｜　已上线 **%d / %d**（部四 %d / %d ｜ 部八 %d / %d）"
             % (today, len(pub), total, c4, doc["counts"]["部四"], c8, doc["counts"]["部八"]), "",
             "| 日期 | 部 | 编号 | 篇目 | 幕 | 汉字 |",
             "|---|---|---|---|---|---:|"]
    for x in pub:
        lines.append("| %s | %s | %s | [%s](%s) | %s %s | %s |"
                     % (x.get("date") or "—", x["bu"], x["code"], x["title"].replace("|", "／"),
                        x["path"], x["mu"], x["mu_name"], format(x["han"], ",")))
    lines.append("")
    return "\n".join(lines)


def sync(write=True):
    doc = load_index()
    tree = remote_tree()
    today = datetime.now().strftime("%Y-%m-%d")
    old = {}
    if PROGJSON.exists():
        try:
            old = {x["path"]: x for x in json.loads(PROGJSON.read_text(encoding="utf-8")).get("published", [])}
        except Exception:
            old = {}
    pub = []
    for x in doc["items"]:
        if x["path"] in tree:
            y = dict(x)
            y["date"] = (old.get(x["path"]) or {}).get("date") or "—"
            pub.append(y)
    # 新上线的（上一次 progress.json 里没有的）标今天
    for x in pub:
        if x["date"] == "—" and x["path"] not in old:
            x["date"] = today
    print("remote published: %d / %d (部四 %d/%d, 部八 %d/%d)" % (
        len(pub), doc["total"],
        sum(1 for x in pub if x["bu"] == "部四"), doc["counts"]["部四"],
        sum(1 for x in pub if x["bu"] == "部八"), doc["counts"]["部八"]))
    if not write:
        return pub
    DATA.mkdir(exist_ok=True)
    PROGJSON.write_text(json.dumps({
        "updated": today, "total": doc["total"],
        "published": [{"bu": x["bu"], "code": x["code"], "path": x["path"], "date": x["date"]} for x in pub],
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    PROGMD.write_text(progress_md(doc, pub, today), encoding="utf-8")
    if README.exists():
        t = README.read_text(encoding="utf-8")
        if BEGIN in t and END in t:
            a = t.index(BEGIN) + len(BEGIN)
            b = t.index(END)
            t2 = t[:a] + "\n" + progress_block(doc, pub, today) + "\n" + t[b:]
            README.write_text(t2, encoding="utf-8")
            print("README progress block updated")
        else:
            print("WARN: README 缺 <!-- BEGIN PROGRESS --> / <!-- END PROGRESS --> 标记，未改 README")
    print("wrote PROGRESS.md / data/progress.json")
    return pub


def main():
    args = sys.argv[1:]
    if "--build-index" in args:
        build_index()
        return 0
    if "--sync" in args:
        sync(write=True)
        return 0
    sync(write=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
