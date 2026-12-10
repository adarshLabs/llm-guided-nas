import json
from collections import defaultdict
from statistics import median

OPTIMUM = 94.37
CHECKPOINTS = [10, 20, 50]

runs = defaultdict(list)
with open("results/baselines.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["dataset"] in ("cifar-10", "cifar10"):
            runs[(r["method"], r["seed"])].append(r)

regrets = defaultdict(list)
for (method, seed), rows in runs.items():
    rows.sort(key=lambda r: r["query"])
    best_valid, best_test = -1, None
    for i, r in enumerate(rows, start=1):
        if r["valid"] > best_valid:
            best_valid, best_test = r["valid"], r["test"]
        if i in CHECKPOINTS:
            regrets[(method, i)].append(OPTIMUM - best_test)

for method in ["random", "re", "ls"]:
    line = [f"{method:7s}"]
    for k in CHECKPOINTS:
        vals = regrets[(method, k)]
        line.append(f"@{k}: {median(vals):.3f} (n={len(vals)})")
    print("  ".join(line))
