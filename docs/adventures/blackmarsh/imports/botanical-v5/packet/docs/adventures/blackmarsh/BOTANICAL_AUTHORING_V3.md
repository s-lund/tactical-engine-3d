# Botanical additive authoring mapping, revision 3

Independently reviewed, 3 October 2026. Author: Codex worker `/root/botanical_authoring_text_v3`.
Independent source/editorial reviewer: coordinator `/root`, who approved the
exact eight texts, contexts, provenance rows and this new mapping on 3 October. This record supplements the approved [manuscript](BOTANICAL.md) and
[G1 `bm25c-g1-v1`](BOTANICAL_CONTRACTS.md); those files remain unchanged.
The [writing brief/review](../../writing/blackmarsh-botanical-authoring-v3.md)
records the eight new messages in the [additive supplement](../../../content/text/supplements/blackmarsh_botanical_authoring_v3.yaml).

## Authority and fixed identities

The exact-green starting commit is
`d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`, with passed
[Verify](https://github.com/s-lund/tactical-engine/actions/runs/37135609895).
The historical catalog keeps all 194 approved assets and eight profiles byte
for byte. The supplement has catalog identity `blackmarsh_botanical`, schema 1,
source locale `en`, eight additive `message` assets and no speaker profiles.
It uses [text_supplements.py](../../../engine-backend/adventure/text_supplements.py)
for collision-checked merging; no registration or package consumer is changed.

| Read-only authority | Raw Windows-checkout SHA-256 | LF-normalized SHA-256 |
| --- | --- | --- |
| `BOTANICAL.md`, reviewed `bm25d-text-v2` | `6055ed8e1125d0913d9c6fae1f1d7a78986e484ee331ecf9eac4cc4d366db32c` | `c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0` |
| `BOTANICAL_CONTRACTS.md`, reviewed `bm25c-g1-v1` | `13fdf6ea8dc9a6570e78770caa15934f31ee41ddbb1dc0bd5fd0fb3b0613f0be` | `3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e` |
| `content/text/blackmarsh_botanical.yaml` | `f30f432f38df69b897909f896b63c4fa4b60fbf547da409b30ec18037a488f69` | `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57` |
| `content/text/blackmarsh_undercastle.yaml` | `17b6c3a0dcafc736131c05a4f870a3f0ff5be929533f2a950db5caf48a35a94c` | `95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404` |
| `docs/writing/blackmarsh-botanical.md` | `b757a2c7ba2bfd22a3df8f3cd995b1628e8f03201714a6a70658ccace8f83b95` | `e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09` |
| supplied `story/Blackmarsh/Blackmarsh_Ver_11.rtf` | `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b` | Not used; raw supplied RTF is the source authority. |

Raw hashes identify the exact local bytes read. LF hashes normalize CRLF only
and distinguish text packet identity from Windows checkout bytes. No frozen
packet is regenerated or approved here.

The original [0814 paragraph](intake/extracted/Blackmarsh_Ver_11.rtf.txt#L214)
establishes former research homes, worn dry stone links, abandonment, occupants
and reported unfinished work. The particular dwellings, actors, procedures,
commissions and rewards are reviewed authored additions. Original Blackmarsh
text/maps: Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0; see
[source review](SOURCE_REVIEW.md). No source conversion, candidate generation
or prior trial review is performed in this step.

The imported location is exactly `loc.bmu.gate`, displayed as **Castle gate**
through existing `bmu.name.gate`. Its source is the approved
[undercastle manuscript, section 3](UNDERCASTLE.md#3-the-castle-gate) and
[undercastle catalog](../../../content/text/blackmarsh_undercastle.yaml).
The existing speaker is `actor.bmu.ilvaren`, Warden Ilvaren Sael, a Greywood elf.
Retain her verbatim characterization, formal measured register, rule-first
cadence, profile and portrait. The existing narrator remains concrete,
present-tense and restrained. No gate rename, duplicate actor or profile edit
is introduced. Old gate choices and their ownership remain authoritative.

## Source-to-slot assignments

These are authored assignments for future consuming input. They name the
intended completion/confirmation slots, not a claim that this supplement has
been registered or that a future candidate field already works.

| Source action and exact scene | Intended presentation slot | New message ID | Knowledge boundary |
| --- | --- | --- | --- |
| First chart of `loc.bmb.herbarium`; manuscript Herbarium house; G1 Existing actions expressed exactly | Completion message of `observation.bmb.herbarium`, existing `bmb.choice.chart.herbarium` | `bmb.observation.herbarium` | Marks the house only; no shutter-success or source-pickup claim. |
| First chart of `loc.bmb.glasshouse`; manuscript Glasshouse residence and outdoor plot; same G1 chart row | Completion message of `observation.bmb.glasshouse`, existing `bmb.choice.chart.glasshouse` | `bmb.observation.glasshouse` | Includes residence and plot; no completed-detour or guardian-count claim. |
| First chart of `loc.bmb.cistern`; manuscript Cistern research dwelling; same G1 chart row | Completion message of `observation.bmb.cistern`, existing `bmb.choice.chart.cistern` | `bmb.observation.cistern` | No sample-documentation, pickup or learned-method assertion. |
| First chart of `loc.bmb.court`; manuscript Cottage remains and root court; same G1 chart row | Completion message of `observation.bmb.court`, existing `bmb.choice.chart.court` | `bmb.observation.court` | Includes cottage and court; no released-frame or isolation assertion. |
| Ordinary attack at `loc.bmb.herbarium`; existing attack label and G1 two-spider identity | Confirmation message of existing `bmb.choice.herbarium.attack` | `bmb.confirmation.herbarium.attack` | Immediate unresolved fight with `actor.bmb.spider_1/_2`; separate from shutter failure and cabinet noise. |
| Ordinary attack at `loc.bmb.glasshouse`; manuscript glasshouse scene and G1 boundary/combat alternative | Confirmation message of existing `bmb.choice.glasshouse.attack` | `bmb.confirmation.glasshouse.attack` | Immediate unresolved fight with `actor.bmb.glass_tree_1/_2`; no agreement or revival. |
| Ordinary attack at `loc.bmb.court`; manuscript court scene and G1 agreement/combat alternative | Confirmation message of existing `bmb.choice.court.attack` | `bmb.confirmation.court.attack` | Immediate unresolved fight with `actor.bmb.court_tree_1/_2`; no knowledge or controls performed. |
| Ordinary attack at admitted `loc.bmb.annex`; manuscript reserve intervention and G1 optional encounter | Confirmation message of existing `bmb.choice.annex.attack` | `bmb.confirmation.annex.attack` | Immediate unresolved fight with `actor.bmb.annex_tree_1/_2`; reserve already disclosed and admitted. |

Each first chart costs **10 real rounds** with the existing eligible visual
witness and, in dark interiors, sufficient owned light for the full action.
Herbarium, glasshouse and court charts require their guarded scenes resolved;
the cistern chart is independent of sample documentation. A chart records only
its observation. It does not pay another objective or settle the survey. Existing
chart access survives full, partial and abandoned survey outcomes; repeated
charting refuses without time, RNG or reward. These messages remain accurate
after peaceful or combat resolution and after other work is delivered.

## Separately reviewed Safe Access ownership mapping

G1 names the shared `reward.bmb.safe_access` claim and its repair/detour
alternatives. It does **not** name a quest owner for that milestone. The following
ownership is a new separate mapping independently approved by coordinator
`/root` on 3 October; it is not attributed retroactively to G1.

| Milestone | Existing owner | Variants | Status result | Shared claim |
| --- | --- | --- | --- | --- |
| Safe Access, `reward.bmb.safe_access` | `quest.bmb.survey` | `repair`, `detour` | `quest_status: null` in both variants; preserve the current survey status | 2,400 party XP / 0 gp, once per campaign instance across both alternatives |

This milestone consumes no quest source and creates no extra quest, encounter,
transition or active-only survey gate. Existing admission, physical access and
real operation eligibility remain applicable. Full, partial and abandoned survey
outcomes remain terminal and are preserved when later access work finishes.
Later repair or detour can change real access state without a second payment.
The actual G1 repair still consumes exactly two personally owned Iron Spikes on
success and retains Rope; failure retains supplies and requires real preparation
before retry. Reward ownership does not replace those operation consumers.

## Shutter check, ordinary attacks and cabinet noise

The accessible herbarium shutters allow one explicitly confirmed attempt while
`encounter.bmb.herbarium` is unresolved and unalerted: DC 14 Dexterity (Stealth),
**20 real rounds**. Success resolves that scene peacefully and its automatic
claim pays 400 party XP once; it adds no explicit duplicate reward. Failure
spends the same time, marks the scene alerted and starts the **same** encounter
with no peaceful reward. Refresh, cancellation or optional-check replay cannot
create another attempt or reroll. Current actors and recorded outcomes stay real.
Planned candidate 7 `EncounterCheck(failure_encounter)` and
`encounter.alerted_flag` are future typed consumers for this accepted behavior;
this document supplies no implementation, schema admission or capability claim.

Each ordinary attack choice is fixed, explicitly confirmed, zero-time in
exploration and has one sole encounter start. Actual deployment, Initiative,
combat actions and their time/resources then follow their real consumers.
The attack confirmation creates no new option, clue, reward or damage effect.
Resolved scenes never offer a replay. The annex attack is available only after
actual disclosure/admission and uses its distinct current actors.

The cabinet's actual noise consumer handles its declared local unresolved spider
encounter after the shared authored Attack action round settles. Do not add a
second authored encounter-start effect to that cabinet action. This preserves
remaining strikes and the one-round settlement. Encounter `noise_locations`
describes additional places from which noise can alert the encounter; do not
duplicate its own location there. No resolved/dead encounter is revived by noise.

## Preserved mechanics and remaining gates

The initial offer grants zero XP, gold, sources or portable resources. Admission,
annex disclosure, charts, clocks, personal supplies, source ownership and current
actors retain the approved manuscript/G1 semantics. The eight messages execute
none of those decisions. Core full reward remains **15,000 party XP / 360 gp**;
the optional annex remains **900 party XP / 40 gp** across distinct scene/report
claims. Terminal survey reports cannot be topped up or reopened. Method reading,
sample documentation, collection and delivery remain separate operations.

Coordinator `/root` independently approved the exact eight texts, contexts and
sources before the writer applied their canonical fingerprints. Local structural/catalog and
byte-preservation evidence is recorded in the linked writing review. Publication
needs exact-commit hosted Verify. Future typed input/consumer integration, G2
freeze/import acceptance, ordinary HUD inspection and earned runtime/player
journeys remain separate gates. Unregistered text supplies no browser acceptance;
this worker opens no browser or service and does not claim visual evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
