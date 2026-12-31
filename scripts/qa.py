"""Dedicated browser QA services. Refuses occupied ports; never uses live saves."""

import argparse
import errno
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen, Request
from urllib.parse import urlparse
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "map-visualizer"
MODULES = FRONTEND / "node_modules"
OUTPUT = ROOT / "tmp/visual-checks"
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
from qa_canvas import SETTLE_MS
from qa_report import new_report, finish_report, record_evidence


def require_free_port(port):
    if port in (3000, 8000) or not 1024 <= port <= 65535:
        raise ValueError(f"QA port {port} is invalid or reserved for the live game")
    with socket.socket() as probe:
        if os.name == "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            # A stopped server can leave accepted connections in TIME_WAIT.
            # Match POSIX server reuse semantics; an active listener still fails.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", port))


def read_url(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=5) as response:
        return response.read().decode()


def read_browser_state(page, session):
    """Read the same tab's backend state, never the legacy/default arena."""
    tab_id = page.evaluate("sessionStorage.getItem('tactical-session-v1')")
    if not tab_id:
        raise RuntimeError('Browser has not established its game session')
    return json.loads(read_url(session['backend'] + '/game/state', {'X-Game-Session': tab_id}))


def wait_owned(process, url, expected, timeout=120):
    deadline = time.monotonic() + timeout
    last = "not ready"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"QA service exited with {process.returncode}; inspect service log")
        try:
            body = read_url(url)
            if expected not in body:
                raise RuntimeError(f"Ownership mismatch at {url}; refusing this service")
            return
        except (OSError, TimeoutError) as exc:
            last = str(exc)
        time.sleep(0.2)
    raise TimeoutError(f"QA service did not become ready at {url}: {last}")


def stop_owned(process):
    if os.name == "nt":
        if process.poll() is not None:
            return
        # Only the process tree returned by our own Popen; no port-based killing.
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       capture_output=True, timeout=15,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        import signal
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            process.wait(timeout=5)
            return
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
        process.wait(timeout=5)
    finally:
        if os.name != "nt":
            # Next's launcher can exit before its workers finish shutdown.
            # Waiting only for Popen leaves writers racing TemporaryDirectory.
            # This process group was created exclusively by our own Popen.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


class QATemporaryDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        # SIGKILL is delivered asynchronously. Next workers can finish a write
        # after their launcher exits; retry only this transient removal race.
        for attempt in range(6):
            try:
                return super().cleanup()
            except OSError as exc:
                if exc.errno != errno.ENOTEMPTY or attempt == 5:
                    raise
                time.sleep(0.1 * (attempt + 1))


def _link_dir(link: Path, target: Path) -> None:
    resolved = target.resolve()
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(resolved)],
            check=True,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    else:
        link.symlink_to(resolved, target_is_directory=True)


def _unlink_dir(link: Path, target: Path) -> None:
    if not link.exists() and not link.is_symlink():
        return
    # Remove the link itself, never recursively traverse target directories.
    assert link.resolve() == target.resolve()
    if os.name == "nt":
        link.rmdir()
    else:
        link.unlink()


def parse_cases(raw_values, valid_cases):
    """Parse and validate comma-separated/repeated --cases values."""
    allowed = {"smoke", *valid_cases}
    parsed = []
    seen = set()
    for raw in raw_values or ():
        for token in raw.split(","):
            name = token.strip()
            if not name:
                continue
            if name not in allowed:
                raise ValueError(f"Unknown QA case {name!r}; expected 'smoke' or a named case from qa_fixtures.CASES")
            if name in seen:
                raise ValueError(f"Duplicate QA case {name!r} in --cases")
            seen.add(name)
            parsed.append(name)
    if not parsed:
        raise ValueError("--cases requires at least one case name")
    return parsed


def prepare_batch_case(backend_url: str, token: str, case_name: str, data_subdir: str) -> dict:
    """Ask the owned QA backend to switch active case and isolate disposable storage."""
    payload = json.dumps({"case": case_name, "data_subdir": data_subdir}).encode("utf-8")
    request = Request(
        backend_url + "/_qa/batch/prepare",
        data=payload,
        headers={"Content-Type": "application/json", "X-QA-Token": token},
        method="POST",
    )
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


