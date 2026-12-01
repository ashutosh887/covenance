import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIGIN = "https://trycovenance.vercel.app"


def load():
    path = ROOT / "results" / "live.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def report():
    rows = load()
    latest = {r["fixture"]: r for r in rows if "fixture" in r}
    if not latest:
        return
    times = sorted(r["round_trip_seconds"] for r in latest.values())
    print(f"live endpoint (walker + Cedar, no model): {sum(r['matches_expected'] for r in latest.values())}/{len(latest)} "
          f"fixtures match the frozen answers, {sum(r['allow'] for r in latest.values())} edges ALLOW, "
          f"{sum(len(r['denied']) for r in latest.values())} edges DENY")
    print(f"live endpoint CORS: {sum(r['cors_origin'] == ORIGIN for r in latest.values())}/{len(latest)} replies carry the site origin, "
          f"round trip median {times[len(times) // 2]} s, max {times[-1]} s")
    for c in (r for r in rows if r.get("kind") == "cap_test"):
        print(f"live endpoint daily cap test: cap {c['daily_cap_set']}, call statuses {c['statuses']}")


if __name__ == "__main__":
    report()
