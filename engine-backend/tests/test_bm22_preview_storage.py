"""BM22 preview storage on a fresh checkout; synthetic snapshots only."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]


def test_preview_generates_without_an_existing_scratch_directory(tmp_path, monkeypatch):
    preview = runpy.run_path(str(ROOT / 'scripts/preview_undercastle_l2.py'))
    generate = preview['generate']
    monkeypatch.setitem(generate.__globals__, 'ROOT', tmp_path)
    scratch = tmp_path / 'tmp'
    assert not scratch.exists()

    result = generate()

    assert {'fresh', 'workroom', 'drained'} <= {row['id'] for row in result['scenes']}
    assert scratch.is_dir()
    assert list(scratch.iterdir()) == []