@contextmanager
def _environment_with_token(frontend_port=3031, backend_port=8031, case=None, seed_data=None):
    if frontend_port == backend_port:
        raise ValueError("Frontend and backend require different ports")
    node = shutil.which("node")
    if not node or not (MODULES / "next/dist/bin/next").is_file():
        raise RuntimeError("Install Node 24 and run npm ci --prefix map-visualizer")
    cache = MODULES / ".cache"
    cache.mkdir(exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    lock = cache / f"tactical-qa-{frontend_port}-{backend_port}.lock"
    # Exclusive creation is the single map-check operator lease for this pair.
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    processes, logs = [], []
    try:
        require_free_port(frontend_port)
        require_free_port(backend_port)
        # Next's webpack alias resolver skips source beneath node_modules.
        # Keep browser source outside it and link read-only dependencies and static assets.
        scratch_root = ROOT / "tmp"
        scratch_root.mkdir(exist_ok=True)
        with QATemporaryDirectory(prefix="tactical-qa-", dir=scratch_root) as scratch:
            scratch = Path(scratch)
            copied = scratch / "frontend"
            public_dir = (FRONTEND / "public").resolve()
            assets_source = public_dir / "assets"

            def _ignore_frontend(directory, names):
                ignored = {
                    name for name in names
                    if name in {"node_modules", ".next", ".git", "next-env.d.ts", "raw_frames", "source_renders"}
                    or name.endswith(".tsbuildinfo")
                    or name.startswith(".env")
                }
                if Path(directory).resolve() == public_dir and "assets" in names:
                    ignored.add("assets")
                return ignored

            shutil.copytree(FRONTEND, copied, ignore=_ignore_frontend)
            created_links = []
            try:
                dependency_link = copied / "node_modules"
                _link_dir(dependency_link, MODULES)
                created_links.append((dependency_link, MODULES))
                if assets_source.is_dir():
                    assets_link = copied / "public/assets"
                    _link_dir(assets_link, assets_source)
                    created_links.append((assets_link, assets_source))
                token = uuid4().hex
                (copied / "public/_qa-owner.txt").write_text(token)
                front = f"http://127.0.0.1:{frontend_port}"
                back = f"http://127.0.0.1:{backend_port}"
                env = {**os.environ, "ENGINE_DATA_DIR": str(scratch / "data"),
                       "NEXT_PUBLIC_API_BASE": back, "NEXT_TELEMETRY_DISABLED": "1",
                       "TACTICAL_QA_TOKEN": token, "TACTICAL_QA_ORIGIN": front,
                       "BLACKMARSH_PREVIEW_ROOT": str(ROOT / "tmp")}
                env["TACTICAL_QA_CASE"] = case or ""
                if seed_data is not None:
                    # A copy of retained evidence; the source directory is never opened for writing.
                    shutil.copytree(seed_data, env["ENGINE_DATA_DIR"])
                session = {"frontend": front, "backend": back, "data_dir": env["ENGINE_DATA_DIR"],
                           "frontend_port": frontend_port, "backend_port": backend_port,
                           "stop_file": str(scratch / "stop")}
                for name, command, cwd in (
                    ("backend", [sys.executable, "-m", "uvicorn", "qa_backend:app", "--app-dir",
                                 str(ROOT / "scripts"), "--host", "127.0.0.1", "--port", str(backend_port)], ROOT),
                    ("frontend", [node, str(MODULES / "next/dist/bin/next"), "dev", "--webpack",
                                  "--hostname", "127.0.0.1", "--port", str(frontend_port)], copied),
                ):
                    log_path = OUTPUT / f"qa-{frontend_port}-{name}.log"
                    log = log_path.open("w", encoding="utf-8")
                    logs.append(log)
                    kwargs = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
                    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, **kwargs)
                    processes.append(process)
                    session[name + "_pid"] = process.pid
                wait_owned(processes[0], back + "/_qa/health", token)
                wait_owned(processes[1], front + "/_qa-owner.txt", token)
                print(json.dumps(session), flush=True)
                yield session, token
            finally:
                for process in reversed(processes):
                    stop_owned(process)
                for log in logs:
                    log.close()
                for link, target in reversed(created_links):
                    _unlink_dir(link, target)
    finally:
        lock.unlink()


@contextmanager
def environment(frontend_port=3031, backend_port=8031, case=None, seed_data=None):
    with _environment_with_token(frontend_port, backend_port, case, seed_data) as (session, _token):
        yield session


