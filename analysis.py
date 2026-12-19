import json, glob
from collections import defaultdict
from statistics import median
import numpy as np

OPTIMUM = 94.37333333333333
CHECKPOINTS = [10, 20, 50]

runs = defaultdict(list)
with open("results/baselines.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["dataset"] in ("cifar-10", "cifar10"):
            runs[(r["method"], r["seed"])].append(r)


for path in sorted(glob.glob("results/runs/llm_seed*.jsonl")):
    lines = open(path).read().splitlines()
    runs[("llm", json.loads(lines[0])["seed"])] = [json.loads(l) for l in lines[1:]]

regrets = defaultdict(list)
for (method, seed), rows in runs.items():
    rows.sort(key=lambda r: r["query"])
    best_valid, best_test = -1, None
    for i, r in enumerate(rows, start=1):
        if r["valid"] > best_valid:
            best_valid, best_test = r["valid"], r["test"]
        if i in CHECKPOINTS:
            regrets[(method, i)].append((seed, OPTIMUM - best_test))

    for k in CHECKPOINTS:
           if len(rows) < k: regrets[(method, k)].append((seed, OPTIMUM - best_test))

for method in ["random", "re", "ls", "llm"]:
    for k in CHECKPOINTS:
        vals = [v for _, v in regrets[(method, k)]]
        q25, q75 = np.percentile(vals, [25, 75])
        print(f"{method:7s} @{k:<3d} median {median(vals):.3f}  IQR [{q25:.3f}, {q75:.3f}]  n={len(vals)}")
