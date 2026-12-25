"""CI gate: exit code 1 on high findings or breaking changes."""
import sys
from pathlib import Path

import yaml

from app.diff import compare
from app.rules import run_checks


def load(path):
    spec = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if (not isinstance(spec, dict) or not str(spec.get("openapi", "")).startswith("3.")
            or not isinstance(spec.get("paths"), dict)):
        sys.exit(f"FAIL: {path} is not an OpenAPI 3.x file with paths.")
    return spec


def main(args):
    if len(args) not in (1, 2):
        sys.exit("Usage: python -m app.gate NEW_SPEC [OLD_SPEC]")
    new = load(args[0])
    blocked = False
    for f in run_checks(new):
        print(f"{f['severity'].upper()} {f['endpoint']}: {f['message']}")
        blocked = blocked or f["severity"] == "high"
    if len(args) == 2:
        for c in compare(load(args[1]), new):
            print(f"BREAKING {c['endpoint']}: {c['message']}")
            blocked = True
    print("FAIL" if blocked else "PASS")
    return int(blocked)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
