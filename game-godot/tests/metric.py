"""Every text the server and the stories can say, put into metric, and what is left in feet, miles, pounds.

  python game-godot/tests/metric.py <Godot program> [<file for all changed texts>]

Texts put together at run time have 10 where a value goes.  The errors for programmers are among them, so not everything in the list is ever shown."""
import ast, json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNIT = re.compile(r"(?i)\b(ft|feet|foot|inch|inches|miles?|lbs?|pounds?|ounces?|oz|gallons?|gal|pints?|quarts?|yards?|yd|mi|in of (?:metal|stone|dirt|wood)|acres?|leagues?|fathoms?|fahrenheit)\b|(?<![\w.,'-])\d+(?:\.\d+)?'(?:[x×]\d+(?:\.\d+)?')+")


def spoken(tree):
    """All strings but the comments at the top of modules, classes and functions."""
    skip = set()
    for n in ast.walk(tree):
        body = getattr(n, "body", None)
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body and isinstance(body[0], ast.Expr):
            skip.add(id(body[0].value))
        if isinstance(n, ast.JoinedStr):
            skip.update(id(v) for v in n.values)
            yield "".join(v.value if isinstance(v, ast.Constant) else "10" for v in n.values)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip:
            yield n.value


def main():
    texts = set()
    for f in (ROOT / "engine-backend").rglob("*.py"):
        if not {"tests", ".venv", "data", "__pycache__"} & set(f.relative_to(ROOT / "engine-backend").parts):
            texts.update(spoken(ast.parse(f.read_text(encoding="utf-8-sig"))))
    for d, kinds in ((ROOT / "content", ("*.yaml", "*.json")), (ROOT / "engine-backend" / "adventure", ("*.yaml", "*.json"))):
        for k in kinds:
            for f in d.rglob(k):
                # a text over several lines is one text
                texts.update(re.sub(r"\s+", " ", p) for p in re.split(r"\n\s*(?:- |[\w.]+:)|\n\s*\n", f.read_text(encoding="utf-8")))
    texts = sorted(t for t in texts if UNIT.search(t))
    print(len(texts), "texts with a unit")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        Path(d, "texts.json").write_text(json.dumps(texts), encoding="utf-8")
        run = subprocess.run([sys.argv[1], "--headless", "--path", str(ROOT / "game-godot"), "--script", "res://tests/metric.gd", "--", str(Path(d, "texts.json")), *[str(Path(a).resolve()) for a in sys.argv[2:3]]],
                             capture_output=True, text=True, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(run.stdout[run.stdout.find("\n"):].strip(), run.stderr.strip()[:2000], sep="\n")
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
