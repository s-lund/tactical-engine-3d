# Blackmarsh BM06 reproduction brief

User: “Go for BM06 then”, after requiring the completed BM04/BM05b work to be
committed/pushed and hosted CI green before BM06. That gate passed at
`b5e138c3aa2ef2bd1b3076a08f80c45d3f1a2585`,
[Verify run](https://github.com/s-lund/tactical-engine/actions/runs/36243250440).

Implement the accepted campaign identity, ownership, site persistence, travel,
versioned save and recovery contracts in docs/adventures/blackmarsh/CONTRACTS.md.
Reuse the BM05b interpreter and all five frozen imports. Keep one portable party,
one current campaign aggregate and authored costs/outcomes; entry/return must not
refill supplies or repeat rewards. Preserve old independent adventures/saves.

Retain the existing exploration checkpoint boundary. Commit a complete checkpoint
before deployment, require explicit recovery after interrupted combat, and never
serialize replay closures or arenas. Reject stale writers and incompatible or
incomplete saves before any live/durable progress is published. Verify exact
party/state/RNG restart equivalence, travel/return, independent settlement and
owned items, disk faults, duplicate requests and legacy compatibility.

Work split: primary implements snapshot/runtime and route/restart tests; one
inherited-primary agent audits legacy persistence and independently reviews;
another implements only campaign_store.py and its storage tests. The requested
Luna ultra setting is unavailable; no different weaker setting is substituted.

Record evidence and remaining scope in the campaign plan and root PLAN.md.
BM06 does not register a playable scenario, create artwork or change the UI.
BM07 owns maps; BM08 owns REST/picker/UI and normal journey acceptance. New
Publication follow-up: the user subsequently requested all completed BM06 work
be committed and pushed, with hosted CI green before starting BM07.
