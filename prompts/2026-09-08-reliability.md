# Reliability implementation prompts

User: “implement R — Reliability and acceptance of the existing game”.

Confirmed adaptations:

- Give each browser tab an independent game session.
- Recover to the last exploration checkpoint after backend restart; browser refresh resumes live combat.

One unresolved question: whether a damaged/unsupported save should appear unavailable while other saves remain usable, or block the whole list. Files must be preserved in either case.

Execution: preserve the dirty working tree; extract per-tab runtime, transport and record validation; verify retries, revisions, playback, restart and storage faults; play both adventures with normal UI intents; fix discovered defects; update generated capability prose and retain bounded evidence without claiming exhaustive acceptance.
