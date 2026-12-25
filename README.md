# Twiggy & Genie (Python / FastAPI + MCP)

AI-ready food delivery backend, Streamable HTTP MCP server (`/mcp`), and Genie web client seeded from `twiggy_genie_v1`.

## Quick Start

```bash
cd apps/api
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed.py
uvicorn app.main:app --reload --port 8000
```

## Get a Test Token (`POST /api/eval/token`)

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Use the returned `token` as `Authorization: Bearer <token>` against:
- REST API: `http://localhost:8000/api/*`
- MCP Server: `http://localhost:8000/mcp`

## MCP Tools Exposed at `/mcp`
1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Run Evals

```bash
python evals/run_evals.py
```
