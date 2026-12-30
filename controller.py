import os, re, json, random, time
from datetime import datetime, timezone
from pathlib import Path
from google import genai
from search_space import random_arch, ArchConfig, N_NODES, OPS
from nats_bench import create
from serializer import as_combined, as_adjacency, as_nats, as_prose
from dotenv import load_dotenv
from google.genai import types
from bench import lookup
load_dotenv()

MODEL = "gemini-3.5-flash-lite" # "gemma-4-31b-it"
TEMPERATURE = 1.0
SEED = 42
LLM_SEED = None     # None = unseeded sampling. Set to an int to make calls repeatable.
MAX_QUERIES = 15     # distinct architectures the LLM may spend
LOG_PATH = Path("results/search_runs.jsonl")

# |op~src| repeated per group, groups joined by '+'.
ARCH_RE = re.compile(r"\|(?:\w+~\d\|)+(?:\+\|(?:\w+~\d\|)+)*")
HISTORY_NOTE = {
    as_nats:      "Each architecture below is given as that string.",
    as_adjacency: "Each architecture below is given as its six edges, one per line, as source -> target : operation. Line order carries no meaning.",
    as_prose:     "Each architecture below is described in words, one sentence per node.",
}

def parse_response(text, n_nodes=N_NODES):
    """Model output -> ArchConfig, or None if it is not a valid in-space cell.

    Never raises. Rejects: no text, no arch-shaped substring, parser blew up,
    wrong edge set, operation outside the space.
    """
    if not isinstance(text, str):
        return None
    m = ARCH_RE.search(text)
    if not m:
        return None
    try:
        arch = ArchConfig.from_arch_str(m.group(0))
    except Exception:
        return None
    expected = [[j, i] for i in range(1, n_nodes) for j in range(i)]
    if [[f, t] for f, t, _ in arch.edges] != expected:
        return None
    if any(op not in OPS for _, _, op in arch.edges):
        return None
    return arch


def build_prompt(arch_list, fmt=as_adjacency):
    history = "\n\n".join(
        f"Architecture {i + 1}: \n {as_combined(arch,acc, fmt)}"
        for i, (arch, acc) in enumerate(arch_list)
    )

    return f"""You are searching the NAS-Bench-201 cell space for the architecture with the highest CIFAR-10 validation accuracy.
    A cell has 4 nodes. Node 0 is the input. Every node i receives one edge from every node j < i, so there are exactly 6 edges. Each edge carries exactly one operation from this set:
    {", ".join(OPS)}
    An architecture is written as a single string: the incoming edges of node 1, then node 2, then node 3, joined by "+". Within a group each edge is written operation~source_node, and every edge is wrapped in pipes.
    Example: |nor_conv_3x3~0|+|skip_connect~0|nor_conv_1x1~1|+|none~0|nor_conv_3x3~1|avg_pool_3x3~2|
    {HISTORY_NOTE[fmt]}
    Architectures already evaluated, with their measured accuracy:
    {history}
    Propose ONE new architecture that does not appear above and that you expect to score higher.
    Reply with the architecture string and nothing else. No explanation, no markdown, no code fences."""



# ---------- disguised search ----------
EDGES = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3)]


def make_disguise(seed):
    r = random.Random(seed)
    tokens = ["op_A", "op_B", "op_C", "op_D", "op_E"]
    r.shuffle(tokens)
    enc = dict(zip(OPS, tokens))
    dec = {token: op for op, token in enc.items()}
    return enc, dec


def encode(arch, enc):
    return ", ".join(enc[op] for _, _, op in arch.edges)


def parse_disguised(text, dec):
    if not isinstance(text, str):
        return None
    tokens = re.findall(r"op_[A-E]", text)
    if len(tokens) != 6:
        return None
    return ArchConfig([[f, t, dec[k]] for (f, t), k in zip(EDGES, tokens)])


def build_disguised_prompt(arch_list, enc):
    history = "\n".join(
        f"{encode(arch, enc)}  Score: {acc:.2f}" for arch, acc in arch_list
    )
    return f"""You are searching for the design with the highest score.
        A design has 4 points, numbered 0 to 3. Point 0 is the input and point 3 is the output.
        There are exactly 6 connections, always in this order: 0->1, 0->2, 1->2, 0->3, 1->3, 2->3.
        Each connection uses exactly one operation from this set: op_A, op_B, op_C, op_D, op_E.
        A design is written as 6 operations separated by commas, in the connection order above.
        Example: op_A, op_B, op_C, op_D, op_E, op_A
        Designs already evaluated, with their scores (higher is better):
        {history}
        Propose ONE new design that does not appear above and that you expect to score higher.
        Reply with the 6 operations and nothing else. No explanation, no markdown."""

def make_plain_names():
    enc = {op: op.replace("nor_", "") for op in OPS}
    dec = {name: op for op, name in enc.items()}
    return enc, dec

