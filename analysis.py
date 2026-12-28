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


for path in sorted(glob.glob("results/runs/disguised_seed*.jsonl")):
    lines = open(path).read().splitlines()
    runs[("disguised", json.loads(lines[0])["seed"])] = [json.loads(l) for l in lines[1:]]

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

for method in ["random", "re", "ls", "llm", "disguised"]:
    for k in CHECKPOINTS:
        vals = [v for _, v in regrets[(method, k)]]
        q25, q75 = np.percentile(vals, [25, 75])
        print(f"{method:7s} @{k:<3d} median {median(vals):.3f}  IQR [{q25:.3f}, {q75:.3f}]  n={len(vals)}")

# ---------- significance tests, n = 20 check, table file, figure ----------
from scipy.stats import mannwhitneyu
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

METHODS = ["random", "re", "ls", "llm", "disguised"]
NAMES = {"random": "Random search", "re": "Regularized evolution",
         "ls": "Local search", "llm": "LLM-guided (ours)", "disguised": "LLM-guided, disguised"}


def values(method, k, seeds=None):
    """Regrets for one method at k lookups; seeds=None keeps every seed."""
    if method in ("llm", "disguised"):
        seeds = None
    return [v for s, v in regrets[(method, k)] if seeds is None or s in seeds]


def holm(pvals):
    """Holm correction: sort, multiply the i-th smallest by (m - i + 1), running max, cap at 1."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * pvals[i])
        adjusted[i] = min(1.0, running)
    return adjusted


def table(title, seeds=None):
    out = [f"### {title}", "",
           "| Method | n | @10 median [IQR] | @20 median [IQR] | @50 median [IQR] |",
           "|---|---|---|---|---|"]
    for m in METHODS:
        cells = []
        for k in CHECKPOINTS:
            v = values(m, k, seeds)
            q25, q75 = np.percentile(v, [25, 75])
            cells.append(f"{median(v):.3f} [{q25:.3f}, {q75:.3f}]")
        out.append(f"| {NAMES[m]} | {len(values(m, 10, seeds))} | " + " | ".join(cells) + " |")

    tests, raw = [], []
    for b in ["random", "re", "ls", "disguised"]:
        for k in CHECKPOINTS:
            p = mannwhitneyu(values("llm", k), values(b, k, seeds), alternative="two-sided").pvalue
            tests.append((b, k))
            raw.append(p)
    corrected = holm(raw)

    out += ["", "Mann-Whitney U, LLM vs each baseline and the disguised run, two-sided, Holm-corrected over 12 tests:", "",
            "| LLM vs | lookups | raw p | Holm p |", "|---|---|---|---|"]
    for (b, k), p, c in zip(tests, raw, corrected):
        out.append(f"| {NAMES[b]} | {k} | {p:.2e} | {c:.2e} |")
    return "\n".join(out)


t_all = table("Table 1a: all seeds (baselines n = 100, LLM n = 20)")
t_20 = table("Table 1b: matched n (baseline seeds 0-19 only)", seeds=set(range(20)))
print()
print(t_all)
print()
print(t_20)

with open("results/table1.md", "w") as f:
    f.write("## Table 1: median regret (accuracy points) on NAS-Bench-201, CIFAR-10\n\n")
    f.write("Regret = best CIFAR-10 test accuracy in the benchmark minus the test accuracy of the "
            "architecture with the best validation accuracy found so far.\n\n")
    f.write(t_all + "\n\n" + t_20 + "\n")


def curve(rows, budget=50):
    """Regret after each lookup 1..budget; a short run carries its last value forward."""
    out, best_valid, best_test = [], -1, None
    for r in rows[:budget]:
        if r["valid"] > best_valid:
            best_valid, best_test = r["valid"], r["test"]
        out.append(OPTIMUM - best_test)
    while len(out) < budget:
        out.append(out[-1])
    return out


x = np.arange(1, 51)
plt.figure(figsize=(6, 4))
for m in METHODS:
    curves = np.array([curve(rows) for (meth, s), rows in runs.items() if meth == m])
    med = np.median(curves, axis=0)
    lo, hi = np.percentile(curves, [25, 75], axis=0)
    plt.plot(x, med, label=f"{NAMES[m]} (n={len(curves)})")
    plt.fill_between(x, lo, hi, alpha=0.2)
plt.xlabel("Architectures evaluated (lookups)")
plt.ylabel("Regret (accuracy points)")
plt.title("NAS-Bench-201, CIFAR-10: median and 25-75% band")
plt.legend()
plt.tight_layout()
plt.savefig("fig_anytime.pdf")
print("\nwrote results/table1.md and fig_anytime.pdf")