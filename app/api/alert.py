"""Daily cost-jump check.

Compares the last N full days with the 7 full days before them, per cloud and in total.
A cloud is flagged when its daily average rose by at least `pct` percent AND by at least
`min_usd` dollars a day. The newest day (today) is left out because billing exports lag.
A cloud with no spend in the baseline is skipped, not flagged: a new cloud would
otherwise raise an alarm the first day its data arrives.
"""
BASELINE_DAYS = 7
CLOUDS = ("aws", "azure", "gcp")
NAMES = {"aws": "AWS", "azure": "Azure", "gcp": "Google Cloud", "all": "All clouds"}


def _num(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def settings(body):
    """Clamp what the scheduler sends. Anything odd falls back to a safe default."""
    body = body if isinstance(body, dict) else {}
    return (_num(body.get("pct"), 5, 1000, 50.0),
            _num(body.get("min_usd"), 0.01, 100000, 1.0),
            int(_num(body.get("days"), 1, 14, 3)))


def check(data, pct=50.0, min_usd=1.0, days=3):
    """Return one result per cloud plus 'all'. Each: flagged, recent_avg, baseline_avg, ..."""
    rows = data.get("resources", [])
    results = []
    for cloud in CLOUDS + ("all",):
        series = [r["series"] for r in rows if cloud == "all" or r["cloud"] == cloud]
        need = days + BASELINE_DAYS + 1  # +1 for today
        if not series or min(len(s) for s in series) < need:
            results.append({"cloud": cloud, "flagged": False, "reason": "not enough days of data"})
            continue
        recent = sum(sum(s[-1 - days:-1]) for s in series) / days
        base = sum(sum(s[-1 - days - BASELINE_DAYS:-1 - days]) for s in series) / BASELINE_DAYS
        item = {"cloud": cloud, "flagged": False,
                "recent_avg": round(recent, 2), "baseline_avg": round(base, 2)}
        if base <= 0:
            item["reason"] = "no spend in the baseline"
        else:
            rise = recent - base
            item["rise_usd_per_day"] = round(rise, 2)
            item["rise_percent"] = round(rise / base * 100, 1)
            item["flagged"] = rise >= min_usd and rise / base * 100 >= pct
        results.append(item)
    return results


def summary(item, days):
    return (f"{NAMES.get(item['cloud'], item['cloud'])} daily cost rose from "
            f"${item['baseline_avg']:.2f} to ${item['recent_avg']:.2f} "
            f"(+{item['rise_percent']:.0f}%) over the last {days} full days")
