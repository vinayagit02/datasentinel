import json, os
from dotenv import load_dotenv
from openai import OpenAI
from datasentinel_core.tools import list_tables, profile_table, run_check, CHECKS
from datasentinel_core.fixes import propose_fix, FIXES
from datasentinel_core.knowledge import search_knowledge

load_dotenv()
client = OpenAI()
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
# gpt-4.1-mini prices, USD per 1M tokens (check openai.com/api/pricing)
PRICE_IN = float(os.getenv("PRICE_IN_PER_M", "0.40"))
PRICE_OUT = float(os.getenv("PRICE_OUT_PER_M", "1.60"))
MAX_COST_USD = float(os.getenv("MAX_COST_USD", "0.05"))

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
            {"type": "function", "function": {
        "name": "search_knowledge",
        "description": "Search the data dictionary and business rules. Use it to "
            "check whether a failed check is a real problem, its severity, and how to fix it.",
        "parameters": {"type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"]}}},
]
FUNCS = {"list_tables": list_tables, "profile_table": profile_table,
         "run_check": run_check, "propose_fix": propose_fix,
         "search_knowledge": search_knowledge}

SYSTEM = ("You are DataSentinel, a data reliability agent. Use the tools to "
          "investigate data quality. Never guess numbers; get them from tools. "
          "For each failed check, call search_knowledge to learn the business rule, "
          "decide if it is a real issue or expected behavior, and use the severity "
          "from the rules. If the rule says some failing rows may be expected, "
          "say so and suggest a narrower check. Call propose_fix for real issues. "
          "You can NEVER apply fixes; a human reviews them. Finish with a short "
          "report: issue, real or expected, severity, cited rule, proposed fix SQL.")

def run_agent(question: str, max_steps: int = 10,
              max_cost: float = MAX_COST_USD) -> str:
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": question}]
    cost = 0.0
    for _ in range(max_steps):
        resp = client.chat.completions.create(
            model=MODEL, temperature=0, messages=messages, tools=TOOLS)
        if resp.usage:
            cost += (resp.usage.prompt_tokens * PRICE_IN
                     + resp.usage.completion_tokens * PRICE_OUT) / 1_000_000
        if cost > max_cost:
            return f"Stopped: cost limit reached (${cost:.4f} > ${max_cost})."
        msg = resp.choices[0].message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content
        for call in msg.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args, result = {}, {"error": "arguments were not valid JSON"}
            else:
                if name not in FUNCS:
                    result = {"error": f"unknown tool {name}"}
                else:
                    print(f"  -> calling {name}({args})")
                    try:
                        result = FUNCS[name](**args)
                    except Exception as e:
                        result = {"error": str(e)}
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, default=str)})
    return "Stopped: too many steps."