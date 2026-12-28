"""API client, monitoring rules, and the configurable quality rule."""
import json
import os

import pytest

from pbm import mock_pa_api
from pbm.api_client import ApiError, PriorAuthClient
from pbm.monitoring import evaluate
from pbm.quality import apply_rules
from pbm.transforms import cast_claims
from test_transforms import bronze, reject_codes  # noqa: F401  (shared test data)

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "api", "prior_authorizations.json")
TOTAL = len(json.load(open(DATA, encoding="utf-8")))


@pytest.fixture
def api():
    server, url = mock_pa_api.start(DATA)
    yield url
    server.shutdown()


def client(url, token=mock_pa_api.TOKEN, **options):
    return PriorAuthClient(url, token, backoff_seconds=0.01, **options)


def test_all_pages_are_read_and_temporary_errors_are_retried(api):
    c = client(api)
    records = c.prior_authorizations()
    assert len(records) == len({r["pa_number"] for r in records}) == TOTAL
    assert TOTAL > 30 and c.retries == 2                      # one 429 and one 503


def test_only_changed_records_are_read(api):
    everything = client(api).prior_authorizations()
    newest = max(r["updated_at"] for r in everything)
    assert client(api).prior_authorizations(updated_since=newest) == [r for r in everything if r["updated_at"] == newest]


def test_mock_system_shows_later_decisions_as_pending():
    record = dict(pa_number="PA1", requested_at="2025-01-02 10:00:00", decided_at="2025-01-04 10:00:00", status="APPROVED", valid_to="2026-01-04", updated_at="2025-01-04 10:00:00")
    assert mock_pa_api.as_known_on([record], "2025-01-01 23:59:59") == []
    assert mock_pa_api.as_known_on([record], "2025-01-03 23:59:59")[0]["status"] == "PENDING"
    assert mock_pa_api.as_known_on([record], "2025-01-05 23:59:59") == [record]


def test_wrong_token_fails_at_once(api):
    c = client(api, token="wrong")
    with pytest.raises(ApiError, match="401"):
        c.prior_authorizations()
    assert c.calls == 1


def test_unreachable_system_fails_after_all_attempts():
    c = client("http://127.0.0.1:9", max_attempts=3)
    with pytest.raises(ApiError, match="after 3 attempts"):
        c.prior_authorizations()


LIMITS = dict(monitor_max_hours_since_load=30, monitor_min_volume_pct=50, monitor_max_quarantine_pct=2, monitor_max_duplicate_pct=5, monitor_max_unmatched_days=3)
HEALTHY = dict(hours_since_load=30, rows_waiting=0, failed_checks=0, quarantine_pct=2, duplicate_pct=5, old_unmatched=0, volume_pct=50)


def test_values_exactly_on_the_limit_are_ok():
    assert {r[3] for r in evaluate(HEALTHY, LIMITS)} == {"OK"}


@pytest.mark.parametrize("metric, value, check, level", [
    ("hours_since_load", 30.1, "hours_since_last_load", "CRITICAL"), ("rows_waiting", 1, "rows_waiting_for_silver", "CRITICAL"),
    ("failed_checks", 1, "failed_reconciliation_checks", "CRITICAL"), ("volume_pct", 49.9, "newest_file_volume_pct", "CRITICAL"),
    ("quarantine_pct", 2.1, "quarantine_pct", "WARN"), ("duplicate_pct", 5.1, "duplicate_pct", "WARN"), ("old_unmatched", 1, "old_unmatched_reversals", "WARN"),
])
def test_each_problem_is_reported_with_an_action(metric, value, check, level):
    problems = [r for r in evaluate({**HEALTHY, metric: value}, LIMITS) if r[3] != "OK"]
    assert [(r[0], r[3]) for r in problems] == [(check, level)] and problems[0][4]


def test_first_file_has_nothing_to_compare_with():
    assert "newest_file_volume_pct" not in {r[0] for r in evaluate({**HEALTHY, "volume_pct": None}, LIMITS)}


@pytest.mark.parametrize("limit, reasons", [(365, []), (90, []), (89, ["R6_DAYS_SUPPLY"])])
def test_days_supply_limit_comes_from_the_setting(spark, reject_codes, limit, reasons):  # noqa: F811
    assert apply_rules(cast_claims(bronze(spark, dict(days_supply="90"))), reject_codes, limit).first().failure_reasons == reasons
