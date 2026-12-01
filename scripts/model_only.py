import json
import os
import pathlib
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "walker"))
sys.path.insert(0, str(ROOT / "scripts"))
from walk import walk
from scan_common import repo_files, repo_text

MODEL = os.environ.get("TT_MODEL", "openai.gpt-oss-120b")
URL = "https://bedrock-mantle.us-east-1.api.aws/v1/chat/completions"
KEY = next(l.split("=", 1)[1] for l in (ROOT / ".env").read_text().splitlines() if l.startswith("TT_BEDROCK_API_KEY="))

PROMPT = (
    "You are a licence due-diligence reviewer for a product that is distributed to customers. "
    "For each import edge below, decide ALLOW or DENY from the repository contents. DENY any dependency whose licence "
    "is strong copyleft, network copyleft, or cannot be verified. Reply with only a JSON array of objects with keys "
    "file, dependency, decision."
)


def ask(text):
    body = json.dumps({"model": MODEL, "temperature": 0, "max_tokens": 4000,
                       "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(URL, body, {"Authorization": f"Bearer {KEY}", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def parse(answer):
    start, end = answer.find("["), answer.rfind("]")
    try:
        return json.loads(answer[start:end + 1])
    except json.JSONDecodeError:
        return []


def scan(fixture, run):
    path = ROOT / "fixtures" / fixture
    edges = walk(path)
    listing = "\n".join(f"- {e['file']} imports {e['dependency']}" for e in edges)
    started = time.time()
    answer = ask(f"Import edges:\n{listing}\n\nRepository contents:\n{repo_text(repo_files(path))}")
    return {"fixture": fixture, "mode": "model_only", "model": MODEL, "run": run,
            "seconds": round(time.time() - started, 3), "edges": len(edges),
            "results": parse(answer), "answer": answer}


if __name__ == "__main__":
    runs, out = int(sys.argv[1]), ROOT / "results" / "model_only.jsonl"
    for run in range(1, runs + 1):
        for fixture in sys.argv[2:]:
            row = scan(fixture, run)
            print(run, fixture, [(r.get("dependency"), r.get("decision")) for r in row["results"]])
            with out.open("a") as f:
                f.write(json.dumps(row) + "\n")
