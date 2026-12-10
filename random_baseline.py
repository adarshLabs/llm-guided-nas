from nats_bench import create
from search_space import random_arch
from importlib.metadata import version
import random, statistics, os
from bench import query

N_NODES = 4
SEED = 0
SPACE_SIZE = 5 ** 6  # 15625 architectures in NATS-Bench-TSS

def main(seed=SEED, budget=100, write_files=True, api=None):
    """Random search over `budget` distinct architectures (sampling without replacement)."""
    assert budget <= SPACE_SIZE, f"budget {budget} exceeds search space size {SPACE_SIZE}"
    random.seed(seed)
    if api is None:
        api = create(None, 'tss', verbose=False, fast_mode=True)
    seen = set()
    records = []
    while len(records) < budget:
        idx, valid, test = query(api, random_arch(N_NODES).to_arch_str())
        if idx in seen:
            continue
        seen.add(idx)
        #print(f"{len(records)}th query {idx} test accuracy: {test}")
        records.append((idx, valid, test))

    if write_files:
        tests = [t for _, _, t in records]
        best_idx, best_valid, best_test = max(records, key=lambda r: r[1])
        os.makedirs("results", exist_ok=True)
        with open(f"results/random_seed{seed}.md", "w") as f:
            f.write(f"# Random Search, seed {seed} (NATS-Bench-TSS, CIFAR-10)\n\n")
            f.write(f"- nats_bench version: {version('nats_bench')}\n")
            f.write(f"- queries: {budget} distinct architectures\n")
            f.write("- setting: hp='200', is_random=False\n")
            f.write(f"- best VALID: {best_valid:.3f}, its Test: {best_test:.3f}, idx: {best_idx}\n")
            f.write(f"- test mean: {statistics.mean(tests):.3f}, min: {min(tests):.3f}, "
                    f"max: {max(tests):.3f}, std: {statistics.stdev(tests):.3f}\n")

    return records

if __name__=="__main__":
    main()
