"""Writes the MySQL seed and the two daily change scripts in db/mysql. Fixed seed; all people are invented.
Run:  python tools/generate_data.py      (then tools/extract_from_mysql.py to rebuild data/raw)
"""
import os
import random
from datetime import date, datetime, timedelta

random.seed(23)
DB = os.path.join(os.path.dirname(__file__), "..", "db", "mysql")
D1, D2, D3 = datetime(2025, 6, 1), datetime(2025, 6, 2), datetime(2025, 6, 3)      # extract dates
DEPTS = {"DEP01": "Cardiology", "DEP02": "Orthopedics", "DEP03": "Pediatrics", "DEP04": "General Medicine", "DEP05": "Dermatology", "DEP06": "Neurology"}
TESTS = {"Complete Blood Count": 350, "Lipid Profile": 700, "Thyroid Panel": 600, "HbA1c": 450, "X-Ray": 800, "MRI": 5500}
MEDS = {"Paracetamol 500mg": 2, "Amoxicillin 500mg": 9, "Atorvastatin 10mg": 6, "Cetirizine 10mg": 3, "Metformin 500mg": 4, "Pantoprazole 40mg": 7}
state = {t: {} for t in ("departments", "doctors", "patients", "appointments", "lab_orders", "prescriptions", "invoices", "payments")}
out, counters = [], {}


