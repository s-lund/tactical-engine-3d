# BM25a — verification and handoff

Owner/author: BM25a sub-agent. Separate reviewer: coordinator.
Task branch: `codex/blackmarsh-bm25a`.
Accepted worker base: `810f991f981831af879e77e3f38ea51b57c7561c`.
Contract/interface revision: `bm25a-g0-v1`.

## Scope and source evidence

Documentation-only G0 quartet contracts and implementation interfaces.
Changed files: [mechanics](C5_L5_CONTRACTS.md), [interfaces](C5_L5_INTERFACES.md),
this record, and [reproducible prompt](../../../prompts/2026-10-02-blackmarsh-bm25a.md).
No implementation, historical freeze, root roadmap, assets, data or frontend edits.
No gameplay/visual/player acceptance claim.

Fresh `pypdf` extraction of all 361 pages from pinned
`rules/SRD_CC_v5.2.pdf` retained in local gitignored `tmp/bm25a/srd.txt`.
Pinned PDF SHA256:
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Read named Character Advancement/class tables/features, Life/Draconic grants,
new spells, selectable cantrips, Components, Attack/equip/object interaction,
Dead/Flying/Falling/Speed and Poisoner's Kit. Independently checked key page
locators, including Revivify159, Ray of Frost157, Attack177 and Interacting with
Things13. BM25q flagged the initial Attack175 locator; a fresh read of the pinned
entry confirmed177 and both citations were corrected before publication.
No alternate SRD/web sources.
Audited current types, resources/advancement, spell choices/catalogs/resolvers,
Reaction/decision continuations, death/drain, terrain, complete snapshots/manual
digests and actual district combat clock delta.

## Checks and review

- `git diff --check`: passed after review; staged diff repeated before commit.
- Local Markdown link/heading-anchor and trailing-whitespace check: passed after
  final review on all four deliverables, 32 local links, one heading anchor and
  zero failures. Actual command used the existing uv-managed Python executable
  with the local gitignored `tmp/bm25a/check_docs.py` helper.
- Coordinator separate source/architecture review: accepted G0-FND/F/R/CS/L/
  D-FEAR/S at `bm25a-g0-v1` on 2 October 2026. Typed schema closure, server-only
  contexts, dead-hero advancement, exact one-HP revival and actual clock owner
  reviewed. Final source corrections confirm Attack p177 and Second Wind's
  Tactical Shift trigger even at full HP or blocked healing when movement can
  benefit; shared admission/resolver and free-playback validation fixes are
  explicitly required. Fly consumer remains held; structural fields accepted.
- Backend/root/browser/visual tests: not required for this documentation-only
  step; remain required for implementation and integrated delivery.
- Publication is pending at the time this evidence file is committed. The worker
  must push, inspect the exact new SHA's Verify conclusion, fix/repeat to green
  and return its final SHA/run URL to the coordinator's execution ledger before
  the step is complete. An earlier SHA's result never certifies this revision.

Accepted planning base Verify was independently checked and passed for
`810f991f981831af879e77e3f38ea51b57c7561c`:
[Verify run 37056968032](https://github.com/s-lund/tactical-engine/actions/runs/37056968032).
That run does not certify this documentation step's new commit.

## Integration needs

G0-FND releases reviewed source/fields/migration scope independently; implementation
must add actual PB/resource/choice/storage consumers. Feature/spell modules need
shared reviewed hooks and focused real-engine tests before acceptance. Integrator
owns shared spell metadata, catalogs, turn/Reaction/death/inventory dispatch.
Sole visualizer worker owns frontend slot-three/types/controls/assets/screenshots.
Fly's actual traversal contract remains held pending the accepted adaptation;
structural fields do not grant airborne movement. Other G0 slices proceed after
their particular source/interface review. Preserve historical freezes and BM23
earned data; exact new combined revision needs its own hosted Verify.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
