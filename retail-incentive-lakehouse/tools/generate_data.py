"""Creates the synthetic source files in data/raw (three monthly deliveries). Fixed seed, fictional names.
Run:  python tools/generate_data.py
"""
import calendar
import csv
import json
import os
import random
import shutil
from datetime import datetime, timedelta

random.seed(7)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
MONTHS = ["2025-01", "2025-02", "2025-03"]
CATEGORIES = {"Beverages": (40, 120), "Snacks": (15, 90), "Personal Care": (60, 400)}
SALES_COLUMNS = ["txn_id", "txn_type", "original_txn_id", "retailer_id", "product_category", "sku", "quantity", "unit_price", "discount_amount", "net_amount", "txn_timestamp"]


def write(path, rows, columns=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, columns or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def schemes(month):
    """Retailer schemes are slab based; the distributor scheme is tiered. Rates change in March."""
    march = month == "2025-03"
    slab = lambda *r: [dict(from_value=a, to_value=b, rate_pct=c) for a, b, c in r]
    return [
        dict(scheme_id="SCH-BEV", scheme_name="Beverages Booster", payee_type="RETAILER", product_category="Beverages", calc_method="SLAB",
             slabs=slab((0, 80, 0), (80, 100, 1.5), (100, 120, 3.0), (120, None, 4.5 if not march else 5.0))),
        dict(scheme_id="SCH-SNK", scheme_name="Snacks Sprint", payee_type="RETAILER", product_category="Snacks", calc_method="SLAB",
             slabs=slab((0, 90, 0), (90, 100, 2.0), (100, 110, 3.5), (110, None, 5.0))),
        dict(scheme_id="SCH-PC", scheme_name="Personal Care Push" if not march else "Personal Care Push 2.0", payee_type="RETAILER", product_category="Personal Care", calc_method="SLAB",
             slabs=slab((0, 85, 0), (85, 100, 1.0 if not march else 1.5), (100, None, 2.5))),
        dict(scheme_id="SCH-DIST", scheme_name="Distributor Commission", payee_type="DISTRIBUTOR", product_category="ALL", calc_method="TIERED",
             slabs=slab((0, 200000, 0.5), (200000, 500000, 1.0), (500000, None, 1.5))),
    ]


def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    regions = {"South": ["Bengaluru", "Chennai", "Kochi"], "West": ["Mumbai", "Pune", "Surat"], "North": ["Delhi", "Jaipur"], "East": ["Kolkata", "Patna"]}
    distributors = [dict(distributor_id=f"D{i:03d}", distributor_name=f"{n} Distribution", region=r) for i, (n, r) in enumerate(
        [("Deccan", "South"), ("Coastal", "South"), ("Sahyadri", "West"), ("Aravali", "North"), ("Ganga", "North"), ("Delta", "East")], 1)]
    retailers = []
    for i in range(1, 61):
        d = random.choice(distributors)
        retailers.append(dict(retailer_id=f"R{i:04d}", retailer_name=f"{random.choice(['Sri', 'New', 'City', 'Royal', 'Metro', 'Green'])} {random.choice(['Mart', 'Stores', 'Bazaar', 'Traders', 'Super'])} {i}",
                              distributor_id=d["distributor_id"], region=d["region"], city=random.choice(regions[d["region"]]), tier=random.choice(["Gold", "Silver", "Silver", "Bronze"])))
    strength = {r["retailer_id"]: random.uniform(.6, 1.5) for r in retailers}
    seq, history = iter(range(1, 10 ** 6)), []

    for n, month in enumerate(MONTHS):
        if n:                                                      # hierarchy changes: tier, distributor, new shop, closed shop
            for r in random.sample(retailers, 5):
                r["tier"] = random.choice([t for t in ("Gold", "Silver", "Bronze") if t != r["tier"]])
            for r in random.sample(retailers, 3):
                d = random.choice([d for d in distributors if d["distributor_id"] != r["distributor_id"]])
                r.update(distributor_id=d["distributor_id"], region=d["region"], city=random.choice(regions[d["region"]]))
            new = dict(retailers[n], retailer_id=f"R{60 + n:04d}", retailer_name=f"Fresh Corner {60 + n}", tier="Bronze")
            retailers.append(new)
            strength[new["retailer_id"]] = 1.0
        if n == 2:
            retailers = [r for r in retailers if r["retailer_id"] != "R0050"]
        year, mon = map(int, month.split("-"))
        last = calendar.monthrange(year, mon)[1]
        when = lambda: datetime(year, mon, random.randint(1, last), random.randint(9, 20), random.randint(0, 59), random.randint(0, 59))
        rows = []
        for r in retailers:
            for cat, (lo, hi) in CATEGORIES.items():
                for _ in range(random.randint(8, 14)):
                    qty, price = random.randint(20, 120), round(random.uniform(lo, hi), 2)
                    disc = round(qty * price * random.choice([0, 0, .02, .05]), 2)
                    qty = max(1, int(qty * strength[r["retailer_id"]]))
                    disc = min(disc, round(qty * price * .05, 2))
                    rows.append(dict(txn_id=f"T{next(seq):07d}", txn_type="SALE", original_txn_id="", retailer_id=r["retailer_id"], product_category=cat, sku=f"{cat[:3].upper()}-{random.randint(1, 20):03d}",
                                     quantity=qty, unit_price=f"{price:.2f}", discount_amount=f"{disc:.2f}", net_amount=f"{qty * price - disc:.2f}", txn_timestamp=when().strftime("%Y-%m-%d %H:%M:%S")))

        def undo(sale, kind, at):
            return dict(sale, txn_id=f"T{next(seq):07d}", txn_type=kind, original_txn_id=sale["txn_id"], txn_timestamp=at.strftime("%Y-%m-%d %H:%M:%S"))

        sales = list(rows)
        same_month = random.sample(sales, 45)
        for s in same_month:                                       # returned / cancelled in the same month
            at = datetime.strptime(s["txn_timestamp"], "%Y-%m-%d %H:%M:%S") + timedelta(hours=random.randint(1, 30))
            at = min(at, datetime(year, mon, last, 23, 59, 59))
            rows.append(undo(s, random.choice(["RETURN", "CANCEL"]), at))
        used = {s["txn_id"] for s in same_month}
        if n:                                                      # returned after the incentive was already paid -> clawback
            for s in random.sample(history, 40):
                rows.append(undo(s, "RETURN", when()))
                history.remove(s)
        history += [s for s in sales if s["txn_id"] not in used]

        bad = [dict(random.choice(sales), txn_id=f"T{next(seq):07d}") for _ in range(6)]
        bad[0]["retailer_id"] = "R9999"
        bad[1]["quantity"] = "-5"
        bad[2]["net_amount"] = "1.00"
        bad[3]["txn_timestamp"] = "31/31/2025"
        bad[4].update(txn_type="RETURN", original_txn_id="T9999999")
        bad[5]["product_category"] = "Electronics"
        rows += bad
        random.shuffle(rows)
        rows += random.sample(rows, 4)                             # rows sent twice

        targets = [dict(period=month, retailer_id=r["retailer_id"], product_category=c,
                        target_amount=f"{round(11 * 70 * (lo + hi) / 2 * random.uniform(.75, 1.25), -2):.2f}") for r in retailers for c, (lo, hi) in CATEGORIES.items()]
        folder = f"{ROOT}/{month}"
        write(f"{folder}/sales_transactions.csv", rows, SALES_COLUMNS)
        write(f"{folder}/retailers.csv", retailers)
        write(f"{folder}/distributors.csv", distributors)
        write(f"{folder}/targets.csv", targets)
        with open(f"{folder}/schemes.json", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(s) + "\n" for s in schemes(month))


if __name__ == "__main__":
    main()
