"""Metadata for every hospital table. Adding a table means adding an entry here, not new pipeline code."""
from dataclasses import dataclass, field

MONEY = "decimal(12,2)"


@dataclass(frozen=True)
class Table:
    key: str
    columns: dict                                    # column -> type
    rules: dict = field(default_factory=dict)        # rule name -> SQL condition that is TRUE for a good row
    parents: dict = field(default_factory=dict)      # column -> parent table that must contain the value


# Order matters: parents come before children, so a child can be checked against its parent.
TABLES = {
    "departments": Table("department_id", dict(department_id="string", department_name="string", updated_at="timestamp")),
    "doctors": Table(
        "doctor_id", dict(doctor_id="string", doctor_name="string", department_id="string", consultation_fee=MONEY, daily_slots="int", updated_at="timestamp"),
        {"fee_positive": "consultation_fee > 0", "slots_positive": "daily_slots > 0"}, {"department_id": "departments"}),
    "patients": Table(
        "patient_id", dict(patient_id="string", first_name="string", last_name="string", birth_date="date", gender="string", phone="string", email="string", city="string",
                           registered_on="date", updated_at="timestamp"),
        {"name_present": "first_name IS NOT NULL AND last_name IS NOT NULL", "birth_date_valid": "birth_date <= CAST(updated_at AS DATE)", "phone_10_digits": "phone RLIKE '^[0-9]{10}$'"}),
    "appointments": Table(
        "appointment_id", dict(appointment_id="string", patient_id="string", doctor_id="string", scheduled_at="timestamp", status="string", updated_at="timestamp"),
        {"status_allowed": "status IN ('SCHEDULED','COMPLETED','CANCELLED','NO_SHOW')", "time_present": "scheduled_at IS NOT NULL"},
        {"patient_id": "patients", "doctor_id": "doctors"}),
    "lab_orders": Table(
        "lab_order_id", dict(lab_order_id="string", appointment_id="string", test_name="string", ordered_at="timestamp", reported_at="timestamp", result_flag="string", updated_at="timestamp"),
        {"report_after_order": "reported_at IS NULL OR reported_at >= ordered_at"}, {"appointment_id": "appointments"}),
    "prescriptions": Table(
        "prescription_id", dict(prescription_id="string", appointment_id="string", medicine_name="string", quantity="int", unit_price=MONEY, updated_at="timestamp"),
        {"quantity_positive": "quantity > 0"}, {"appointment_id": "appointments"}),
    "invoices": Table(
        "invoice_id", dict(invoice_id="string", appointment_id="string", patient_id="string", invoice_date="date", consultation_amount=MONEY, lab_amount=MONEY, pharmacy_amount=MONEY,
                           discount_amount=MONEY, total_amount=MONEY, status="string", updated_at="timestamp"),
        {"total_adds_up": "total_amount = consultation_amount + lab_amount + pharmacy_amount - discount_amount", "status_allowed": "status IN ('PAID','PARTIAL','UNPAID')"},
        {"appointment_id": "appointments", "patient_id": "patients"}),
    "payments": Table(
        "payment_id", dict(payment_id="string", invoice_id="string", paid_at="timestamp", amount=MONEY, method="string", status="string", updated_at="timestamp"),
        {"amount_positive": "amount > 0", "status_allowed": "status IN ('SUCCESS','REFUNDED')"}, {"invoice_id": "invoices"}),
}
