"""Actual isolated v6 CLI probes; no runtime/G2/generator acceptance claims.

SRD_CC_v5.2.pdf: Rope p99, Objects pp177–178; see NOTICE.
"""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys

import yaml

from test_bm26b_contract import raw_package
from test_candidate import catalog, entity

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
SPEC = importlib.util.spec_from_file_location('bm26b_cli', ROOT / 'scripts/adventure_candidates_v6.py')
CLI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLI)


def inputs(tmp_path):
    text_root = tmp_path / 'text'
    text_root.mkdir()
    (text_root / 'probe.yaml').write_text(yaml.safe_dump(catalog().model_dump(mode='json')),
        encoding='utf-8')
    raw = raw_package()
    raw['personal_supplies'] = [entity('supply.rope', location='hub', item='rope',
        price_gp=1, quantity=1, weight_lb=5)]
    raw['actions'][0]['once'] = False
    raw['actions'][0]['resolution'] = dict(kind='hero_operation', operation=dict(
        op='purchase_personal_supply', supply='supply.rope', hero='selected_living_hero'),
        success=raw['actions'][0]['resolution']['result'], failure={})
    path = tmp_path / 'candidate.yaml'
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    return path, text_root, raw


def test_cli_checks_all_actual_exports_and_refuses_one_stale_transport(tmp_path, capsys):
    schemas = tmp_path / 'schemas'
    assert CLI.main(['schema', '--write', '--directory', str(schemas)]) == 0
    assert CLI.main(['schema', '--check', '--directory', str(schemas)]) == 0
    path = schemas / 'v6-operation-settlement.schema.json'
    data = json.loads(path.read_text())
    data['required'].remove('transaction_id')
    path.write_text(json.dumps(data), encoding='utf-8')
    assert CLI.main(['schema', '--check', '--directory', str(schemas)]) == 1
    assert 'v6-operation-settlement.schema.json' in capsys.readouterr().err


def test_static_cli_can_validate_new_operations_without_claiming_installed_consumers(tmp_path, capsys):
    path, text_root, _ = inputs(tmp_path)
    before = path.read_bytes(), (text_root / 'probe.yaml').read_bytes()
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['runtime_enabled'] is False and result['runtime_admission'] == 'not_performed'
    assert result['result'] == 'valid_static_authoring_candidate'
    assert before == (path.read_bytes(), (text_root / 'probe.yaml').read_bytes())


def test_static_cli_rejects_unknown_operation_and_unapproved_actual_text(tmp_path, capsys):
    path, text_root, raw = inputs(tmp_path)
    raw['actions'][0]['resolution']['operation']['op'] = 'repair_anything'
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 1
    assert 'repair_anything' in capsys.readouterr().err
    raw['actions'][0]['resolution']['operation']['op'] = 'purchase_personal_supply'
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    text_path = text_root / 'probe.yaml'
    text = yaml.safe_load(text_path.read_text())
    text['assets'][0]['review']['status'] = 'draft'
    text_path.write_text(yaml.safe_dump(text), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root)]) == 1
    assert 'text is not approved' in capsys.readouterr().err.lower()


def test_static_cli_checks_exact_generation_inputs_without_opening_withheld_oracle(tmp_path, capsys):
    path, text_root, raw = inputs(tmp_path)
    source = ROOT / 'NOTICE'
    pin = hashlib.sha256(source.read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    raw['sources'][0].update(path='NOTICE', sha256_lf=pin)
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    freeze = tmp_path / 'input-freeze.json'
    freeze.write_text(json.dumps(dict(generation_inputs=[dict(path='NOTICE', sha256_lf=pin)],
        withheld_oracle=dict(path='tmp/nonexistent-withheld-oracle', sha256_lf='0' * 64))), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root),
        '--input-freeze', str(freeze), '--contract-freeze', str(freeze)]) == 0
    assert json.loads(capsys.readouterr().out)['runtime_admission'] == 'not_performed'
    raw['sources'][0]['sha256_lf'] = '0' * 64
    path.write_text(yaml.safe_dump(raw), encoding='utf-8')
    assert CLI.main(['static-validate', str(path), '--text-root', str(text_root),
        '--input-freeze', str(freeze)]) == 1
    assert 'exactly the frozen generation inputs' in capsys.readouterr().err
