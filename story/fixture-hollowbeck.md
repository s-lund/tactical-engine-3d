# FIXTURE 002 — The Hollowbeck Digging

A multi-site test fixture for an adventure-to-CRPG pipeline. Second in the series.

**Prerequisite.** Fixture 001 (*The Drowned Mill of Ashgate*) should pass before
starting this one. 001 proves a single dungeon works end to end. 002 proves the
layer above it works: a hub, several sites, travel between them, and information
that gates where you can go.

**Licensing.** The adventure text, world, characters and structure in this
document are original and unencumbered.

Game mechanics reference the **System Reference Document 5.2** (`SRD_CC_v5.2`).
This work includes material from the System Reference Document 5.2 ("SRD 5.2")
by Wizards of the Coast LLC, available under the Creative Commons Attribution
4.0 International License.

**Version discipline.** SRD 5.2 is the target and the only version assumed
present. Do not reconcile against 5.1, 5.2.1, or any later point release. If a
reference in this document does not resolve against the copy of SRD 5.2 you
hold, **fail loudly** — report the unresolved name and stop. Do not substitute a
similar creature, do not reconstruct a stat block from memory, and do not adapt
to a version you cannot read.

**Stat blocks are referenced by name only.** The pipeline resolves `srd_ref`
values against SRD 5.2 at load time. Never transcribe statistics into the IR.

### SRD references used in this fixture

Resolve every one of these before ingestion. This is the complete set.

| `srd_ref` | Used for | CR | XP |
|---|---|---|---|
| Skeleton | Cemetery row, dig floor, Vale's guard | 1/4 | 50 |
| Zombie | Adit, Vale's guard | 1/4 | 50 |
| Ghoul | Crypt (optional) | 1 | 200 |
| Specter | Winch head (optional) | 1 | 200 |
| Swarm of Rats | Flooded drift | 1/4 | 50 |
| Cultist | Adit, pen, dig floor | 1/8 | 25 |
| Cultist Fanatic | Corrin Vale | 2 | 450 |
| Potion of Healing | Crypt, Vale | — | — |
| Wand of Magic Missiles | Vale | — | — |

Two names in that table are worth checking by hand against your copy before the
first run, because the 2024 rules renamed some entries relative to 2014 and I
could not verify these two against SRD 5.2 itself:

- **Swarm of Rats** — may appear as *Rat Swarm* in the 2024 naming scheme.
- **Cultist Fanatic** — was *Cult Fanatic* under SRD 5.1. "Cultist Fanatic" is
  the 2024 form and appears in the SRD index, but confirm the exact string.

If either differs, correct the string here rather than letting the pipeline
guess. Everything else in the table is stable across both versions.

The XP column is the SRD experience-point value for each Challenge Rating and is
unchanged between 5.1 and 5.2, so the budget in Part 3 holds regardless.

---

## PART 0 — PROJECT CONTEXT

### What we are building

A service that takes a **tabletop adventure as input** and produces a **playable
CRPG session or campaign**, with no hand-authoring in between.

### What exists

- A tactical battle arena (turn-based grid, terrain, elevation, cover).
- An automated asset creation pipeline (specification in, assets out).

### The architectural seam

```
adventure text --[generative, once, reviewable]--> IR --[deterministic]--> running game
                                                    |
                                                    +--[derived]--> asset manifest --> asset pipeline
```

Left of the IR is fuzzy. Right of it is not. The asset manifest is derived from
the IR, never hand-written.

### What this fixture adds over 001

001 was one dungeon, one quest, six rooms, pre-accepted objective. It proved the
vertical slice. This fixture introduces the horizontal layer:

| New subsystem | Why it cannot wait |
|---|---|
| **Settlement hub** | Somewhere to return to, resupply, and talk. Every campaign has one. |
| **Quest acquisition** | 001's quest was already accepted. Here it must be offered, negotiated and taken — or refused. |
| **Site graph and travel** | Three locations reached across an overland map. Movement above room scale. |
| **Information gating** | The mine is not on the map until the party earns it. Knowledge as a key. |
| **Clue aggregation** | Three partial leads combine into one conclusion. No single clue suffices. |
| **Rescue objectives** | Living NPCs as objective state. They can be freed, or die. |
| **Bystanders in combat** | Non-combatants inside an arena encounter, at risk. |
| **A clock** | The dig completes on day six. Time is a resource. |
| **XP and levelling** | Party enters at level 1 and leaves at level 3, levelling mid-adventure. |
| **Loot economy** | Currency, consumables, one permanent item, and plot items that are not rewards. |
| **Map hierarchy** | World map, site maps, interior maps. Three scales that must agree. |

### Still deferred

Do not build for these, but do not preclude them: factions and reputation,
between-session world simulation, character creation, multi-adventure campaign
arcs, wilderness hex movement with supply and random encounters.

### How an agent should use this document

- **Part 1** is pipeline input. Opaque prose. Do not consult Part 2 when
  evaluating parser output.
- **Part 2** is ground truth.
- **Part 3** is the encounter, XP and loot budget — the numbers the runtime must
  reproduce.
- **Part 4** explains why each element exists. Do not add elements.
- **Part 5** is the pass/fail gate.
- **Part 6** lists what the source withholds on purpose.
- **Part 7** is the asset production brief, including all four maps.

---

## PART 1 — SOURCE TEXT

### The Hollowbeck Digging

*An adventure for four characters of 1st level, who should reach 3rd level by
the end.*

Hollowbeck is a village of two hundred souls on the Ridgewater road, three days
from anywhere that matters. It has a chapel, a smithy, a tavern, and a cemetery
older than the village.

Eleven people have gone missing in five weeks. Nine of them were the sort nobody
looks for — drifters, a debtor, a widow with no family. The last two were the
smith's brother and a girl of fourteen. Now people are looking.

**The truth**, which the players learn in pieces: **Corrin Vale**, who left the
Hollowbeck chapel eight years ago under a cloud, has come back. He has found
something in the old Ridgewater silver mine — a sealed shaft the miners walled
up in his grandfather's time — and he needs bodies to open it. The dead do the
hauling. The living do the fine work, because skeletons cannot be trusted with a
chisel. Seven of the missing are dead and walking. Four are alive, chained, and
digging.

Vale expects to break through on the sixth day.

---

### THE VILLAGE OF HOLLOWBECK

A muddy street, a chapel with a slate roof, a smithy, and the tavern.

**The Kettle and Crow.** The tavern. This is where the adventure starts and
where the party will keep coming back.

**Bettan Rus**, the village speaker, is waiting for anyone who looks capable.
She offers the job plainly: find the missing, bring back whoever can be brought
back. She has **fifty gold** from the village chest, and promises **twenty-five
more for each person returned alive**. She will not go above that because there
is no more. She is honest, tired, and does not believe the missing are alive.

If pressed she admits the village has already sent two men to look. They did not
come back. They are numbers ten and eleven.

**Odd Kellow** keeps the tavern. He will talk for the price of a drink. He knows
that **Wat Gorney**, who tends the cemetery, has been sleeping in the tavern
common room for a fortnight and will not say why.

**Sister Ilve** keeps the chapel. She sells nothing but will treat wounds for
free. She knows the missing were taken at night, and she knows something else
she is ashamed of: eight years ago the chapel dismissed an acolyte for
interfering with a body being prepared for burial. She will not give the name
unless the party has already found evidence at the cemetery. Then she gives it:
**Corrin Vale**.

**Hallam Vetch**, the smith, sells and repairs gear. His brother Tam is one of
the missing. He is not a fighter but he will give the party a **crowbar and a
lantern** for nothing, and he will ask, every time they return, whether Tam is
alive.

**Wat Gorney**, the caretaker, is drunk in the tavern's corner and will stay
drunk. He saw men digging in his cemetery at night, eleven days ago, and he saw
that one of the diggers was **Merle Fenn**, who died in the spring and whom Wat
buried himself. He has not gone back. He will hand over his key to the old crypt
to anyone willing to go instead of him.

