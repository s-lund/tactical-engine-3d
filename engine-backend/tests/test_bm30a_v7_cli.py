"""Actual static-only candidate7 CLI, schema and frozen-input boundaries.

Hand-authored probes only; no generated import, oracle or runtime admission.
Rules: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import yaml

from test_bm30a_v7_contract import encounter_check_package
from test_candidate import catalog

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
SPEC = importlib.util.spec_from_file_location('bm30a_cli', ROOT / 'scripts/adventure_candidates_v7.py')
CLI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLI)


def inputs(tmp_path):
    text_root = tmp_path / 'text'
    text_root.mkdir()
    (text_root / 'probe.yaml').write_text(yaml.safe_dump(catalog().model_dump(mode='json')), encoding='utf-8')
    raw = encounter_check_package()
    path = tmp_path / 'candidate.yaml'
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    return path, text_root, raw


def test_cli_exports_actual_new_shape_and_refuses_staleness(tmp_path, capsys):
    assert CLI.main(['schema', '--check']) == 0
    schemas = tmp_path / 'schemas'
    assert CLI.main(['schema', '--write', '--directory', str(schemas)]) == 0
    assert CLI.main(['schema', '--check', '--directory', str(schemas)]) == 0
    path = schemas / 'v7.schema.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    assert data['$defs']['EncounterCheck']['properties']['failure_encounter']
    assert data['$defs']['Encounter']['properties']['alerted_flag']
    data['$defs']['EncounterCheck']['required'].remove('failure_encounter')
    path.write_text(json.dumps(data), encoding='utf-8')
    assert CLI.main(['schema', '--check', '--directory', str(schemas)]) == 1
    assert 'stale: v7.schema.json' in capsys.readouterr().err


def test_cli_reports_static_only_and_does_not_modify_candidate_or_text(tmp_path, capsys):
    path, text_root, _ = inputs(tmp_path)
    before = path.read_bytes(), (text_root / 'probe.yaml').read_bytes()
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['schema_version'] == 7
    assert result['runtime_enabled'] is False
    assert result['runtime_admission'] == result['composition'] == 'not_performed'
    assert before == (path.read_bytes(), (text_root / 'probe.yaml').read_bytes())


def test_cli_refuses_actual_latch_violation_and_unapproved_text(tmp_path, capsys):
    path, text_root, raw = inputs(tmp_path)
    raw['flags'][-1]['initial'] = True
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 1
    assert 'initially-false' in capsys.readouterr().err
    raw['flags'][-1]['initial'] = False
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    text_path = text_root / 'probe.yaml'
    data = yaml.safe_load(text_path.read_text(encoding='utf-8'))
    data['assets'][0]['review']['status'] = 'draft'
    text_path.write_text(yaml.safe_dump(data), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 1
    assert 'text is not approved' in capsys.readouterr().err.lower()


def test_cli_reads_generation_freeze_only_and_requires_exact_source_membership(tmp_path, capsys):
    path, text_root, raw = inputs(tmp_path)
    pin = hashlib.sha256((ROOT / 'NOTICE').read_text(encoding='utf-8').encode()).hexdigest()
    raw['sources'][0].update(path='NOTICE', sha256_lf=pin)
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    freeze = tmp_path / 'freeze.json'
    freeze.write_text(json.dumps(dict(generation_inputs=[dict(path='NOTICE', sha256_lf=pin)],
        withheld_oracle=dict(path='unavailable-never-opened.json', sha256_lf='0' * 64))), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root),
        '--input-freeze', str(freeze), '--contract-freeze', str(freeze)]) == 0
    assert json.loads(capsys.readouterr().out)['runtime_admission'] == 'not_performed'
    raw['sources'][0]['sha256_lf'] = '0' * 64
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root),
        '--input-freeze', str(freeze)]) == 1
    assert 'exactly the frozen generation inputs' in capsys.readouterr().err


def test_cli_has_no_compose_admit_or_publish_command():
    assert 'admit' not in CLI.SCHEMAS
    assert list(CLI.SCHEMAS) == ['v7.schema.json']
    # Unknown subcommands are rejected by argparse before any content is read.
    import pytest
    with pytest.raises(SystemExit) as raised:
        CLI.main(['compose', 'unopened.yaml'])
    assert raised.value.code == 2
