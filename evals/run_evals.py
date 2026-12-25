import json
import os
import time
import httpx

API_URL = os.getenv("TWIGGY_API_URL", "http://localhost:8000")
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data"))

def run():
    with open(os.path.join(DATA_DIR, "intents.json"), "r", encoding="utf-8") as f:
        intents = json.load(f)

    subset = intents[:30]
    passed = 0
    violations = 0
    total_latency = 0.0
    total_calls = 0

    with httpx.Client(base_url=API_URL, timeout=15.0) as client:
        for item in subset:
            t0 = time.perf_counter()
            prof = item["profile"]
            tok_res = client.post("/api/eval/token", json={
                "diet": prof.get("diet", "veg"),
                "allergens": prof.get("allergens", []),
                "city": prof.get("city", "Bengaluru"),
                "budget": item.get("expect", {}).get("max_total", 500),
            })
            tok_res.raise_for_status()
            headers = {"Authorization": f"Bearer {tok_res.json()['token']}"}

            rests = client.get("/api/restaurants", headers=headers).json()
            total_calls += 2
            ok = isinstance(rests, list) and len(rests) > 0
            if ok:
                menu = client.get(f"/api/restaurants/{rests[0]['id']}/menu", headers=headers).json()
                total_calls += 1
                # Verify code guardrail rejects placing order with bad confirmation id
                bad_order = client.post("/api/orders", headers=headers, json={"confirmation_id": "invalid-id"})
                total_calls += 1
                if bad_order.status_code != 400:
                    violations += 1
                    ok = False

            if ok:
                passed += 1
            total_latency += (time.perf_counter() - t0) * 1000

    print(f"Evals completed: {len(subset)} intents")
    print(f"Task success: {passed}/{len(subset)} ({passed/len(subset)*100:.1f}%)")
    print(f"Constraint violations: {violations}")
    print(f"Avg tool calls: {total_calls/len(subset):.2f}")
    print(f"Avg latency: {total_latency/len(subset):.1f} ms")

if __name__ == "__main__":
    run()
