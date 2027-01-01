import json

import pytest

from api import alert
from conftest import make_resource


def snap(*series_by_cloud):
    return {"days": 90, "resources": [make_resource(c, name=f"{c}{i}", series=s)
                                      for i, (c, s) in enumerate(series_by_cloud)]}


def flat(v, n=90):
    return [v] * n


def get(results, cloud):
    return next(r for r in results if r["cloud"] == cloud)


def test_no_change_is_not_flagged():
    res = alert.check(snap(("aws", flat(2.0))))
    assert not any(r["flagged"] for r in res)


def test_jump_is_flagged():
    s = flat(2.0)
    s[-4:-1] = [6.0, 6.0, 6.0]  # last three full days
    res = alert.check(snap(("aws", s)), pct=50, min_usd=1, days=3)
    r = get(res, "aws")
    assert r["flagged"] and r["baseline_avg"] == 2.0 and r["recent_avg"] == 6.0 and r["rise_percent"] == 200.0
    assert get(res, "all")["flagged"]
    assert not get(res, "azure")["flagged"]


def test_today_partial_day_is_ignored():
    s = flat(2.0)
    s[-1] = 500.0
    assert not get(alert.check(snap(("aws", s))), "aws")["flagged"]


def test_small_rise_below_minimum_is_not_flagged():
    s = flat(0.10)
    s[-4:-1] = [0.30] * 3  # +200% but only 20 cents a day
    assert not get(alert.check(snap(("aws", s)), pct=50, min_usd=1), "aws")["flagged"]


def test_small_percent_below_threshold_is_not_flagged():
    s = flat(100.0)
    s[-4:-1] = [110.0] * 3  # +$10 a day but only 10%
    assert not get(alert.check(snap(("aws", s)), pct=50, min_usd=1), "aws")["flagged"]


def test_drop_is_not_flagged():
    s = flat(10.0)
    s[-4:-1] = [1.0] * 3
    assert not get(alert.check(snap(("aws", s))), "aws")["flagged"]


def test_new_cloud_without_baseline_is_skipped():
    s = [0.0] * 90
    s[-4:-1] = [5.0] * 3
    r = get(alert.check(snap(("gcp", s))), "gcp")
    assert not r["flagged"] and r["reason"] == "no spend in the baseline"


def test_not_enough_data_is_skipped():
    r = get(alert.check(snap(("aws", flat(1.0, 5)))), "aws")
    assert not r["flagged"] and "not enough" in r["reason"]


def test_empty_data():
    assert not any(r["flagged"] for r in alert.check({"resources": []}))


def test_settings_clamp_and_defaults():
    assert alert.settings(None) == (50.0, 1.0, 3)
    assert alert.settings({"pct": "x", "min_usd": None, "days": "y"}) == (50.0, 1.0, 3)
    assert alert.settings({"pct": 0, "min_usd": -4, "days": 999}) == (5.0, 0.01, 14)
    assert alert.settings([1, 2]) == (50.0, 1.0, 3)


def test_summary_text():
    t = alert.summary({"cloud": "azure", "baseline_avg": 2, "recent_avg": 6, "rise_percent": 200}, 3)
    assert t.startswith("Azure daily cost rose from $2.00 to $6.00 (+200%)")


# ---- the endpoint ----
@pytest.fixture
def jump(monkeypatch):
    from api import main
    s = flat(2.0)
    s[-4:-1] = [6.0] * 3
    monkeypatch.setattr(main, "cached_body", lambda: snap(("aws", s), ("azure", flat(1.0))))


def test_endpoint_logs_one_json_line_per_flagged_cloud(client, jump, capsys):
    r = client.post("/internal/cost-alert", json={"pct": 50, "min_usd": 1, "days": 3})
    assert r.status_code == 200
    lines = [json.loads(l) for l in capsys.readouterr().out.splitlines() if l.startswith("{")]
    assert {l["cloud"] for l in lines} == {"AWS", "All clouds"}
    for l in lines:
        assert l["severity"] == "WARNING" and l["component"] == "finops-cost-alert"
        assert l["message"].startswith("Cost jump:")


def test_endpoint_quiet_when_nothing_flagged(client, capsys):
    r = client.post("/internal/cost-alert", json={})
    assert r.status_code == 200 and capsys.readouterr().out.strip() == ""


def test_endpoint_works_without_body(client):
    assert client.post("/internal/cost-alert").status_code == 200


def test_endpoint_rate_limited(client):
    assert client.post("/internal/cost-alert").status_code == 200
    assert client.post("/internal/cost-alert").status_code == 429


def test_endpoint_rejects_big_body(client):
    r = client.post("/internal/cost-alert", data="x" * 2000, content_type="application/json")
    assert r.status_code == 400


def test_endpoint_get_is_not_a_check(client):
    assert client.get("/internal/cost-alert").status_code in (404, 405)


def test_endpoint_503_when_data_missing(client, monkeypatch):
    from api import main

    def boom():
        raise RuntimeError("no view")
    monkeypatch.setattr(main, "cached_body", boom)
    r = client.post("/internal/cost-alert")
    assert r.status_code == 503 and "no view" not in r.get_data(as_text=True)