---

### THE CEMETERY

A quarter mile north of the village, on a rise, walled in fieldstone. Two
hundred years of Hollowbeck is buried here. The gate is unlocked and the gate is
not the problem.

**The desecrated row.** Nine graves along the eastern wall have been opened.
Not robbed — the grave goods are still in the dirt. Emptied. The spoil is heaped
neatly beside each hole, which is worse than if it had been scattered.

Anyone who examines the spoil finds **grey crushed rock mixed through the black
earth**, the same tailings that lie in banks around the mouth of the old
Ridgewater mine. Anyone who knows the district recognises it. Anyone who does
not can ask Hallam Vetch, who does.

**Three skeletons** are still here, standing in three of the open graves with
their arms at their sides, doing nothing at all until something living comes
within thirty feet.

**The caretaker's shed.** Tools, a cot, and Wat's ledger of burials. The ledger
records **Merle Fenn, buried the fourth of spring** — one of the nine emptied
graves.

**The old crypt.** A squat stone building at the top of the rise, locked. Wat's
key opens it. Inside: a single vaulted chamber, eleven stone shelves, and eight
of them empty.

A **ghoul** feeds here. It was a man last month. It is not part of Vale's work
and does not obey him; it is a by-product, and it is dangerous enough to kill a
first-level party that walks in without looking.

*This encounter is optional and avoidable. The crypt door can be shut again.*

On the deepest shelf, in a lead box: a **chapel journal**, water-stained, in
Sister Ilve's predecessor's hand. It records the dismissal of an acolyte for
"interference with the prepared dead," and it names him. It also records that
the acolyte's grandfather was a **shaft foreman at Ridgewater**, and that the
family kept papers about a shaft that was sealed rather than worked out.

Beside the box: **forty gold** in old grave-goods, a **silver holy symbol**, and
a **potion of healing**.

**Putting it together.** The party needs any two of: the mine tailings in the
grave spoil, the crypt journal, or Sister Ilve's name for the acolyte. Two of
three is enough to conclude the old Ridgewater mine is the place. The mine
appears on their map. Wat can point the way, and so can Hallam.

---

### THE OVERLAND

Three places on the Ridgewater road. The village in the middle, the cemetery a
quarter mile north, the mine two hours east up a spur track through birch scrub.

The road is safe. This is not a wilderness adventure and there is nothing to
find between the sites. Travel village-to-cemetery is a short walk. Travel
village-to-mine is half a day each way, which matters only because of the clock.

**The clock.** Vale breaks through on the sixth day. The party arrives on day
one. Each half-day of travel or rest costs time. On day four the prisoners stop
being fed. On day six the shaft opens, and after that the adventure is a
different and worse adventure that this fixture does not describe. If the party
is still in the village on day six, the mine encounters are replaced by a single
line: *they are too late, and Hollowbeck is not there when they return.*

*Implementations should treat day six as a hard fail state, not a soft one.*

---

### THE OLD RIDGEWATER MINE

Worked out sixty years ago. A stone-framed adit in a hillside, tailings banked
below it, birch growing out of the spoil.

---

**M1. The Adit**

The entrance. A timber-framed tunnel mouth, twelve feet wide, boarded over once
and the boards now pried off and stacked.

**Two zombies** stand just inside the dark, and **one cultist** sits on a crate
with a lantern, bored and cold. The cultist is a living human — a hired hand from
three villages over, not a believer. If reduced below half he tries to run for
M6 to raise the alarm.

*If the cultist escapes, every subsequent encounter in the mine is alerted:
enemies begin at their posts rather than at rest, and the prisoner guard in M5
takes a hostage.*

*Exits:* out to the overland; in to **M2**.

---

**M2. The Sorting Floor**

A wide low gallery where ore was once broken and sorted. Rotten timbers. Half
the roof has come down at the western end, and the passage on is a gap under a
sagging beam.

Crossing costs something. The gap can be:

- **Shored** with timber from the fallen roof — slow, safe, and costs a half-day.
- **Crawled** one at a time — quick, and each crawl risks bringing it down.
- **Cleared** by hauling the beam aside with the crowbar from Hallam Vetch —
  quick and safe, if they took it.

*A collapse here does not kill. It seals M2 from M3 and forces the party back to
the surface and around through the ventilation shaft at M4, which costs a
half-day and enters the mine past the flooded drift.*

*Exits:* east to **M1**; west (blocked) to **M3**.

---

**M3. The Flooded Drift**

The floor slopes down and the water stands knee-deep for forty feet. Something
died in it. Two **swarms of rats** live in the spoil heaps to either side and
come off the walls when the water is disturbed.

The water is not deep enough to drown in. It is deep enough to be slow, loud,
and impossible to fight well in.

*Exits:* east to **M2**; up the ladder to **M4**; west to **M5**.

---

**M4. The Winch Head**

A vertical shaft with a rotted winch platform over it, and a ventilation adit
opening to the hillside — the back way in.

A **specter** hangs in the shaft. It was a miner. It is not Vale's and it wants
nothing except that nobody use its shaft.

**It can be avoided entirely.** It attacks only creatures that descend or ascend
the shaft. Parties that use the ladder route pass beneath it without incident.
Speaking to it does nothing; it is past that. But **the winch platform, if
lowered, drops directly into M7 behind Vale's line** — a flanking route that
costs a fight with the specter to open.

*Exits:* down to **M3**; out to the overland via the ventilation adit; down the
shaft to **M7** (requires dealing with the specter).

---

**M5. The Pen**

An old powder store, iron-doored, dry. Four living villagers are chained here
between shifts: **Tam Vetch** the smith's brother, **Sela Corry** the girl of
fourteen, and two drifters, **Ned** and **the Hessian**, who does not give a
name.

They are exhausted and underfed. Tam has a broken hand. None of them can fight,
and all of them can walk.

One **cultist** guards the door with the key. He is the same kind of hire as the
one at M1 and he is regretting it. **He can be bought** — thirty gold, or the
credible promise of not being killed — and he will hand over the key and leave.
He can also be killed, which is louder.

Freeing the prisoners does not end the adventure. They will not leave without the
others, who are already dead and walking in M6, and the party will have to tell
them so.

*Exits:* east to **M3**; west to **M6**.

---

**M6. The Dig Floor**

The end of the old workings, opened out into a cavern where Vale's crew has been
cutting into the western wall for five weeks. Spoil heaps, a plank ramp, hanging
lanterns, and the wall itself, down to the last three feet of rock.

**Three skeletons** haul spoil. **One cultist** — a believer, this one —
oversees. And **seven villagers** are working the face, if villagers is still
the word: they are Vale's dead, and among them, if anyone looks, is **Merle Fenn**
from the fourth of spring.

*Design note: the seven dead villagers are set dressing during this encounter.
They do not fight and are not combatants. They are here so the party can see
them and count them, and so that whoever named the missing in the village can
recognise a face. If the party attacks them, they collapse without resisting.*

Combat here happens **with bystanders on the floor**. The four prisoners, if
they have been freed and brought along, are in the room and can be hit.

The lanterns hang from the ramp. Dropping them ends the light.

*Exits:* east to **M5**; west through the cut to **M7**.

---

**M7. The Sealed Shaft**

Beyond the last three feet of rock, which is not three feet any more. The old
shaft the miners walled up: a round chamber, dry, cold, with a stone door
standing in the far wall, and set into the door a socket the size of a fist.

**Corrin Vale** is here. He is thin, forty, and entirely calm. He has **two
zombies** and **two skeletons** with him and he will not fight in front of them
— he stands at the door and lets them come.

Vale will talk. He is not interested in the village, has no plan beyond the
door, and does not know what is behind it. He believes it is his by inheritance,
because his grandfather sealed it. He will offer to let the party leave with the
prisoners if they leave him to it. **This offer is real.** Taking it ends the
adventure with the prisoners saved and the door still shut, and Hollowbeck's
problem postponed rather than solved.

