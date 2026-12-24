"""Creates synthetic device events and master data for three days. Fixed seed, fictional hospitals.
Run:  python tools/generate_data.py      (then tools/run_legacy.sh to rebuild the legacy baseline)
"""
import csv
import json
import os
import random
import shutil
from datetime import datetime, timedelta

random.seed(11)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
START, DAYS = datetime(2025, 3, 3), 3


def write(name, rows):
    os.makedirs(f"{ROOT}/master", exist_ok=True)
    with open(f"{ROOT}/master/{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    facilities = [dict(facility_id="F01", facility_name="Lakeview Medical Center", city="Austin"), dict(facility_id="F02", facility_name="Cedar Hill Hospital", city="Denver")]
    zone_types = [("Storage", "STORAGE"), ("Emergency", "CARE"), ("ICU", "CARE"), ("Operating Room", "CARE"), ("Ward A", "CARE"), ("Ward B", "CARE"), ("Biomed Workshop", "MAINTENANCE")]
    zones, gateways = [], []
    for f in facilities:
        for i, (n, t) in enumerate(zone_types, 1):
            z = dict(zone_id=f"{f['facility_id']}-Z{i:02d}", facility_id=f["facility_id"], zone_name=n, zone_type=t)
            zones.append(z)
            for tech in ("BLE", "WIFI"):
                gateways.append(dict(gateway_id=f"{z['zone_id']}-{tech}", zone_id=z["zone_id"], technology=tech, status="ACTIVE"))
    kinds = ["Infusion Pump", "Wheelchair", "Ventilator", "Patient Monitor", "ECG Machine"]
    assets, tags = [], []
    for i in range(1, 41):
        assets.append(dict(asset_id=f"AST{i:04d}", asset_name=f"{kinds[i % 5]} {i:02d}", asset_type=kinds[i % 5], facility_id=random.choice(facilities)["facility_id"], purchase_date=f"20{random.randint(18, 24)}-0{random.randint(1, 9)}-15"))
        tags.append(dict(tag_id=f"TAG{i:04d}", asset_id=f"AST{i:04d}", technology=random.choice(["BLE", "BLE", "WIFI"])))
    for name, rows in dict(facilities=facilities, zones=zones, gateways=gateways, assets=assets, tags=tags).items():
        write(name, rows)

    seq = iter(range(1, 10 ** 7))
    events = {d: [] for d in range(DAYS)}
    for n, (asset, tag) in enumerate(zip(assets, tags)):
        local = [z for z in zones if z["facility_id"] == asset["facility_id"]]
        zone, battery = random.choice(local), random.uniform(12, 100)
        silent_from = START + timedelta(days=2, hours=random.randint(0, 8)) if n % 13 == 0 else None
        t = START + timedelta(minutes=random.randint(0, 14), seconds=random.randint(0, 59))
        while t < START + timedelta(days=DAYS):
            if silent_from and t >= silent_from:
                break
            if random.random() < .06:
                zone = random.choice(local)
            battery = max(1, battery - random.uniform(0, .06))
            heard = [(zone, random.randint(-65, -40))]
            if random.random() < .45:                             # a neighbouring gateway hears it too, but weaker
                heard.append((random.choice([z for z in local if z is not zone]), random.randint(-95, -70)))
            for z, rssi in heard:
                e = dict(event_id=f"E{next(seq):07d}", tag_id=tag["tag_id"], gateway_id=f"{z['zone_id']}-{tag['technology']}", rssi=rssi, battery_pct=round(battery, 1), event_ts=t.strftime("%Y-%m-%d %H:%M:%S"))
                day = events[(t - START).days]
                day.append(e)
                r = random.random()
                if r < .004:
                    day.append(dict(e))                           # gateway sends the same event twice
                elif r < .006:
                    day.append(dict(e, event_id=f"E{next(seq):07d}", tag_id=None))
                elif r < .008:
                    day.append(dict(e, event_id=f"E{next(seq):07d}", gateway_id="GW-UNKNOWN"))
                elif r < .010:
                    day.append(dict(e, event_id=f"E{next(seq):07d}", rssi=20))
                elif r < .012:
                    day.append(dict(e, event_id=f"E{next(seq):07d}", event_ts="not-a-date"))
            t += timedelta(minutes=random.randint(12, 18), seconds=random.randint(0, 59))
            if random.random() < .004:
                t += timedelta(hours=random.randint(2, 5))        # out of coverage for a while
    for d, rows in events.items():
        day = f"{START + timedelta(days=d):%Y-%m-%d}"
        os.makedirs(f"{ROOT}/events/{day}", exist_ok=True)
        random.shuffle(rows)
        with open(f"{ROOT}/events/{day}/device_events.json", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)


if __name__ == "__main__":
    main()
