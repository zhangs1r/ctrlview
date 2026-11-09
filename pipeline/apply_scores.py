#!/usr/bin/env python3
"""把打分员写好的分数合并回 data/triage/<column>.json。

打分员只负责产出 `data/_scores_<column>.json`（{id: {"scores": {...}, "note": "..."}}），
这个脚本负责校验 + 回写，避免每个打分员各写一段容易出错的改文件代码。

用法:
  python pipeline/apply_scores.py <repo> <column> [--dry-run]

校验项:
  - 短名单里每一篇都出现在评分文件里（漏了直接 exit 1 并列出）
  - 每篇的每一项判据都在 0/1/2 里（null / 缺项直接 exit 1）
  - 评分文件里出现的 id 必须在短名单内（防止把别栏的分数串进来）
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("column")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rub = json.load(open(os.path.join(HERE, "rubric.json"), encoding="utf-8"))
    meta = rub["columns"].get(a.column)
    if not meta:
        print(f"✗ rubric.json 里没有栏目 {a.column}")
        return 1
    crit_ids = [c["id"] for c in meta["criteria"]]

    tpath = os.path.join(a.repo, "data", "triage", f"{a.column}.json")
    spath = os.path.join(a.repo, "data", f"_scores_{a.column}.json")
    if not os.path.exists(tpath):
        print(f"✗ 没有短名单 {tpath}，先跑 triage.py")
        return 1
    if not os.path.exists(spath):
        print(f"✗ 没有评分文件 {spath}")
        return 1

    doc = json.load(open(tpath, encoding="utf-8"))
    sc = json.load(open(spath, encoding="utf-8"))
    short = doc.get("shortlist") or []
    by_id = {p["id"]: p for p in short}

    problems = []
    for pid in sc:
        if pid not in by_id:
            problems.append(f"评分文件里的 {pid} 不在短名单内")
    for p in short:
        pid = p["id"]
        if pid not in sc:
            problems.append(f"短名单里的 {pid} 没打分")
            continue
        got = sc[pid].get("scores") or {}
        for cid in crit_ids:
            v = got.get(cid)
            if v not in (0, 1, 2):
                problems.append(f"{pid} 的 {cid} 不是 0/1/2（当前 {v!r}）")
    if problems:
        print("✗ 校验失败：")
        for s in problems[:40]:
            print("  -", s)
        if len(problems) > 40:
            print(f"  …共 {len(problems)} 条")
        return 1

    for p in short:
        rec = sc[p["id"]]
        p["scores"] = {cid: rec["scores"][cid] for cid in crit_ids}
        p["note"] = rec.get("note", "")

    if a.dry_run:
        print("✓ 校验通过（dry-run，未写盘）")
    else:
        json.dump(doc, open(tpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"✓ 已回写 {tpath}")

    # 三份账算平
    tot = len(short) + len(doc.get("rest") or []) + len(doc.get("offtopic") or [])
    ok = tot == doc.get("candidates_total")
    print(f"  核对：短名单 {len(short)} + rest {len(doc.get('rest') or [])} + "
          f"offtopic {len(doc.get('offtopic') or [])} = {tot}，候选总数 "
          f"{doc.get('candidates_total')} → {'平' if ok else '不平！'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
