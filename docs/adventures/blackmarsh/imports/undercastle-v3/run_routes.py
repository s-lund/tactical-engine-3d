"""Retain actual pytest outcomes per raw import, including failed routes."""
import hashlib
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from evaluate_raw import BASE, ROOT, write

for arg in sys.argv[1:]:
    number = int(arg)
    folder = BASE / f"run-{number:02d}"
    candidate = folder / "candidate.yaml"
    digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
    temp = ROOT / "tmp/bm13-v3"
    temp.mkdir(parents=True, exist_ok=True)
    suite = os.environ.get("BM13_SUITE", "route_harness")
    assert suite in {"route_harness", "supplemental_routes", "revision_checks"}
    filename = {"route_harness": "routes", "supplemental_routes": "supplemental-routes", "revision_checks": "revision-checks"}[suite]
    xml_path = temp / f"{filename}-{number:02d}.xml"
    env = dict(os.environ, BM13_RUN=str(number))
    command = [sys.executable, "-m", "pytest", str(BASE / f"{suite}.py"), "-q", "--tb=short", f"--junitxml={xml_path}"]
    run = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    cases = []
    if xml_path.exists():
        for case in ET.parse(xml_path).iter("testcase"):
            errors = [child for child in case if child.tag in {"failure", "error", "skipped"}]
            cases.append({"name": case.attrib["name"], "status": errors[0].tag if errors else "pass",
                          "detail": "\n".join(e.text or e.attrib.get("message", "") for e in errors)})
    output = {"candidate_sha256_bytes": digest, "command": command, "exit_code": run.returncode,
              "stdout": run.stdout, "stderr": run.stderr, "cases": cases,
              "passed": sum(c["status"] == "pass" for c in cases),
              "failed": sum(c["status"] in {"failure", "error"} for c in cases),
              "skipped": sum(c["status"] == "skipped" for c in cases),
              "scope": "Test-only registered raw candidate; BM12 assertions via candidate label/location lookup. win() is synthetic settlement; three real seeded fights separately identified. No UI proof."}
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == digest
    target = folder / f"{filename}.json"
    assert not target.exists(), "Retain previous evidence instead of overwriting"
    write(target, output)
    print(number, output["passed"], "passed;", output["failed"], "failed;", output["skipped"], "skipped")
