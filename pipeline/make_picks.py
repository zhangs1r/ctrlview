#!/usr/bin/env python3
"""从 data/triage/<column>.json 生成 data/picks.json（挑中的篇目 + 分数 + 理由）。

主流程里直接手写 picks.json 容易把标题和分数抄错，这里按 (column, id) 从打分产物里取，
总分按 rubric 的 sum(score/2*weight) 现算，保证登记进 history 的数字与 triage-ranked.md 一致。

用法:
  python pipeline/make_picks.py <repo> picks.txt
  picks.txt 每行: <column> <arxiv-id> <一句话理由>
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    spec = sys.argv[2] if len(sys.argv) > 2 else "picks.txt"
    rub = json.load(open(os.path.join(HERE, "rubric.json"), encoding="utf-8"))

    cache = {}
    out, bad = [], []
    for line in open(spec, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        col, aid, note = (line.split(None, 2) + ["", ""])[:3]
        if col not in cache:
            p = os.path.join(repo, "data", "triage", f"{col}.json")
            cache[col] = json.load(open(p, encoding="utf-8"))
        doc = cache[col]
        hit = next((x for x in doc["shortlist"] if x["id"] == aid), None)
        if not hit:
            bad.append(f"{col} {aid} 不在短名单里")
            continue
        crit = rub["columns"][col]["criteria"]
        total = sum(hit["scores"][c["id"]] / 2.0 * c["weight"] for c in crit)
        out.append({"id": aid, "column": col, "title": hit["title"],
                    "score": round(total, 1), "scores": hit["scores"],
                    "note": note})

    if bad:
        print("✗ 有问题：")
        for b in bad:
            print("  -", b)
        return 1

    json.dump(out, open(os.path.join(repo, "data", "picks.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"✓ {len(out)} 篇 → data/picks.json")
    for p in out:
        print(f"  {p['column']:<11} {p['id']}  {p['score']:>5}  {p['title'][:58]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
