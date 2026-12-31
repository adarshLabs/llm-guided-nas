import json
from collections import defaultdict
from statistics import median

def searches(run):
    return [r for r in run if r["phase"]=="search"]

def is_complete(run):
    ended = any(row["phase"]=="end" for row in run)
    return ended and len(searches(run))==50

def label(run):
    if any("op_" in (r.get("raw_response") or "") for r in searches(run)):
        return "disguised"
    if run[0].get("fmt") == "hidden":
        return "benchmark hidden"
    return "plain"

def count(run):
    s = searches(run)
    repeats = sum(r.get("duplicate") is True for r in s)
    failures = sum(r.get("parse_ok") is False for r in s)
    return len(s), repeats, failures, len(s) - repeats - failures

def main():

    rows = []
    with open("results/search_runs.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))


    runs = defaultdict(list)
    for row in rows:
        runs[row["run_id"]].append(row)

    complete = [run for run in runs.values() if is_complete(run)]


    chosen = {}
    for run in complete:
        key = (label(run), run[0]["sampler_seed"])
        if key not in chosen:               # keep the first complete run
            chosen[key] = run



    lines = [
        "# Repetition per condition",
        "",
        "First complete 50-call run per seed.",
        "",
        "| Condition | Runs | Calls | Repeats | Parse failures | New cells | Median new cells per run |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in ["plain", "benchmark hidden", "disguised"]:
        counts = [count(run) for (cond, seed), run in chosen.items() if cond == name]
        calls, repeats, failures, new = [sum(c) for c in zip(*counts)]
        med = median(c[3] for c in counts)
        lines.append(f"| {name} | {len(counts)} | {calls} | {repeats} | {failures} | {new} | {med} |")

    text = "\n".join(lines) + "\n"
    print(text)
    with open("results/repetition.md", "w", encoding="utf-8") as f:
        f.write(text)


if __name__=="__main__":
    main()