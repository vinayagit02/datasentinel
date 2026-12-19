# DataSentinel: AI Data Reliability Agent

An LLM agent that investigates a database for data quality problems, checks business rules with RAG, explains issues in plain English, and proposes SQL fixes that **only a human can apply**.

## What it does
- **Profiles tables and runs 11 SQL checks** across the Olist e-commerce dataset (9 tables, 1.5M+ rows).
- **RAG over a data dictionary and business rules** (OpenAI embeddings + Chroma), so the agent can tell real bugs from expected behavior.
- **Human-in-the-loop fixes:** the agent can *propose* fix SQL with affected row counts, but has no tool to apply it. The API has no apply endpoint, and a test enforces that.
- **FastAPI service** with `/health`, `/checks`, `/checks/{name}/fix`, `/ask`.

## Results so far
| Finding | Rows | Status |
|---|---|---|
| Delivered orders with no delivery date | 8 | Real issue (medium), quarantine fix proposed |
| Delivered/shipped orders with no items | 1 | Real issue (high) |
| Products with no category | 610 | Fixed after human approval |

Aligning checks with the business rules cut false positives from ~1,560 to 0 (orders without items: 775 -> 1; duplicate reviews: 789 -> 0).

## Architecture
```
User / API -> Agent (OpenAI tool calling)
                 |-- list_tables, profile_table, run_check  -> SQLite
                 |-- search_knowledge                       -> Chroma (RAG)
                 |-- propose_fix (never applies)            -> human approves
```

## Evaluation
100 known errors planted across 6 checks in a copy of the database (`eval/plant_errors.py`, fixed seed).

| | Detection | False positives | Latency | Cost/run |
|---|---|---|---|---|
| SQL checks | 100% (100/100 rows) | 0 | 2.5s | $0 |
| LLM agent v1 (3 runs) | 95.2% | 0 | 17.5s | $0.004 |
| LLM agent v2 (5 runs) | **100%** | 0 | 19.5s | $0.005 |

v1 missed `products_missing_category` once by judging it not a real issue. v2 added an explicit business rule for product categories and set temperature to 0, which brought detection to 100% in all 5 runs. Deterministic checks stay the source of truth, and the LLM explains and prioritizes.

Run: `python -m eval.eval_checks` and `python -m eval.eval_agent`

## Run it
```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
1. Add `OPENAI_API_KEY=...` to a `.env` file.
2. Download the [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) CSVs into `data/raw`.
3. `python load_data.py` then `python build_kb.py`
4. `uvicorn api:app --reload` and open http://127.0.0.1:8000/docs
5. Tests: `python -m pytest -v`

## Run with Docker
```
docker build -t datasentinel .
docker run --rm -p 8000:8000 --env-file .env -v "${PWD}/data:/app/data" datasentinel
```
Then open http://localhost:8000/docs. The API key comes from `.env` and the database is mounted at runtime, so neither is baked into the image.

## Roadmap
Evaluation harness (planted errors: detection rate, false positives, cost, latency), Docker, Streamlit UI, demo video.

## UI

Run the dashboard with: `streamlit run app.py`

Or start the API and UI together with `docker compose up`, then open http://localhost:8501 (UI) and http://localhost:8000/docs (API).

![DataSentinel UI](docs/ui.png)


