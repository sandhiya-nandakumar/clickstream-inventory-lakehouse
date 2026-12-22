"""Generate realistic synthetic e-commerce events into the Bronze JSONL layer."""
import argparse, json, random, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.order_ids import stable_order_id

EVENT_TYPES = [
    "page_view", "product_search", "product_view", "add_to_cart",
    "remove_from_cart", "checkout_started", "purchase", "order_cancelled",
    "inventory_received", "inventory_adjusted", "inventory_reserved",
    "inventory_replenished", "product_returned", "inventory_update"
]

def make_events(count=5000, seed=42, customer_count=250, product_count=30,
                period_days=14, invalid_rate=0.0, duplicate_rate=0.0):
    random.seed(seed)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    products = [f"SKU-{i:03d}" for i in range(1, product_count + 1)]
    categories = [f"CAT-{i:02d}" for i in range(1, 9)]
    stock = {p: random.randint(4, 150) for p in products}
    events = []
    sessions = [f"s-{i:05d}" for i in range(max(20, count // 8))]
    customers = [f"customer-{i:04d}" for i in range(1, customer_count + 1)]
    for i in range(count):
        session = random.choice(sessions)
        customer = random.choice(customers)
        product = random.choice(products)
        kind = random.choices(
            EVENT_TYPES,
            weights=[12, 8, 24, 16, 4, 5, 10, 2, 5, 4, 4, 3, 2, 1]
        )[0]
        qty = random.randint(1, 3) if kind in (
            "add_to_cart", "remove_from_cart", "purchase",
            "inventory_received", "inventory_adjusted",
            "inventory_reserved", "inventory_replenished",
            "product_returned"
        ) else 1
        price = round(random.uniform(5, 250), 2)
        event_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{seed}:{i}"))
        order_id = stable_order_id(event_id) if kind in (
            "purchase", "order_cancelled", "product_returned"
        ) else None
        if kind in ("purchase", "inventory_reserved"):
            stock[product] = max(0, stock[product] - qty)
        elif kind in ("inventory_received", "inventory_replenished", "inventory_update"):
            stock[product] = max(0, stock[product] + random.randint(-5, 20))
        elif kind == "product_returned":
            stock[product] = min(150, stock[product] + qty)
        ts = now - timedelta(minutes=random.randint(0, 60 * 24 * period_days), seconds=random.randint(0, 59))
        events.append({
            "event_id": event_id,
            "event_ts": ts.isoformat(),
            "event_timestamp": ts.isoformat(),
            "customer_id": customer,
            "user_id": customer,
            "session_id": session,
            "event_type": kind,
            "product_id": product,
            "category_id": random.choice(categories),
            "store_id": f"store-{random.randint(1, 5):02d}",
            "order_id": order_id,
            "quantity": qty,
            "unit_price": price,
            "stock_after": stock[product] if kind.startswith("inventory") or kind in ("purchase", "product_returned") else None,
            "device_type": random.choice(["desktop", "mobile", "tablet"]),
            "traffic_source": random.choice(["organic", "paid", "direct", "email", "social"]),
            "source": "synthetic-generator"
        })
    if invalid_rate > 0:
        invalid_count = max(1, int(count * invalid_rate))
        for index in range(invalid_count):
            position = random.randrange(len(events))
            events[position]["event_type"] = "unknown_event"
    if duplicate_rate > 0:
        duplicate_count = max(1, int(count * duplicate_rate))
        for _ in range(duplicate_count):
            events.append(dict(random.choice(events)))
    return events

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=5000)
    ap.add_argument("--output", default="data/bronze/events.jsonl")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--customer-count", type=int, default=250)
    ap.add_argument("--product-count", type=int, default=30)
    ap.add_argument("--period-days", type=int, default=14)
    ap.add_argument("--invalid-rate", type=float, default=0.0)
    ap.add_argument("--duplicate-rate", type=float, default=0.0)
    args = ap.parse_args()
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    events = make_events(
        args.count, args.seed, args.customer_count, args.product_count,
        args.period_days, args.invalid_rate, args.duplicate_rate
    )
    with out.open("a", encoding="utf-8") as f:
        for event in events: f.write(json.dumps(event) + "\n")
    print(f"Wrote {len(events)} events to {out}")
if __name__ == "__main__": main()
