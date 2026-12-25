"""Seal verification and the independent report after completion, without rewriting reviews."""
from datetime import datetime, timezone
from evaluate_raw import BASE, read, sha, write

write(BASE / 'verification-record.json', dict(
    recorded_at=datetime.now(timezone.utc).isoformat(),
    command='uv run --project engine-backend --locked python scripts/verify.py',
    exit_code=0, log='root-verify.log', log_sha256_lf=sha(BASE / 'root-verify.log'),
    backend=dict(passed=1624, skipped=3), images=dict(passed=842, total=842),
    other_checks='text, assets, schemas, all old/new freezes, catalogs, TypeScript and frontend assertions passed',
    first_attempt=dict(log='root-verify-attempt-01.log', log_sha256_lf=sha(BASE / 'root-verify-attempt-01.log'),
        passed=1623, skipped=3, errors=1, cause='Existing persistence fixture socket bind: WinError10055',
        isolated_retry='test_party_journal_recovers_both_records_after_interrupted_materialization: 1 passed in1.87s; full second run then passed without code changes'),
    frozen_import_checks=dict(passed=275, failed_or_error=75, skipped=0),
    post_freeze_diagnostics=dict(passed=16, invalid_baseline_errors=4),
    negative_probes=dict(attempts=45, isolated_rejections=36, invalid_baseline=9),
    hosted_status='Not started at evidence commit; exact pushed SHA and run result reported in task completion',
    player_acceptance=False))
write(BASE / 'run-05/runtime-assistance.json', dict(
    kind='operational runtime assistance only',
    worker_report='Python unavailable; uv cache and managed-Python discovery inaccessible.',
    primary_response='Supplied bundled Python executable path from workspace dependency metadata; use isolated -I serialization.',
    content_feedback=False, candidate_or_validator_feedback=False))
launch = read(BASE / 'review-launch.json')
assert launch['report_sha256_lf'] is None
launch['report_sha256_lf'] = sha(BASE / 'independent-review.md')
launch['completed_at'] = datetime.now(timezone.utc).isoformat()
launch['agent_task'] = '/root/bm13_v2_independent_review'
write(BASE / 'review-launch.json', launch)
