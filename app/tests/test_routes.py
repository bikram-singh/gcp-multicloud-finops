import json
import sys
import types
from datetime import date, timedelta

import pytest

from api import main


def post(client, body, **kw):
    return client.post("/api/ask", data=json.dumps(body), content_type="application/json", **kw)


@pytest.fixture(autouse=True)
def fake_agent(monkeypatch):
    from api import agent
    monkeypatch.setattr(agent, "ask", lambda q, d: f"answer to: {q}")


# ---- /api/ask limits ----
def test_ask_ok(client):
    r = post(client, {"question": "  hello  "})
    assert r.status_code == 200 and r.get_json()["answer"] == "answer to: hello"


@pytest.mark.parametrize("body", [{}, {"question": ""}, {"question": "   "}, {"question": 5},
                                  {"question": ["a"]}, {"question": None}, {"q": "x"}])
def test_ask_rejects_bad_questions(client, body):
    assert post(client, body).status_code == 400


def test_ask_length_limit(client):
    assert post(client, {"question": "a" * 300}).status_code == 200
    assert post(client, {"question": "a" * 301}).status_code == 400


def test_ask_requires_json(client):
    r = client.post("/api/ask", data="question=hi", content_type="application/x-www-form-urlencoded")
    assert r.status_code == 400
    r = client.post("/api/ask", data='{"question":"hi"}', content_type="text/plain")
    assert r.status_code == 400


def test_ask_rejects_big_body(client):
    r = post(client, {"question": "hi", "pad": "x" * 3000})
    assert r.status_code == 400


def test_ask_get_not_allowed(client):
    assert client.get("/api/ask").status_code in (404, 405)  # never answers a GET


def test_ask_rate_limit(client):
    for _ in range(main.ASK_PER_MINUTE):
        assert post(client, {"question": "hi"}).status_code == 200
    assert post(client, {"question": "hi"}).status_code == 429


def test_ask_switch_off(client, monkeypatch):
    monkeypatch.setenv("ASK_ENABLED", "0")
    assert post(client, {"question": "hi"}).status_code == 503


def test_ask_failure_hides_details(client, monkeypatch):
    from api import agent

    def boom(q, d):
        raise RuntimeError("secret project path /x/y")
    monkeypatch.setattr(agent, "ask", boom)
    r = post(client, {"question": "hi"})
    assert r.status_code == 503 and "secret" not in r.get_data(as_text=True)


def test_ask_empty_answer_has_fallback(client, monkeypatch):
    from api import agent
    monkeypatch.setattr(agent, "ask", lambda q, d: "")
    assert "could not find" in post(client, {"question": "hi"}).get_json()["answer"]


