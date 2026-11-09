#!/usr/bin/env python3
"""检查精读正文里引用的配图是否都在 figs/ 里，以及 figs/ 里有没有孤儿文件。

构建脚本不会因为缺图报错，只会在页面上留一个 404 的 img，所以这一层要单独查。

用法:
  python pipeline/check_figs.py <repo> [arxiv-id ...]
"""
import glob
import os
import re
import sys


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    only = set(sys.argv[2:])

    posts = sorted(glob.glob(os.path.join(repo, "posts", "*.md")))
    all_refs = set()
    bad = 0
    rows = []
    for p in posts:
        aid = os.path.basename(p)[:-3]
        if only and aid not in only:
            continue
        text = open(p, encoding="utf-8").read()
        srcs = re.findall(r'<figure\s+src="([^"]+)"', text)
        all_refs.update(srcs)
        miss = [s for s in srcs if not os.path.exists(os.path.join(repo, "figs", s))]
        own = {os.path.basename(f) for f in
               glob.glob(os.path.join(repo, "figs", f"{aid}-*"))}
        orphan = sorted(own - set(srcs))
        rows.append((aid, len(srcs), miss, orphan))
        if miss:
            bad += 1

    for aid, n, miss, orphan in rows:
        flag = "✗" if miss else "✓"
        line = f"{flag} {aid:<16} 引用 {n:>2} 张"
        if miss:
            line += f"  缺图 {miss}"
        if orphan:
            line += f"  未被引用 {orphan}"
        print(line)

    if not only:
        allfigs = {os.path.basename(f) for f in
                   glob.glob(os.path.join(repo, "figs", "*"))}
        uncited = sorted(allfigs - all_refs)
        if uncited:
            print(f"\nfigs/ 里没有任何正文引用的文件 {len(uncited)} 个：")
            for f in uncited:
                print("  -", f)

    print(f"\n缺图 {bad} 篇")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
