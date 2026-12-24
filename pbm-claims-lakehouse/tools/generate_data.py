"""Creates the synthetic source files in data/raw. Fixed seed, so it always gives the same data.

Everything is fictional: NDCs use the made-up labeler 99999, member ids and NPIs are invented.
Run:  python tools/generate_data.py
"""
import csv
import os
import random
import shutil
from datetime import date, datetime, timedelta

random.seed(42)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
START, DAYS, CLAIMS_PER_DAY = date(2025, 1, 1), 10, 400

COLUMNS = [
    "authorization_number", "transaction_code", "transaction_status", "bin_number", "pcn", "group_id",
    "cardholder_id", "service_provider_id", "prescriber_id", "prescription_ref_number", "fill_number",
    "date_of_service", "product_service_id", "quantity_dispensed", "days_supply", "ingredient_cost_paid",
    "dispensing_fee_paid", "patient_pay_amount", "total_amount_paid", "reject_code", "submitted_at",
]


def write(path, columns, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, columns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def reference():
    plans = [
        dict(plan_id="PLN01", plan_name="Aloha Medicaid FFS", line_of_business="Medicaid FFS", bin_number="999001", pcn="ALOHAFFS", group_id="GRPA1"),
        dict(plan_id="PLN02", plan_name="Aloha Medicaid MCO", line_of_business="Medicaid MCO", bin_number="999001", pcn="ALOHAMCO", group_id="GRPA2"),
        dict(plan_id="PLN03", plan_name="Pioneer Commercial PPO", line_of_business="Commercial", bin_number="999002", pcn="PIONEER", group_id="GRPB1"),
        dict(plan_id="PLN04", plan_name="Silver Years Part D", line_of_business="Medicare Part D", bin_number="999003", pcn="SILVERD", group_id="GRPC1"),
    ]
    drug_list = [
        ("Metformin HCl", "500 MG", "Antidiabetic", "G", 0.05, 60), ("Metformin HCl", "1000 MG", "Antidiabetic", "G", 0.08, 60),
        ("Insulin Glargine", "100 U/ML", "Antidiabetic", "B", 9.50, 15), ("Semaglutide", "1 MG/DOSE", "Antidiabetic", "B", 310.0, 3),
        ("Atorvastatin", "20 MG", "Cardiovascular", "G", 0.07, 30), ("Atorvastatin", "40 MG", "Cardiovascular", "G", 0.09, 30),
        ("Lisinopril", "10 MG", "Cardiovascular", "G", 0.04, 30), ("Amlodipine", "5 MG", "Cardiovascular", "G", 0.04, 30),
        ("Apixaban", "5 MG", "Cardiovascular", "B", 9.10, 60), ("Losartan", "50 MG", "Cardiovascular", "G", 0.06, 30),
        ("Albuterol HFA", "90 MCG", "Respiratory", "G", 3.90, 8.5), ("Fluticasone-Salmeterol", "250-50 MCG", "Respiratory", "G", 1.60, 60),
        ("Montelukast", "10 MG", "Respiratory", "G", 0.12, 30), ("Sertraline", "50 MG", "Behavioral Health", "G", 0.08, 30),
        ("Escitalopram", "10 MG", "Behavioral Health", "G", 0.09, 30), ("Aripiprazole", "5 MG", "Behavioral Health", "G", 0.21, 30),
        ("Amoxicillin", "500 MG", "Anti-infective", "G", 0.11, 21), ("Azithromycin", "250 MG", "Anti-infective", "G", 0.95, 6),
        ("Oseltamivir", "75 MG", "Anti-infective", "G", 2.40, 10), ("Adalimumab", "40 MG/0.4ML", "Specialty Immunology", "B", 2850.0, 2),
        ("Etanercept", "50 MG/ML", "Specialty Immunology", "B", 1480.0, 4), ("Omeprazole", "20 MG", "Gastrointestinal", "G", 0.06, 30),
        ("Pantoprazole", "40 MG", "Gastrointestinal", "G", 0.07, 30), ("Gabapentin", "300 MG", "Pain & Neurology", "G", 0.09, 90),
    ]
    drugs = [dict(ndc=f"99999{1000 + i:04d}{10 + i % 5:02d}", drug_name=n, strength=s, therapeutic_class=c, brand_generic=bg,
                  unit_cost=f"{u:.2f}", typical_quantity=q) for i, (n, s, c, bg, u, q) in enumerate(drug_list)]
    pharmacies = [dict(npi=f"19{i:08d}", pharmacy_name=f"{a} Pharmacy #{i:02d}", pharmacy_type=t, city=c, state=st)
                  for i, (a, t, c, st) in enumerate(random.choices(
                      [("Harbor", "Retail", "Honolulu", "HI"), ("Lakeside", "Retail", "Hilo", "HI"), ("Summit", "Retail", "Denver", "CO"),
                       ("Evergreen", "Specialty", "Portland", "OR"), ("CarePoint", "Long Term Care", "Austin", "TX"), ("Mailwell", "Mail Order", "Phoenix", "AZ")], k=30), 1)]
    prescribers = [dict(npi=f"15{i:08d}", prescriber_name=f"Dr. {random.choice('ABCDEFGHJKLMNPRST')}. {random.choice(['Rivera', 'Chen', 'Okafor', 'Kealoha', 'Patel', 'Novak', 'Haddad', 'Larsen'])}",
                        specialty=random.choice(["Family Medicine", "Internal Medicine", "Cardiology", "Endocrinology", "Psychiatry", "Rheumatology"]))
                   for i in range(1, 61)]
    members = []
    for i in range(1, 801):
        p = random.choices(plans, [4, 3, 2, 2])[0]
        dob = date(1935 if p["plan_id"] == "PLN04" else 1960, 1, 1) + timedelta(days=random.randint(0, 7000 if p["plan_id"] == "PLN04" else 20000))
        members.append(dict(member_id=f"M{i:09d}", plan_id=p["plan_id"], birth_date=dob.isoformat(), gender=random.choice("MF"),
                            coverage_start="2024-01-01", coverage_end="9999-12-31" if random.random() > .04 else "2024-12-31"))
    rejects = [("07", "M/I Cardholder ID"), ("19", "M/I Days Supply"), ("21", "M/I Product/Service ID"), ("25", "M/I Prescriber ID"),
               ("41", "Submit Bill To Other Processor Or Primary Payer"), ("65", "Patient Is Not Covered"), ("69", "Filled After Coverage Terminated"),
               ("70", "Product/Service Not Covered"), ("75", "Prior Authorization Required"), ("76", "Plan Limitations Exceeded"),
               ("79", "Refill Too Soon"), ("88", "DUR Reject Error")]
    rejects = [dict(reject_code=c, reject_description=d) for c, d in rejects]
    for name, rows in dict(plans=plans, drugs=drugs, pharmacies=pharmacies, prescribers=prescribers, members=members, reject_codes=rejects).items():
        write(f"{ROOT}/reference/{name}.csv", list(rows[0]), rows)
    return plans, drugs, pharmacies, prescribers, members


def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    plans, drugs, pharmacies, prescribers, members = reference()
    plan_by_id = {p["plan_id"]: p for p in plans}
    files = {START + timedelta(days=d): [] for d in range(DAYS)}
    auth = iter(range(1, 10 ** 6))
    rx = iter(range(7000001, 8000000))

    def new_auth():
        return f"A{next(auth):09d}"

    def reversal(claim, when):
        r = dict(claim, authorization_number=new_auth(), transaction_code="B2", transaction_status="A", quantity_dispensed="", days_supply="",
                 ingredient_cost_paid="", dispensing_fee_paid="", patient_pay_amount="", total_amount_paid="", reject_code="")
        r["submitted_at"] = when.strftime("%Y-%m-%d %H:%M:%S")
        return r

    for day in list(files):
        for _ in range(CLAIMS_PER_DAY):
            m, d = random.choice(members), random.choices(drugs, [1 if float(x["unit_cost"]) > 100 else 6 for x in drugs])[0]
            plan = plan_by_id[m["plan_id"]]
            qty = d["typical_quantity"] * random.choice([1, 1, 1, 2, 3])
            days_supply = random.choice([30, 30, 30, 60, 90]) if d["therapeutic_class"] != "Anti-infective" else random.choice([5, 7, 10])
            at = datetime(day.year, day.month, day.day, random.randint(8, 19), random.randint(0, 59), random.randint(0, 59))
            c = dict(authorization_number=new_auth(), transaction_code="B1", bin_number=plan["bin_number"], pcn=plan["pcn"], group_id=plan["group_id"],
                     cardholder_id=m["member_id"], service_provider_id=random.choice(pharmacies)["npi"], prescriber_id=random.choice(prescribers)["npi"],
                     prescription_ref_number=str(next(rx)), fill_number=str(random.choice([0, 0, 0, 1, 2])), date_of_service=day.strftime("%Y%m%d"),
                     product_service_id=d["ndc"], quantity_dispensed=f"{qty:g}", days_supply=str(days_supply), submitted_at=at.strftime("%Y-%m-%d %H:%M:%S"))
            reject = None
            if m["coverage_end"] < day.isoformat():
                reject = "69"
            elif float(d["unit_cost"]) > 100 and random.random() < .45:
                reject = "75"
            elif random.random() < .13:
                reject = random.choice(["79", "79", "79", "70", "76", "88", "41", "65"])
            if reject:
                c.update(transaction_status="R", ingredient_cost_paid="0.00", dispensing_fee_paid="0.00", patient_pay_amount="0.00", total_amount_paid="0.00", reject_code=reject)
                files[day].append(c)
                if reject == "79" and random.random() < .3:      # pharmacy resubmits the same fill later and it pays
                    paid = dict(c, authorization_number=new_auth(), reject_code="", submitted_at=(at + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"))
                    price(paid, d, qty, plan)
                    files[day].append(paid)
                continue
            price(c, d, qty, plan)
            files[day].append(c)
            if random.random() < .07:                             # reversal, same day up to 4 days later
                lag = random.choice([0, 0, 1, 2, 4])
                when = at + timedelta(days=lag, minutes=random.randint(5, 60))
                if when.date() in files:
                    files[when.date()].append(reversal(c, when))
                    if random.random() < .3:                      # corrected rebill of the same prescription
                        again = dict(c, authorization_number=new_auth(), submitted_at=(when + timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S"))
                        files[when.date()].append(again)

    days = list(files)
    # A reversal that reaches us a day BEFORE its billing claim (out-of-order files)
    for i in (2, 5):
        c = next(r for r in files[days[i]] if r["transaction_code"] == "B1" and r["transaction_status"] == "P" and
                 not any(x is not r and x["prescription_ref_number"] == r["prescription_ref_number"] for d2 in days for x in files[d2]))
        files[days[i]].append(reversal(c, datetime.strptime(c["submitted_at"], "%Y-%m-%d %H:%M:%S") + timedelta(minutes=30)))
        files[days[i]].remove(c)
        files[days[i + 1]].append(c)
    # Two reversals whose original claim never arrives
    for i in (3, 7):
        ghost = dict(files[days[i]][0], prescription_ref_number=f"699999{i}", transaction_status="P")
        files[days[i]].append(reversal(ghost, datetime(2025, 1, days[i].day, 20, 0, 0)))

    # Bad rows: two for each data-quality rule
    breakers = [
        lambda r: r.update(transaction_code="B9"), lambda r: r.update(product_service_id=r["product_service_id"][:9]),
        lambda r: r.update(cardholder_id=random.choice(["", "12345"])), lambda r: r.update(date_of_service=random.choice(["20251399", "20270101"])),
        lambda r: r.update(quantity_dispensed=random.choice(["0", "-30", "ABC"])), lambda r: r.update(days_supply=random.choice(["0", "999"])),
        lambda r: r.update(service_provider_id="12AB"), lambda r: r.update(reject_code="75"),
        lambda r: r.update(total_amount_paid=f"{float(r['total_amount_paid']) + 10:.2f}"),
    ]
    for breaker in breakers * 2:
        day = random.choice(days)
        src = next(r for r in random.sample(files[day], 60) if r["transaction_code"] == "B1" and r["transaction_status"] == "P")
        bad = dict(src, authorization_number=new_auth(), prescription_ref_number=str(next(rx)))
        breaker(bad)
        files[day].append(bad)
    worst = dict(files[days[4]][0], authorization_number=new_auth(), prescription_ref_number=str(next(rx)), product_service_id="BAD", days_supply="0", cardholder_id="")
    files[days[4]].append(worst)                                  # one row that fails several rules at once

    for i, day in enumerate(days):
        rows = files[day]
        random.shuffle(rows)
        rows += random.sample(rows, 5)                            # duplicates inside the file
        write(f"{ROOT}/claims/{day}/claims_{day:%Y%m%d}.csv", COLUMNS, rows)
        if i == 4:                                                # yesterday's file is sent again
            shutil.copy(f"{ROOT}/claims/{days[3]}/claims_{days[3]:%Y%m%d}.csv", f"{ROOT}/claims/{day}/claims_{days[3]:%Y%m%d}_resend.csv")


def price(c, drug, qty, plan):
    ingredient = round(qty * float(drug["unit_cost"]) * random.uniform(.95, 1.05), 2)
    fee = 10.13 if "Medicaid" in plan["line_of_business"] else 1.75
    copay = 0.0 if "Medicaid" in plan["line_of_business"] else min(random.choice([5.0, 10.0, 25.0]), round(ingredient + fee, 2))
    c.update(transaction_status="P", ingredient_cost_paid=f"{ingredient:.2f}", dispensing_fee_paid=f"{fee:.2f}", patient_pay_amount=f"{copay:.2f}",
             total_amount_paid=f"{ingredient + fee - copay:.2f}", reject_code="")


if __name__ == "__main__":
    main()
