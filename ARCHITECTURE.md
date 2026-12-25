# Twiggy & Genie Architecture

## 1. Overview
- **Twiggy Commerce API (`apps/api`)**: FastAPI backend seeded from `data/restaurants.json` (120 restaurants) and `data/dishes.json` (3,000 dishes).
- **Twiggy MCP Server (`/mcp`)**: Streamable HTTP MCP server using the official Python `FastMCP` SDK, sharing the exact same service layer as the REST API.
- **Genie Web UI (`apps/web`)**: Thin web client showing chat, tool traces, and live cart state.

## 2. Why `confirmation_id` Lives in Code
An LLM prompt can be overridden or hallucinated. Storing `OrderPreview` rows in the database with a short-lived, single-use `confirmation_id` bound to `user_id` guarantees that `place_order` can never execute without a prior `preview_order` call.

## 3. Hard Guardrails (Enforced in `app/services.py`)
1. **Diet isolation**: Strictly enforces `jain` (`jain_friendly=True` & `veg`), `veg`, `eggetarian`, and `nonveg` in `add_to_cart_service`.
2. **Allergen blocking**: Rejects any dish whose `allergens` overlap with `user.allergens`.
3. **Closed restaurants**: Rejects orders when `is_open` is `false`.
4. **Prompt injection mitigation**: Wraps untrusted restaurant descriptions in `<restaurant_description>` tags and filters instruction patterns.
5. **High-value threshold**: Flags `requires_extra_confirmation_over_2000: true` when cart total exceeds ₹2,000.

## 4. Order Status Simulator
`compute_simulated_status` advances orders deterministically based on elapsed time:
`PLACED` (0s) → `ACCEPTED` (15s) → `PREPARING` (45s) → `OUT_FOR_DELIVERY` (90s) → `DELIVERED` (150s).
