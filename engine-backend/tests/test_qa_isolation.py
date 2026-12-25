"""Safety guards for the browser harness; no live game services are accessed."""

import importlib.util
import os
from pathlib import Path
import socket

import pytest

spec = importlib.util.spec_from_file_location("qa", Path(__file__).resolve().parents[2] / "scripts/qa.py")
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


@pytest.mark.parametrize("port", [3000, 8000, 80, 65536])
def test_live_and_invalid_ports_are_rejected(port):
    with pytest.raises(ValueError):
        qa.require_free_port(port)


@pytest.mark.parametrize("reuse", [False, True])
def test_occupied_port_is_rejected_without_killing_owner(reuse):
    with socket.socket() as owner:
        if reuse:
            owner.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        owner.bind(("127.0.0.1", 0))
        owner.listen()
        port = owner.getsockname()[1]
        with pytest.raises(OSError):
            qa.require_free_port(port)
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            pass


@pytest.mark.skipif(os.name == "nt", reason="POSIX TIME_WAIT/reuse semantics")
def test_stopped_server_port_can_be_checked_after_active_close():
    with socket.socket() as owner:
        owner.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        owner.bind(("127.0.0.1", 0))
        owner.listen()
        port = owner.getsockname()[1]
        with socket.create_connection(("127.0.0.1", port), timeout=1) as client:
            connection, _ = owner.accept()
            connection.close()
            assert client.recv(1) == b""
    qa.require_free_port(port)


def test_wrong_service_token_is_rejected(monkeypatch):
    class RunningProcess:
        def poll(self):
            return None
    monkeypatch.setattr(qa, "read_url", lambda url: "another service")
    with pytest.raises(RuntimeError, match="Ownership mismatch"):
        qa.wait_owned(RunningProcess(), "http://127.0.0.1:9999", "my-token")


def test_early_service_exit_fails_without_waiting():
    class ExitedProcess:
        returncode = 1
        def poll(self):
            return self.returncode
    with pytest.raises(RuntimeError, match="exited"):
        qa.wait_owned(ExitedProcess(), "http://127.0.0.1:9999", "my-token")
