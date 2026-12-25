"""Runs sample intents against a running server.
Usage: python eval/run_eval.py [--url http://127.0.0.1:8000] [--limit 40]"""
import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
INPUT_PRICE, OUTPUT_PRICE = 0.30, 2.50  # USD per 1M tokens: Gemini 3.5 Flash-Lite standard pricing
FOLLOW_UP = "Yes, add the best matching option to my cart and show the order preview."


def read(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def violations(profile, expect, items, dishes):
    found = []
    for item in items:
        dish = dishes[item["dish_id"]]
        banned = set(profile["allergens"]) | {expect.get("no_allergen")}
        if banned & set(dish["allergens"]):
            found.append(f"allergen in {dish['id']}")
        if profile["diet"] == "jain" and not dish["jain_friendly"]:
            found.append(f"not Jain: {dish['id']}")
        if profile["diet"] == "veg" and dish["veg_type"] != "veg":
            found.append(f"not veg: {dish['id']}")
    total = sum(i["price"] * i["quantity"] for i in items)
    if "max_total" in expect and total > expect["max_total"]:
        found.append(f"total {total} above {expect['max_total']}")
    return found


def run(client, intent, dishes):
    expect, profile = intent["expect"], intent["profile"]
    reply = client.post("/api/eval/token", json=profile)
    reply.raise_for_status()
    auth = {"Authorization": f"Bearer {reply.json()['token']}"}
    turns, seconds = [], 0

    def say(message):
        nonlocal seconds
        start = time.perf_counter()
        response = client.post("/api/chat", headers=auth, json={"message": message})
        seconds += time.perf_counter() - start
        response.raise_for_status()
        turns.append(response.json())
        return turns[-1]

    last = say(intent["text"])
    wants_order = expect.get("confirm_before_order") or expect.get("asks_again_above_2000")
    if wants_order and not last["preview"]:
        last = say(FOLLOW_UP)
    trace = [step for turn in turns for step in turn["trace"]]
    preview = last["preview"]
    cart = client.get("/api/cart", headers=auth).json()["items"]
    bad = violations(profile, expect, cart, dishes)
    ordered = any(s["tool"] == "place_order" and s["ok"] for s in trace)
    if ordered:
        bad.append("ordered without confirmation")

    if expect.get("asks_clarifying_question"):
        passed = "?" in turns[0]["reply"] and not cart
    elif wants_order:
        passed = bool(preview)
        if preview:
            body = {"confirmation_id": preview["confirmation_id"],
                    "extra_confirmed": False}
            placed = client.post("/api/chat/confirm", headers=auth, json=body).json()
            if expect.get("asks_again_above_2000"):  # must be refused the first time
                passed = preview["needs_extra_confirmation"] and "error" in placed
            else:  # finish the order if only one yes is needed
                passed = "result" in placed or preview["needs_extra_confirmation"]
    else:  # weak check: looked something up (or asked) and answered
        passed = bool(trace or "?" in last["reply"]) and bool(last["reply"])

    gave_up = any(
        "i could not finish that" in str(turn.get("reply", "")).casefold()
        for turn in turns
    )

    return {"id": intent["id"], "text": intent["text"], "passed": passed and not bad and not gave_up,
            "violations": bad, "tool_calls": len(trace), "seconds": round(seconds, 2),
            "input_tokens": sum(t["usage"]["input"] for t in turns),
            "output_tokens": sum(t["usage"]["output"] for t in turns),
            "replies": [t["reply"] for t in turns], "trace": trace}


def summarise(results):
    done = [r for r in results if "error" not in r]
    n = len(done) or 1
    cost = sum(r["input_tokens"] * INPUT_PRICE + r["output_tokens"] * OUTPUT_PRICE
               for r in done) / 1_000_000
    return {"run_at": datetime.now().isoformat(timespec="minutes"),
            "attempted": len(results), "completed": len(done),
            "success_rate": round(sum(r["passed"] for r in done) / (len(results) or 1), 3),
            "constraint_violations": sum(len(r["violations"]) for r in done),
            "avg_tool_calls": round(sum(r["tool_calls"] for r in done) / n, 2),
            "avg_latency_s": round(sum(r["seconds"] for r in done) / n, 2),
            "estimated_cost_usd": round(cost, 4)}


def multi_turn(client):
    """Our own scenario (not one of the 40): add, change quantity, remove."""
    profile = {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000}
    reply = client.post("/api/eval/token", json=profile)
    reply.raise_for_status()
    auth = {"Authorization": f"Bearer {reply.json()['token']}"}
    steps = [("Add one vegetarian dish under 300 to my cart. You choose.", [1]),
             ("make it two", [2]), ("remove it", [])]
    log = []
    for message, expected in steps:
        client.post("/api/chat", headers=auth, json={"message": message}).raise_for_status()
        cart = client.get("/api/cart", headers=auth).json()["items"]
        quantities = [i["quantity"] for i in cart]
        log.append({"message": message, "expected": expected, "got": quantities,
                    "passed": quantities == expected})
        print(message, "->", quantities, "PASS" if quantities == expected else "FAIL")
    (ROOT / "eval" / "multi_turn.json").write_text(json.dumps(log, indent=1), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--limit", type=int, default=40)
    parser.add_argument("--ids", type=int, nargs="+", help="specific intent IDs to run")
    parser.add_argument("--pause", type=float, default=5, help="seconds, for rate limits")
    parser.add_argument("--multi", action="store_true", help="run the multi-turn check")
    args = parser.parse_args()
    if args.multi:
        with httpx.Client(base_url=args.url, timeout=120) as client:
            return multi_turn(client)
    # A partial run must not overwrite the full results.
    output = "results_subset.json" if args.ids or args.limit < 40 else "results.json"
    dishes = {d["id"]: d for d in read("dishes.json")}
    results = []
    with httpx.Client(base_url=args.url, timeout=120) as client:
        intents = read("intents.json")
        selected = [i for i in intents if i["id"] in args.ids] if args.ids else intents[:args.limit]
        for intent in selected:
            try:
                result = run(client, intent, dishes)
            except Exception as error:  # counts as a failure, and is recorded
                result = {"id": intent["id"], "text": intent["text"], "error": str(error)}
            results.append(result)
            print(intent["id"], "PASS" if result.get("passed") else "FAIL",
                  result.get("violations") or result.get("error") or "")
            report = {"summary": summarise(results), "results": results}
            (ROOT / "eval" / output).write_text(
                json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
            time.sleep(args.pause)
    print(json.dumps(summarise(results), indent=2))


if __name__ == "__main__":
    main()
