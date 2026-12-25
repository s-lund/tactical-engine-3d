# Hollowbeck actor, knowledge, and dialogue text migration: context and review

Date: 20 December 2026. Scope: remaining 62 actor presentation fields in
`engine-backend/adventure/fixtures/hollowbeck.yaml` (10 actor names, 4 knowledge
entries, 18 dialogue lines, and 30 dialogue choice labels), migrated into
`content/text/hollowbeck.yaml` alongside the 9 W4 reaction assets
(`docs/writing/w4-reactions-review.md`) and 51 world/quest/item assets
(`docs/writing/hollowbeck-world-migration.md`). This completes Hollowbeck's
inline-prose migration and empties `content/text/legacy-inline.json` (`{}`).

Source: `story/fixture-hollowbeck.md`, existing authored runtime fixture
`engine-backend/adventure/fixtures/hollowbeck.yaml` (baseline `HEAD` / `e97bd6d8`),
and `docs/writing/hollowbeck-world-migration.md`.

## Brief and migration constraints

This migration is a faithful extraction to reviewed text assets, not a creative
rewrite. Every migrated string preserves exact baseline wording, entity names,
numbers (eleven missing in five weeks, fifty gold upfront plus twenty-five per
living villager returned, two lost searchers as numbers ten and eleven, a
fortnight in the common room, eight years since dismissal, eleven nights ago,
Merle Fenn buried in spring), clue/knowledge/currency gates, option ordering,
dialogue node transitions, outcomes, and save/log compatibility.

- Every dialogue node in `engine-backend/adventure/fixtures/hollowbeck.yaml` now
  binds `speaker` to the stable actor ID (`actor.bettan`, `actor.kellow`,
  `actor.ilve`, `actor.hallam`, `actor.wat`, `actor.vale`) matching its catalog
  speaker profile (required by `engine-backend/adventure/text_assets.py:208-211`
  and matching `drowned_mill.yaml`), while keeping `actor.name` as the
  player-facing `speaker_name`. `WorldHUD.tsx` displays `dialogue.speaker_name`
  unchanged and `dialoguePortraitKind()` strips `^actor\.` from `dialogue.speaker`.
  `engine-backend/tests/test_world_projection_parity.py:320` was updated to assert
  both `speaker == "actor.bettan"` and `speaker_name == "Bettan Rus"`.
- Every dialogue option receives its own stable `text_id` even when English
  labels match (`Leave`, `Back`), because scene context and effects differ per
  node.
- Three new character speaker profiles were added (`actor.kellow`, `actor.wat`,
  `actor.vale`). Existing profiles `narrator`, `actor.bettan`, and `actor.ilve`
  were left untouched.
- One factual continuity fix was made to `actor.hallam`'s existing speaker
  profile: `whose son Tam` was corrected to `whose brother Tam` to match
  `story/fixture-hollowbeck.md` and `node.hallam` (`intent: asks_after_brother`).
  Its dependent W4 reaction asset `hb.reaction.hallam_theft` was re-reviewed and
  its digest updated accordingly.

## Review execution

Role disclosure: the current agent (`gemini-4-neon`, effort `medium`, session
`swarm-hollowbeck-actors-dev-01`) performed the extraction and the full
scene-by-scene continuity and prose review pass directly. No separate writer
model was dispatched.

## Scene-based prose and continuity review

