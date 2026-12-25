# Blackmarsh BM12 — district consumers and the candidate v2 contract

## Prompt

Continuation of the BM11/BM12 thread started from
[the handoff](2026-09-27-blackmarsh-bm11-bm12-handoff.md). Core BM12 instruction
(abridged): implement every BM12-owned "Undercastle (BM10)" row in
ENGINE_GAPS.md — typed traps with reset/inert rules and repeatable best-kept
searches, no-roll and tool disarms, the Thieves' Tools strongbox with a previewed
noise fight and a precombat checkpoint before the triggering commit, several
encounters per site, the five exact SRD creatures (vulnerability/immunities,
Undead Fortitude, Multiattack, Paralyzed save, necrotic riders, enemy Command,
Hold Person and Spiritual Weapon), the shop with the SRD price table, buy/sell,
bundles and Dax quality, temple potions, the party-level condition, the copied
speaker profile check and Accept defeat; freeze the v2 contract and the BM13
procedure with an updated authoring guide; add a labelled hand-authored fixture;
test every paper route, atomicity, stale/cancelled intents, loot duplication and
refusals; review legacy fights. The session resumed once after a usage limit.

## Decisions made during implementation (engine design, not re-grilled)

- The v1 contract freeze hashes `gear.py`, `srd/sheets.py`, `srd/equipment.py`
  and `srd/checks.py`; they stay byte-identical. Exact blocks, prices and extra
  weights are new modules used only by v2 encounters (arena-only `stat_block`).
- The strongbox contents are granted on opening: the frozen catalog has no
  "take contents" label and the contracts do not require a separate step.
- The noise preview is engine-owned (shown only while the pens are unresolved),
  so the fixture's force action carries no static confirmation.
- Unnamed exact combatants use the SRD creature name ("Skeleton"): the frozen
  catalog has no creature labels, and the room name read wrongly in combat logs.
- "First time" potion line: a scene paragraph shown until the first purchase.
- The speaker profile check covers character profiles only; narrator profiles
  legitimately differ between works.
- BM13 generators need the opening's importable IDs, so a generated
  `opening-extension-surface.json` joins the frozen packet.

## New player-visible and internal messages

Combat log lines (written and reviewed against docs/writing/guide.md; SRD
terminology from Monsters → Ghoul/Zombie; checked for accuracy on every branch):

- `The {Claw} cannot leave {hero} Paralyzed.` (elf or Undead target, or immune)
- `{hero} succeeds on a Constitution save against the {Claw}.`
- `{hero} fails a Constitution save against the {Claw} and is Paralyzed until the end of their next turn.`
- `{Zombie} succeeds on an Undead Fortitude save and drops to 1 Hit Point instead.`
- `{Zombie} fails its Undead Fortitude save.`
- `{Bite}: {n} extra Necrotic damage.`

These mirror the existing Hold Person log lines and stay with their consumer
(dynamic messages are not catalog assets yet). The first review pass replaced
colon-and-dash fragments ("Ada: Claw — Constitution save success.") with whole
sentences. Internal intent codes surface only as API error details:
`trap_not_here`, `trap_not_armed`, `trap_not_found`, `disarm_item_required`,
`disarm_tool_required`, `container_not_here`, `container_not_locked`,
`container_contents_unavailable`, `lock_tool_required`, `no_capacity`,
`personal_stash_full`, `insufficient_gold`, `service_not_here`, `shop_not_here`,
`shop_not_buying`, `not_in_stock`, `not_saleable`, `item_equipped_or_missing`,
`item_in_use`, `accept_defeat_unavailable`, `rest_unavailable`,
`confirmation_required`, `insufficient_carried_light`, `search_requires_light`.

No catalog text, frozen input or legacy allowance changed. Writer and reviewer:
Claude (Opus 5.5) primary agent; the review was a separate same-agent pass.

## Verification

See [BM12_CONSUMERS.md](../docs/adventures/blackmarsh/BM12_CONSUMERS.md) and the
[Blackmarsh delivery record](../docs/adventures/blackmarsh/PLAN.md#delivery-and-resume-record).
