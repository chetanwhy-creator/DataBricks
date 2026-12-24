import os
from datetime import datetime

import pytest

from hospital.qa import load_test_cases, next_defect_state, run_test_case
from hospital.tables import TABLES
from hospital.transforms import cast_columns, check_rows, deidentify_patients, latest_version

QA = os.path.join(os.path.dirname(__file__), "..", "qa", "test_cases.csv")


def rows(spark, name, *records):
    table = TABLES[name]
    schema = ", ".join(f"{c} string" for c in table.columns) + ", _ingested_at timestamp, _row_id string"
    data = [tuple(r.get(c) for c in table.columns) + (datetime(2025, 6, 1), f"r{i}") for i, r in enumerate(records)]
    return cast_columns(spark.createDataFrame(data, schema), table)


PATIENT = dict(patient_id="P1", first_name="Asha", last_name="Rao", birth_date="1990-06-02", gender="Female", phone="5550000001", email="a@example.com", city="Mysuru",
               registered_on="2025-01-01", updated_at="2025-06-01 10:00:00")
APPOINTMENT = dict(appointment_id="A1", patient_id="P1", doctor_id="D1", scheduled_at="2025-06-01 09:00:00", status="COMPLETED", updated_at="2025-06-01 10:00:00")


@pytest.mark.parametrize("change, reasons", [
    ({}, []),
    ({"phone": "12345"}, ["phone_10_digits"]),
    ({"first_name": ""}, ["name_present"]),
    ({"birth_date": "2031-01-01"}, ["birth_date_valid"]),
    ({"birth_date": "32/13/1990"}, ["type:birth_date", "birth_date_valid"]),
    ({"patient_id": " "}, ["key_missing"]),
])
def test_patient_rules(spark, change, reasons):
    assert check_rows(rows(spark, "patients", {**PATIENT, **change}), TABLES["patients"], {}).first().failure_reasons == reasons


def test_orphan_is_found_and_accepted_once_the_parent_exists(spark):
    typed, table = rows(spark, "appointments", APPOINTMENT), TABLES["appointments"]
    doctors = spark.createDataFrame([("D1",)], "doctor_id string")
    before = check_rows(typed, table, {"patient_id": spark.createDataFrame([("P9",)], "patient_id string"), "doctor_id": doctors})
    after = check_rows(typed, table, {"patient_id": spark.createDataFrame([("P1",)], "patient_id string"), "doctor_id": doctors})
    assert before.first().failure_reasons == ["orphan:patient_id"]
    assert after.first().failure_reasons == []


def test_latest_version_wins(spark):
    typed = rows(spark, "appointments", APPOINTMENT, {**APPOINTMENT, "status": "NO_SHOW", "updated_at": "2025-06-02 10:00:00"}, {**APPOINTMENT, "status": "SCHEDULED", "updated_at": "2025-05-01 10:00:00"})
    assert [r.status for r in latest_version(typed, "appointment_id").collect()] == ["NO_SHOW"]


def test_gold_patient_has_no_personal_data(spark):
    result = deidentify_patients(rows(spark, "patients", PATIENT), "2025-06-01")
    assert result.columns == ["patient_key", "gender", "city", "age_band"]
    row = result.first()
    assert row.age_band == "18-39" and "P1" not in row.patient_key


def test_defect_life_cycle():
    d = next_defect_state(None, True, 1)
    assert d is None
    d = next_defect_state(d, False, 2)
    assert (d["status"], d["opened_run"]) == ("OPEN", 2)
    d = next_defect_state(d, False, 3)
    assert (d["status"], d["runs_failed"]) == ("OPEN", 2)
    d = next_defect_state(d, True, 4)
    assert (d["status"], d["closed_run"]) == ("CLOSED", 4)
    d = next_defect_state(d, False, 5)
    assert (d["status"], d["closed_run"]) == ("REOPENED", None)


def test_a_test_case_that_cannot_run_is_blocked_not_passed():
    def broken(_):
        raise ValueError("table not found")
    assert run_test_case(broken, {"sql": "SELECT 1", "expected": "0"}, {}) == ("table not found", "BLOCKED")


def test_test_case_file_is_complete():
    cases = load_test_cases(QA)
    assert len({c["test_case_id"] for c in cases}) == len(cases) == 17
    assert all(all(v for v in c.values()) and c["severity"] in ("Critical", "Major") for c in cases)
