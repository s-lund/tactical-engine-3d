"""Read-only asset runtime/path checks, with optional bounded server probes."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, required=True)
    parser.add_argument("--servers", action="store_true")
    args = parser.parse_args()
    print(f"Python: {sys.executable}")
    failures = []
    try:
        import PIL
        from PIL import Image
        Image.new("RGBA", (1, 1)).getchannel("A")
        print(f"Pillow: {PIL.__version__} OK")
    except ImportError as exc:
        failures.append(f"Pillow unavailable in this interpreter: {exc}")
    repo = Path(__file__).resolve().parents[4]
    asset = args.asset_dir.resolve()
    try:
        relative = asset.relative_to(repo / "assets")
        print(f"Source: {asset / 'source_renders'} (exists={(asset / 'source_renders').is_dir()})")
        print(f"Public: {repo / 'map-visualizer/public/assets' / relative}")
    except ValueError:
        failures.append(f"asset-dir must be inside {repo / 'assets'}")
    for index in (repo / "assets_index.json", repo / "map-visualizer/public/assets/assets_index.json"):
        try:
            json.loads(index.read_text(encoding="utf-8"))
            print(f"Index readable: {index}")
        except (OSError, ValueError) as exc:
            failures.append(f"Index unavailable: {exc}")
    if args.servers:
        for url in ("http://localhost:3000", "http://127.0.0.1:8000/game/state"):
            try:
                with urlopen(url, timeout=5) as response:
                    print(f"HTTP {response.status}: {url}")
            except Exception as exc:
                failures.append(f"HTTP probe failed {url}: {exc}")
        if sys.platform == "win32":
            shell = shutil.which("pwsh") or shutil.which("powershell")
            if shell:
                command = "$ErrorActionPreference='Stop'; Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 3000,8000 } | ForEach-Object { $listenerProcess = Get-Process -Id $_.OwningProcess; [pscustomobject]@{Port=$_.LocalPort; PID=$_.OwningProcess; Process=$listenerProcess.ProcessName; Path=$listenerProcess.Path} } | ConvertTo-Json"
                try:
                    result = subprocess.run([shell, "-NoProfile", "-Command", command], capture_output=True, text=True, timeout=10)
                    print("Listener inventory: " + (result.stdout.strip() or result.stderr.strip() or "none"))
                    if result.returncode:
                        failures.append("Listener inventory failed; inspect processes before recovery")
                except (OSError, subprocess.TimeoutExpired) as exc:
                    failures.append(f"Listener inventory unavailable: {exc}")
            else:
                failures.append("PowerShell unavailable for listener inventory")
        else:
            print("Inspect port listeners with the host's process tools before any restart.")
    for failure in failures:
        print("FAIL: " + failure)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
