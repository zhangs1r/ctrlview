#!/usr/bin/env python3
"""批量准备原文：下载 PDF（arXiv 直连 + %PDF- 魔数校验）→ MinerU 解析成 document.md。

精读契约第二节的硬前提落成一步可重复的命令，避免每篇各写一遍容易出错的下载/解析代码。

用法:
  python pipeline/prep_papers.py <repo> <arxiv-id> [<arxiv-id> ...] [--workers 3] [--force]

产物:
  data/.work/<id>/paper.pdf      原文 PDF（校验过魔数）
  data/.work/<id>/md/document.md MinerU 解析出的 Markdown（写作唯一依据）
  data/.work/<id>/md/*.jpg|png   从 PDF 抽出的图（MinerU 平铺在输出目录）
  data/.work/prep_status.json    每篇的状态，便于下一轮直接复用
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
FETCH = os.path.join(HOME, ".dsh", "skills", "paper-download", "scripts", "fetch_paper.py")
MINERU = os.path.join(HOME, ".agents", "skills", "mineru-pdf-reader", "scripts", "convert_pdf.py")
MAGIC = b"%PDF"


def ensure_token():
    """MinerU 的 token 只在用户变量里，dsh 进程读不到，从注册表回填。"""
    if os.environ.get("MINERU_API_TOKEN"):
        return True
    try:
        import winreg
    except ImportError:
        return False
    for root, path in ((winreg.HKEY_CURRENT_USER, r"Environment"),
                       (winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(root, path) as k:
                val, _ = winreg.QueryValueEx(k, "MINERU_API_TOKEN")
                if val:
                    os.environ["MINERU_API_TOKEN"] = val
                    return True
        except OSError:
            continue
    return False


def pdf_ok(path):
    try:
        with open(path, "rb") as f:
            head = f.read(4)
        return head == MAGIC and os.path.getsize(path) > 20000
    except OSError:
        return False


def download(repo, aid):
    d = os.path.join(repo, "data", ".work", aid)
    os.makedirs(d, exist_ok=True)
    pdf = os.path.join(d, "paper.pdf")
    if pdf_ok(pdf):
        return pdf, "reuse"
    man = os.path.join(d, "manifest.json")
    json.dump([{"site": "arxiv", "id": aid, "out": pdf, "key": aid}],
              open(man, "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run([sys.executable, FETCH, man, "--workers", "1", "--force"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    if pdf_ok(pdf):
        return pdf, "downloaded"
    return None, "download-failed"


def parse(pdf, mddir):
    md = os.path.join(mddir, "document.md")
    if os.path.exists(md) and os.path.getsize(md) > 5000:
        return md, "reuse"
    os.makedirs(mddir, exist_ok=True)
    subprocess.run([sys.executable, MINERU, pdf, mddir],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    if os.path.exists(md) and os.path.getsize(md) > 5000:
        return md, "parsed"
    return None, "parse-failed"


def one(repo, aid, force):
    d = os.path.join(repo, "data", ".work", aid)
    mddir = os.path.join(d, "md")
    if force:
        for p in (os.path.join(d, "paper.pdf"), os.path.join(mddir, "document.md")):
            if os.path.exists(p):
                os.remove(p)
    pdf, ds = download(repo, aid)
    if not pdf:
        return {"id": aid, "ok": False, "step": "download", "status": ds}
    md, ps = parse(pdf, mddir)
    if not md:
        return {"id": aid, "ok": False, "step": "parse", "status": ps, "pdf": pdf}
    nimg = len([f for f in os.listdir(mddir)
                if f.lower().endswith((".jpg", ".jpeg", ".png"))])
    return {"id": aid, "ok": True, "status": f"{ds}/{ps}",
            "pdf": pdf, "md": md,
            "md_kb": round(os.path.getsize(md) / 1024),
            "images": nimg}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if not ensure_token():
        print("✗ MINERU_API_TOKEN 没拿到（环境变量和注册表都没有）")
        return 1

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(lambda i: one(a.repo, i, a.force), a.ids))

    d = os.path.join(a.repo, "data", ".work")
    os.makedirs(d, exist_ok=True)
    stp = os.path.join(d, "prep_status.json")
    old = {}
    if os.path.exists(stp):
        try:
            old = json.load(open(stp, encoding="utf-8"))
        except (OSError, ValueError):
            old = {}
    for r in res:
        old[r["id"]] = r
    json.dump(old, open(stp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"{'arXiv':<14} {'结果':<6} {'步骤':<26} md(KB) 图")
    bad = 0
    for r in res:
        if r["ok"]:
            print(f"{r['id']:<14} {'OK':<6} {r['status']:<26} {r['md_kb']:>5}  {r['images']}")
        else:
            bad += 1
            print(f"{r['id']:<14} {'FAIL':<6} {r['step']}:{r['status']}")
    print(f"\n{len(res) - bad}/{len(res)} 篇准备好；失败 {bad} 篇")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
