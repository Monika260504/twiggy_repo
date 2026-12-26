# Twiggy & Genie (Python / FastAPI + MCP)

AI-ready food delivery backend, Streamable HTTP MCP server (`/mcp`), and Genie web client seeded from `twiggy_genie_v1`.

## Live Demo & API Docs
- **API Base URL:** https://twiggy-repo.onrender.com
- **Swagger UI / Docs:** https://twiggy-repo.onrender.com/docs
- **Health Check:** https://twiggy-repo.onrender.com/health

## Quick Start

```bash
cd apps/api
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed.py
uvicorn app.main:app --reload --port 8000
Get a Test Token (POST /api/eval/token)
curl -X POST http://localhost:8000/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
  Use the returned token as Authorization: Bearer <token> against:

REST API: http://localhost:8000/api/* (Live: https://twiggy-repo.onrender.com/api/*)

MCP Server: http://localhost:8000/mcp (Live: https://twiggy-repo.onrender.com/mcp)
MCP Tools Exposed at /mcp
search_restaurants

get_menu

add_to_cart

view_cart

preview_order

place_order

track_order

cancel_order

Run Evals
python evals/run_evals.py
Evaluation Results
Intents tested: 30

Task success: 30/30 (100.0%)

Constraint violations: 0

Avg tool calls: 4.00

Avg latency: 127.2 ms