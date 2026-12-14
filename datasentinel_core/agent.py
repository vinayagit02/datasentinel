import json, os
from dotenv import load_dotenv
from openai import OpenAI
from datasentinel_core.tools import list_tables, profile_table, run_check, CHECKS
from datasentinel_core.fixes import propose_fix, FIXES

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

TOOLS = [
    {"type": "function", "function": {
        "name": "list_tables",
        "description": "List all tables in the database.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "profile_table",
        "description": "Get row count and per-column nulls, distinct, min, max.",
        "parameters": {"type": "object",
            "properties": {"table": {"type": "string"}},
            "required": ["table"]}}},
    {"type": "function", "function": {
        "name": "run_check",
        "description": "Run a named data quality check. Available: "
            + ", ".join(f"{k} ({v['description']})" for k, v in CHECKS.items()),
        "parameters": {"type": "object",
            "properties": {"name": {"type": "string", "enum": list(CHECKS)}},
            "required": ["name"]}}},
        {"type": "function", "function": {
        "name": "propose_fix",
        "description": "Propose (NOT apply) a SQL fix for a failed check. "
            "A human must approve it. Fixes exist for: " + ", ".join(FIXES),
        "parameters": {"type": "object",
            "properties": {"check": {"type": "string", "enum": list(CHECKS)}},
            "required": ["check"]}}},
]
FUNCS = {"list_tables": list_tables, "profile_table": profile_table,
         "run_check": run_check, "propose_fix": propose_fix}

SYSTEM = ("You are DataSentinel, a data reliability agent. Use the tools to "
          "investigate data quality. Never guess numbers; get them from tools. "
          "For each failed check, call propose_fix. You can NEVER apply fixes; "
          "a human reviews them. Finish with a short report: issues found, "
          "severity, likely cause, and the proposed fix SQL for each.")


def run_agent(question: str, max_steps: int = 10) -> str:
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": question}]
    for _ in range(max_steps):
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS)
        msg = resp.choices[0].message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            print(f"  -> calling {call.function.name}({args})")
            try:
                result = FUNCS[call.function.name](**args)
            except Exception as e:
                result = {"error": str(e)}
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, default=str)})
    return "Stopped: too many steps."