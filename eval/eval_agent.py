"""Score the LLM agent on eval.db: detection, false positives, cost, latency."""
import json, re, time
from pathlib import Path
from datasentinel_core import tools, agent

ROOT = Path(__file__).resolve().parent.parent
tools.DB_PATH = ROOT / "data" / "eval.db"
planted = json.loads((ROOT / "eval" / "manifest.json").read_text())

# Real issues = planted ones + the 2 already in the real data
EXPECTED = set(planted) | {"delivered_without_date", "orders_without_items"}

# Prices per 1M tokens for gpt-4.1-mini (check openai.com/pricing if you change model)
PRICE_IN, PRICE_OUT = 0.40, 1.60
RUNS = 5

# Count tokens by wrapping the OpenAI call, without editing agent.py
usage = {"in": 0, "out": 0}
_create = agent.client.chat.completions.create
def counting_create(*args, **kwargs):
    resp = _create(*args, **kwargs)
    usage["in"] += resp.usage.prompt_tokens
    usage["out"] += resp.usage.completion_tokens
    return resp
agent.client.chat.completions.create = counting_create

QUESTION = ("Run all checks and decide which failures are real issues. "
            "End your answer with one line: ISSUES: [\"check_name\", ...] "
            "listing the check names that are real issues, as JSON.")

results = []
for i in range(RUNS):
    usage.update({"in": 0, "out": 0})
    start = time.perf_counter()
    report = agent.run_agent(QUESTION)
    seconds = time.perf_counter() - start
    m = re.search(r"ISSUES:\s*(\[.*?\])", report, re.S)
    found = set(json.loads(m.group(1))) if m else set()
    cost = usage["in"] / 1e6 * PRICE_IN + usage["out"] / 1e6 * PRICE_OUT
    hit, fp, miss = found & EXPECTED, found - EXPECTED, EXPECTED - found
    results.append((len(hit), len(fp), seconds, cost))
    print(f"Run {i+1}: caught {len(hit)}/{len(EXPECTED)}, false positives {len(fp)}, "
          f"{seconds:.1f}s, ${cost:.4f}")
    if miss: print("   missed:", sorted(miss))
    if fp:   print("   false positives:", sorted(fp))

n = len(results)
print(f"\nAverage detection: {100 * sum(r[0] for r in results) / (n * len(EXPECTED)):.1f}%")
print(f"Average false positives: {sum(r[1] for r in results) / n:.1f}")
print(f"Average latency: {sum(r[2] for r in results) / n:.1f}s")
print(f"Average cost per run: ${sum(r[3] for r in results) / n:.4f}")