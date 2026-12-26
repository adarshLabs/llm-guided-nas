from controller import MODEL, parse_response, build_prompt, HISTORY_NOTE, TEMPERATURE
from pathlib import Path
from serializer import as_nats
from google import genai
from google.genai import types
import json, time, os





CALLS = 50
OUT = Path("results/probe_gemini.jsonl")

def main():

    base = build_prompt([], as_nats).split("Architectures already evaluated")[0]
    base = base.replace(HISTORY_NOTE[as_nats], "")
    prompt = base + "Reply with only the single best architecture string for CIFAR-10. No explanation, no markdown."

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(
        attempts=10, initial_delay=5, max_delay=120)))

    for i in range(CALLS):
        text = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=TEMPERATURE)).text
        arch = parse_response(text)
        row = {"call": i, "model": MODEL, "temperature": TEMPERATURE,
           "raw": text, "arch_str": arch.to_arch_str() if arch else None,
           "parse_ok": arch is not None}

        with OUT.open('a') as f:
            f.write(json.dumps(row) + "\n")

        print(i, row["arch_str"])

        time.sleep(2.1)


if __name__=="__main__":
    main()