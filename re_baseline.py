from nats_bench import create
from search_space import random_arch, ArchConfig, OPS
import random, os
from collections import deque
from bench import query

N_NODES = 4
SEED = 0
BUDGET = 100
POP= 20
SAMPLE = 5


def mutate(arch_str):
    arch = ArchConfig.from_arch_str(arch_str)
    edge = random.choice(arch.edges)
    edge[2] = random.choice([op for op in OPS if op != edge[2]])
    return arch.to_arch_str()


def main(seed = SEED, budget =100, write_files=True, api=None):
    random.seed(seed)
    if api is None:
        api = create(None, 'tss', verbose=False, fast_mode=True)
    history = []
    records = []
    pop = deque()
    best = dict()
    for i in range(POP):
        while True:
            arch_str = random_arch(N_NODES).to_arch_str()
            idx, accuracy, test = query(api, arch_str)
            if idx not in history:
                break

        history.append(idx)
        records.append((idx, accuracy, test))
        pop.append((arch_str, accuracy))
        if not best or accuracy> best["accuracy"]:
            best = {"idx":idx, "accuracy":accuracy, "test":test}

    for i in range(POP, budget):
        while True:
            sample = random.sample(list(pop), SAMPLE)
            parent = max(sample, key = lambda x: x[1])

            child_arch = mutate(parent[0])
            idx, accuracy, test = query(api, child_arch)
            if idx not in history:
                break

        if not best or accuracy > best["accuracy"]:
            best = {"idx":idx, "accuracy":accuracy, "test":test}
        history.append(idx)
        records.append((idx, accuracy, test))
        pop.append((child_arch, accuracy))
        pop.popleft()

    if write_files:
        os.makedirs("results", exist_ok=True)
        with open(f"results/re_seed{seed}.md", "w") as f:
            f.write(f"Regularised Evolution with Seed {seed}\n\n")
            f.write(f"- best VALID : {best['accuracy']:.3f}, its Test: {best['test']:.3f}, idx : {best['idx']}\n")
            f.write(f"- queries: {len(history)}, unique: {len(set(history))}\n")
            f.write("- setting: CIFAR-10, hp='200', is_random=False, POP=20, SAMPLE=5\n")

    #print("Best:", best)
    #print("queries:", len(history), "unique:", len(set(history)))
    assert len(history) == budget
    return records


if __name__=="__main__":
    main()
