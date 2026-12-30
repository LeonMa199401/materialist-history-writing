#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部四（魏晋南北朝 · 13 工程：117 子幕 ＋ 13 幕级件 ＝ 130 件）GitHub 上线：进度、下一件、单篇质检。

用法（cwd＝仓库根，或 中国史写作/）：
    python 中国史写作/_progress/next_publish.py            # JSON：下一件 + 进度
    python 中国史写作/_progress/next_publish.py --write    # 另写 中国史写作/_progress/部四上线进度.md
    python 中国史写作/_progress/next_publish.py --verify <上线稿路径>
    python 中国史写作/_progress/next_publish.py --materialize [Mxx] [--out <路径>]
        # 幕级件专用：按固定规则生成上线稿（H1 改写、v166→v168、缺「参考信息」章者补《部四幕级件_参考信息补/Mxx.md》）

规则：
  顺序   = 逐幕：先该幕幕级件（01_幕级件/Mxx_*.md，幕之母本，先行），再该幕子幕（13 工程 01_子幕总表_117子幕.md 行序）
  已上线 = GitHub 远端 main 树里存在 articles/部四_魏晋南北朝/MYY_<幕名>/部四_<code>_<short>.md
           或 …/部四_Mxx_幕级件.md（2026-12-29 改：以远端为准，不看本地文件是否存在）
  暂缓   = 每次运行重写《部四上线暂缓清单.txt》（未出现在远端的部四正文），供 push_api.py 整树推送时跳过
  源稿   = 分幕深析层/13_魏晋南北朝工程/02_子幕正文/<M01_01_...>.md（子幕）
           分幕深析层/13_魏晋南北朝工程/01_幕级件/M01_汉末州郡化.md（幕级件）