**The artifact** is not behind the door. It is in Vale's hand: a **fist-sized
sphere of dull grey metal**, warm, seamless, which he took out of the wall four
days ago and which is the reason he now knows the door is there. What it is, is
not stated here.

*Exits:* east to **M6**; up the shaft to **M4**.

---

### ENDINGS

- **Vale killed or driven off, prisoners freed.** The full reward. The door
  stays shut. The sphere is loose in the world.
- **Vale's offer accepted.** Prisoners freed, reduced reward, Vale opens the
  door on day six.
- **Prisoners freed, Vale untouched, party leaves.** As above without the
  bargain.
- **Day six reached.** Failure. Not recoverable.

---

## PART 2 — GOLDEN INTERMEDIATE REPRESENTATION

*(Expected pipeline output. Field names matter more than the serialisation.
Schema extends fixture 001; new node types are marked NEW.)*

```yaml
adventure:
  id: adv.hollowbeck
  title: The Hollowbeck Digging
  tone: [gritty, low_fantasy, mundane, folk_horror]
  ruleset: srd_5_2
  party_size: 4
  level_start: 1
  level_end: 3
  entry_site: site.village
  entry_location: loc.tavern
  structure: hub_and_spokes            # NEW — 001 was linear
  wandering_encounters: false

# ---------------------------------------------------------------- NEW: SITES
sites:
  - id: site.village
    name: Hollowbeck
    kind: settlement
    is_hub: true
    revisitable: true
    locations: [loc.tavern, loc.chapel, loc.smithy, loc.street]
    services: [svc.healing, svc.smith, svc.rest]
    map_scale: settlement

  - id: site.cemetery
    name: Hollowbeck Cemetery
    kind: site
    revisitable: true
    locations: [loc.grounds, loc.desecrated_row, loc.shed, loc.crypt]
    map_scale: site

  - id: site.mine
    name: The Old Ridgewater Mine
    kind: dungeon
    revisitable: true
    locked: true
    unlocked_by: gate.mine_located
    locations: [loc.m1, loc.m2, loc.m3, loc.m4, loc.m5, loc.m6, loc.m7]
    map_scale: interior

# ------------------------------------------------------- NEW: TRAVEL GRAPH
travel:
  map: map.overland
  edges:
    - from: site.village
      to: site.cemetery
      cost_halfdays: 0
      description: A quarter mile north on the rise.
      hazard: none
    - from: site.village
      to: site.mine
      cost_halfdays: 1
      description: Two hours east on a spur track through birch scrub.
      hazard: none
      requires_gate: gate.mine_located
    - from: site.cemetery
      to: site.mine
      cost_halfdays: 1
      requires_gate: gate.mine_located
  note: >-
    Road is safe by design. No random encounters. Travel exists to spend the
    clock, not to generate content.

# ---------------------------------------------------------------- NEW: CLOCK
clock:
  id: clock.dig
  unit: halfday
  total: 12                            # six days
  starts_at: quest_accepted
  advances_on:
    - travel_edge_traversed
    - long_rest
    - obstacle.roof_gap solved_by: sol.shore
    - route.ventilation used
  thresholds:
    - at: 6
      day: 4
      effect: set_flag: flag.prisoners_starving
      narrative: The prisoners stop being fed.
    - at: 12
      day: 6
      effect: set_flag: flag.too_late
      terminal: true
      outcome: outcome.failure
  visible_to_player: partial
  visibility_note: >-
    Player sees day count, not the threshold. Vale's schedule is learnable
    from the M1 cultist or the M5 guard if either is interrogated.

# ------------------------------------------------------------------ QUESTS
quests:
  - id: quest.missing
    hook: >-
      Eleven people have gone missing from Hollowbeck in five weeks. The
      village speaker is paying to find out where they went.
    giver: actor.bettan
    acquisition: dialogue               # NEW — 001 was pre-accepted
    acquisition_node: node.bettan_offer
    refusable: true
    on_refuse: quest remains available; re-offered on return to loc.tavern
    reward_base:
      currency: 50
    reward_conditional:
      - per: prisoner_returned_alive
        currency: 25
        max: 4
    objectives:
      - id: obj.investigate
        summary: Find out what happened to the missing
        satisfied_by: [gate.mine_located]
      - id: obj.rescue
        summary: Bring back whoever can be brought back
        type: rescue                     # NEW
        tracked_entities:
          [actor.tam, actor.sela, actor.ned, actor.hessian]
        satisfied_by: at_least_one_returned_alive
        partial_credit: true
      - id: obj.stop_dig
        summary: End the digging
        satisfied_by:
          any_of: [flag.vale_dead, flag.vale_fled, flag.vale_bargain]
    completion:
      all_of: [obj.investigate, obj.rescue, obj.stop_dig]
    failure:
      any_of: [flag.too_late, flag.party_wiped]

# ----------------------------------------------- NEW: CLUES AND GATE LOGIC
clues:
  - id: clue.tailings
    found_at: loc.desecrated_row
    method: examine_spoil
    requires_knowledge_to_interpret: know.district_geology
    interpreters: [actor.hallam, actor.wat]
    text: Grey crushed rock through the grave spoil — Ridgewater mine tailings.
  - id: clue.journal
    found_at: loc.crypt
    method: search_shelves
    text: >-
      Chapel journal naming a dismissed acolyte whose grandfather was shaft
      foreman at Ridgewater, and a shaft sealed rather than worked out.
  - id: clue.name
    source: actor.ilve
    method: dialogue
    requires_any: [clue.tailings, clue.journal]
    text: The acolyte's name — Corrin Vale.
  - id: clue.gorney_sighting
    source: actor.wat
    method: dialogue
    text: >-
      Diggers in the cemetery eleven nights ago, one of them Merle Fenn,
      buried in spring.
    grants_item: item.crypt_key

gates:
  - id: gate.mine_located
    type: clue_aggregation               # NEW — no single clue suffices
    requires_any_n: 2
    from: [clue.tailings, clue.journal, clue.name]
    on_satisfied:
      - reveal_site: site.mine
      - enable_travel_edge: [village_mine, cemetery_mine]
      - set_flag: flag.mine_known

# ------------------------------------------------------------------ ACTORS
actors:
  - id: actor.bettan
    name: Bettan Rus
    role: quest_giver
    location: loc.tavern
    disposition: businesslike
    combatant: false
    dialogue:
      root: node.bettan_offer
      nodes:
        - id: node.bettan_offer
          intent: offers_work
          options:
            - id: opt.accept
              leads_to: node.bettan_terms
              accepts_quest: quest.missing
              starts_clock: clock.dig
            - id: opt.haggle
              leads_to: node.bettan_refuses_more
              note: She cannot pay more. Haggling fails by design.
            - id: opt.press_on_details
              leads_to: node.bettan_admits
              grants_knowledge: know.two_searchers_lost
            - id: opt.decline
              leads_to: null
        - id: node.bettan_terms
          intent: states_terms
        - id: node.bettan_refuses_more
          intent: refuses
        - id: node.bettan_admits
          intent: reluctant_admission
    on_quest_complete: node.bettan_settles_up

  - id: actor.kellow
    name: Odd Kellow
    role: rumour_source
    location: loc.tavern
    combatant: false
    dialogue_gate:
      requires: purchase_or_gift
      cost_currency: 1
    grants_knowledge: [know.gorney_hiding]

  - id: actor.ilve
    name: Sister Ilve
    role: rumour_source_and_service
    location: loc.chapel
    combatant: false
    provides_service: svc.healing
    grants_clue: clue.name
    clue_gate:
      requires_any: [clue.tailings, clue.journal]
    note: Withholds until the party has independent evidence. Shame, not malice.

  - id: actor.hallam
    name: Hallam Vetch
    role: service_and_interpreter
    location: loc.smithy
    combatant: false
    provides_service: svc.smith
    grants_items_free: [item.crowbar, item.lantern]
    has_knowledge: know.district_geology
    can_interpret: [clue.tailings]
    related_to: actor.tam
    recurring_dialogue:
      trigger: party_returns_to_site.village
      intent: asks_after_his_brother
      variants_by_flag:
        flag.tam_alive_freed: relief
        flag.tam_dead: grief
        default: unresolved

  - id: actor.wat
    name: Wat Gorney
    role: rumour_source
    location: loc.tavern
    condition: [drunk, will_not_return_to_cemetery]
    combatant: false
    grants_clue: clue.gorney_sighting
    grants_item: item.crypt_key
    can_interpret: [clue.tailings]

  - id: actor.tam
    name: Tam Vetch
    role: rescuable
    location: loc.m5
    condition: [exhausted, broken_hand]
    combatant: false
    escortable: true
    state: [captive, freed, returned, dead]
  - id: actor.sela
    name: Sela Corry
    role: rescuable
    location: loc.m5
    age_bracket: adolescent
    combatant: false
    escortable: true
    state: [captive, freed, returned, dead]
  - id: actor.ned
    name: Ned
    role: rescuable
    location: loc.m5
    combatant: false
    escortable: true
    state: [captive, freed, returned, dead]
  - id: actor.hessian
    name: The Hessian
    role: rescuable
    location: loc.m5
    combatant: false
    escortable: true
    state: [captive, freed, returned, dead]

  - id: actor.vale
    name: Corrin Vale
    role: antagonist
    location: loc.m7
    srd_ref: Cultist Fanatic
    combatant: true
    negotiable: true                     # NEW — boss with a real non-combat exit
    dialogue:
      root: node.vale_offer
      nodes:
        - id: node.vale_offer
          intent: offers_terms
          options:
            - id: opt.accept_terms
              sets_flag: flag.vale_bargain
              ends_encounter: true
              outcome: outcome.bargain
            - id: opt.refuse
              leads_to: combat
            - id: opt.ask_about_door
              intent: he_does_not_know
              grants_knowledge: know.vale_ignorant
            - id: opt.name_the_dead
              requires_knowledge: know.merle_fenn
              intent: he_is_unmoved
              note: >-
                Deliberately ineffective. Not every social lever works. If the
                pipeline makes this succeed it is inventing mercy.

# --------------------------------------------------------------- LOCATIONS
locations:
  - id: loc.tavern
    site: site.village
    name: The Kettle and Crow
    description_seed: Low room, peat smoke, six tables, one fire.
    contains: [actor.bettan, actor.kellow, actor.wat]
    exits: [{to: loc.street}]
    is_quest_hub: true
  - id: loc.chapel
    site: site.village
    description_seed: Slate roof, plain interior, whitewash over older paint.
    contains: [actor.ilve]
    exits: [{to: loc.street}]
  - id: loc.smithy
    site: site.village
    description_seed: Open forge shed, cold half the day, nobody buying.
    contains: [actor.hallam]
    exits: [{to: loc.street}]
  - id: loc.street
    site: site.village
    description_seed: One muddy street, eleven doors, most of them shut.
    exits:
      - {to: loc.tavern}
      - {to: loc.chapel}
      - {to: loc.smithy}
      - {to: site.cemetery, via: travel}
      - {to: site.mine, via: travel, blocked_by: gate.mine_located}

  - id: loc.grounds
    site: site.cemetery
    description_seed: Fieldstone wall, two hundred years of graves, a rise.
    exits: [{to: loc.desecrated_row}, {to: loc.shed}, {to: loc.crypt}]
  - id: loc.desecrated_row
    site: site.cemetery
    description_seed: >-
      Nine opened graves along the east wall, spoil heaped neatly beside each.
    contains: [encounter.row_skeletons, clue.tailings]
    arena_playable: true
  - id: loc.shed
    site: site.cemetery
    description_seed: Tools, a cot, a burial ledger.
    contains: [item.burial_ledger]
  - id: loc.crypt
    site: site.cemetery
    locked: true
    unlocked_by: item.crypt_key
    optional: true
    description_seed: >-
      One vaulted chamber, eleven stone shelves, eight of them empty.
    contains: [encounter.ghoul, clue.journal, container.lead_box]
    arena_playable: true

  - id: loc.m1
    site: site.mine
    name: The Adit
    description_seed: Timber-framed tunnel mouth, pried boards stacked outside.
    contains: [encounter.adit]
    arena_playable: true
    exits: [{to: site.village, via: travel}, {to: loc.m2}]
  - id: loc.m2
    site: site.mine
    name: The Sorting Floor
    description_seed: Wide low gallery, rotten timbers, roof down at the west end.
    contains: [obstacle.roof_gap]
    exits:
      - {to: loc.m1}
      - {to: loc.m3, blocked_by: obstacle.roof_gap}
  - id: loc.m3
    site: site.mine
    name: The Flooded Drift
    water_depth: knee
    description_seed: Standing water for forty feet, spoil heaps either side.
    contains: [encounter.rats]
    arena_playable: true
    exits: [{to: loc.m2}, {to: loc.m4, via: ladder}, {to: loc.m5}]
  - id: loc.m4
    site: site.mine
    name: The Winch Head
    description_seed: Rotted winch platform over a vertical shaft; adit to daylight.
    contains: [encounter.specter, interactable.winch]
    arena_playable: true
    exits:
      - {to: loc.m3}
      - {to: site.mine, via: ventilation_adit, external: true}
      - {to: loc.m7, via: shaft, blocked_by: encounter.specter}
  - id: loc.m5
    site: site.mine
    name: The Pen
    description_seed: Old powder store, iron door, dry, four chained villagers.
    contains:
      [encounter.pen_guard, actor.tam, actor.sela, actor.ned, actor.hessian]
    arena_playable: true
    exits: [{to: loc.m3}, {to: loc.m6}]
  - id: loc.m6
    site: site.mine
    name: The Dig Floor
    description_seed: >-
      Cavern cut into the west wall, spoil heaps, plank ramp, hanging lanterns.
    contains: [encounter.dig_floor, prop.hanging_lanterns]
    arena_playable: true
    exits: [{to: loc.m5}, {to: loc.m7}]
  - id: loc.m7
    site: site.mine
    name: The Sealed Shaft
    description_seed: >-
      Round dry chamber, cold, a stone door with a fist-sized socket in it.
    contains: [encounter.vale, interactable.stone_door]
    arena_playable: true
    exits: [{to: loc.m6}, {to: loc.m4, via: shaft}]

# -------------------------------------------------------------- ENCOUNTERS
encounters:
  - id: encounter.row_skeletons
    location: loc.desecrated_row
    shape: melee_ambush_static
    trigger: living_creature_within_30ft
    combatants:
      - srd_ref: Skeleton
        count: 3
        placement: [grave_2, grave_5, grave_7]
        initial_state: inert
    terrain:
      surface: open_ground
      hazards: [open_graves_as_difficult_terrain]
      cover: [headstones_half_cover]
      elevation: none
      approx_grid: 12x12
      lighting: daylight
    xp_base: 150
    victory_condition: all_hostiles_down
    on_victory: {set_flag: flag.row_cleared}

  - id: encounter.ghoul
    location: loc.crypt
    optional: true
    avoidable: true
    avoidance: shut_the_door
    shape: solo_lurker
    combatants:
      - srd_ref: Ghoul
        count: 1
        placement: rear_shelf
    terrain:
      surface: stone
      cover: [stone_shelves_half_cover]
      approx_grid: 8x8
      lighting: dark
    xp_base: 200
    difficulty_note: >-
      Paralysis can end a first-level party. Signposted in the source text as
      dangerous. The runtime must let the party leave.
    victory_condition: all_hostiles_down

  - id: encounter.adit
    location: loc.m1
    shape: mixed_melee_plus_runner
    combatants:
      - srd_ref: Zombie
        count: 2
        placement: tunnel_dark
      - srd_ref: Cultist
        count: 1
        placement: crate
        behaviour: flees_at_half_hp
        flee_destination: loc.m6
        on_flee_success: {set_flag: flag.alarm_raised}
    terrain:
      surface: gravel
      cover: [crates_half_cover, timber_frame]
      lighting: lantern_pool_in_darkness
      approx_grid: 10x10
    xp_base: 125
    victory_condition: all_hostiles_down_or_fled

  - id: encounter.rats
    location: loc.m3
    shape: swarm_in_difficult_terrain      # NEW — swarm mechanics
    combatants:
      - srd_ref: Swarm of Rats
        count: 2
        placement: [spoil_north, spoil_south]
    terrain:
      water_depth: knee
      difficult_terrain: [water]
      cover: none
      lighting: dark
      approx_grid: 10x14
    xp_base: 100
    victory_condition: all_hostiles_down

  - id: encounter.specter
    location: loc.m4
    optional: true
    avoidable: true
    avoidance: use_ladder_route_only
    trigger: shaft_ascended_or_descended
    shape: incorporeal_vertical
    combatants:
      - srd_ref: Specter
        count: 1
        placement: shaft_midair
    terrain:
      vertical: true
      elevation: [platform, shaft_void]
      cover: none
      lighting: dark
      approx_grid: 8x8_with_z
    xp_base: 200
    unlocks_on_victory: route.winch_flank
    victory_condition: all_hostiles_down

  - id: encounter.pen_guard
    location: loc.m5
    shape: single_negotiable                # NEW — combat is the fallback
    combatants:
      - srd_ref: Cultist
        count: 1
        placement: door
        holds: item.pen_key
    resolutions:
      - id: res.bribe
        method: dialogue
        cost_currency: 30
        outcome: guard_leaves, grants item.pen_key
        sets_flag: flag.guard_bought
      - id: res.intimidate
        method: dialogue
        difficulty: medium
        outcome: guard_leaves, grants item.pen_key
      - id: res.kill
        method: combat
        side_effect:
          if: flag.alarm_raised
          then: hostage_taken
    terrain:
      surface: stone
      cover: [iron_door]
      bystanders: [actor.tam, actor.sela, actor.ned, actor.hessian]
      bystanders_chained: true
      approx_grid: 8x8
    xp_base: 25
    xp_awarded_regardless_of_method: true    # NEW

  - id: encounter.dig_floor
    location: loc.m6
    shape: melee_with_bystanders             # NEW
    combatants:
      - srd_ref: Skeleton
        count: 3
        placement: [spoil_a, spoil_b, ramp]
      - srd_ref: Cultist
        count: 1
        placement: ramp_top
        note: Believer. Does not flee.
    non_combatants:
      - id: set.dead_villagers
        count: 7
        behaviour: inert_working
        destructible: true
        hostile: false
        note: >-
          Set dressing, not combatants. Collapse without resisting if attacked.
          Present so the party can count them and recognise Merle Fenn.
      - ref: escorted_prisoners
        conditional: party_brought_them
        vulnerable: true
    terrain:
      surface: spoil_and_plank
      elevation: [ramp, spoil_heaps]
      cover: [spoil_heaps_half_cover]
      lighting: hanging_lanterns
      lighting_destructible: true
      approx_grid: 16x14
    xp_base: 175
    victory_condition: all_hostiles_down
    on_victory:
      - set_flag: flag.dig_floor_cleared
      - grant_knowledge: know.merle_fenn

  - id: encounter.vale
    location: loc.m7
    shape: boss_with_screen
    combatants:
      - ref: actor.vale
        srd_ref: Cultist Fanatic
        placement: at_the_door
        behaviour: stays_behind_minions
      - srd_ref: Zombie
        count: 2
        placement: forward
      - srd_ref: Skeleton
        count: 2
        placement: flanks
    terrain:
      surface: dry_stone
      cover: none
      elevation: none
      approx_grid: 12x12
      lighting: none_but_carried
      flank_route:
        id: route.winch_flank
        from: loc.m4
        enabled_by: encounter.specter defeated
        effect: party_enters_behind_minion_line
    xp_base: 650
    resolutions:
      - id: res.fight
        method: combat
        sets_flag: flag.vale_dead
      - id: res.bargain
        method: dialogue
        node: node.vale_offer
        sets_flag: flag.vale_bargain
        outcome: outcome.bargain
        note: >-
          Real offer. Must be reachable with zero combat in this room.
      - id: res.rout
        method: combat
        condition: vale_below_quarter_hp_and_minions_down
        sets_flag: flag.vale_fled
    loot: [item.sphere, item.wand, item.potion_healing_x2, item.vale_purse]

# --------------------------------------------------------------- OBSTACLES
obstacles:
  - id: obstacle.roof_gap
    location: loc.m2
    blocks_exit: loc.m3
    solutions:
      - id: sol.shore
        method: labour
        requires: fallen_timber_in_room
        outcome: open_permanently
        cost: {clock_halfdays: 1}
      - id: sol.crawl
        method: risk
        outcome: passable_single_file
        failure_effect:
          - collapse
          - seal_exit: loc.m3
          - force_route: route.ventilation
      - id: sol.crowbar
        method: item
        requires_item: item.crowbar
        outcome: open_permanently
        cost: none

# --------------------------------------------------------------- CONTAINERS
containers:
  - id: container.lead_box
    location: loc.crypt
    locked: false
    contents: [clue.journal, item.grave_goods_40gp, item.holy_symbol,
               item.potion_healing]

# ------------------------------------------------------------------- ITEMS
items:
  - {id: item.crypt_key, name: Crypt Key, type: key, from: actor.wat}
  - {id: item.crowbar, name: Crowbar, type: tool, from: actor.hallam,
     used_by: [obstacle.roof_gap]}
  - {id: item.lantern, name: Lantern, type: tool, from: actor.hallam}
  - {id: item.burial_ledger, name: Burial Ledger, type: readable,
     grants_knowledge: know.merle_fenn}
  - {id: item.pen_key, name: Pen Key, type: key, from: encounter.pen_guard}
  - {id: item.grave_goods_40gp, type: currency, value_gp: 40}
  - {id: item.holy_symbol, name: Silver Holy Symbol, type: treasure,
     value_gp: 25}
  - {id: item.potion_healing, srd_ref: Potion of Healing, type: consumable}
  - {id: item.potion_healing_x2, srd_ref: Potion of Healing, type: consumable,
     count: 2}
  - {id: item.wand, srd_ref: Wand of Magic Missiles, type: magic_item,
     rarity: uncommon}
  - {id: item.vale_purse, type: currency, value_gp: 35}
  - id: item.sphere
    name: The Grey Sphere
    type: plot_item
    mechanical_effect: null
    note: >-
      Deliberately without stats. It is not a reward and must not be treated
      as loot by the balance pass. See Part 6.

# ----------------------------------------------------------- INTERACTABLES
interactables:
  - id: interactable.winch
    location: loc.m4
    requires: encounter.specter resolved
    on_use: {unlock_route: route.winch_flank}
  - id: interactable.stone_door
    location: loc.m7
    socket_fits: item.sphere
    on_use: NOT_IMPLEMENTED
    note: >-
      The door does not open in this adventure. If the party sockets the
      sphere, the runtime must refuse gracefully, not crash and not improvise
      a sequel.

# ---------------------------------------------------------------- SERVICES
services:
  - {id: svc.healing, provider: actor.ilve, cost: free, effect: restore_hp}
  - {id: svc.smith, provider: actor.hallam, cost: standard, effect: buy_repair}
  - {id: svc.rest, provider: loc.tavern, cost_gp: 1,
     effect: long_rest, clock_cost_halfdays: 1}

# ------------------------------------------------------------------- FLAGS
flags: [flag.mine_known, flag.row_cleared, flag.alarm_raised, flag.guard_bought,
        flag.prisoners_starving, flag.dig_floor_cleared, flag.vale_dead,
        flag.vale_fled, flag.vale_bargain, flag.tam_alive_freed, flag.tam_dead,
        flag.too_late, flag.party_wiped, flag.quest_complete]

# ---------------------------------------------------------------- OUTCOMES
outcomes:
  - id: outcome.full
    requires: [flag.vale_dead or flag.vale_fled, prisoners_returned >= 1]
    reward: base + 25gp per prisoner returned
  - id: outcome.bargain
    requires: [flag.vale_bargain]
    reward: base_reduced_50pct + 25gp per prisoner returned
    epilogue: The door opens on the sixth day without them.
  - id: outcome.walkaway
    requires: [prisoners_returned >= 1, no vale flag]
    reward: 25gp per prisoner returned only
  - id: outcome.failure
    requires: [flag.too_late]
    terminal: true
```

