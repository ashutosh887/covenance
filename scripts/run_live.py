import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIGIN = "https://trycovenance.vercel.app"
expected = json.loads((ROOT / "fixtures" / "expected.json").read_text())
url = json.loads((ROOT / "infra" / "state.json").read_text())["live_url"]


def call(fixture):
    req = urllib.request.Request(url, data=json.dumps({"fixture": fixture}).encode(),
                                 headers={"content-type": "application/json", "origin": ORIGIN}, method="POST")
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read()), time.time() - started, r.headers.get("access-control-allow-origin")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}"), time.time() - started, e.headers.get("access-control-allow-origin")


def row(fixture):
    status, body, elapsed, cors = call(fixture)
    denied = sorted((r["file"], r["dependency"], r["rule_id"]) for r in body.get("results", []) if r["decision"] == "DENY")
    want = sorted((d["file"], d["dependency"], d["rule_id"]) for d in expected[fixture]["deny"])
    return {"fixture": fixture, "status": status, "edges": body.get("edges"), "expected_edges": expected[fixture]["edges"],
            "denied": denied, "matches_expected": status == 200 and denied == want and body["edges"] == expected[fixture]["edges"],
            "allow": sum(r["decision"] == "ALLOW" for r in body.get("results", [])), "cors_origin": cors,
            "round_trip_seconds": round(elapsed, 3), "ts": int(time.time())}


if __name__ == "__main__":
    out = ROOT / "results" / "live.jsonl"
    for fixture in sys.argv[1:] or list(expected):
        r = row(fixture)
        print(json.dumps(r))
        with out.open("a") as f:
            f.write(json.dumps(r) + "\n")
