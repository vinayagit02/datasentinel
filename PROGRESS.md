# DataSentinel Progress Log

## Day 1
Set up the project: Python virtual environment, OpenAI API key stored safely in .env (git-ignored), and a first test call to GPT.

## Day 2
Loaded the Olist e-commerce dataset (9 tables, 1.5M+ rows) into SQLite. Built profiling and rule-based SQL check tools, then an OpenAI tool-calling agent loop that investigates tables on its own. First real finding: 8 orders are marked delivered but have no delivery date.

## Day 3
Expanded to 11 SQL data quality checks across 6 tables, surfacing 4 real issues in the Olist dataset (775 orders with no items, 789 duplicate review IDs, 610 uncategorized products, 8 delivered orders with no date). Added a human-in-the-loop fix flow: the agent proposes SQL fixes with affected row counts, but only a human can apply them.
Also built a RAG knowledge base: a data dictionary and business rules, chunked, embedded with OpenAI, and stored in Chroma. The agent searches it before judging each issue, so it can tell real bugs from expected behavior (e.g. canceled orders with no items) and cite the rule it used.

## Day 4
Tightened checks to match the business rules, cutting false positives from ~1,560 to 0 (orders without items: 775 -> 1; duplicate reviews: 789 -> 0). Exposed the agent through a FastAPI service with /health, /checks, /checks/{name}/fix and /ask endpoints. There is deliberately no endpoint to apply a fix: applying stays a human action.

## Day 5
Added 7 pytest tests covering the checks, the API endpoints, and a safety test that makes sure no endpoint can apply a fix. Wrote the README with architecture, results, and setup steps, and made the repo public. Working version milestone reached.

## Day 6
Built the evaluation harness: planted 100 known errors in a copy of the database, then scored both the SQL checks (100% detection, 0 false positives, 2.5s) and the LLM agent over 3 runs (95.2% detection, 0 false positives, 17.5s and $0.004 per run). Made the database path configurable through an environment variable.

## Day 7
Used the eval to improve the agent: added a missing business rule for product categories and set temperature to 0. Detection went from 95.2% to 100% over 5 runs, with 0 false positives at about $0.005 per run.

## Day 8
Added guardrails: the agent uses a read-only database connection, so it cannot change data. It also has a step limit and a per-question cost cap, and it handles hallucinated tool names and malformed JSON arguments without crashing (14 pytest tests). Containerized the FastAPI service with Docker. Secrets and data are passed in at runtime, not baked into the image.

## Day 9
Built a Streamlit UI with three tabs: run all checks (summary metrics, pass/fail table, sample row IDs, and proposed SQL fixes that are never applied), ask the agent in plain English, and profile any table.