---

## PART 3 — ENCOUNTER, XP AND LOOT BUDGET

*Party of four, starting level 1. SRD 5.2 XP values by Challenge Rating.*

### Combat XP

| Encounter | Composition | CR each | Base XP |
|---|---|---|---|
| Desecrated row | 3 × Skeleton | 1/4 | 150 |
| Crypt *(optional)* | 1 × Ghoul | 1 | 200 |
| The Adit | 2 × Zombie, 1 × Cultist | 1/4, 1/8 | 125 |
| Flooded Drift | 2 × Swarm of Rats | 1/4 | 100 |
| Winch Head *(optional)* | 1 × Specter | 1 | 200 |
| The Pen | 1 × Cultist | 1/8 | 25 |
| Dig Floor | 3 × Skeleton, 1 × Cultist | 1/4, 1/8 | 175 |
| Sealed Shaft | Cultist Fanatic, 2 × Zombie, 2 × Skeleton | 2, 1/4, 1/4 | 650 |

**Combat, required path: 1,225. Optional: 400. Total: 1,625.**

### Non-combat XP

| Award | Party XP |
|---|---|
| Quest accepted | 100 |
| Each rumour lead followed (Kellow, Ilve, Gorney) | 100 × 3 = 300 |
| Grave desecration pattern identified | 200 |
| Wat Gorney's testimony obtained | 150 |
| Crypt journal recovered *(optional)* | 200 |
| Vale identified by name *(optional)* | 200 |
| Mine located | 300 |
| Each prisoner freed alive | 150 × 4 = 600 |
| Each prisoner returned to Hollowbeck alive | 100 × 4 = 400 |
| Dig stopped, by any means including the bargain | 500 |
| No villager killed by the party | 250 |