def parse_hidden(text, dec):
    if not isinstance(text, str):
        return None

    tokens = re.findall("|".join(dec), text)

    if len(tokens)!=6:
        return None

    return ArchConfig([[frm, to, dec[k]] for (frm, to), k in zip(EDGES, tokens) ])

def build_hidden_prompt(arch_list, enc):
    history = "\n".join(
        f"{encode(arch, enc)}  Score: {acc:.2f}" for arch, acc in arch_list
    )
    return f"""You are searching for the network cell with the highest validation accuracy on an image-classification benchmark.
        A design has 4 points, numbered 0 to 3. Point 0 is the input and point 3 is the output.
        There are exactly 6 connections, always in this order: 0->1, 0->2, 1->2, 0->3, 1->3, 2->3.
        Each connection uses exactly one operation from this set: none, skip_connect, conv_1x1, conv_3x3, avg_pool_3x3.
        A design is written as 6 operations separated by commas, in the connection order above.
        Example: none, skip_connect, conv_1x1, conv_3x3, avg_pool_3x3, none
        Designs already evaluated, with their scores (higher is better):
        {history}
        Propose ONE new design that does not appear above and that you expect to score higher.
        Reply with the 6 operations and nothing else. No explanation, no markdown."""



def main(seed=SEED, budget=MAX_QUERIES, write_files=True, api=None, disguise=False, hide=False):
    enc, dec = make_plain_names() if hide else make_disguise(seed)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(
        attempts=10, initial_delay=5, max_delay=120)))
    if api is None:
        api = create(None, 'tss', verbose=False, fast_mode=True)

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    #fmt_all = [as_prose, as_nats, as_adjacency]
    fmt = as_nats
    run_id = f"{datetime.now().strftime('%Y%m%dT%H%M%S')}-s{seed}-{fmt.__name__}"

    def log(**fields):
        row = {
            "run_id": run_id,
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sampler_seed": seed,
            "llm_seed": LLM_SEED,
            "model": MODEL,
            "temperature": TEMPERATURE,
            "fmt": "hidden" if hide else "disguised" if disguise else fmt.__name__,
            "disguise":disguise,
            **fields,
        }
        with LOG_PATH.open("a") as f:
            f.write(json.dumps(row) + "\n")

    def accuracy_of(arch):
        arch_str = arch.to_arch_str()
        idx = api.query_index_by_arch(arch_str)
        if idx < 0:
            raise ValueError(f"arch string not in NATS-Bench: {arch_str}")
        valid, test = lookup(api, idx)
        return valid, test, idx


    random.seed(seed)
    arch_list = []
    records = []
    for n in range(5):
        arch = random_arch(N_NODES)
        acc, test, idx = accuracy_of(arch)
        arch_list.append((arch, acc))
        records.append((idx, acc, test))
        log(phase="seed", iteration=-1, arch_str=arch.to_arch_str(),
            idx=idx, accuracy=acc,test_accuracy=test, parse_ok=True)

    def make_prompt():
        if hide:
            return build_hidden_prompt(arch_list, enc)
        if disguise:
            return build_disguised_prompt(arch_list, enc)
        return build_prompt(arch_list, fmt)

    def parse(text):
        if hide:
            return parse_hidden(text, dec)
        if disguise:
            return parse_disguised(text, dec)
        return parse_response(text)

    prompt = make_prompt()
    if disguise or hide:
        print(prompt)

    seen = {a.to_arch_str() for a, _ in arch_list}
    queries = calls = 0
    while len(records)< budget and calls < budget:
        text = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=TEMPERATURE,
                                                seed=LLM_SEED)).text
        calls += 1
        
        result_arch = parse(text)
        if result_arch is None:
            print(f"iter {calls - 1}: PARSE FAIL <- {text[:90]!r}")
            log(phase="search", iteration=calls - 1, query=None, raw_response=text,
                arch_str=None, idx=None, accuracy=None, parse_ok=False)
            continue


        arch_str = result_arch.to_arch_str()
        if arch_str in seen:
            log(phase="search", iteration=calls - 1, query=None, raw_response=text,
                arch_str=arch_str, idx=None, accuracy=None,
                parse_ok=True, duplicate=True)
            continue

        seen.add(arch_str)
        queries += 1

        accuracy, test, idx = accuracy_of(result_arch)
        #print(text, idx, accuracy)
        log(phase="search", iteration=calls-1, query=queries, raw_response=text,
            arch_str=result_arch.to_arch_str(), idx=idx,
            accuracy=accuracy,test_accuracy=test, parse_ok=True, duplicate=False)

        arch_list.append((result_arch, accuracy))
        records.append((idx, accuracy, test))
        prompt  = build_disguised_prompt(arch_list, enc) if disguise else build_prompt(arch_list, fmt)

    log(phase="end", iteration=calls - 1, query=queries,
        stop_reason="budget" if len(records) >= budget else "call_cap")

    return records

if __name__=="__main__":
    main()
