"""Score the SQL checks against planted errors (no LLM, free)."""
import json, time
from pathlib import Path
from datasentinel_core import tools

ROOT = Path(__file__).resolve().parent.parent
planted = json.loads((ROOT / "eval" / "manifest.json").read_text())


def run_all(db):
    tools.DB_PATH = db
    return {name: tools.run_check(name)["failed_rows"] for name in tools.CHECKS}


baseline = run_all(ROOT / "data" / "olist.db")   # issues already in the real data
start = time.perf_counter()
evald = run_all(ROOT / "data" / "eval.db")
seconds = time.perf_counter() - start

caught = false_pos = 0
print(f"{'check':28} {'planted':>7} {'found':>6}")
for name in tools.CHECKS:
    new = evald[name] - baseline[name]           # only what we added
    exp = planted.get(name, 0)
    caught += min(new, exp)
    false_pos += max(new - exp, 0)
    flag = "" if new == exp else "  <-- mismatch"
    print(f"{name:28} {exp:>7} {new:>6}{flag}")

total = sum(planted.values())
print(f"\nDetection rate: {caught}/{total} = {100 * caught / total:.1f}%")
print(f"False positives: {false_pos}")
print(f"Time for all checks: {seconds:.2f}s")