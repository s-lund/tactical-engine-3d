# MS-3 · TKT-130

Compare interrupted district and regional fights with a control that never stopped.
Use separate processes, disposable data and fixed seeds. Kill the process with an
animation waiting, on both sides of a combat commit, and on both sides of the
settlement. Slots, damage, rewards and acknowledgments must never repeat. Check
autosave off, a damaged live save and another engine build: stated reason, working
before-combat fallback, unchanged manual saves, manual load as a separate branch.
Record new compatibility bundles; never rewrite the historical ones.

Visual check: `scripts/qa_live_restart.py`. Switch autosave on in Load game, start the
fight, kill the backend, resume, play a turn, kill it again, rewind. Read every PNG.
