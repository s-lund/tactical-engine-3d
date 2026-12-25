"""One-time BM13 packet/launch preparation. Never refresh a freeze."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()

def write(path, data):
    assert not path.exists(), f"Already retained: {path}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")

if __name__ == "__main__":
    procedure = json.loads((BASE / "procedure-freeze.json").read_text())
    content = json.loads((ROOT / procedure["content_freeze"]).read_text())
    contract = json.loads((ROOT / procedure["contract_freeze"]).read_text())
    for row in content["generation_inputs"] + [content["withheld_oracle"]] + contract["files"] + procedure["files"]:
        assert sha(ROOT / row["path"]) == row["sha256_lf"], row["path"]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    files = []
    for name in procedure["generation_packet"]:
        source = ROOT / name
        dest = BASE / "packet" / name
        assert not dest.exists()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(source.read_bytes())
        files.append({"path": name, "sha256_lf": sha(source)})
    manifest = {"id": "blackmarsh-bm13-generator-packet", "base_commit": commit,
                "content_inputs": content["generation_inputs"], "files": files,
                "isolation": "Nine frozen files only; no oracle, implementation, tests, fixture, other candidates, evaluations or parent history. Fresh contexts on a shared filesystem, not OS isolation."}
    write(BASE / "packet/manifest.json", manifest)
    text = (ROOT / procedure["generation_packet"][-1]).read_text(encoding="utf-8")
    instruction = text.split("Generator instruction: ", 1)[1].split("\n\nNo generator", 1)[0] + "\n"
    for number in range(1, 6):
        folder = BASE / f"run-{number:02d}"
        folder.mkdir()
        (folder / "prompt.md").write_text(instruction, encoding="utf-8", newline="\n")
        message = (f"Perform BM13 independent generator run {number:02d}. Repository root: C:/Users/big10/projects/tactical-engine. "
                   f"Read docs/adventures/blackmarsh/imports/undercastle/run-{number:02d}/prompt.md (the frozen generator instruction verbatim), "
                   "then packet/manifest.json under docs/adventures/blackmarsh/imports/undercastle and exactly its nine frozen files from that packet directory. "
                   "Read all nine in full, splitting large reads to avoid truncation. Manifest original paths and LF SHA-256 digests are provenance metadata. "
                   "Use only that nine-file packet as generation input; links are provenance, not permission to follow them. "
                   "No oracle, implementation, tests, development fixture, campaign plan, other candidates/evaluations or parent history. "
                   f"Write only docs/adventures/blackmarsh/imports/undercastle/run-{number:02d}/candidate.yaml and generation-report.md (a serialization helper in that own directory is allowed). "
                   "Report actual exposed model/settings or unavailable, files read, assumptions and unrepresentable requirements. "
                   "No repository validator, evaluator feedback, further agents, model overrides, commit or push. "
                   "This user-authorized frozen blind evaluation overrides general repository reconnaissance. "
                   "Fresh context and scoped reads share a filesystem; do not claim OS isolation. Stop when both final raw outputs are written.")
        write(folder / "launch.json", {"task_name": f"bm13_run{number:02d}", "fork_turns": "none", "message": message})
        write(folder / "record.json", {"run": number, "status": "prepared", "base_commit": commit,
              "prompt_sha256_lf": sha(folder / "prompt.md"), "packet_manifest_sha256_lf": sha(BASE / "packet/manifest.json"),
              "procedure_freeze_sha256_lf": sha(BASE / "procedure-freeze.json"),
              "model": "Codex, described as based on GPT-6; inherited parent; exact serving model ID unavailable",
              "settings": "No model or reasoning override; exact effective settings unavailable",
              "isolation": "collaboration.spawn_agent fork_turns=none; nine-file packet scope; own output directory; shared filesystem, not OS isolation",
              "candidate_sha256_lf": None})
    print("PASS: all content/contract/procedure hashes checked; nine-file packet and five launch requests retained")
