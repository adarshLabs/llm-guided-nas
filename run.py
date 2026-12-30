import argparse, json, os
from nats_bench import create
import random_baseline, re_baseline, ls_baseline, controller

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["random", "re", "ls", "llm"], required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--budget", type=int, default=100)
    parser.add_argument("--dataset", choices=["cifar10"], default="cifar10")
    parser.add_argument("--disguise", action="store_true")
    parser.add_argument("--hide-benchmark", action="store_true")
    return parser.parse_args()

def main():
    args = parse_args()

    module = {"random": random_baseline, "re": re_baseline, "ls": ls_baseline, "llm":controller}[args.method]
    out_dir = "results/runs"
    name = "hidden" if args.hide_benchmark else "disguised" if args.disguise else args.method
    path = os.path.join(out_dir, f"{name}_seed{args.seed}.jsonl")
    api = create(None, 'tss', verbose=False, fast_mode=True)
    extra = {"hide": True} if args.hide_benchmark else {"disguise": True} if args.disguise else {}
    records = module.main(seed=args.seed, budget=args.budget, write_files=False, api=api, **extra)
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w") as f:
        f.write(json.dumps({"method": name, "seed": args.seed}) + "\n")
        for q, (idx, valid, test) in enumerate(records):
            f.write(json.dumps({"query": q, "idx": idx, "valid": valid, "test": test}) + "\n")
    
    print("wrote", path)
    best_idx, best_valid, best_test = max(records, key=lambda l: l[1])
    distinct = len({r[0] for r in records})
    print(f"best valid {best_valid:.3f} (test {best_test:.3f}, idx {best_idx}) | distinct {distinct} of {len(records)} queries")
    

if __name__=="__main__":
    main()