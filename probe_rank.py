from pathlib import Path
from nats_bench import create
import json
from statistics import median





CACHE = Path("results/cifar10_test_all.jsonl")


def main():
    api = create(None, 'tss', verbose=False, fast_mode=True)
    if CACHE.exists():
        acc = json.loads(CACHE.read_text())
    else:
        acc = []
        for idx in range(15625):
            acc.append(api.get_more_info(idx, 'cifar10', hp='200', is_random=False)['test-accuracy'])
            api.clear_params(idx)
            if idx %100==0:
                print(idx)

        CACHE.write_text(json.dumps(acc))


    rows = [json.loads(l) for l in open('results/probe_gemini.jsonl')]
    ranks, fails = [], 0
    for r in rows:
        if not r["parse_ok"]:
            fails += 1
            continue
        idx = api.query_index_by_arch(r['arch_str'])
        if idx<0:
            fails += 1
            continue
        a = acc[idx]
        ranks.append(1+ sum(x>a for x in acc))
        r['idx'], r['test'], r['rank'] = idx, a, ranks[-1]
        pass
    best = max(acc)
    print("median rank:", median(ranks))
    print("hit optimum:", sum(r == 1 for r in ranks))
    print("within 0.01:", sum(best - r["test"] <= 0.01 for r in rows if "test" in r))
    print("parse failures:", fails)
    print("random median rank: 7813")
    print("distinct answers:", len({r["arch_str"] for r in rows if r["parse_ok"]}))



if __name__=="__main__":
    main()
