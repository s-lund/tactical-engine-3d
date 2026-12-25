"""Seal verification and independent report without changing either review."""
from datetime import datetime, timezone
from evaluate_raw import BASE, read, sha, write

assert not (BASE / 'verification-record.json').exists()
write(BASE / 'verification-record.json', dict(
    recorded_at=datetime.now(timezone.utc).isoformat(),
    command='uv run --project engine-backend --locked python scripts/verify.py',
    exit_code=0, log='root-verify.log', log_sha256_lf=sha(BASE / 'root-verify.log'),
    backend=dict(passed=1624, skipped=3), images=dict(passed=842, total=842),
    other_checks='text, assets, schemas, old/new freezes, catalogs, TypeScript/lint and frontend assertions passed',
    complete_attempts=1,
    frozen_import_checks=dict(passed=360, failed_or_error=0, skipped=0),
    negative_probes=dict(attempts=75, isolated_rejections=75, invalid_baseline=0),
    hosted_status='Not started at evidence commit; exact pushed SHA and run result reported in task completion',
    player_acceptance=False))
launch = read(BASE / 'review-launch.json')
assert launch['report_sha256_lf'] is None
launch['report_sha256_lf'] = sha(BASE / 'independent-review.md')
launch['completed_at'] = datetime.now(timezone.utc).isoformat()
launch['agent_task'] = '/root/bm13_v3_independent_review'
write(BASE / 'review-launch.json', launch)
