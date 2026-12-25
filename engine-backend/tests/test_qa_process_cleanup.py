"""Disposable QA workers must exit before their source directory is removed."""
import os
from pathlib import Path
import signal
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from qa import QATemporaryDirectory, stop_owned


def test_scratch_cleanup_retries_late_worker_write(tmp_path, monkeypatch):
    import errno
    import tempfile
    original = tempfile.TemporaryDirectory.cleanup
    calls = []

    def delayed_cleanup(directory):
        calls.append(directory.name)
        if len(calls) == 1:
            raise OSError(errno.ENOTEMPTY, 'late worker write')
        return original(directory)

    monkeypatch.setattr(tempfile.TemporaryDirectory, 'cleanup', delayed_cleanup)
    with QATemporaryDirectory(dir=tmp_path) as scratch:
        (Path(scratch) / 'late').write_text('worker output')
    assert len(calls) == 2
    assert not Path(scratch).exists()


def test_scratch_cleanup_does_not_hide_other_errors(tmp_path, monkeypatch):
    import errno
    import tempfile
    directory = QATemporaryDirectory(dir=tmp_path)
    original = tempfile.TemporaryDirectory.cleanup
    def denied(_directory):
        raise OSError(errno.EACCES, 'denied')
    monkeypatch.setattr(tempfile.TemporaryDirectory, 'cleanup', denied)
    try:
        with pytest.raises(OSError, match='denied'):
            directory.cleanup()
    finally:
        original(directory)


@pytest.mark.skipif(os.name == 'nt', reason='POSIX process-group lifecycle')
@pytest.mark.parametrize('launcher_exits', [False, True])
def test_cleanup_stops_workers_even_after_launcher_exits(launcher_exits):
    import select
    worker = "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); print('ready',flush=True); time.sleep(60)"
    launcher = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{worker!r}]); " + (
        "sys.exit(0)" if launcher_exits else "time.sleep(60)"
    )
    process = subprocess.Popen([sys.executable, '-c', launcher],
        start_new_session=True, stdout=subprocess.PIPE, text=True)
    try:
        assert select.select([process.stdout], [], [], 5)[0], 'Worker did not start'
        assert process.stdout.readline().strip() == 'ready'
        if launcher_exits:
            process.wait(timeout=5)
        stop_owned(process)
        # The worker inherits stdout: EOF proves it closed its descriptors,
        # unlike waiting for the launcher alone or accepting its exit code.
        assert select.select([process.stdout], [], [], 5)[0], 'Worker survived cleanup'
        assert process.stdout.read() == ''
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)
        process.stdout.close()
