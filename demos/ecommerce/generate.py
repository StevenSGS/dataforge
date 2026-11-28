"""Deterministic ecommerce dataset and its star schema.

Fifty thousand orders over two years, generated from a fixed seed so the same
commit always yields byte-identical files. Nothing is downloaded: the point is
to run the same pipeline on a different domain.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20260401
ORDERS = 50_000
CUSTOMERS = 4_000
START = date(2024, 1, 1)
DAYS = 730

REGIONS = [
    ("ES", "Spain", "Europe"),
    ("MX", "Mexico", "North America"),
    ("AR", "Argentina", "South America"),
    ("CO", "Colombia", "South America"),
    ("DE", "Germany", "Europe"),
    ("US", "United States", "North America"),
    ("BR", "Brazil", "South America"),
    ("FR", "France", "Europe"),
]

CHANNELS = ["web", "mobile", "marketplace", "retail"]
SEGMENTS = ["consumer", "smb", "enterprise"]
STATUSES = ["delivered", "shipped", "pending", "cancelled", "returned"]

CATALOG = [
    ("Electronics", "Laptop 14", 899.0),
    ("Electronics", "Laptop 16", 1299.0),
    ("Electronics", "Tablet 11", 449.0),
    ("Electronics", "Monitor 27", 329.0),
    ("Electronics", "Keyboard", 79.0),
    ("Electronics", "Headphones", 149.0),
    ("Electronics", "Webcam", 89.0),
    ("Home", "Desk Lamp", 39.0),
    ("Home", "Office Chair", 259.0),
    ("Home", "Standing Desk", 499.0),
    ("Home", "Bookshelf", 189.0),
    ("Home", "Coffee Maker", 119.0),
    ("Sports", "Running Shoes", 109.0),
    ("Sports", "Yoga Mat", 45.0),
    ("Sports", "Dumbbell Set", 159.0),
    ("Sports", "Bicycle", 649.0),
    ("Books", "Technical Handbook", 59.0),
    ("Books", "Data Modeling", 49.0),
    ("Books", "SQL Practice", 39.0),
    ("Books", "Statistics Primer", 44.0),
]

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _write(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def _customers(rng: random.Random) -> list[list]:
    first = ["ana", "luis", "marta", "diego", "sofia", "hugo", "elena", "pablo", "lucia", "ivan"]
    last = ["garcia", "lopez", "martin", "diaz", "ruiz", "moreno", "alonso", "torres"]
    rows = []
    for index in range(1, CUSTOMERS + 1):
        code, country_name, region_name = REGIONS[rng.randrange(len(REGIONS))]
        name = f"{first[rng.randrange(len(first))]}.{last[rng.randrange(len(last))]}{index}"
        joined = START + timedelta(days=rng.randrange(DAYS))
        rows.append(
            [
                f"C{index:05d}",
                name,
                SEGMENTS[rng.choices([0, 1, 2], weights=[70, 22, 8])[0]],
                code,
                region_name,
                joined.isoformat(),
            ]
        )
    return rows


def _products() -> list[list]:
    return [
        [f"P{index:03d}", name, category, f"{price:.2f}"]
        for index, (category, name, price) in enumerate(CATALOG, start=1)
    ]


def _orders(rng: random.Random, customers: list[list], products: list[list]) -> list[list]:
    rows: list[list] = []
    weights = []
    for day_offset in range(DAYS):
        growth = 1 + (day_offset / DAYS) * 0.6
        weekend = 1.25 if (START + timedelta(days=day_offset)).weekday() >= 5 else 1.0
        weights.append(growth * weekend * rng.uniform(0.85, 1.15))
    scale = ORDERS / sum(weights)
    counts = [max(1, int(w * scale)) for w in weights]
    counts[counts.index(max(counts))] += ORDERS - sum(counts)
    order_id = 0
    for day_offset in range(len(weights)):
        order_date = START + timedelta(days=day_offset)
        for _ in range(counts[day_offset]):
            order_id += 1
            if order_id > ORDERS:
                break
            customer = customers[rng.randrange(len(customers))]
            segment = customer[2]
            channel = rng.choices(CHANNELS, weights=[45, 30, 15, 10])[0]
            product = products[rng.randrange(len(products))]
            quantity = rng.choices([1, 2, 3, 4], weights=[70, 18, 8, 4])[0]
            unit_price = float(product[3])
            if segment == "enterprise":
                quantity += rng.randint(1, 5)
                unit_price *= 0.88
            elif segment == "smb":
                unit_price *= 0.95
            discount = rng.choices([0.0, 0.05, 0.1, 0.15], weights=[65, 18, 12, 5])[0]
            net = quantity * unit_price * (1 - discount)
            status = rng.choices(STATUSES, weights=[78, 10, 5, 4, 3])[0]
            rows.append(
                [
                    f"O{order_id:06d}",
                    order_date.isoformat(),
                    customer[0],
                    product[0],
                    channel,
                    quantity,
                    f"{unit_price:.2f}",
                    f"{discount:.2f}",
                    f"{net:.2f}",
                    status,
                    customer[3],
                ]
            )
        if order_id >= ORDERS:
            break
    return rows


def generate(outdir: Path, source_dir: Path | None = None, seed: int = 0) -> dict:
    rng = random.Random(seed or SEED)
    outdir = Path(outdir)
    customers = _customers(rng)
    products = _products()
    orders = _orders(rng, customers, products)

    region_keys = {code: f"R{index:02d}" for index, (code, _, _) in enumerate(REGIONS, 1)}
    customer_keys = {row[0]: f"CU{index:05d}" for index, row in enumerate(customers, 1)}
    product_keys = {row[0]: f"PR{index:03d}" for index, row in enumerate(products, 1)}
    channel_keys = {name: f"CH{index:02d}" for index, name in enumerate(CHANNELS, 1)}
    status_keys = {name: f"ST{index:02d}" for index, name in enumerate(STATUSES, 1)}

    dim_date = []
    seen_dates: set[str] = set()
    for row in orders:
        day = row[1]
        if day in seen_dates:
            continue
        seen_dates.add(day)
        parsed = date.fromisoformat(day)
        dim_date.append(
            [
                day,
                str(parsed.year),
                str((parsed.month - 1) // 3 + 1),
                str(parsed.month),
                str(parsed.day),
                str(parsed.isoweekday()),
                MONTH_NAMES[parsed.month - 1],
            ]
        )
    dim_date.sort()

    fact = [
        [
            row[0],
            row[1],
            customer_keys[row[2]],
            product_keys[row[3]],
            region_keys[row[10]],
            channel_keys[row[4]],
            status_keys[row[9]],
            str(row[5]),
            row[6],
            row[7],
            row[8],
        ]
        for row in orders
    ]

    _write(
        outdir / "stg_orders.csv",
        ["order_id", "order_date", "customer_id", "product_id", "channel", "quantity",
         "unit_price", "discount", "net_amount", "status", "country_code"],
        orders,
    )
    _write(
        outdir / "dim_customer.csv",
        ["customer_key", "customer_id", "customer_name", "segment", "country_code", "region_key",
         "joined_at"],
        [
            [customer_keys[r[0]], r[0], r[1], r[2], r[3], region_keys[r[3]], r[5]]
            for r in customers
        ],
    )
    _write(
        outdir / "dim_product.csv",
        ["product_key", "product_id", "product_name", "category", "list_price"],
        [[product_keys[r[0]], r[0], r[1], r[2], r[3]] for r in products],
    )
    _write(
        outdir / "dim_region.csv",
        ["region_key", "country_code", "country_name", "region_name"],
        [[region_keys[code], code, name, region] for code, name, region in REGIONS],
    )
    _write(
        outdir / "dim_channel.csv",
        ["channel_key", "channel_name"],
        [[channel_keys[name], name] for name in CHANNELS],
    )
    _write(
        outdir / "dim_status.csv",
        ["status_key", "status_name"],
        [[status_keys[name], name] for name in STATUSES],
    )
    _write(
        outdir / "dim_date.csv",
        ["date_key", "calendar_year", "calendar_quarter", "calendar_month", "calendar_day",
         "weekday_number", "month_name"],
        dim_date,
    )
    _write(
        outdir / "fact_sales.csv",
        ["order_id", "date_key", "customer_key", "product_key", "region_key", "channel_key",
         "status_key", "quantity", "unit_price", "discount", "net_amount"],
        fact,
    )

    return {
        "rows": len(orders) + len(customers) + len(products) + len(REGIONS) + len(dim_date),
        "counts": {
            "orders": len(orders),
            "customers": len(customers),
            "products": len(products),
            "dates": len(dim_date),
        },
    }