| Scene / Actor | Asset IDs | Continuity, branch, and voice check |
| --- | --- | --- |
| Tavern — Bettan Rus (`actor.bettan`, `loc.tavern`) | `hb.actor.bettan.name`, `hb.bettan.{offer,terms,refuses_more,admits,settles_up}`, `hb.bettan.opt.*` (8), `hb.bettan.knowledge.two_searchers_lost` (15) | Plain, weary village-speaker voice preserved. `node.bettan_offer` holds all four choices in exact order (`opt.accept`, `opt.haggle`, `opt.press_on_details`, `opt.decline`). Accepting sets `quest.missing`, starts `clock.dig`, sets `flag.quest_accepted`, and states 50 gp + 25 gp/survivor terms. Pressing grants `know.two_searchers_lost` ("numbers ten and eleven") and returns cleanly to the offer. Haggling refuses cleanly and loops back. Settlement stays brief and unsentimental. |
| Tavern — Odd Kellow (`actor.kellow`, `loc.tavern`) | `hb.actor.kellow.name`, `hb.kellow.{intro,talks}`, `hb.kellow.opt.*` (3), `hb.kellow.knowledge.gorney_hiding` (7) | Curt, transactional tavern-keeper cadence. `opt.buy_drink` stays currency-gated (`currency:1`) and accurately states `(1 gp)`. `node.kellow_talks` grants `know.gorney_hiding` (fortnight in common room) without leaking what Wat saw. |
| Tavern — Wat Gorney (`actor.wat`, `loc.tavern`) | `hb.actor.wat.name`, `hb.wat.{intro,rock}`, `hb.wat.opt.*` (3), `hb.wat.knowledge.gorney_sighting` (7) | Shaken, stubborn caretaker voice. `node.wat` preserves eleven nights ago, Merle Fenn buried in spring, refusal to return, `know.gorney_sighting` (`flag.clue_gorney` + map reveal of `loc.desecrated_row`), and `item.crypt_key` yield. `opt.show_wat_rock` remains gated on `clue:clue.tailings` and directs east up the spur to Ridgewater. |
| Chapel — Sister Ilve (`actor.ilve`, `loc.chapel`) | `hb.actor.ilve.name`, `hb.ilve.{intro,name,nights}`, `hb.ilve.opt.*` (5), `hb.ilve.knowledge.vale_name` (10) | Composed, guarded chapel keeper. `opt.ask_name` remains gated on `clue_any:clue.tailings,clue.journal` so Corrin Vale is never named prematurely. `node.ilve_name` grants `know.vale_name` (`flag.clue_name`, eight years ago). `node.ilve_nights` keeps the night-takings clue and loops back cleanly. |
| Smithy — Hallam Vetch (`actor.hallam`, `loc.smithy`) | `hb.actor.hallam.name`, `hb.hallam.{intro,tools,reads}`, `hb.hallam.opt.*` (5), plus re-reviewed `hb.reaction.hallam_theft` (9 + 1 re-reviewed) | Blunt, worried tradesman voice. Speaker profile corrected (`son` -> `brother` Tam) to match source and `asks_after_brother`. `node.hallam` works on first visit and revisits. Tool handoff (`item.crowbar`, `item.lantern`) loops back cleanly; `opt.show_tailings` stays gated on `clue:clue.tailings` and points east to the old Ridgewater adit. Re-reviewed `hb.reaction.hallam_theft`: text, delivery, and context remain consistent with the corrected profile. |
| The Pen — Captive villagers (`loc.m5`) | `hb.actor.{tam,sela,ned,hessian}.name` (4) | Exact baseline names (`Tam Vetch`, `Sela Corry`, `Ned`, `The Hessian`) retained for `obj.rescue` tracking and escort state. |
| The Sealed Shaft — Corrin Vale (`actor.vale`, `loc.m7`) | `hb.actor.vale.name`, `hb.vale.{offer,ignorant,unmoved}`, `hb.vale.opt.*` (6) (10) | Cool, calm, detached antagonist voice. `node.vale_offer` preserves all four choices in exact order (`opt.accept_terms`, `opt.refuse`, `opt.ask_about_door`, `opt.name_the_dead`). `opt.accept_terms` preserves `flag.vale_bargain` and `outcome.bargain`; `opt.refuse` enters combat; `opt.name_the_dead` remains gated on `know.merle_fenn`. `node.vale_unmoved` preserves the authored third-person beat verbatim (`"Naming the dead does not move him. The offer stands."`) with matching `actor.vale` speaker metadata. |

Editorial status: approved after verifying exact baseline parity, slot kinds,
matching dialogue speaker IDs, delivery metadata, branch/revisit continuity,
and `hb.reaction.hallam_theft` re-review after the `actor.hallam` profile fix.
Digests in `content/text/hollowbeck.yaml` are bound via
`uv run --project engine-backend --locked python scripts/text_assets.py --inspect hollowbeck`.
