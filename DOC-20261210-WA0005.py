#!/usr/bin/env python3
"""Run eval_set.json through the assistant, score each case, report totals and cost."""
import json
from collections import defaultdict
from assistant import Assistant

def score(case, r):
    if r["status"] != case["expect_status"]:
        return 0, f"expected {case['expect_status']}, got {r['status']}"
    if case["expect_status"] == "answered":
        if case["expect_keyword"].lower() not in r["answer"].lower():
            return 0, f"answer missing '{case['expect_keyword']}'"
        if not any(case["expect_source"] in s for s in r["sources"][:1]):
            return 0, "wrong top source"
    return 1, "ok"

def main():
    bot = Assistant("docs")
    cases = json.load(open("eval_set.json"))
    rows, by_cat = [], defaultdict(list)
    for c in cases:
        r = bot.ask(c["question"])
        s, why = score(c, r)
        by_cat[c["category"]].append(s)
        rows.append({**c, "status": r["status"], "score": s, "reason": why, "answer": r["answer"],
                     "tokens_in": r["tokens_in"], "tokens_out": r["tokens_out"], "cost_usd": r["cost_usd"]})
    total = sum(r["score"] for r in rows)
    t_in = sum(r["tokens_in"] for r in rows); t_out = sum(r["tokens_out"] for r in rows)
    cost = sum(r["cost_usd"] for r in rows)
    lines = ["# Evaluation results", "", "| # | Category | Question | Result | Note |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['category']} | {r['question']} | {'PASS' if r['score'] else 'FAIL'} | {r['reason']} |")
    lines += ["", f"**Overall: {total}/{len(rows)} ({100*total/len(rows):.0f}%)**", ""]
    for cat, v in by_cat.items():
        lines.append(f"- {cat}: {sum(v)}/{len(v)}")
    lines += ["", "## Token / cost usage (estimated, ~4 chars per token)",
              f"- Input tokens: {t_in}", f"- Output tokens: {t_out}",
              f"- Avg per request: {(t_in+t_out)/len(rows):.0f} tokens",
              f"- Total cost: ${cost:.6f} (at $0.15/M in, $0.60/M out)"]
    open("results.md", "w").write("\n".join(lines) + "\n")
    json.dump(rows, open("results.json", "w"), indent=2)
    print("\n".join(lines))

if __name__ == "__main__":
    main()
