# MS-3 · TKT-128

Wire the campaign autosave preference, listing and resume requests to the verified
district and regional restore paths in docs/live-combat-checkpoints.md. Keep an
unchanged in-memory arena distinct from restarting a saved fight. Legacy
`recover_interrupted` requests still select the precombat checkpoint. Reject
contradictory or stale commands before any write, and give a player-facing reason
for unusable live data while the original checkpoint stays available. Drive both
owners over HTTP and restart after every request. Confirm that loading a manual
save leaves its source untouched, then run the wire drift check.
