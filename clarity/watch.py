"""Price watch: save each check's competitor prices and say what changed since the last one.

Run it on a schedule without the app:

    .venv/bin/python -m clarity.watch "Cupcake shop" "Ballard, Seattle"
"""
import json
import re
import sys
import threading
from datetime import date

from . import config

_lock = threading.Lock()


def _key(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def compare(business, competitors):
    """Save today's prices for this business and return {"since": last date or None, "changes": [...]}."""
    key = f"{_key(business.name)}|{_key(business.area)}"
    now = {_key(c["name"]): {"name": c["name"], "price": c["price"]} for c in competitors}
    with _lock:
        history = json.loads(config.WATCH_FILE.read_text()) if config.WATCH_FILE.exists() else {}
        result = {"since": None, "changes": []}
        if key in history:
            before = history[key]["prices"]
            changes = [f"New: {item['name']} ({item['price']})" for k, item in now.items() if k not in before]
            changes += [
                f"{item['name']}: {before[k]['price']} → {item['price']}"
                for k, item in now.items() if k in before and before[k]["price"] != item["price"]
            ]
            changes += [f"No longer listed: {item['name']}" for k, item in before.items() if k not in now]
            result = {"since": history[key]["date"], "changes": changes}
        history[key] = {"date": date.today().isoformat(), "prices": now}
        config.WATCH_FILE.write_text(json.dumps(history, indent=2))
    return result


def main():
    from .engine import run_job
    from .jobs.base import Business

    if len(sys.argv) != 3:
        sys.exit(__doc__)
    result = run_job("competitors", Business(sys.argv[1], sys.argv[2]), options={"extract": True, "watch": True})
    if not result.report:
        sys.exit("No report came back. Try again.")
    found = result.report["watch"]
    if not found["since"]:
        print(f"Baseline saved for {len(result.report['competitors'])} competitors.")
    elif not found["changes"]:
        print(f"No changes since {found['since']}.")
    else:
        print(f"Changes since {found['since']}:")
        print("\n".join(f"- {change}" for change in found["changes"]))


if __name__ == "__main__":
    main()
