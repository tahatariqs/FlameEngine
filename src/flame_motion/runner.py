"""Runs a move script and turns a mistake in it into one clear message with the line it is on."""
import json
import runpy
import sys
import traceback

from flame.core import FlameError

if __name__ == "__main__":
    script = sys.argv[1]
    try:
        runpy.run_path(script, run_name="__main__")
    except FlameError as e:
        line = next((f.lineno for f in reversed(traceback.extract_tb(e.__traceback__)) if f.filename == script), None)
        ds = [d.as_dict() for d in getattr(e, "diagnostics", None) or []]
        first = ds[0] if ds else {}
        sys.stderr.write(json.dumps({"message": str(e), "code": first.get("code", "error"), "fix": first.get("fix", ""), "line": line, "diagnostics": ds if len(ds) > 1 else []}) + "\n")
        sys.exit(3)