# ---- headers and static files ----
def test_security_headers(client):
    r = client.get("/healthz")
    h = r.headers
    assert h["X-Content-Type-Options"] == "nosniff" and h["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in h["Content-Security-Policy"]
    assert "default-src 'none'" in h["Content-Security-Policy"]
    assert h["Referrer-Policy"] == "no-referrer"


def test_json_is_not_cached(client):
    assert client.get("/api/costs").headers["Cache-Control"] == "private, no-store"


def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200 and b"<html" in r.data.lower()


@pytest.mark.parametrize("path", ["/../api/main.py", "/..%2fapi%2fmain.py", "/%2e%2e/api/main.py",
                                  "/fonts/../../api/main.py", "/nope.txt"])
def test_no_path_traversal(client, path):
    r = client.get(path)
    assert r.status_code == 404 and b"Flask(" not in r.data


def test_page_makes_no_outside_requests():
    html = (main.WEB / "index.html").read_text() + (main.WEB / "design.css").read_text()
    import re
    urls = [u for u in re.findall(r"https?://[^\s\"')]+", html) if "w3.org" not in u]
    assert urls == [], urls


# ---- /api/costs ----
def test_costs_returns_data(client, data):
    assert client.get("/api/costs").get_json() == data


def test_costs_503_when_no_data(monkeypatch):
    def boom():
        raise RuntimeError("view missing")
    monkeypatch.setattr(main, "cached_body", boom)
    r = main.app.test_client().get("/api/costs")
    assert r.status_code == 503 and r.get_json() == {"error": "no data yet"}


def test_costs_cache(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "build", lambda: calls.append(1) or {"resources": []})
    main._cache.update(at=0.0, body=None)
    main.cached_body(); main.cached_body()
    assert len(calls) == 1


# ---- data cleaning: BigQuery rows to daily series ----
class Row:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def fake_bigquery(monkeypatch, rows):
    class Job:
        def result(self):
            return rows

    class Client:
        def __init__(self, project=None):
            self.sql = None

        def query(self, sql):
            Client.last = sql
            return Job()

    bq = types.SimpleNamespace(Client=Client)
    pkg = sys.modules.get("google.cloud") or types.ModuleType("google.cloud")
    monkeypatch.setitem(sys.modules, "google.cloud", pkg)
    monkeypatch.setattr(pkg, "bigquery", bq, raising=False)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", bq)
    return Client


def test_query_costs_builds_series(monkeypatch):
    today = date.today()
    rows = [
        Row(provider="aws", service_name="EC2", resource_name="i-1", env="prod", owner="a",
            usage_date=today, cost=2.5),
        Row(provider="aws", service_name="EC2", resource_name="i-1", env="prod", owner="a",
            usage_date=today - timedelta(days=1), cost=None),          # empty cost becomes 0
        Row(provider="aws", service_name="EC2", resource_name="i-1", env="prod", owner="a",
            usage_date=today - timedelta(days=500), cost=9.0),         # outside the window: ignored
        Row(provider="aws", service_name="EC2", resource_name="i-1", env="prod", owner="a",
            usage_date=today + timedelta(days=3), cost=9.0),           # future: ignored
        Row(provider="azure", service_name="VM", resource_name="vm", env="dev", owner="b",
            usage_date=today - timedelta(days=89), cost=1.25),         # oldest day in the window
    ]
    client = fake_bigquery(monkeypatch, rows)
    out, latest = main.query_costs()
    assert len(out) == 2
    aws = next(r for r in out if r["cloud"] == "aws")
    assert len(aws["series"]) == main.DAYS and aws["series"][-1] == 2.5 and sum(aws["series"]) == 2.5
    az = next(r for r in out if r["cloud"] == "azure")
    assert az["series"][0] == 1.25
    assert "INTERVAL 90 DAY" in client.last and "IFNULL(env, 'prod')" in client.last


def test_query_costs_merges_duplicate_rows(monkeypatch):
    today = date.today()
    r = dict(provider="aws", service_name="S", resource_name="n", env="prod", owner="o", usage_date=today, cost=1.0)
    fake_bigquery(monkeypatch, [Row(**r), Row(**r)])
    out, _ = main.query_costs()
    assert len(out) == 1 and out[0]["series"][-1] == 2.0


def test_freshness_is_newest_valid_day_per_cloud(monkeypatch):
    today = date.today()
    base = dict(service_name="S", resource_name="n", env="prod", owner="o", cost=1.0)
    rows = [Row(provider="aws", usage_date=today - timedelta(days=1), **base),
            Row(provider="aws", usage_date=today - timedelta(days=5), **base),
            Row(provider="azure", usage_date=today - timedelta(days=2), **base),
            Row(provider="azure", usage_date=today + timedelta(days=2), **base),   # future: ignored
            Row(provider="gcp", usage_date=today - timedelta(days=400), **base)]   # outside window: ignored
    fake_bigquery(monkeypatch, rows)
    _, latest = main.query_costs()
    assert latest == {"aws": (today - timedelta(days=1)).isoformat(),
                      "azure": (today - timedelta(days=2)).isoformat()}
    assert "gcp" not in latest  # no data yet: the page says "waiting"


def test_budgets_read_and_filtered(monkeypatch):
    fake_bigquery(monkeypatch, [Row(provider="aws", monthly_usd=120), Row(provider="azure", monthly_usd=40.5),
                                Row(provider="gcp", monthly_usd=0), Row(provider="oracle", monthly_usd=10),
                                Row(provider="aws", monthly_usd=-5)])
    assert main.query_budgets() == {"aws": 120.0, "azure": 40.5}


def test_budgets_failure_means_no_budgets_not_fake_ones(monkeypatch):
    class Boom:
        def __init__(self, project=None): pass
        def query(self, sql): raise RuntimeError("no such table")
    bq = types.SimpleNamespace(Client=Boom)
    pkg = sys.modules.get("google.cloud") or types.ModuleType("google.cloud")
    monkeypatch.setitem(sys.modules, "google.cloud", pkg)
    monkeypatch.setattr(pkg, "bigquery", bq, raising=False)
    monkeypatch.setitem(sys.modules, "google.cloud.bigquery", bq)
    assert main.query_budgets() == {}


def test_build_includes_freshness_and_budgets(monkeypatch):
    monkeypatch.setattr(main, "FIXTURE", None)
    monkeypatch.setattr(main, "query_costs", lambda: ([], {"aws": "2026-12-31"}))
    monkeypatch.setattr(main, "query_budgets", lambda: {"aws": 100.0})
    body = main.build()
    assert body["freshness"] == {"aws": "2026-12-31"} and body["budgets"] == {"aws": 100.0}
