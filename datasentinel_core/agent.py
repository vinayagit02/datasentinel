import json, os
from dotenv import load_dotenv
from openai import OpenAI
from datasentinel_core.tools import list_tables, profile_table, run_check, CHECKS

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
]
FUNCS = {"list_tables": list_tables, "profile_table": profile_table, "run_check": run_check}

SYSTEM = ("You are DataSentinel, a data reliability agent. Use the tools to "
          "investigate data quality. Never guess numbers; get them from tools. "
          "Finish with a short report: issues found, severity, likely cause.")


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