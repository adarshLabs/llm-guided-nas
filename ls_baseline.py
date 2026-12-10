from bench import query
from nats_bench import create
from search_space import random_arch, ArchConfig, OPS
import random, os

N_NODES = 4


def neighbours(arch_str):
    """All architectures differing from arch_str in exactly one edge op, in random order."""
    base = ArchConfig.from_arch_str(arch_str)
    out = []
    for i, (_, _, op) in enumerate(base.edges):
        for new_op in OPS:
            if new_op != op:
                new_edges = [edge.copy() for edge in base.edges]
                new_edges[i][2] = new_op
                out.append(ArchConfig(new_edges, base.n_nodes).to_arch_str())
    random.shuffle(out)
    return out


def main(seed=0, budget=100, write_files=True, api=None):
    """First-improvement hill climbing with random restarts.

    Budget counts distinct architectures queried; revisits are free.
    """
    random.seed(seed)
    if api is None:
        api = create(None, "tss", verbose=False, fast_mode=True)

    cache = {}    # arch_str -> valid accuracy
    records = []  # (idx, valid, test) per distinct query, in query order
    starts = 0

    def evaluate(arch_str):
        if arch_str not in cache:
            idx, valid, test = query(api, arch_str)
            cache[arch_str] = valid
            records.append((idx, valid, test))
        return cache[arch_str]

    def fresh_start():
        # Restart only from unvisited architectures, so a restart never re-climbs a known path.
        while True:
            arch_str = random_arch(N_NODES).to_arch_str()
            if arch_str not in cache:
                return arch_str

    current = None
    while len(records) < budget:
        if current is None:
            current = fresh_start()
            current_valid = evaluate(current)
            starts += 1
            continue

        for nb in neighbours(current):
            if len(records) >= budget:
                break
            v = evaluate(nb)
            if v > current_valid:
                current, current_valid = nb, v
                break
        else:
            current = None  # no neighbour improves: local optimum, restart

    best_idx, best_valid, best_test = max(records, key=lambda r: r[1])
    #print(f"Best: idx={best_idx} valid={best_valid:.3f} test={best_test:.3f}, starts: {starts}")

    if write_files:
        os.makedirs("results", exist_ok=True)
        with open(f"results/ls_seed{seed}.md", "w") as f:
            f.write(f"Local Search (first-improvement, random restarts) with Seed {seed}\n\n")
            f.write(f"- best VALID: {best_valid:.3f}, its Test: {best_test:.3f}, idx: {best_idx}\n")
            f.write(f"- queries: {len(records)} distinct, starts: {starts} (1 initial + restarts)\n")
            f.write("- setting: CIFAR-10, hp='200', is_random=False\n")

    assert len(records) == budget
    return records


if __name__ == "__main__":
    main()