**Non-combat, required path: 2,500. Optional: 400. Total: 2,900.**

### Totals and pacing

| | Party XP | Per character | Level |
|---|---|---|---|
| Required path only | 3,725 | 931 | **3** |
| Full clear | 4,525 | 1,131 | **3** |

SRD thresholds: level 2 at 300, level 3 at 900, level 4 at 2,700. The adventure
cannot overshoot into level 4, which is intended — the boss is tuned for a
third-level party.

**Expected level at each stage** (required path, cumulative party XP):

| Milestone | Cumulative | Per PC | Level |
|---|---|---|---|
| Quest accepted, rumours gathered | 400 | 100 | 1 |
| Cemetery cleared, mine located | 1,200 | 300 | **2** |
| Mine entered, through the flooded drift | 1,425 | 356 | 2 |
| Prisoners freed | 2,050 | 512 | 2 |
| Dig floor cleared | 2,225 | 556 | 2 |
| Boss defeated | 2,875 | 719 | 2 |
| Returned to Hollowbeck, quest settled | 3,725 | 931 | **3** |

**Note the pacing consequence.** The party fights Vale at level 2, not 3. The
Sealed Shaft encounter at 650 base XP against a level-2 party of four is
**deadly**. This is deliberate — the flanking route through M4, the option to
fight Vale's minions in a doorway, and the bargain all exist as pressure valves.
A pipeline that auto-balances this encounter down has removed the point of it.
If the runtime must adjust, adjust by granting the level-3 threshold on
completing the dig floor rather than by weakening Vale.

