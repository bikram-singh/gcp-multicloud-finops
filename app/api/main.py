"""GCP Multi-Cloud Cost Hub: serves the dashboard, /api/costs and /api/ask.

One small Cloud Run service. IAP (switched on at the service) decides who gets in.
The dashboard falls back to sample data when /api/costs has nothing yet.
"""
import json
import os
import time
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

WEB = Path(__file__).resolve().parent.parent / "web"
PROJECT = os.environ.get("BQ_PROJECT", "multicloud-finops")
VIEW = os.environ.get("BQ_VIEW", "multihub_finops.focus_unified")
TTL = int(os.environ.get("CACHE_SECONDS", "300"))
BUDGET_TABLE = os.environ.get("BQ_BUDGET_TABLE", "multihub_finops.budgets")
FIXTURE = os.environ.get("FIXTURE_FILE")  # local testing only
DAYS = 90

app = Flask(__name__, static_folder=None)
_cache = {"at": 0.0, "body": None}

CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")


@app.after_request
def harden(resp):
    resp.headers["Content-Security-Policy"] = CSP
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Strict-Transport-Security"] = "max-age=31536000"
    resp.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    if resp.mimetype == "application/json":
        resp.headers["Cache-Control"] = "private, no-store"
    return resp


def query_costs():
    """Read the normalised view. Contract (built in step 6):
    provider ('aws'|'azure'|'gcp'), service_name, resource_name, env, owner,
    usage_date (DATE), billed_cost (one currency, USD)."""
    from google.cloud import bigquery  # imported here so the page works without it

    sql = f"""
      SELECT provider, service_name, resource_name,
             IFNULL(env, 'prod') AS env, IFNULL(owner, 'platform') AS owner,
             usage_date, SUM(billed_cost) AS cost
      FROM `{PROJECT}.{VIEW}`
      WHERE usage_date >= DATE_SUB(CURRENT_DATE(), INTERVAL {DAYS} DAY)
      GROUP BY 1, 2, 3, 4, 5, 6
    """
    client = bigquery.Client(project=PROJECT)
    rows = client.query(sql).result()
    today = date.today()
    start = today - timedelta(days=DAYS - 1)
    res = {}
    latest = {}  # newest day with a row, per cloud (not today: exports lag)
    for r in rows:
        if r.usage_date <= today and r.usage_date >= start:
            if r.provider not in latest or r.usage_date > latest[r.provider]:
                latest[r.provider] = r.usage_date
        key = (r.provider, r.service_name, r.resource_name, r.env, r.owner)
        item = res.setdefault(key, {
            "cloud": r.provider, "svc": r.service_name, "name": r.resource_name,
            "env": r.env, "owner": r.owner, "series": [0.0] * DAYS})
        idx = (r.usage_date - start).days
        if 0 <= idx < DAYS:
            item["series"][idx] += float(r.cost or 0)
    return list(res.values()), {k: v.isoformat() for k, v in latest.items()}


def query_budgets():
    """Monthly budget per cloud in USD, from the small table you control (provider, monthly_usd).
    No table, no permission or no rows simply means no budget bars: never invented numbers."""
    try:
        from google.cloud import bigquery
        rows = bigquery.Client(project=PROJECT).query(
            f"SELECT provider, monthly_usd FROM `{PROJECT}.{BUDGET_TABLE}`").result()
        out = {}
        for r in rows:
            v = float(r.monthly_usd or 0)
            if r.provider in ("aws", "azure", "gcp") and 0 < v < 1e9:
                out[r.provider] = v
        return out
    except Exception:
        app.logger.warning("no budgets read")
        return {}


def build():
    if FIXTURE:
        return json.loads(Path(FIXTURE).read_text())
    resources, latest = query_costs()
    return {"source": "bigquery", "currency": "USD", "days": DAYS,
            "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "freshness": latest, "budgets": query_budgets(),
            "resources": resources}


def cached_body():
    now = time.time()
    if _cache["body"] is None or now - _cache["at"] > TTL:
        _cache["body"], _cache["at"] = build(), now
    return _cache["body"]


@app.get("/api/costs")
def costs():
    try:
        return jsonify(cached_body())
    except Exception:  # view not built yet, no permission, etc.
        app.logger.exception("cost query failed")
        return jsonify(error="no data yet"), 503


ASK_MAX_CHARS = 300
ASK_PER_MINUTE = int(os.environ.get("ASK_PER_MINUTE", "12"))
_asks = []  # timestamps of recent questions on this instance


@app.post("/api/ask")
def ask_route():
    """Cost agent. Same-origin JSON only, short questions, rate limited."""
    if os.environ.get("ASK_ENABLED", "1") != "1":
        return jsonify(error="The ask box is switched off."), 503
    if request.mimetype != "application/json" or (request.content_length or 0) > 2048:
        return jsonify(error="Send a short JSON question."), 400
    q = (request.get_json(silent=True) or {}).get("question")
    if not isinstance(q, str) or not q.strip() or len(q) > ASK_MAX_CHARS:
        return jsonify(error=f"Ask in up to {ASK_MAX_CHARS} characters."), 400
    now = time.time()
    _asks[:] = [t for t in _asks if now - t < 60]
    if len(_asks) >= ASK_PER_MINUTE:
        return jsonify(error="Too many questions. Try again in a minute."), 429
    _asks.append(now)
    try:
        try:
            from api import agent  # gunicorn api.main:app
        except ImportError:
            import agent  # python main.py
        answer = agent.ask(q.strip(), cached_body())
    except Exception:
        app.logger.exception("ask failed")
        return jsonify(error="The ask box could not answer right now."), 503
    return jsonify(answer=answer or "I could not find an answer in the cost data.")


_last_check = {"at": 0.0}


@app.post("/internal/cost-alert")
def cost_alert():
    """Called once a day by Cloud Scheduler (own service account, Cloud Run IAM decides who may call).
    Reads the same cached data as the dashboard and writes one WARNING log line per flagged
    cloud. A log-based alert in Cloud Monitoring turns each line into an email."""
    if request.content_length and request.content_length > 1024:
        return jsonify(error="Body too large."), 400
    now = time.time()
    if now - _last_check["at"] < 30:
        return jsonify(error="Checked a moment ago."), 429
    _last_check["at"] = now
    try:
        from api import alert  # gunicorn api.main:app
    except ImportError:
        import alert  # python main.py
    pct, min_usd, days = alert.settings(request.get_json(silent=True))
    try:
        results = alert.check(cached_body(), pct, min_usd, days)
    except Exception:
        app.logger.exception("cost check failed")
        return jsonify(error="The cost check could not read the data."), 503
    for r in results:
        if r["flagged"]:
            # one JSON line on stdout: Cloud Run turns it into a structured log entry
            print(json.dumps({"severity": "WARNING", "component": "finops-cost-alert",
                              "cloud": alert.NAMES[r["cloud"]],
                              "message": "Cost jump: " + alert.summary(r, days),
                              "recent_avg": r["recent_avg"], "baseline_avg": r["baseline_avg"],
                              "rise_percent": r["rise_percent"]}), flush=True)
    return jsonify(settings={"pct": pct, "min_usd": min_usd, "days": days}, results=results)


@app.get("/healthz")
def healthz():
    return "ok"


@app.get("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.get("/<path:path>")
def static_files(path):
    return send_from_directory(WEB, path)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8080")))
