# E1 reproducibility

User: “please commit, do E1 and commit again”. Reliability committed first as `68b7643`.

Resolved adaptation questions:
1. Show a small ordering chooser for tied heroes; resolve monster ties deterministically.
2. After formation confirmation and tie choices, play enemies automatically until a hero acts, with a visible Initiative order.
3. Apply surprise only when explicitly declared by the encounter; do not infer it from attacking/stumble.

User: “Use the recommendations”.

Implementation scope: PLAN E1's individual Initiative, resource reset and source/target turn hooks, AI/playback migration, backend actor authority and necessary HUD. Read the pinned SRD 5.2 sections before implementation. Preserve diagnostic fixtures, checkpoint contract and existing zero-HP boundary; Alert/Champion consumers remain C1.

Reproduce: `python scripts/verify.py`; isolated visual fixture `python scripts/qa.py --serve --case initiative-ties`, then the normal formation and tie buttons. Follow the visualizer-playwright skill, inspect screenshots, fix visible issues, update PLAN/ledger and make the second commit.
