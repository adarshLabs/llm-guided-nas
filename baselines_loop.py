import argparse, json, os
from nats_bench import create
import random_baseline, ls_baseline, re_baseline

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--budget", type=int, default=100)
    parser.add_argument("--out", default="results/baseline_tests.jsonl")
    return parser.parse_args()

METHODS = {"re":re_baseline, "random": random_baseline, "ls": ls_baseline}
def main():
    args = parse_args()
    dataset = "cifar-10"
    api = create(None, 'tss', verbose=False, fast_mode=True)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    rows = 0

    with open(args.out, "w") as f:

        for method, module in METHODS.items():
            for seed in range(args.seeds):
                records = module.main(seed=seed, budget=args.budget, write_files=False, api = api)

                for q, (idx, valid, test) in enumerate(records):
                    f.write(json.dumps({"method": method, "seed": seed, "dataset": dataset, "query": q, "idx": idx, "valid": valid, "test": test}) + "\n")

                    rows += 1

                f.flush()
                print(f"done {method} seed {seed}")


        print("rows:", rows)



if __name__=="__main__":
    main()