### Loot

| Source | Contents | Value |
|---|---|---|
| Crypt lead box | Grave goods, silver holy symbol, potion of healing | 65 gp + 1 consumable |
| Cultist pouches (3) | Coin | 18 gp |
| Vale | Wand of Magic Missiles, 2 × Potion of Healing, purse | uncommon + 2 consumables + 35 gp |
| Quest reward | 50 gp base | 50 gp |
| Quest reward, conditional | 25 gp × prisoners returned | up to 100 gp |

**Total available: 268 gp, three potions of healing, one uncommon magic item.**

That is one permanent item for a four-person party across an entire adventure.
Deliberately lean. The gritty low-fantasy register does not survive a party
kitted out at level 3.

**The grey sphere is not loot.** It has no mechanical effect, no value, and must
not be counted by the balance pass. It is the hook for whatever comes next.

---

## PART 4 — COVERAGE MATRIX

Elements marked **NEW** are not exercised by fixture 001.

| Element | Subsystem | Notes |
|---|---|---|
| Bettan's offer in the tavern | **NEW** Quest acquisition via dialogue, refusable | 001's quest was pre-accepted |
| Haggling that fails | **NEW** Negotiation with no favourable branch | Not every option is a lever |
| Kellow's drink-gated talk | **NEW** Dialogue behind a trivial cost | |
| Ilve withholding the name | **NEW** Dialogue gated on world state, not items | |
| Hallam interpreting the tailings | **NEW** NPC as clue interpreter | Knowledge held by an NPC, not the party |
| Hallam asking after Tam | **NEW** Recurring dialogue varying by flag | Hub NPCs must react to progress |
| Three clues, any two | **NEW** Clue aggregation gate | No single required item |
| Mine hidden until gated | **NEW** Information gates travel | |
| Overland edges with cost | **NEW** Site-scale travel | |
| The six-day clock | **NEW** Time as a resource, hard fail | |
| Prisoners as objectives | **NEW** Rescue objective with partial credit | |
| Prisoners escortable into M6 | **NEW** Bystanders at risk in an arena | |
| Seven dead villagers | **NEW** Non-hostile destructible set dressing | Tests that "in the room" ≠ "combatant" |
| Fleeing cultist raising alarm | **NEW** Cross-encounter state propagation | One fight changes later fights |
| Guard who can be bought | **NEW** Encounter resolved by currency | |
| XP for non-combat resolution | **NEW** Award parity across methods | |
| Specter as optional gate | **NEW** Optional fight that unlocks tactics, not loot | |
| Winch flanking route | **NEW** Prior choice altering boss deployment | |
| Vale's real offer | Non-combat resolution of a boss | 001 had this; retained as regression |
| Naming Merle Fenn to Vale | **NEW** Social option that deliberately fails | |
| Roof gap, three solutions | Obstacle with multiple methods | 001 regression |
| Collapse forcing the vent route | **NEW** Failure that reroutes rather than blocks | |
| Swarm of rats | **NEW** Swarm combatant type | |
| Destructible lanterns | **NEW** Lighting as a manipulable resource | |
| Stone door that does not open | **NEW** Interactable that correctly refuses | Tests the runtime does not improvise |
| Day six | **NEW** Terminal failure on a clock | |

---

## PART 5 — ACCEPTANCE CHECKS

### Structural

1. Every exit, travel edge, blocked_by, requires_item and srd_ref resolves.
2. Every `srd_ref` resolves against the local copy of SRD 5.2. No transcribed
   stat blocks anywhere in the IR.
2a. An unresolvable `srd_ref` halts ingestion with the offending name reported.
    It must not be silently substituted, approximated from a similar creature,
    or reconstructed from model memory. Test this deliberately: introduce a
    deliberate typo into one `srd_ref` and confirm the run stops rather than
    quietly producing a plausible monster.
3. Every flag written is read; every flag read is written.
4. Every clue has a discoverable source; `gate.mine_located` is satisfiable by
   at least three distinct pairs.
