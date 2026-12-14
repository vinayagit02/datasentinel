from datasentinel_core.tools import CHECKS, run_check

for name in CHECKS:
    r = run_check(name)
    status = "PASS" if r["passed"] else "FAIL"
    print(f"{status}  {name}: {r['failed_rows']} rows")