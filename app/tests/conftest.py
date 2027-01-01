import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # makes `api` importable


def make_resource(cloud="aws", svc="Compute", name="vm-1", env="prod", owner="team", daily=1.0, days=90, series=None):
    return {"cloud": cloud, "svc": svc, "name": name, "env": env, "owner": owner,
            "series": series if series is not None else [daily] * days}


@pytest.fixture
def data():
    """Small, predictable snapshot: 90 days, last entry is today."""
    return {"days": 90, "currency": "USD", "resources": [
        make_resource("aws", "Compute", "i-aaa", "prod", "team-a", 2.0),
        make_resource("aws", "Storage", "bucket-1", "dev", "team-a", 1.0),
        make_resource("azure", "Database", "psql-1", "prod", "team-b", 5.0),
        make_resource("azure", "Network", "vpn-1", "test", "", 3.0),
        make_resource("gcp", "Compute", "gce-1", "untagged", "team-c", 0.0),
    ]}


@pytest.fixture
def client(monkeypatch, data):
    from api import main
    main._asks.clear()
    main._last_check["at"] = 0.0
    monkeypatch.setattr(main, "cached_body", lambda: data)
    main.app.config["TESTING"] = True
    return main.app.test_client()


TODAY = date.today()