def smoke(session, report, *, browser=None):
    from playwright.sync_api import sync_playwright, expect
    report["session"] = session
    pw_ctx = nullcontext(None) if browser is not None else sync_playwright()
    with pw_ctx as playwright:
        owned_browser = browser is None
        active_browser = browser if browser is not None else playwright.chromium.launch(
            headless=True, args=["--use-angle=swiftshader"]
        )
        context = active_browser.new_context(viewport=report["viewport"])
        def isolated_requests(route):
            url = urlparse(route.request.url)
            if url.hostname in ("localhost", "127.0.0.1", "::1") and url.port not in (
                    session["frontend_port"], session["backend_port"]):
                report["console_errors"].append(f"Blocked request outside QA: {route.request.url}")
                route.abort()
            else:
                route.continue_()
        context.route("**/*", isolated_requests)
        page = context.new_page()
        page.set_default_timeout(20000)
        page.on("pageerror", lambda error: report["console_errors"].append(str(error)))
        page.on("console", lambda message: report["console_errors"].append(message.text) if message.type == "error" else None)
        requests = []
        responses = []
        page.on("request", lambda request: requests.append({"url": request.url, "method": request.method, "body": request.post_data})
                if "/game/" in request.url else None)
        def record_response(response):
            if "/game/" in response.url:
                try:
                    body = response.json()
                except Exception:
                    try:
                        body = response.text()[:10000]
                    except Exception as exc:
                        body = {"unavailable": str(exc)}
                responses.append({"url": response.url, "status": response.status, "body": body})
        page.on("response", record_response)
        try:
            page.goto(session["frontend"] + "/?adventure=drowned_mill", timeout=120000)
            report["stage"] = "journey"
            report["steps"].append("Open Drowned Mill; expect Credits Continue")
            page.get_by_role("button", name="Continue", exact=True).click()
            report["steps"].append("Dismiss credits through Continue")
            expect(page.get_by_text("Mill Floor", exact=True).filter(visible=True).first).to_be_visible()
            report["before"] = read_browser_state(page, session)
            # This short smoke deliberately uses the existing debug adventure
            # roster; saved-character/full combat journeys belong to Priority 3.
            loft = next(action for action in report["before"]["world"]["actions"]
                        if action["id"] == "travel:loc.loft")
            assert loft["enabled"]
            page.get_by_role("button", name=loft["label"], exact=True).click()
            expect(page.get_by_text("Mill Loft", exact=True).filter(visible=True).first).to_be_visible()
            report["steps"].append("Travel to Mill Loft using the HUD")
            report["after"] = read_browser_state(page, session)
            report["actual"] = {"mode": report["after"]["mode"], "location_name": report["after"]["world"]["location_name"]}
            assert report["after"]["mode"] == "explore"
            assert report["after"]["world"]["location_name"] == "Mill Loft"
            assert not report["console_errors"], report["console_errors"]
            record_evidence(report, "hud_interaction", "pass",
                            "Credits Continue and Mill Loft travel clicked through semantic HUD locators; backend readback agrees.",
                            driver="playwright_python")
            report["status"] = "pass"
        except Exception as exc:
            report["status"] = "fail"
            report["error"] = str(exc)
            raise
        finally:
            report["requests"] = requests
            report["responses"] = responses
            try:
                report["last_backend_state"] = read_browser_state(page, session)
                state = report["last_backend_state"]
                report["actual"] = {"mode": state.get("mode"), "location_name": (state.get("world") or {}).get("location_name")}
            except Exception as exc:
                report["artifact_errors"].append(f"Backend read: {exc}")
            try:
                page.screenshot(path=report["screenshot_target"], timeout=SETTLE_MS)
                report["screenshot"] = report["screenshot_target"]
            except Exception as exc:
                report["artifact_errors"].append(f"Screenshot: {exc}")
            finally:
                context.close()
                if owned_browser:
                    active_browser.close()


def _init_case_report(port: int, name: str, CASES, CAMERA) -> dict:
    report = new_report(ROOT, OUTPUT, port, case=name)
    if name != "smoke":
        report.update({
            "case": name,
            "fixture": name,
            "seed": CASES[name]["seed"],
            "seed_note": "Recorded test-only fixture seed.",
            "viewport": CAMERA["viewport"],
            "camera": {"yaw": CAMERA["yaw"], "zoom": CAMERA["zoom"]},
            "expected": CASES[name]["expected"],
        })
    return report