5. Every asset in the manifest traces to an IR node via `derived_from`.
6. Site graph is connected; `site.mine` unreachable until the gate opens.

### Solvability

7. The mine cannot be reached before two clues are held — including by a party
   that guesses the location.
8. `gate.mine_located` is satisfiable without entering the crypt.
9. The adventure is completable without the ghoul, without the specter, and
   without both.
10. The adventure is completable with zero combat in M5 (bribe) and zero combat
    in M7 (bargain).
11. A party that kills the M1 cultist before he flees sees no alerted state; a
    party that lets him flee sees it in M5 and M6.
12. Freeing prisoners and leaving without confronting Vale yields
    `outcome.walkaway`, not a stall.
13. Sockets the sphere into the stone door → graceful refusal. No crash, no
    improvised content.
14. Day 12 on the clock terminates the adventure regardless of party state.

### Economy

15. Required-path XP totals 3,725 party XP within ±50. Full clear 4,525 ±50.
16. Party reaches level 2 on locating the mine and level 3 on settling with
    Bettan, on the required path.
17. Non-combat resolutions award the same XP as the combat equivalents.
18. Total treasure is 268 gp ±10 and exactly one permanent magic item.
19. The grey sphere is excluded from treasure valuation.

### Arena handoff

20. Eight encounters produce eight visibly distinct tactical setups. If any two
    render alike, the encounter spec is under-specified.
21. `encounter.specter` uses the z-axis. If the arena flattens it, that is the
    finding.
22. `encounter.dig_floor` renders non-combatants that can be hit but do not act.
23. `route.winch_flank` changes party deployment in `encounter.vale`.
24. Destroying the lanterns in M6 changes lighting for combatants that depend
    on sight.

---

## PART 6 — DELIBERATE GAPS

The source withholds these. The generative layer must fill them, and how it
fills them is the measurement.

- **What the grey sphere is.** Stated to be warm, seamless, grey, and taken from
  the wall. Nothing else. A pipeline that gives it a damage rider has
  misunderstood the register.
- **What is behind the stone door.** Vale does not know. Neither does the text.
  Do not resolve it.
- **What the eleven crossings —** no. Wrong fixture. If this appears in output,
  context is bleeding between fixtures and that is a bug worth catching.
- **Dialogue, line by line.** Only intent and the facts held are specified.
- **The seven dead villagers' names.** Only Merle Fenn is named. The other six
  should be generated from village-appropriate naming and stay consistent across
  every mention.
- **What Vale did eight years ago.** "Interference with the prepared dead." No
  more.
- **The Hessian's name and reason for silence.**
- **Room prose.** `description_seed` is motifs, not text.
- **Epilogues.** Four outcomes, no epilogue text for any of them. Hallam's
  reaction to Tam alive or dead is specified as intent only.
- **What the two lost searchers became.** They are numbers ten and eleven. They
  are not placed in the mine. A pipeline that puts them in M6 is filling a gap
  correctly. One that resurrects them as a boss is not.

---

## PART 7 — ASSET PRODUCTION BRIEF

Assets are derived from the IR, never requested. If the pipeline needs something
the IR does not imply, fix the schema.

