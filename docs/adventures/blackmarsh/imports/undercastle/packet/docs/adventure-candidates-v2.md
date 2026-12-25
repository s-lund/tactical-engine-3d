# Strict adventure candidates, version 2

Version 2 describes a **district that joins an existing campaign**. It was built
in BM11 (multi-package ownership) and BM12 (district consumers) and frozen at the
end of BM12 for the five independent undercastle imports (BM13). The frozen
[version 1](adventure-candidates.md) contract, its validator and the BM04
evidence are unchanged: a v2 document declares `schema_version: 2` and
`profile: authored-district-v2`, and a v1 consumer rejects it.

- Schema: [v2.schema.json](adventure-candidates/v2.schema.json), exported from
  [candidate_v2.py](../engine-backend/adventure/candidate_v2.py).
- Standalone semantics: [candidate_v2_validation.py](../engine-backend/adventure/candidate_v2_validation.py).
- Cross-package proof: [composition.py](../engine-backend/adventure/composition.py).
- Authoring guide: [authoring-guide-v3.md](adventure-candidates/authoring-guide-v3.md).
- Runtime consumers: the BM12 [delivery record](adventures/blackmarsh/BM12_CONSUMERS.md).

All v1 guarantees still hold: every model forbids extra fields and scalar
coercion; conditions and effects are discriminated by `op`; unknown operations
cannot hide as notes; evidence is metadata and never behavior.

## What version 2 adds

| Part | Contract |
| --- | --- |
| Extensions | `extends` names an earlier pinned package and version and imports typed read/attach points: sites, locations (with site and the owner's reviewed name label), actors (with location), quests (the statuses this package reads) and campaign facts. Imported locations accept this package's routes (one endpoint must be its own), actions, scenes and services; an imported location's name may be reused only as that exit's label. Imported quests and facts are read-only. Composition proves every import against the actual pinned package. |
| Campaign facts | `campaign_facts` declares typed boolean facts owned by the campaign. `campaign_fact` reads one; `set_campaign_fact` sets it and is allowed only in the declaring package. Facts are never unset. |
| Ownership | A package may write only its own quests, flags, facts, sources, caches, encounters, rewards, traps and containers. Transitions of an imported quest, writes of an imported fact and references to non-imported entities fail validation. |
| Routes and scenes | Route `kind: passage` crosses sites on foot. Extension scenes may add choices with no paragraphs. `on_talk` quest transitions apply at zero time when talking to that scene's speaker while its condition holds. |
| Encounters | `departed` resolution (actors leave with their gear). `noise_locations` lets a declared container noise start the same encounter elsewhere. Exact SRD creatures (`kind: srd`) must have an implemented exact stat block ([srd/monsters.py](../engine-backend/srd/monsters.py)); recoverable gear must come from that block's Gear. A non-speaking exact combatant may omit its name and then uses the SRD creature name. |
| Traps | `traps` declare a reviewed SRD trap (`Fire-Casting Statue` or `Poisoned Needle`); save, damage, condition, discovery thresholds and tool DC must match the reviewed registry, and an exploration `adaptation` must be declared. Trigger on a route crossing (either direction) or a container lock. Reset `rearm` or `inert_after_trigger`. Discovery is a repeatable Wisdom (Perception) search by every eligible living hero; the best total is kept. Disarm methods: a carried item class (no roll), consuming an item such as one iron spike (no roll), or a tool check whose failure triggers the trap on that hero. A found warning tier makes crossing require confirmation. |
| Containers | A Thieves' Tools lock (Equipment → Lock, DC 15), an optional lock trap, required light, a no-roll force with optional noise, and contents (gp, Potion of Healing) either granted on opening or taken by a later action. The engine previews a noisy force as a confirmation only while its encounter is unresolved; the precombat checkpoint precedes the forcing commit. |
| Shops | Stock of engine item kinds or declared bundles (`iron_spikes_10`, `torches_5`) with reviewed names. Prices come from the SRD table ([srd/prices.py](../engine-backend/srd/prices.py)): buy `ceil(cost × markup)` in whole gp; sell `floor(cost ÷ 2)` in whole gp, excluding items worth 0 gp by that rule, items without a single SRD price, quest items, equipped copies and magic items. `quality: dax` marks the weapons and tools sold (+1 to attack rolls or tool checks; a declared non-magical adaptation). |
| Services | Gold for one item (Potion of Healing) delivered to a selected hero, offered by an action at the service's location. |
| Conditions | `party_level_below`, `trap_armed`, `trap_found`, `container_open`, `container_taken`. |
| Rest and defeat | `rest.long_rest_gp: null` forbids a Long Rest there. `accept_defeat` declares the reviewed concession label and confirmation; the engine offers it in this package's fights only while no party member has HP above 0, and it restores the existing precombat checkpoint. |

## Execution semantics beyond version 1

1. Rejected, cancelled or stale intents change nothing: not the clock, items,
   RNG, currency, XP, quests, facts, discoveries or device state.
2. Device prerequisites are intrinsic. An action's condition may hide a choice,
   but the engine still checks the trap, container, tool, light, capacity and
   price before any write.
3. Messages are selected after the commit. A trap that fires during an action
   prepends its reviewed trigger message.
4. Damage from a trap is rolled once for all targets; a successful save halves
   it (rounded down). A failed save applies the declared timed condition.
5. Forcing: the checkpoint is taken first, the forcing time passes, the box
   opens, and then the noise may start its encounter at the current location.
6. Accept defeat never changes death rules; it rewinds to the precombat point.

## Validation and its limits

The standalone validator checks every v1 rule, the import/ownership rules above,
the SRD trap registry, exact stat-block availability, shop prices, service
locality and text kinds. It runs the conservative prerequisite relaxation with
imported statuses and facts assumed possible. Composition then proves imports,
unique identities, attempts and text IDs, and identical copied character
profiles. As in version 1, passing is **not** proof of solvability, balance,
persistence or presentation.

## Commands

```text
uv run --project engine-backend --locked python scripts/adventure_candidates_v2.py schema --check
uv run --project engine-backend --locked python scripts/adventure_candidates_v2.py surface --check
uv run --project engine-backend --locked python scripts/adventure_candidates_v2.py validate path/to/candidate.yaml --input-freeze docs/adventures/blackmarsh/undercastle-freeze.json --contract-freeze docs/adventures/blackmarsh/candidate-contract-v2-freeze.json
```

`validate` composes the candidate with the registered Blackmarsh opening unless
`--no-compose` is given. `surface` prints the opening's importable IDs
([opening-extension-surface.json](adventures/blackmarsh/opening-extension-surface.json)).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