def run_batch(cases: list[str], *, frontend_port: int, backend_port: int) -> int:
    """Run multiple isolated browser QA cases against one shared QA server pair."""
    from playwright.sync_api import sync_playwright
    from qa_combat import smoke as combat_smoke
    from qa_fixtures import CAMERA, CASES

    failures = []
    with _environment_with_token(frontend_port, backend_port, case=None) as (session, token):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--use-angle=swiftshader"])
            try:
                for idx, name in enumerate(cases, start=1):
                    started = time.monotonic()
                    report = _init_case_report(frontend_port, name, CASES, CAMERA)
                    try:
                        prepared = prepare_batch_case(
                            session["backend"],
                            token,
                            "" if name == "smoke" else name,
                            f"case-{idx:02d}-{name}",
                        )
                        case_session = {**session, "data_dir": prepared["data_dir"]}
                        if name == "smoke":
                            smoke(case_session, report, browser=browser)
                        else:
                            combat_smoke(case_session, report, name, browser=browser)
                        finish_report(report)
                        if report["status"] != "pass":
                            raise RuntimeError("QA evidence incomplete; inspect report artifact/provenance errors")
                        print(f"  [{idx}/{len(cases)}] PASS: {name} ({time.monotonic() - started:.1f}s)", flush=True)
                    except Exception as exc:
                        finish_report(report, exc)
                        failures.append((name, str(exc)))
                        print(f"  [{idx}/{len(cases)}] FAIL: {name} ({time.monotonic() - started:.1f}s): {exc}", flush=True)
            finally:
                browser.close()

    if failures:
        summary = ", ".join(name for name, _ in failures)
        print(f"QA BATCH FAILED ({len(failures)}/{len(cases)} failed: {summary}). See {OUTPUT}/qa-* logs.", file=sys.stderr)
        return 1
    print(f"Browser batch PASS ({len(cases)}/{len(cases)})", flush=True)
    return 0


def build_parser(cases):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frontend-port", type=int, default=3031)
    parser.add_argument("--backend-port", type=int, default=8031)
    parser.add_argument("--serve", action="store_true", help="Keep dedicated services available for Playwright MCP until Ctrl+C")
    parser.add_argument("--serve-seconds", type=int, default=900, help="Maximum manual QA lifetime (default 15 minutes)")
    parser.add_argument("--case", choices=cases, help="Use a recorded test-only combat fixture")
    parser.add_argument(
        "--cases",
        action="append",
        metavar="CASE[,CASE...]",
        help="Run multiple isolated cases ('smoke' or qa_fixtures.CASES keys) against one shared QA server",
    )
    parser.add_argument("--seed-data", type=Path, help="Serve a disposable copy of retained QA saves (with --serve)")
    return parser


def main(argv=None):
    from qa_fixtures import CAMERA, CASES
    parser = build_parser(CASES)
    args = parser.parse_args(argv)
    if args.seed_data is not None and (not args.serve or not args.seed_data.is_dir()):
        parser.error("--seed-data requires --serve and an existing directory")
    if args.cases is not None and (args.case is not None or args.serve):
        parser.error("--cases cannot be combined with --case or --serve")
    if args.cases is not None:
        try:
            batch_cases = parse_cases(args.cases, CASES)
        except ValueError as exc:
            parser.error(str(exc))
        try:
            return run_batch(batch_cases, frontend_port=args.frontend_port, backend_port=args.backend_port)
        except KeyboardInterrupt:
            return 1
        except Exception as exc:
            print(f"QA FAILED: {exc}. See {OUTPUT}/qa-* logs. Install browser with: uv run --project engine-backend --group qa playwright install chromium", file=sys.stderr)
            return 1

    report = None if args.serve else _init_case_report(args.frontend_port, args.case or "smoke", CASES, CAMERA)
    try:
        with environment(args.frontend_port, args.backend_port, args.case, args.seed_data) as session:
            if args.serve:
                print("QA ready for one browser operator; create stop_file for graceful cleanup.", flush=True)
                deadline = time.monotonic() + args.serve_seconds
                while time.monotonic() < deadline and not Path(session["stop_file"]).exists():
                    time.sleep(1)
            else:
                if args.case:
                    from qa_combat import smoke as combat_smoke
                    combat_smoke(session, report, args.case)
                else:
                    smoke(session, report)
                finish_report(report)
                if report["status"] != "pass":
                    raise RuntimeError("QA evidence incomplete; inspect report artifact/provenance errors")
                print("Browser smoke PASS", flush=True)
        return 0
    except KeyboardInterrupt:
        if report is not None:
            finish_report(report, RuntimeError("QA interrupted by operator"))
            return 1
        return 0
    except Exception as exc:
        if report is not None:
            finish_report(report, exc)
        print(f"QA FAILED: {exc}. See {OUTPUT}/qa-* logs. Install browser with: uv run --project engine-backend --group qa playwright install chromium", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
