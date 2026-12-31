# Repair the hosted Verify workflow

Make the eight backend shards of `.github/workflows/verify.yml` run their tests again. They stop at fetching commit `19d20985`, which this repository does not have. Keep the rollback coverage through the checked-in contract. Look at the browser job of run 52925919350 as well, and run every step behind its first failure locally, because those have never run here:

```powershell
uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser
uv run --project engine-backend --locked --group qa python scripts/qa_w7_journeys.py --kind all
```

The causes are in [the note](../learnings/2026-12-31-hosted-verify-repair.md).
