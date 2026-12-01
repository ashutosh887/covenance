import datetime
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SET = sys.argv[1] if len(sys.argv) > 1 else "fixtures-variants"
OUT = ROOT / SET
if (OUT / "MANIFEST.json").exists():
    sys.exit("manifest exists; refusing to overwrite")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


files = {p.relative_to(OUT).as_posix(): digest(p) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "MANIFEST.json"}
manifest = {"set": SET, "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "generator_sha256": digest(ROOT / "scripts" / "gen_variants.py"), "file_count": len(files), "files": files}
(OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
print(digest(OUT / "MANIFEST.json"))