def sql(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return f"{v:.2f}" if isinstance(v, float) else str(v)
    return "'" + str(v).replace("'", "''") + "'"


def put(table, key, **row):
    """Insert or update one row, in memory and in the script."""
    if key in state[table]:
        state[table][key].update(row)
        name = table[:-1] + "_id"
        out.append(f"UPDATE {table} SET {', '.join(f'{k} = {sql(v)}' for k, v in row.items())} WHERE {name} = '{key}';")
    else:
        state[table][key] = row
        out.append((table, row))


def flush(filename, comment):
    """Groups consecutive inserts into multi-row statements to keep the files small."""
    lines, block, current = [f"-- {comment}", "USE ensurehealthplus;"], [], None

    def close():
        if block:
            lines.append(f"INSERT INTO {current[0]} ({', '.join(current[1])}) VALUES\n" + ",\n".join(block) + ";")
            block.clear()
    for item in out:
        if isinstance(item, str):
            close(); current = None
            lines.append(item)
            continue
        table, row = item
        if current != (table, tuple(row)) or len(block) >= 200:
            close()
        current = (table, tuple(row))
        block.append("(" + ", ".join(sql(v) for v in row.values()) + ")")
    close()
    out.clear()
    with open(f"{DB}/{filename}", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def new_id(prefix):
    counters[prefix] = counters.get(prefix, 0) + 1
    return f"{prefix}{counters[prefix]:05d}"


def add_patient(ts):
    pid = new_id("P")
    first, last = random.choice(["Asha", "Ravi", "Meera", "Arjun", "Kavya", "Imran", "Neha", "Vikram", "Sara", "John"]), random.choice(["Rao", "Shetty", "Khan", "Iyer", "Das", "Gowda", "Nair", "Thomas"])
    reg = ts.date() - timedelta(days=random.randint(0, 600))
    put("patients", pid, patient_id=pid, first_name=first, last_name=last, birth_date=str(date(1945, 1, 1) + timedelta(days=random.randint(0, 28000))), gender=random.choice(["Male", "Female"]),
        phone=f"55500{random.randint(0, 99999):05d}", email=f"{first.lower()}.{pid.lower()}@example.com", city=random.choice(["Bengaluru", "Mysuru", "Hubballi", "Mangaluru"]), registered_on=str(reg), updated_at=str(ts))
    return pid


def book(pid, when, ts, status="SCHEDULED"):
    aid = new_id("A")
    put("appointments", aid, appointment_id=aid, patient_id=pid, doctor_id=random.choice(list(state["doctors"])), scheduled_at=str(when), status=status, updated_at=str(ts))
    return aid


def complete(aid, ts):
    """Everything that follows a completed visit: lab, pharmacy, invoice, payment."""
    a = state["appointments"][aid]
    when = datetime.fromisoformat(a["scheduled_at"])
    lab = pharmacy = 0.0
    if random.random() < .45:
        test = random.choice(list(TESTS)); lid = new_id("L"); lab = float(TESTS[test])
        reported = when + timedelta(hours=random.uniform(2, 40))
        done = reported < ts
        put("lab_orders", lid, lab_order_id=lid, appointment_id=aid, test_name=test, ordered_at=str(when), reported_at=str(reported.replace(microsecond=0)) if done else None,
            result_flag=random.choice(["NORMAL", "NORMAL", "ABNORMAL"]) if done else "PENDING", updated_at=str(ts))
    if random.random() < .55:
        med = random.choice(list(MEDS)); rid = new_id("R"); qty = random.choice([10, 15, 30])
        pharmacy = float(qty * MEDS[med])
        put("prescriptions", rid, prescription_id=rid, appointment_id=aid, medicine_name=med, quantity=qty, unit_price=float(MEDS[med]), updated_at=str(ts))
    fee = state["doctors"][a["doctor_id"]]["consultation_fee"]
    discount = round((fee + lab + pharmacy) * random.choice([0, 0, 0, .1]), 2)
    total = round(fee + lab + pharmacy - discount, 2)
    iid = new_id("I")
    kind = random.choices(["PAID", "PARTIAL", "UNPAID"], [75, 10, 15])[0]
    put("invoices", iid, invoice_id=iid, appointment_id=aid, patient_id=a["patient_id"], invoice_date=str(when.date()), consultation_amount=fee, lab_amount=lab, pharmacy_amount=pharmacy,
        discount_amount=discount, total_amount=total, status=kind, updated_at=str(ts))
    if kind != "UNPAID":
        pay(iid, total if kind == "PAID" else round(total / 2, 2), min(when + timedelta(hours=1), ts), ts)


def pay(iid, amount, when, ts):
    yid = new_id("Y")
    put("payments", yid, payment_id=yid, invoice_id=iid, paid_at=str(when), amount=amount, method=random.choice(["CARD", "UPI", "CASH", "INSURANCE"]), status="SUCCESS", updated_at=str(ts))
    return yid


def main():
    os.makedirs(DB, exist_ok=True)
    ts = D1 - timedelta(hours=2)
    for k, v in DEPTS.items():
        put("departments", k, department_id=k, department_name=v, updated_at=str(ts))
    for i in range(18):
        did = new_id("DOC")
        put("doctors", did, doctor_id=did, doctor_name=f"Dr. {random.choice('ABCDEFGHJKLMNPRSTV')}. {random.choice(['Menon', 'Hegde', 'Pinto', 'Reddy', 'Bose', 'Ali', 'Kulkarni'])}", department_id=list(DEPTS)[i % 6],
            consultation_fee=float(random.choice([400, 500, 600, 800, 1000])), daily_slots=random.choice([6, 8, 10]), updated_at=str(ts))
    pids = [add_patient(ts) for _ in range(300)]
    slot = lambda d: datetime(d.year, d.month, d.day, random.randint(9, 16), random.choice([0, 15, 30, 45]))
    for _ in range(1000):                                                           # history: May
        aid = book(random.choice(pids), slot(date(2025, 5, 1) + timedelta(days=random.randint(0, 30))), ts, random.choices(["COMPLETED", "NO_SHOW", "CANCELLED"], [80, 11, 9])[0])
        if state["appointments"][aid]["status"] == "COMPLETED":
            complete(aid, ts)
    future = [book(random.choice(pids), slot(d), ts) for d in (date(2025, 6, 1), date(2025, 6, 2), date(2025, 6, 3)) for _ in range(35)]

    # Problems planted in the first load
    P, A, I, L, R, Y = (list(state[t]) for t in ("patients", "appointments", "invoices", "lab_orders", "prescriptions", "payments"))
    put("patients", P[10], phone="12345"); put("patients", P[20], birth_date="2031-01-01"); put("patients", P[30], first_name=None)
    a = book("P99999", slot(date(2025, 5, 20)), ts, "NO_SHOW")                      # patient does not exist
    late = book("P00305", slot(date(2025, 6, 2)), ts)                               # patient P00305 is registered on day 2
    b = book(P[1], slot(date(2025, 5, 21)), ts, "DONE")                             # status that does not exist
    put("invoices", I[5], total_amount=state["invoices"][I[5]]["total_amount"] + 100)
    lab = next(x for x in L if state["lab_orders"][x]["reported_at"]); put("lab_orders", lab, reported_at="2025-04-01 08:00:00")
    put("prescriptions", R[3], quantity=-10)
    ghost = pay("I99999", 500.0, ts, ts)                                            # payment without an invoice
    # Two business defects: rows are valid one by one, but wrong together. Found by the QA suite.
    paid = [i for i in I[50:] if state["invoices"][i]["status"] == "PAID"]
    extra = pay(paid[0], state["invoices"][paid[0]]["total_amount"], ts, ts)        # paid twice
    unpaid = next(i for i in I[50:] if state["invoices"][i]["status"] == "UNPAID"); put("invoices", unpaid, status="PAID")   # marked PAID, no payment
    flush("02_seed.sql", "Initial load: May 2025 history")

    for n, (day, name) in enumerate(((D2, "03_changes_day2.sql"), (D3, "04_changes_day3.sql"))):
        ts = day - timedelta(hours=2)
        for _ in range(6):
            pids.append(add_patient(ts))
        for pid in random.sample(P[40:], 5):
            put("patients", pid, phone=f"55500{random.randint(0, 99999):05d}", updated_at=str(ts))
        for aid in [x for x in future if state["appointments"][x]["scheduled_at"][:10] == str((day - timedelta(days=1)).date())]:
            status = random.choices(["COMPLETED", "NO_SHOW", "CANCELLED"], [80, 11, 9])[0]
            put("appointments", aid, status=status, updated_at=str(ts))
            if status == "COMPLETED":
                complete(aid, ts)
        for lid, l in list(state["lab_orders"].items()):
            if l["result_flag"] == "PENDING" and l["updated_at"] < str(ts):
                put("lab_orders", lid, reported_at=str(ts - timedelta(hours=random.randint(1, 5))), result_flag=random.choice(["NORMAL", "ABNORMAL"]), updated_at=str(ts))
        open_invoices = [i for i, v in state["invoices"].items() if v["status"] == "PARTIAL" and v["updated_at"] < str(ts)]
        for iid in random.sample(open_invoices, 8):                                 # second instalment
            inv = state["invoices"][iid]
            already = sum(y["amount"] for y in state["payments"].values() if y["invoice_id"] == iid)
            pay(iid, round(inv["total_amount"] - already, 2), ts, ts)
            put("invoices", iid, status="PAID", updated_at=str(ts))
        if n == 0:                                                                  # the hospital corrects master data
            put("patients", P[10], phone="5550012345", updated_at=str(ts))
            put("appointments", b, status="COMPLETED", updated_at=str(ts))
        else:                                                                       # and the billing defects
            put("payments", extra, status="REFUNDED", updated_at=str(ts))
            put("invoices", unpaid, status="UNPAID", updated_at=str(ts))
        flush(name, f"Changes of the day before {day:%Y-%m-%d}")


if __name__ == "__main__":
    main()