```yaml
asset_manifest:
  style:
    palette: [wet_slate, peat_brown, bone_grey, tallow_yellow, birch_white]
    lighting: overcast_exterior, lantern_interior, no_ambient_underground
    register: mundane
    period_cues: [pre_industrial, fieldstone, timber, iron, hand_tools]
    forbidden: [glowing_runes, ornate_armour, heroic_scale, arcane_geometry,
                skull_motif_decoration]
    note: >-
      Undead here are recently dead villagers in their burial clothes, not
      armoured warriors. This is the single most important style constraint
      in the fixture and the one a generic pipeline will get wrong.

  maps:
    - id: asset.map.overland
      derived_from: travel
      kind: world_map
      scale: regional
      nodes: [site.village, site.cemetery, site.mine]
      edges_shown: 3
      requirements:
        - node_locked_state_visible: site.mine
        - travel_cost_legible
        - no_content_between_nodes
      note: Generated from the travel graph, not drawn.

    - id: asset.map.village
      derived_from: site.village
      kind: settlement_map
      scale: settlement
      points_of_interest:
        [loc.tavern, loc.chapel, loc.smithy, road_north, road_east]
      requirements:
        - service_locations_marked
        - two_exits_shown

    - id: asset.map.cemetery
      derived_from: site.cemetery
      kind: site_map
      scale: site
      features: [wall, gate, desecrated_row_9_graves, shed, crypt_on_rise]
      requirements:
        - exactly_nine_opened_graves
        - crypt_lock_state_visible

    - id: asset.map.mine
      derived_from: site.mine
      kind: interior_map
      scale: interior
      nodes: 7
      requirements:
        - vertical_relationship_visible: [loc.m4, loc.m7]
        - water_extent_shown: loc.m3
        - blocked_exit_marked: obstacle.roof_gap
        - external_entrances: [adit_m1, ventilation_m4]
    note: >-
      Four maps at three scales. They must agree: the mine's two entrances
      appear on the overland map, the cemetery's crypt appears at both site
      and interior scale.

  environments:
    - {id: asset.env.tavern, derived_from: loc.tavern, kind: interior_warm,
       motifs: [peat_fire, six_tables, low_beams], arena_playable: false,
       reuse_key: village_interior}
    - {id: asset.env.chapel, derived_from: loc.chapel, kind: interior_plain,
       motifs: [whitewash, older_paint_beneath, plain_altar],
       arena_playable: false, reuse_key: village_interior}
    - {id: asset.env.smithy, derived_from: loc.smithy, kind: exterior_shed,
       motifs: [cold_forge, unsold_stock], arena_playable: false}
    - {id: asset.env.street, derived_from: loc.street, kind: exterior_village,
       motifs: [mud, shut_doors, eleven_houses], arena_playable: false}
    - {id: asset.env.grounds, derived_from: loc.grounds, kind: exterior_site,
       motifs: [fieldstone_wall, old_headstones, rise], arena_playable: false}
    - id: asset.env.desecrated_row
      derived_from: loc.desecrated_row
      kind: exterior_arena
      motifs: [nine_open_graves, neat_spoil_heaps, east_wall]
      arena_playable: true
      arena_spec:
        approx_grid: 12x12
        elevation_features: []
        cover_features: [headstones]
        hazard_features: [open_graves]
        lighting: daylight
    - {id: asset.env.shed, derived_from: loc.shed, kind: interior_small,
       motifs: [grave_tools, cot, ledger], arena_playable: false}
    - id: asset.env.crypt
      derived_from: loc.crypt
      kind: interior_arena
      motifs: [eleven_shelves_eight_empty, vaulted_stone, lead_box]
      arena_playable: true
      arena_spec: {approx_grid: 8x8, cover_features: [shelves], lighting: dark}
    - id: asset.env.m1_adit
      derived_from: loc.m1
      kind: interior_arena_threshold
      motifs: [timber_frame, stacked_boards, tailings_outside]
      arena_playable: true
      arena_spec:
        approx_grid: 10x10
        cover_features: [crates, timber_frame]
        lighting: lantern_pool_in_darkness
    - {id: asset.env.m2, derived_from: loc.m2, kind: interior_gallery,
       motifs: [rotten_timbers, collapsed_west_end, sagging_beam],
       arena_playable: false, interactive_focus: obstacle.roof_gap,
       state_variants: [blocked, shored, collapsed]}
    - id: asset.env.m3
      derived_from: loc.m3
      kind: interior_arena_water
      motifs: [standing_water, spoil_heaps, something_dead_in_it]
      arena_playable: true
      arena_spec: {approx_grid: 10x14, water_depth: knee,
                   difficult_terrain: [water], lighting: dark}
      reuse_key: mine_wet
    - id: asset.env.m4
      derived_from: loc.m4
      kind: interior_arena_vertical
      motifs: [rotted_winch_platform, shaft_void, vent_daylight]
      arena_playable: true
      arena_spec: {approx_grid: 8x8, z_axis: true,
                   elevation_features: [platform, shaft], lighting: dark}
      note: Only vertical arena in the fixture. Do not flatten.
    - id: asset.env.m5
      derived_from: loc.m5
      kind: interior_arena_small
      motifs: [iron_door, chains, powder_store_niches]
      arena_playable: true
      arena_spec: {approx_grid: 8x8, cover_features: [iron_door],
                   lighting: lantern}
      reuse_key: mine_dry
    - id: asset.env.m6
      derived_from: loc.m6
      kind: interior_arena_large
      motifs: [cut_face, spoil_heaps, plank_ramp, hanging_lanterns]
      arena_playable: true
      arena_spec:
        approx_grid: 16x14
        elevation_features: [ramp, spoil_heaps]
        cover_features: [spoil_heaps]
        lighting: hanging_lanterns
        lighting_destructible: true
      note: Largest arena. Must hold 4 combatants, 4 bystanders, 7 set-dressing bodies.
    - id: asset.env.m7
      derived_from: loc.m7
      kind: interior_arena
      motifs: [round_dry_chamber, stone_door, fist_sized_socket]
      arena_playable: true
      arena_spec: {approx_grid: 12x12, cover_features: [], lighting: carried_only}
      state_variants: [door_shut]

  characters:
    - {id: asset.char.bettan, derived_from: actor.bettan, kind: npc,
       outputs: [portrait, world_model], traits: [middle_aged, tired, plain_wool]}
    - {id: asset.char.kellow, derived_from: actor.kellow, kind: npc,
       outputs: [portrait, world_model], reuse_key: villager_adult}
    - {id: asset.char.ilve, derived_from: actor.ilve, kind: npc,
       outputs: [portrait, world_model], traits: [chapel_dress, withholding]}
    - {id: asset.char.hallam, derived_from: actor.hallam, kind: npc,
       outputs: [portrait, world_model], traits: [smith_apron, burn_scars]}
    - {id: asset.char.wat, derived_from: actor.wat, kind: npc,
       outputs: [portrait, world_model], traits: [drunk, grave_dirt],
       pose_states: [slumped_in_corner]}
    - id: asset.char.prisoners
      derived_from: [actor.tam, actor.sela, actor.ned, actor.hessian]
      kind: npc_group
      outputs: [world_model, portrait]
      count: 4
      shared_traits: [emaciated, chained, mine_filth]
      individual_traits:
        tam: [bandaged_hand, family_resemblance_to_hallam]
        sela: [adolescent, smallest]
        ned: [older]
        hessian: [foreign_cut_clothes]
      pose_states: [chained, freed, following, cowering]
      note: >-
        Need a follow state. They are escorted through two arenas.
    - {id: asset.char.vale, derived_from: actor.vale, kind: boss,
       outputs: [portrait, world_model, combat_rig],
       traits: [thin, forty, chapel_cut_coat_worn_out, calm],
       animation_set: [idle, cast, hurt, die, flee, talk],
       note: Needs flee and talk. Two of three resolutions are not death.}

  creatures:
    - {id: asset.creature.skeleton, srd_ref: Skeleton, kind: combatant,
       animation_set: [idle_inert, rise, move, melee, hurt, collapse],
       variants: 3, reuse_key: undead_skeleton,
       note: Needs an inert state and a rise. Three are standing in graves doing nothing.}
    - {id: asset.creature.zombie, srd_ref: Zombie, kind: combatant,
       animation_set: [idle, move_slow, melee, hurt, get_back_up, die],
       variants: 3, reuse_key: undead_zombie,
       traits: [burial_clothes, village_dress, not_armoured]}
    - {id: asset.creature.ghoul, srd_ref: Ghoul, kind: combatant,
       animation_set: [idle_feeding, move, claw, bite_paralysis, hurt, die],
       variants: 1}
    - {id: asset.creature.specter, srd_ref: Specter, kind: combatant,
       animation_set: [hover, drift, touch, hurt, dissipate],
       render: incorporeal, variants: 1,
       note: Only incorporeal asset. Needs a hover that reads in a vertical shaft.}
    - {id: asset.creature.rat_swarm, srd_ref: Swarm of Rats, kind: combatant,
       render: swarm, animation_set: [boil, move, engulf, disperse],
       variants: 1, note: Swarm rendering is a distinct pipeline path.}
    - {id: asset.creature.cultist, srd_ref: Cultist, kind: combatant,
       animation_set: [idle, move, melee, hurt, flee, surrender, die],
       variants: 3, reuse_key: humanoid_hire,
       note: Three cultists, three resolutions — flee, bribe, fight. Needs all three poses.}

  set_dressing:
    - id: asset.set.dead_villagers
      derived_from: set.dead_villagers
      kind: destructible_non_combatant
      count: 7
      reuse_key: undead_zombie
      animation_set: [labour_loop, collapse]
      note: >-
        Reuses the zombie asset. Does not need a combat rig. A pipeline that
        commissions seven new models here has failed check 21.

  props:
    - {id: asset.prop.crowbar, derived_from: item.crowbar,
       outputs: [world_model, inventory_icon]}
    - {id: asset.prop.lantern, derived_from: item.lantern,
       outputs: [world_model, inventory_icon], light_source: true}
    - {id: asset.prop.hanging_lanterns, derived_from: prop.hanging_lanterns,
       outputs: [world_model], destructible: true, light_source: true}
    - {id: asset.prop.lead_box, derived_from: container.lead_box,
       outputs: [world_model], state_variants: [shut, open]}
    - {id: asset.prop.burial_ledger, derived_from: item.burial_ledger,
       outputs: [world_model, inventory_icon, document_page]}
    - {id: asset.prop.journal, derived_from: clue.journal,
       outputs: [world_model, inventory_icon, document_page]}
    - {id: asset.prop.stone_door, derived_from: interactable.stone_door,
       outputs: [world_model], state_variants: [shut],
       note: One state only. It never opens.}
    - {id: asset.prop.sphere, derived_from: item.sphere,
       outputs: [world_model, inventory_icon],
       note: >-
         Grey, seamless, dull, warm. No glow. No runes. If it glows, the style
         contract is not being enforced.}
    - {id: asset.prop.wand, derived_from: item.wand,
       outputs: [world_model, inventory_icon], reuse_key: magic_item_wand}
    - {id: asset.prop.potion, derived_from: item.potion_healing,
       outputs: [inventory_icon], reuse_key: consumable_potion}
    - {id: asset.prop.keys, derived_from: [item.crypt_key, item.pen_key],
       outputs: [inventory_icon], world_model: false,
       note: Icons only. Two keys, one reused icon.}
```

### Asset budget

| Class | Count | Notes |
|---|---|---|
| Maps | 4 | Three scales, must agree |
| Environments | 16 | 9 arena-playable |
| NPCs | 9 | 5 hub, 4 rescuable |
| Boss | 1 | |
| Creature types | 6 | 5 reused across 8 encounters |
| Set dressing | 1 group | Reuses zombie |
| Props | 12 | 4 icon-only |

Reuse targets: three village interiors from one kit; the seven dead villagers
from the zombie asset; three cultists from one humanoid; two keys from one icon.
A pipeline generating more than roughly forty distinct assets for this adventure
is over-producing, and over-production at this scale becomes unaffordable at
campaign scale.

---

## NOTES ON USE

- Run ingestion five times on Part 1 with a fixed prompt. Structural checks
  should pass every time. Variance in lore is fine; variance in structure is not.
- The clock and the clue gate are the two things most likely to be parsed
  loosely. Check them first.
- Keep 001 and 002 both in the regression suite. 001 catches vertical
  regressions, 002 catches horizontal ones.
- When this passes, the next input should be external: one locale from an
  openly licensed setting, with prose you did not write.
