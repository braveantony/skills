#!/usr/bin/env python3
"""審核結束後，從 Claude Code 的工作階段紀錄算出每個 agent 的實際用量。

用法：usage_report.py <工作階段 jsonl> [--since 2026-12-04T03] [--tsv 輸出檔]
  工作階段 jsonl：~/.claude/projects/<專案>/<session-id>.jsonl；subagent 的紀錄在同名資料夾的 subagents/ 底下。

注意：結束時的上下文大小（peak）不是用量。每一輪都會把整個上下文重送一次，用量是逐輪加總。
「等價 token」＝ 輸入 ＋ 1.25×快取寫入 ＋ 0.1×快取讀取 ＋ 5×輸出（API 計價的常見比例，是假設；訂閱額度的加權不一定相同）。
"""
import argparse, glob, json, os


def load(path):
    reqs, order, first, last = {}, [], None, None
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        ts = d.get("timestamp")
        if ts:
            first = first or ts
            last = ts
        m = d.get("message") or {}
        if d.get("type") == "assistant" and isinstance(m, dict) and m.get("usage"):
            rid = d.get("requestId") or m.get("id")
            if rid not in reqs:
                order.append(rid)
            reqs[rid] = m["usage"]
    s = dict(turns=0, peak=0, inp=0, cw=0, cr=0, out=0, first=first, last=last)
    for rid in order:
        u = reqs[rid]
        a, b, c, o = (u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
        s["turns"] += 1
        s["peak"] = max(s["peak"], a + b + c)
        s["inp"] += a; s["cw"] += b; s["cr"] += c; s["out"] += o
    s["equiv"] = s["inp"] + 1.25 * s["cw"] + 0.1 * s["cr"] + 5 * s["out"]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("session")
    ap.add_argument("--since", default="")
    ap.add_argument("--tsv")
    a = ap.parse_args()
    base = a.session[:-6] if a.session.endswith(".jsonl") else a.session
    rows = [("（主工作階段）", 0, load(a.session))]
    for f in sorted(glob.glob(os.path.join(base, "subagents", "*.jsonl"))):
        meta = {}
        mf = f[:-6] + ".meta.json"
        if os.path.exists(mf):
            meta = json.load(open(mf, encoding="utf-8"))
        s = load(f)
        if (s["last"] or "") < a.since:
            continue
        rows.append((meta.get("description", os.path.basename(f)), meta.get("spawnDepth", 0), s))
    rows.sort(key=lambda r: r[2]["equiv"], reverse=True)
    total = sum(r[2]["equiv"] for r in rows)
    head = "agent\t深度\t輪數\t最大上下文\t等價token\t佔比\t每輪平均"
    lines = [head]
    for desc, depth, s in rows:
        per = s["equiv"] / s["turns"] if s["turns"] else 0
        lines.append(f"{desc}\t{depth}\t{s['turns']}\t{s['peak']}\t{s['equiv']:.0f}\t{100 * s['equiv'] / total if total else 0:.1f}%\t{per:.0f}")
    lines.append(f"合計\t\t{sum(r[2]['turns'] for r in rows)}\t\t{total:.0f}\t100%\t")
    out = "\n".join(lines)
    print(out)
    if a.tsv:
        open(a.tsv, "w", encoding="utf-8").write(out + "\n")


if __name__ == "__main__":
    main()
