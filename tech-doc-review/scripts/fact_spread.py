#!/usr/bin/env python3
"""事實擴散清單：找出這次改動裡被改掉的數字、版本、雜湊、反引號名詞，列出它們在其他文件（沒改到的地方）仍然出現的位置。

只審變動時用：改了一處，別處沒改的舊說法會變成矛盾，而那些頁不一定有連結指向改過的頁。
用法（在 repo 根目錄）：fact_spread.py <上次審核的 commit> [HEAD] [--glob '*.md']
輸出 TSV：舊值｜新值（同一行換成的值，可能空白）｜出現處 檔案:行號｜那一行節錄
"""
import argparse, re, subprocess

TOKEN = re.compile(r"`[^`\n]{2,60}`|\b[0-9a-f]{7,64}\b|\bv?\d+(?:\.\d+){1,3}\b|\b\d{2,}(?:[,，]\d{3})*\b")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("head", nargs="?", default="HEAD")
    ap.add_argument("--glob", default="*.md")
    a = ap.parse_args()
    diff = git("diff", "-U0", a.base, a.head, "--", a.glob)
    removed, added = [], []
    for line in diff.splitlines():
        if line.startswith("-") and not line.startswith("---"):
            removed.append(line[1:])
        elif line.startswith("+") and not line.startswith("+++"):
            added.append(line[1:])
    old = set(t for l in removed for t in TOKEN.findall(l))
    new = set(t for l in added for t in TOKEN.findall(l))
    gone = sorted(old - new)
    print("舊值\t新值候選\t出現處\t節錄")
    for tok in gone:
        cands = sorted(t for t in new if t[:3] == tok[:3] and t != tok)[:3]
        try:
            hits = git("grep", "-n", "-F", tok, a.head, "--", a.glob)
        except subprocess.CalledProcessError:
            continue
        for h in hits.splitlines()[:20]:
            _, path, ln, text = h.split(":", 3)
            print(f"{tok}\t{' '.join(cands)}\t{path}:{ln}\t{text.strip()[:80]}")


if __name__ == "__main__":
    main()