"""
import datetime
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent          # 中国史写作/_progress
CHINA = HERE.parent                              # 中国史写作
WROOT = CHINA.parent                             # 唯物辩证法写史工程
WS = WROOT.parent                                # 网络互喷
SRC_DIR = WS / "分幕深析层" / "13_魏晋南北朝工程" / "02_子幕正文"
MU_SRC_DIR = WS / "分幕深析层" / "13_魏晋南北朝工程" / "01_幕级件"
ZB = WS / "分幕深析层" / "13_魏晋南北朝工程" / "01_子幕总表_117子幕.md"
OUT_DIR = WROOT / "articles"       # 仓库根 articles（部 → 幕 两层文件夹）
BU_DIR = OUT_DIR / "部四_魏晋南北朝"
PROG = HERE / "部四上线进度.md"
HOLD = HERE / "部四上线暂缓清单.txt"
REF_SUPP = HERE / "部四幕级件_参考信息补"        # M12.md / M13.md：体例变例的幕级件补「参考信息」章用
CHK = WROOT / "_qc" / "check.py"
BAD = ("\u8001\u90ed", "\u9053\u957f", "民间讲者", "星雨", "锐哥", "面包人", "皮卡玖", "sswww", "风起地")  # 前两项为原稿两处个人称谓（转义写出，公开仓库不显式出现）


def read_zb():
    t = ZB.read_bytes().decode("utf-8")
    rows = []
    for l in t.split("\n"):
        if l.startswith("| M") and l.count("|") == 5:
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) == 4 and "-" in c[0]:
                rows.append({"code": c[0], "year": c[1], "title": c[2], "yaohai": c[3]})
    return rows


def src_of(code):
    pat = code.replace("-", "_") + "_*.md"
    m = sorted(SRC_DIR.glob(pat))
    return m[0] if m else None


def mu_src_of(mu):
    m = sorted(MU_SRC_DIR.glob(mu + "_*.md"))
    return m[0] if m else None


def short_of(src):
    stem = src.stem                      # M01_01_太平道与黄巾
    parts = stem.split("_", 2)
    return parts[2] if len(parts) == 3 else stem


def mu_dir_of(code):
    """该件所在幕的文件夹（M01_汉末州郡化 之类）。"""
    mu = code.split("-")[0]
    cands = sorted(BU_DIR.glob(mu + "_*"))
    if not cands:
        raise SystemExit("找不到幕文件夹：%s/%s_*（先跑 中国史写作/_build_structure.py）" % (BU_DIR, mu))
    return cands[0]


def year_of_mu(src):
    if not src:
        return ""
    h = src.read_bytes().decode("utf-8").split("\n")[0]
    m = re.search(r"（([0-9]+—[0-9]+)）", h)
    return m.group(1) if m else ""


def read_seq():
    """130 件：逐幕 幕级件（幕之母本，先行）→ 子幕（按总表行序）。"""
    rows = read_zb()
    seq = []
    seen = set()
    for r in rows:
        mu = r["code"].split("-")[0]
        if mu not in seen:
            seen.add(mu)
            ms = mu_src_of(mu)
            mud = mu_dir_of(mu)
            seq.append(dict(kind="幕级件", code=mu, year=year_of_mu(ms), title=mud.name[4:],
                            yaohai="", mu=mu))
        seq.append(dict(kind="子幕", code=r["code"], year=r["year"], title=r["title"],
                        yaohai=r["yaohai"], mu=mu))
    return seq


def gh(method, endpoint):
    last = None
    for _ in range(3):
        r = subprocess.run(["gh", "api", "--method", method, endpoint],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return json.loads(r.stdout) if r.stdout.strip() else None
        last = r.stderr.strip()[:300]
        time.sleep(2)
    raise RuntimeError("gh api %s %s 失败：%s" % (method, endpoint, last))


def remote_tree_paths():
    """远端 GitHub main 树里的 blob 路径集合（「已上线」的唯一判据）。"""
    url = subprocess.run(["git", "-C", str(WROOT), "remote", "get-url", "origin"],
                         capture_output=True, text=True, encoding="utf-8").stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        raise SystemExit("找不到 GitHub remote（origin）：%s" % url)
    d = gh("GET", "repos/%s/%s/git/trees/main?recursive=1" % (m.group(1), m.group(2)))
    if d.get("truncated"):
        raise SystemExit("远端 git 树被截断（truncated）")
    return {x["path"] for x in d.get("tree", []) if x.get("type") == "blob"}


def write_hold(seq, tree, extra_ok=()):
    """写部四上线暂缓清单：所有尚未出现在远端 main 树上的部四正文，整树推送一律跳过。
    extra_ok：本次已质检通过、正要随本轮推送上线的 repo_path（--write 时放行，勿把新篇自己挡住）。"""
    extra_ok = set(extra_ok)
    held = [it["repo_path"] for it in seq if it["repo_path"] not in tree and it["repo_path"] not in extra_ok]
    L = ["# 部四上线暂缓清单（自动生成：中国史写作/_progress/next_publish.py）",
         "# 作用：整树推送（_tools/push_api.py）跳过本清单列出的路径，避免把本地已生成但尚未到期的部四件一次推上 GitHub。",
         "# 判据：远端 GitHub main 树里是否已有该文件（不是本地文件是否存在）。",
         "# 生成：%s ｜ 暂缓 %d 篇" % (datetime.date.today().isoformat(), len(held))] + held
    HOLD.write_bytes(("\n".join(L) + "\n").encode("utf-8"))


def fill_paths(it):
    dst_dir = mu_dir_of(it["code"])
    if it["kind"] == "幕级件":
        s = mu_src_of(it["code"])
        it["src"] = str(s) if s else ""
        it["short"] = "幕级件"
        it["dst"] = str(dst_dir / ("部四_%s_幕级件.md" % it["code"]))
    else:
        s = src_of(it["code"])
        it["src"] = str(s) if s else ""
        it["short"] = short_of(s) if s else it["title"]
        it["dst"] = str(dst_dir / ("部四_%s_%s.md" % (it["code"], it["short"])))
    return it


def scan():
    """已上线 = 远端 GitHub main 树里已有该件（2026-12-29 改：不再看本地文件是否存在，
    否则本地一次生成全部 130 篇源稿后会被误判为「已全部上线」，导致停推）。"""
    seq = read_seq()
    for it in seq:
        fill_paths(it)
        it["repo_path"] = Path(it["dst"]).relative_to(WROOT).as_posix()
    tree = remote_tree_paths()
    pub = [it for it in seq if it["repo_path"] in tree]
    nxt = next((it for it in seq if it["repo_path"] not in tree), None)
    return seq, pub, nxt, tree


def materialize(code=None, out=None):
    """幕级件上线稿：优先以仓库根 articles 本地现稿为底（保留已补「## 导言」等修订）；
    本地缺稿才回退 13 工程源稿。只改 H1 归一与 v166→v168、缺参考信息则补；一律 LF 写盘。"""
    seq, pub, nxt, tree = scan()
    write_hold(seq, tree)
    if code is None:
        if not nxt or nxt["kind"] != "幕级件":
            raise SystemExit("--materialize 只做幕级件；当前下一件不是幕级件（%s）" % (nxt["kind"] if nxt else "done"))
        it = nxt
    else:
        cand = [x for x in seq if x["kind"] == "幕级件" and x["code"] == code]
        if not cand:
            raise SystemExit("找不到幕级件：%s" % code)
        it = fill_paths(dict(cand[0]))
    dst = Path(out) if out else Path(it["dst"])
    local = Path(it["dst"])
    if local.exists():
        t = local.read_bytes().decode("utf-8").replace("\r\n", "\n")
        base = "本地现稿（保留导言）"
    else:
        src = Path(it["src"])
        t = src.read_bytes().decode("utf-8").replace("\r\n", "\n")
        base = "13 工程源稿"
    lines = t.split("\n")
    m = re.match(r"^# 第(\d+)幕·(.+)：幕导言与幕级横剖\s*$", lines[0])
    if m:
        lines[0] = "# 部四·第%s幕·%s：幕级件" % (m.group(1), m.group(2))
    t = "\n".join(lines).replace("v166", "v168")
    if "## 参考信息" not in t:
        add = REF_SUPP / (it["code"] + ".md")
        if not add.exists():
            raise SystemExit("源稿缺「参考信息」章，且没有补件：%s" % add)
        t = t.rstrip("\n") + "\n\n" + add.read_bytes().decode("utf-8").strip() + "\n"
    t = t.replace("\r\n", "\n")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(t.encode("utf-8"))
    print("MATERIALIZED %s | %s | %d 字节 | 底本：%s | 导言：%s" % (
        it["code"], dst, len(t.encode("utf-8")), base, ("有" if "## 导言" in t else "无")))
    return dst


def verify(p):
    p = Path(p)
    mu = "幕级件" in p.name
    ok = True
    r = subprocess.run([sys.executable, str(CHK), str(p), "--min-hanzi", "0" if mu else "8000", "--ver", "v168"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in r.stdout.splitlines() if l.startswith("=== 结果")]
    print("check.py:", tail[-1] if tail else "(no result)")
    if r.returncode != 0:
        ok = False
    t = p.read_bytes().decode("utf-8")

    bad = [w for w in BAD if w in t]
    print("私人称谓残留:", bad if bad else "无")
    if bad:
        ok = False

    if mu:
        need = ["## 参考信息", "【参考文献】", "【相关案例】", "【数据与政策来源】", "【说明】"]  # M12／M13 为体例变例，无「## 导言」节，故不列
        miss = [x for x in need if x not in t]
        print("幕级件（不写编年、无具象化讲解，不查具象化）｜必备区块缺项:", miss if miss else "无")
        if miss:
            ok = False
    else:
        m = re.search(r"^## 具象化讲解[^\n]*$", t, re.M)
        i0 = t.find("## 第〇步")
        if not m:
            print("FAIL: 缺少 `## 具象化讲解` 一节")
            ok = False
        elif not (i0 > m.start()):
            print("FAIL: `## 具象化讲解` 不在 `## 第〇步` 之前")
            ok = False
        else:
            sec = t[m.start():i0]
            n = len(re.findall(r"[\u4e00-\u9fff]", sec))
            print("具象化讲解: 位置 OK（第〇步之前）｜ 汉字 %d（要求 2,300—5,000）" % n)
            if not (2300 <= n <= 5000):
                ok = False
        if len(re.findall(r"^## 具象化讲解", t, re.M)) != 1:
            print("FAIL: `## 具象化讲解` 标题数 ≠ 1")
            ok = False
        need = ["## 第〇步", "## 导言", "## 第一编", "## 第二编", "## 第三编",
                "## 参考信息", "【参考文献】", "【相关案例】", "【数据与政策来源】", "【说明】"]
        miss = [x for x in need if x not in t]
        print("必备区块缺项:", miss if miss else "无")
        if miss:
            ok = False

    print("VERIFY:", "OK" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--verify" in sys.argv:
        return verify(sys.argv[sys.argv.index("--verify") + 1])

    if "--materialize" in sys.argv:
        code = None
        i = sys.argv.index("--materialize")
        if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("--"):
            code = sys.argv[i + 1]
        out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
        materialize(code, out)
        return 0

    seq, pub, nxt, tree = scan()
    write_hold(seq, tree)
    out = {"date": datetime.date.today().isoformat(), "total": len(seq), "published": len(pub),
           "next": nxt if nxt else {"done": True}}
    print(json.dumps(out, ensure_ascii=False, indent=1))

    if "--write" in sys.argv:
        write_hold(seq, tree, extra_ok={nxt["repo_path"]} if nxt else ())
        nsub = len([x for x in seq if x["kind"] == "子幕"])
        nmu = len(seq) - nsub
        psub = len([x for x in pub if x["kind"] == "子幕"])
        pmu = len(pub) - psub
        L = ["# 部四 魏晋南北朝 · GitHub 上线进度（自动生成）\n",
             "> 生成：%s｜命令：`python 中国史写作/_progress/next_publish.py --write`\n" % out["date"],
             "- 已上线 **%d / %d**（子幕 %d / %d ｜ 幕级件 %d / %d）" % (len(pub), len(seq), psub, nsub, pmu, nmu)]
        if nxt:
            nm = ("部四_%s_%s.md" % (nxt["code"], nxt["short"])) if nxt["kind"] == "子幕" else ("部四_%s_幕级件.md" % nxt["code"])
            L.append("- **下一件**：`%s`（%s · %s · %s）" % (nm, nxt["kind"], nxt["code"], nxt["title"]))
            L.append("  - 源稿：`%s`" % nxt["src"])
            L.append("  - 上线稿：`%s`" % nxt["dst"])
        else:
            L.append("- 全部 %d 件已上线（117 子幕＋13 幕级件）。" % len(seq))
        PROG.write_bytes(("\n".join(L) + "\n").encode("utf-8"))
        print("已写", PROG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
