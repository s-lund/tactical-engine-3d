# Candidate v2 authoring guide, revision 3

Guidance for writing an `adventure-candidate` with `schema_version: 2` and
`profile: authored-district-v2`. Use it with [v2.schema.json](v2.schema.json)
and the [format contract](../adventure-candidates-v2.md). Everything in the
[revision 2 guide](authoring-guide-v2.md) still applies unless this guide says
otherwise; the tables below list only what version 2 adds or changes.

## Text slots added by version 2

| Candidate slot | Permitted catalog kinds |
| --- | --- |
| `accept_defeat.label` | `label` |
| `accept_defeat.confirmation` | `message` |
| Trap `name`, container `name`, shop stock bundle `name` | `label` |
| Trap `trigger_message` | `message` |
| Trap `warning.text`, container `force.noise.warning` | `message` |
| Route label to an imported location | `label`, or exactly that location's imported `name` |

Only the package's own catalog is used, with one exception: a route's label
toward an imported location may reuse that location's `name` as declared in
`extends` (the owner's reviewed label). Scenes and actions at imported
locations may use dialogue of an imported speaker only when this catalog holds
a character profile identical to the owner's.

## Reference domains added by version 2

| Field | Reference domain |
| --- | --- |
| `extends[].locations`, `.actors`, `.quests`, `.campaign_facts` | IDs published in the dependency's extension surface ([Blackmarsh opening](../adventures/blackmarsh/opening-extension-surface.json)) |
| Route endpoints | Own or imported locations; at least one own |
| Action, scene and service `location` | Own or imported locations |
| Actor, source, cache, encounter, trap, container, shop, document `location` | Own locations only |
| Scene/action `speaker` | Own actors, or imported actors at that location |
| Quest condition | Own quests, or imported quests with statuses declared in `extends` |
| Quest transition, reward, flag/fact write | Own entities only |
| `campaign_fact` condition | Own or imported campaign facts |
| `set_campaign_fact` | Own campaign facts only |
| `trap_armed`, `trap_found`, `search_trap`, `disarm_trap` | Own traps (and their declared tiers/methods) |
| `container_open`, `container_taken`, `pick_lock`, `force_container`, `take_container` | Own containers |
| `use_service` | Own services |
| Shop stock `item` | An engine item with an SRD price, or `iron_spikes_10` / `torches_5` |

## Things the engine owns (do not author them)

- **Prices.** Declare markup and rounding; never write a gp price on an item.
- **Noise preview.** Do not put a confirmation on an action that forces a noisy
  container; the engine shows the noise warning only while the fight can start.
- **Trap arithmetic.** Save, damage, condition, thresholds and DCs come from the
  reviewed SRD trap. Declare the exploration `adaptation` honestly.
- **Creature statistics.** Use `kind: srd` with an exact stat block, and only
  recoverable gear listed in that block's Gear.
- **Accept defeat.** Declare the reviewed label and confirmation once; the
  engine decides when to offer it.
- **Rest refusals.** `long_rest_gp: null` means no Long Rest; do not simulate
  refusal with dialogue.

## Patterns

- *Recommendation granted elsewhere:* an extension scene at the imported temple,
  speaker the imported actor, with no paragraphs and one action whose result sets
  your campaign fact.
- *Offered on first conversation:* a scene whose condition is the prior status
  and whose `on_talk` transitions to `offered`.
- *First-time line:* a scene paragraph gated by a flag that the purchase action
  sets.
- *Search results:* result messages conditioned on `trap_found` tiers, listed
  from nothing to the highest tier.
- *Contents shown on opening:* `contents_policy: granted_on_open` with result
  messages conditioned on `container_open`.

Format validity still does not prove source fidelity, solvability, balance,
presentation or persistence. Report requirements the format cannot express.
