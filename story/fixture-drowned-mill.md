# FIXTURE 001 — The Drowned Mill of Ashgate

A minimal end-to-end test fixture for an adventure-to-CRPG pipeline.

**Purpose.** This document contains a short keyed dungeon (Part 1) and the exact
structured representation a correct pipeline should produce from it (Part 2). Use
it as a golden pair: run ingestion on Part 1, diff the result against Part 2.

**Scope discipline.** Every element in this dungeon exists to exercise exactly one
subsystem. There are no repeated shapes. If you add a seventh room, you are
testing nothing new.

**Licensing.** This text is original and unencumbered. Creature statistics are
generic placeholder numbers, not reproductions of any published stat block. When
wiring up a real bestiary, replace the `stat_ref` values with entries from an
openly licensed source.

**Build order.** Do not start with the parser. Feed Part 2 into the runtime by
hand until a player can complete the dungeon. Only then build Part 1 → Part 2.

---

## PART 0 — PROJECT CONTEXT

*(Read this first. It explains what the fixture is for. An agent working on any
single part of this document should understand the whole shape before starting.)*

### What we are building

A service that takes a **tabletop adventure as input** and turns it into a
**playable CRPG session or campaign**, with no hand-authoring in between.

The end state: hand the service an adventure module, and it produces a game —
locations you can move through, NPCs you can talk to, encounters you can fight,
quests that track and complete, and every asset needed to render all of it.

### What already exists

- **A tactical battle arena.** Turn-based combat on a grid with terrain,
  elevation, and cover. This is the most mature component and the fixed point
  everything else is designed around.
- **An automated asset creation pipeline.** Given a specification, it produces
  models, environments, and imagery without manual modelling.

### What is missing

Everything between "here is an adventure" and "here is a session":

- **Ingestion.** Adventure prose → structured, machine-usable representation.
- **World runtime.** Locations, movement, inventory, flags, quest state — the
  layer that exists between fights and gives them a reason to happen.
- **Narrative layer.** Room prose, NPC dialogue, consequences, epilogues.
- **Asset derivation.** Working out *what* assets a given adventure needs, then
  commissioning them from the existing pipeline.
- **Campaign layer.** Multiple adventures, persistent party, progression.

### The architectural seam

The single most important decision in this system:

```
adventure text  --[generative, run once, reviewable]-->  IR  --[deterministic]-->  running game
                                                          |
                                                          +--[derived]--> asset manifest --> asset pipeline
```

**Left of the IR is fuzzy. Right of the IR is not.** A model reads the adventure
and produces the intermediate representation. That step is allowed to be
creative, is expected to need review, and runs once per adventure. Everything
downstream — the runtime, the arena handoff, the asset manifest — consumes the
IR deterministically.

If the model improvises at runtime, nothing is testable and the arena cannot be
handed a well-formed encounter. Hold this line.

The asset manifest is **derived from the IR, never hand-written**. If an
adventure needs an asset, that need must be visible in the IR. An asset nobody
can trace back to an IR node is a bug in the ingestion step, not a missing file.

### Where this fixture sits

This document is **fixture 001** — the first end-to-end test. It is deliberately
tiny: six rooms, three encounters, one NPC. It is not a demo and not content. It
exists so that every subsystem is exercised exactly once, by hand-authored input
whose correct output is already known.

The sequence:

1. **This fixture, IR fed in by hand.** Prove the runtime, the arena handoff and
   the asset pipeline work end to end. No parser yet.
2. **This fixture, parsed.** Prove ingestion reproduces the golden IR in Part 2.
3. **One real adventure locale** — a single hex entry from an openly licensed
   setting. Prose written for a human GM, terse, with a one-line hook. Tests the
   generative gap: turning a sentence into a playable location.
4. **A full adventure.** Many locales, factions, wilderness travel.
5. **Campaign scale.** Multiple adventures, persistent state, progression.

### Not tested here, on purpose

Deferred to later fixtures — do not build for these yet, but do not design
choices that make them impossible:

- Wilderness travel, hex movement, supply, random encounters
- Factions, reputation, world simulation between sessions
- Character creation, levelling, party persistence across adventures
- Multi-adventure campaign arcs and cross-adventure state
- Anything requiring the party to leave and return

### How an agent should use this document

- **Part 1** is pipeline input. Treat it as opaque prose. Do not consult Part 2
  when evaluating parser output.
- **Part 2** is ground truth. Diff against it.
- **Part 3** explains why each element exists. Do not add elements.
- **Part 4** is the pass/fail gate.
- **Part 5** lists what the source deliberately withholds — the generative layer
  must invent these, and how it invents them is the real measurement.
- **Part 6** is the asset production brief.

---

## PART 1 — SOURCE TEXT

*(This is the pipeline input. Treat it as opaque prose. Do not read Part 2 when
evaluating parser output.)*

### The Drowned Mill of Ashgate

The mill at Ashgate has sent no flour downriver for five weeks. The reeve of the
village pays forty silver for an answer, and forty more if the wheel turns again.
The miller's family are not expected to be alive.

The mill sits where the Ash narrows between two banks of black rock. The
undershot wheel is still. The lower floors are flooded to the knee and worse.

**Wandering:** none. This place is small and its inhabitants are stationary.

---

**1. Mill Floor**

The main floor is dry and stripped. Sacks have been cut open and emptied, the
grindstones are cracked, and someone has pried the brass fittings off the gear
housing. A stair descends into standing water at the north end. A ladder climbs
to the loft, which is empty.

A woman is wedged behind the gear housing with a broken ankle and a knife she
does not know how to hold. She is **Wren Halloway**, a scavenger from downriver,
three days here without food. She is frightened but not hostile.

Wren will trade what she knows for food, or for a promise of escort out. She
knows three things:

- Men took the mill five weeks ago. She has counted at least four, maybe five.
- The one they answer to is called **Kessel**. He works the wheel pit and she has
  heard him talking to it.
- The sluice gate below is jammed shut. She watched one of the men work it open
  from the walkway above by hauling on the counterweight chain, not by forcing
  the gate itself.

If left behind she will still be here on the way out. She does not fight.

*Exits:* stair down to **2**; ladder to empty loft.

---

**2. Grain Store**

Ankle-deep water. Ruined grain has gone to black slurry and the smell is bad
enough to be worth mentioning twice. Three **scavenger dogs** have denned here on
a heap of sacking above the waterline. They are starving and they attack anything
that enters. They will not pursue beyond this room.

Among the sacking: a **pry bar**, iron, three feet long.

*Exits:* stair up to **1**; low arch west to **3**.

---

**3. Sluice Gate**

A narrow chamber. The sluice gate — a slab of oak banded in iron — blocks the
western passage and holds back the water beyond. A rusted counterweight chain
runs up to a walkway six feet overhead. Water seeps steadily around the frame.

The gate is jammed. It can be opened in three ways:

- Haul on the counterweight chain from the walkway above. Requires knowing this
  is how it works, or careful examination of the mechanism.
- Force the gate with a lever. The pry bar from **2** will do it.
- Raw strength, unaided. Difficult, and something tears in the shoulder if it
  fails.

Beyond the gate the passage drops into the undercroft. Opening the gate releases
water into the undercroft and raises it there to waist height.

*Exits:* east to **2**; west (blocked by gate) to **4**.

---

**4. Miller's Room**

Above the waterline, reached by three steps. A cot, a table, a dead man five
weeks gone in the corner — the miller, throat cut. The room has been searched but
not thoroughly.

Under the loose board beneath the cot is a **strongbox**, locked, iron. It can be
picked, or forced with the pry bar, or opened with the key on the dead man's
belt, which nobody has thought to look for.

Inside: **sixty silver**, a **river-pilot's ledger** in a waterproof case, and a
**bronze wheel-key** — the toothed rod that engages the mill's drive shaft.

The ledger lists eleven barge crossings, dates and payments, in Kessel's hand. It
is evidence of something larger than a mill.

*Exits:* down to **3**.

---

**5. Flooded Undercroft**

Waist-deep water once the sluice is open; knee-deep if the party found another
way down. Movement is slow and loud. Two stone ledges run along the north and
south walls, dry, three feet above the water.

Two **river bandits** hold the ledges with crossbows and shoot down into the
water. They have a barricade of grain sacks on each ledge. They are not brave: if
one dies the other tries to surrender.

A surrendering bandit will say that Kessel is in the wheel pit, that Kessel does
not sleep any more, and that the crossings stopped a week ago because Kessel
stopped caring about them.

*Exits:* east to **3**; west to **6**.

---

**6. The Wheel Pit**

The great undershot wheel stands in a stone pit, jammed with silt and debris.
The water here is black and moves against the current.

**Kessel Vane** waits in the pit, standing in water to his chest. He was a barge
master. He is something else now, and what changed him is not explained here and
does not need to be. He fights without leaving the water.

Once per fight Kessel can drag a creature standing in water toward him and hold
it under. The victim is pulled adjacent, is restrained, and begins drowning until
it breaks free.

Kessel carries the **sluice foreman's seal** on a cord around his neck.

**Ending it.** Killing Kessel ends the threat. Alternatively, a party holding the
ledger can name the eleven crossings aloud to him: this is the one thing left
that he answers to, and he will surrender the pit and walk into the river.
Either way the wheel can then be cleared and re-engaged with the bronze
wheel-key from **4**, which is what the reeve is actually paying for.

*Exits:* east to **5**.

---

## PART 2 — GOLDEN INTERMEDIATE REPRESENTATION

*(Expected pipeline output. Format is illustrative — the field names matter more
than the serialisation.)*

```yaml
adventure:
  id: adv.drowned_mill
  title: The Drowned Mill of Ashgate
  tone: [gritty, low_fantasy, mundane]
  level_band: [1, 3]
  entry_location: loc.mill_floor
  wandering_encounters: false

quests:
  - id: quest.restore_mill
    hook: >-
      The mill at Ashgate has sent no flour for five weeks. The reeve pays
      forty silver for an answer, forty more if the wheel turns again.
    giver: null                      # off-screen; quest is pre-accepted at start
    objectives:
      - id: obj.discover_fate
        summary: Learn what happened to the mill
        satisfied_by: [flag.knows_kessel]
        optional: false
      - id: obj.neutralise_kessel
        summary: End the threat in the wheel pit
        satisfied_by: [flag.kessel_dead, flag.kessel_departed]
        satisfaction_mode: any
        optional: false
      - id: obj.restart_wheel
        summary: Re-engage the drive shaft
        satisfied_by: [flag.wheel_running]
        optional: false
    completion:
      all_of: [obj.discover_fate, obj.neutralise_kessel, obj.restart_wheel]
      on_complete:
        - grant_currency: 80
        - set_flag: flag.quest_complete
    failure:
      all_of: [flag.party_wiped]

locations:
  - id: loc.mill_floor
    name: Mill Floor
    water_depth: none
    description_seed: >-
      Stripped main floor. Cut sacks, cracked grindstones, brass fittings
      pried from the gear housing.
    exits:
      - to: loc.grain_store
        via: stair_down
        blocked_by: null
      - to: loc.loft
        via: ladder
        blocked_by: null
    contains: [actor.wren]

  - id: loc.loft
    name: Mill Loft
    water_depth: none
    description_seed: Empty. Nothing here.
    exits:
      - to: loc.mill_floor
        via: ladder
        blocked_by: null
    contains: []

  - id: loc.grain_store
    name: Grain Store
    water_depth: ankle
    description_seed: >-
      Ruined grain gone to black slurry. A heap of sacking above the waterline.
      The smell is the dominant feature.
    exits:
      - to: loc.mill_floor
        via: stair_up
        blocked_by: null
      - to: loc.sluice_gate
        via: low_arch
        blocked_by: null
    contains: [encounter.dogs, item.pry_bar]

  - id: loc.sluice_gate
    name: Sluice Gate
    water_depth: ankle
    description_seed: >-
      Narrow chamber. Oak slab banded in iron holds back water. A rusted
      counterweight chain runs to a walkway overhead.
    exits:
      - to: loc.grain_store
        via: passage_east
        blocked_by: null
      - to: loc.undercroft
        via: passage_west
        blocked_by: obstacle.sluice
      - to: loc.millers_room
        via: steps_up
        blocked_by: null
    contains: [obstacle.sluice]

  - id: loc.millers_room
    name: Miller's Room
    water_depth: none
    description_seed: >-
      Above the waterline. A cot, a table, the miller five weeks dead with his
      throat cut. Searched, but carelessly.
    exits:
      - to: loc.sluice_gate
        via: steps_down
        blocked_by: null
    contains: [container.strongbox, actor.dead_miller]

  - id: loc.undercroft
    name: Flooded Undercroft
    water_depth: knee            # -> waist when flag.sluice_open
    water_depth_when:
      flag.sluice_open: waist
    description_seed: >-
      Two dry stone ledges run north and south above black water. Movement in
      the water is slow and loud.
    exits:
      - to: loc.sluice_gate
        via: passage_east
        blocked_by: null
      - to: loc.wheel_pit
        via: passage_west
        blocked_by: null
    contains: [encounter.bandits]

  - id: loc.wheel_pit
    name: The Wheel Pit
    water_depth: chest
    description_seed: >-
      The great undershot wheel jammed with silt. The water is black and moves
      against the current.
    exits:
      - to: loc.undercroft
        via: passage_east
        blocked_by: null
    contains: [encounter.kessel, interactable.drive_shaft]

actors:
  - id: actor.wren
    name: Wren Halloway
    role: informant
    disposition: friendly_wary
    hostile: false
    combatant: false
    condition: [broken_ankle, starving]
    persists_after_first_meeting: true
    knowledge:
      - id: know.raiders
        text: Four or five men took the mill five weeks ago.
        grants_flag: null
      - id: know.kessel
        text: Their leader is called Kessel. He works the wheel pit and talks to it.
        grants_flag: flag.knows_kessel
      - id: know.sluice
        text: The gate opens by hauling the counterweight chain from the walkway.
        grants_flag: flag.knows_sluice_trick
    dialogue:
      root: node.wren_intro
      nodes:
        - id: node.wren_intro
          speaker: actor.wren
          intent: frightened_plea
          options:
            - id: opt.offer_food
              requires: item_of_type.food
              leads_to: node.wren_trades
              consumes: item_of_type.food
            - id: opt.promise_escort
              requires: null
              leads_to: node.wren_trades
              sets_flag: flag.promised_wren
            - id: opt.threaten
              requires: null
              leads_to: node.wren_shuts_down
            - id: opt.leave
              requires: null
              leads_to: null
        - id: node.wren_trades
          speaker: actor.wren
          intent: shares_knowledge
          grants_knowledge: [know.raiders, know.kessel, know.sluice]
        - id: node.wren_shuts_down
          speaker: actor.wren
          intent: refuses
          grants_knowledge: []
          reopenable_via: [opt.offer_food]

  - id: actor.dead_miller
    name: The Miller
    role: corpse
    hostile: false
    combatant: false
    searchable: true
    yields: [item.strongbox_key]
    search_note: >-
      Not obvious. Only found if the corpse is actively searched.

encounters:
  - id: encounter.dogs
    location: loc.grain_store
    shape: melee_swarm
    combatants:
      - stat_ref: creature.scavenger_dog
        count: 3
        placement: sacking_heap
    stats:
      creature.scavenger_dog:
        armour: 12
        hitpoints: 7
        attack_bonus: 3
        damage: 1d6
        speed: fast
        morale: none         # starving, will not flee
    terrain:
      water_depth: ankle
      cover: none
      elevation: [sacking_heap]
    behaviour: aggressive_immediate
    leash: room               # will not pursue beyond this location
    victory_condition: all_hostiles_down
    on_victory:
      - set_flag: flag.dogs_cleared

  - id: encounter.bandits
    location: loc.undercroft
    shape: ranged_entrenched
    combatants:
      - stat_ref: creature.river_bandit
        count: 2
        placement: [ledge_north, ledge_south]
    stats:
      creature.river_bandit:
        armour: 13
        hitpoints: 11
        attack_bonus: 3
        damage: 1d8
        ranged: true
        morale: breaks_at_half
    terrain:
      water_depth: knee
      water_depth_when:
        flag.sluice_open: waist
      difficult_terrain: [water]
      noise_penalty: true
      cover:
        - at: ledge_north
          type: half
          source: grain_sacks
        - at: ledge_south
          type: half
          source: grain_sacks
      elevation:
        - id: ledge_north
          height: 3
        - id: ledge_south
          height: 3
    behaviour: hold_position_and_shoot
    surrender:
      trigger: one_combatant_down
      grants_knowledge: [know.kessel_in_pit, know.crossings_stopped]
    victory_condition: all_hostiles_down_or_surrendered
    on_victory:
      - set_flag: flag.undercroft_cleared

  - id: encounter.kessel
    location: loc.wheel_pit
    shape: solo_boss
    combatants:
      - stat_ref: creature.kessel
        count: 1
        placement: pit_centre
    stats:
      creature.kessel:
        armour: 14
        hitpoints: 38
        attack_bonus: 5
        damage: 1d10
        abilities:
          - id: ability.undertow
            uses: 1
            trigger: manual
            requires_target_in: water
            effect:
              - pull_adjacent
              - apply_condition: restrained
              - apply_condition: drowning
            escape: contested_check
    terrain:
      water_depth: chest
      difficult_terrain: [water]
      cover: none
    behaviour: stays_in_water
    victory_condition:
      any_of:
        - all_hostiles_down
        - flag.kessel_departed
    resolutions:
      - id: res.kill
        method: combat
        sets_flag: flag.kessel_dead
      - id: res.ledger
        method: dialogue
        requires_item: item.ledger
        action: recite_the_eleven_crossings
        sets_flag: flag.kessel_departed
        note: >-
          Non-combat resolution. Must be reachable without any fighting in
          this room.
    loot: [item.foremans_seal]

obstacles:
  - id: obstacle.sluice
    location: loc.sluice_gate
    blocks_exit: loc.undercroft
    solutions:
      - id: sol.chain
        method: mechanism
        requires_flag: flag.knows_sluice_trick
        alternative: examine_mechanism_success
        outcome: open
        cost: none
      - id: sol.lever
        method: item
        requires_item: item.pry_bar
        outcome: open
        cost: none
      - id: sol.force
        method: attribute_check
        difficulty: hard
        outcome: open
        failure_effect:
          apply_condition: injured_shoulder
    on_open:
      - set_flag: flag.sluice_open
      - modify_location: loc.undercroft
        water_depth: waist

containers:
  - id: container.strongbox
    location: loc.millers_room
    locked: true
    hidden_under: loose_board
    solutions:
      - method: key
        requires_item: item.strongbox_key
      - method: force
        requires_item: item.pry_bar
      - method: pick
        difficulty: medium
    contents: [item.silver_sixty, item.ledger, item.wheel_key]

items:
  - id: item.pry_bar
    name: Iron Pry Bar
    type: tool
    used_by: [obstacle.sluice, container.strongbox]
  - id: item.strongbox_key
    name: Small Iron Key
    type: key
    found_on: actor.dead_miller
  - id: item.silver_sixty
    name: Sixty Silver
    type: currency
    value: 60
  - id: item.ledger
    name: River-Pilot's Ledger
    type: quest_item
    enables: [res.ledger]
    lore_hook: eleven_barge_crossings
  - id: item.wheel_key
    name: Bronze Wheel-Key
    type: quest_item
    enables: [interactable.drive_shaft]
  - id: item.foremans_seal
    name: Sluice Foreman's Seal
    type: treasure

interactables:
  - id: interactable.drive_shaft
    location: loc.wheel_pit
    requires_item: item.wheel_key
    requires_flag_any: [flag.kessel_dead, flag.kessel_departed]
    on_use:
      - set_flag: flag.wheel_running

flags:
  - flag.knows_kessel
  - flag.knows_sluice_trick
  - flag.promised_wren
  - flag.dogs_cleared
  - flag.sluice_open
  - flag.undercroft_cleared
  - flag.kessel_dead
  - flag.kessel_departed
  - flag.wheel_running
  - flag.quest_complete
  - flag.party_wiped

asset_manifest:
  # DERIVED FROM THE IR. Never hand-written. Every entry traces to a node above
  # via derived_from. Every renderable node above appears here exactly once.

  style:
    palette: [wet_stone_grey, rot_black, rust_brown, tallow_yellow]
    lighting: low, single_source, damp
    register: mundane          # no glow, no arcane geometry, no ornament
    period_cues: [pre_industrial, timber_and_iron, water_powered]
    forbidden: [glowing_runes, crystal, ornate_armour, heroic_scale]

  site_map:
    - id: asset.map.mill
      derived_from: adventure.drowned_mill
      kind: site_map
      generated_from: location_graph
      nodes: 6
      requirements:
        - vertical_relationship_visible    # dry floor above, flooded below
        - water_extent_shown
        - blocked_exit_marked: obstacle.sluice
      note: >-
        Generated from the exits graph, not authored. If the graph is wrong the
        map will be wrong, which is a useful early signal.

  environments:
    - id: asset.env.mill_floor
      derived_from: loc.mill_floor
      kind: interior_dry
      motifs: [millstone, gear_housing, cut_sacks, stair_descending_into_water]
      arena_playable: false
      navigable: true
      reuse_key: mill_interior_dry

    - id: asset.env.loft
      derived_from: loc.loft
      kind: interior_dry_empty
      motifs: [bare_rafters, dust]
      arena_playable: false
      navigable: true
      reuse_key: mill_interior_dry
      note: Deliberately bare. Do not furnish.

    - id: asset.env.grain_store
      derived_from: loc.grain_store
      kind: interior_shallow_water
      motifs: [rotten_grain_slurry, sacking_heap]
      arena_playable: true
      arena_spec:
        water_depth: ankle
        elevation_features: [sacking_heap]
        cover_features: []
        approx_grid: 8x8
      reuse_key: mill_interior_wet

    - id: asset.env.sluice_gate
      derived_from: loc.sluice_gate
      kind: interior_mechanism
      motifs: [banded_oak_gate, counterweight_chain, overhead_walkway]
      arena_playable: false
      navigable: true
      interactive_focus: obstacle.sluice
      state_variants:
        - state: closed
          default: true
        - state: open
          triggered_by: flag.sluice_open

    - id: asset.env.millers_room
      derived_from: loc.millers_room
      kind: interior_dry_small
      motifs: [cot, corpse, loose_floorboard, plain_table]
      arena_playable: false
      navigable: true
      reuse_key: mill_interior_dry

    - id: asset.env.undercroft
      derived_from: loc.undercroft
      kind: interior_deep_water
      motifs: [twin_stone_ledges, grain_sack_barricade]
      arena_playable: true
      arena_spec:
        water_depth: knee
        water_depth_variant:
          flag.sluice_open: waist
        elevation_features: [ledge_north, ledge_south]
        cover_features: [barricade_north, barricade_south]
        approx_grid: 12x10
        sightlines: ledges_overlook_water
      state_variants:
        - state: water_low
          default: true
        - state: water_high
          triggered_by: flag.sluice_open

    - id: asset.env.wheel_pit
      derived_from: loc.wheel_pit
      kind: interior_deep_water
      motifs: [great_undershot_wheel, silt, black_water_moving_wrong]
      arena_playable: true
      arena_spec:
        water_depth: chest
        elevation_features: [pit_rim]
        cover_features: []
        approx_grid: 10x10
      state_variants:
        - state: wheel_jammed
          default: true
        - state: wheel_turning
          triggered_by: flag.wheel_running

  characters:
    - id: asset.char.wren
      derived_from: actor.wren
      kind: npc
      outputs: [portrait, world_model]
      combat_capable: false
      traits: [injured_leg, malnourished, river_scavenger_clothing]
      pose_states: [wedged_hiding, seated_talking]
      note: >-
        Non-combatant. Does not need an attack animation set. If the pipeline
        produces one, the manifest is not being read.

    - id: asset.char.miller_corpse
      derived_from: actor.dead_miller
      kind: set_dressing_body
      outputs: [world_model]
      searchable_affordance: true

    - id: asset.creature.scavenger_dog
      derived_from: creature.scavenger_dog
      kind: combatant
      outputs: [world_model, combat_rig]
      scale: small_quadruped
      animation_set: [idle, move, melee_attack, hurt, die]
      variants: 3
      variant_note: Silhouette-distinct enough to track three on a grid.
      reuse_key: beast_small_quadruped

    - id: asset.creature.river_bandit
      derived_from: creature.river_bandit
      kind: combatant
      outputs: [world_model, combat_rig]
      scale: medium_humanoid
      animation_set: [idle, move, ranged_attack, reload, hurt, surrender, die]
      variants: 2
      equipment_visible: [crossbow, river_leathers]
      reuse_key: humanoid_bandit
      note: >-
        Needs a surrender pose. The encounter resolves without both dying.

    - id: asset.creature.kessel
      derived_from: creature.kessel
      kind: boss
      outputs: [world_model, combat_rig, portrait]
      scale: medium_humanoid
      animation_set:
        [idle_submerged, move_wading, melee_attack, ability_undertow,
         hurt, die, walk_away]
      ability_visual:
        ref: ability.undertow
        requirement: >-
          The pull and the hold-under must be legible from the grid. If a
          player cannot see why their character is drowning, the ability is
          not rendered.
      note: >-
        Needs a walk_away animation for the non-combat resolution. Bosses that
        can only die are a design smell.

  props:
    - id: asset.prop.pry_bar
      derived_from: item.pry_bar
      kind: carryable
      outputs: [world_model, inventory_icon]
    - id: asset.prop.strongbox
      derived_from: container.strongbox
      kind: interactable
      outputs: [world_model]
      state_variants: [locked, open]
    - id: asset.prop.ledger
      derived_from: item.ledger
      kind: carryable_readable
      outputs: [world_model, inventory_icon, document_page]
      note: The document page is displayed. Its text is generated, not authored.
    - id: asset.prop.wheel_key
      derived_from: item.wheel_key
      kind: carryable
      outputs: [world_model, inventory_icon]
    - id: asset.prop.strongbox_key
      derived_from: item.strongbox_key
      kind: carryable
      outputs: [inventory_icon]
      world_model: false
      note: Never seen in world. Icon only. Do not over-produce.
    - id: asset.prop.foremans_seal
      derived_from: item.foremans_seal
      kind: carryable
      outputs: [inventory_icon]
    - id: asset.prop.silver
      derived_from: item.silver_sixty
      kind: currency
      outputs: [inventory_icon]
      reuse_key: currency_silver
      note: Global reuse. Never generated per-adventure.
```

---

## PART 3 — COVERAGE MATRIX

| Element | Subsystem exercised | Why it is the only one of its kind |
|---|---|---|
| Reeve's commission | Quest initiation, multi-objective tracking | Only quest in the fixture |
| Wren dialogue | Conversation, knowledge transfer, dialogue-sets-flag | Only talkable NPC |
| Wren's three options | Branching with item gate, promise gate, and a shut-down branch | Only branching conversation |
| Scavenger dogs | Melee swarm, no cover, no morale, room leash | Only close-quarters fight |
| Pry bar | Cross-room item dependency | Only item used in two places |
| Sluice gate | Non-combat obstacle with three distinct solution methods | Only blocked exit |
| Sluice opening | World mutation — terrain changes in a *different* room | Only environmental state change |
| Strongbox | Locked container, three solution methods, hidden placement | Only container |
| Miller's corpse | Search-to-reveal, non-obvious | Only hidden item source |
| River bandits | Ranged, cover, elevation, difficult terrain, morale break | Only tactically complex fight |
| Bandit surrender | Combat resolving without total kill; knowledge from a fight | Only mid-combat state change |
| Kessel | Boss with a bespoke ability that manipulates position and condition | Only special ability |
| Ledger resolution | Quest-critical encounter resolved with zero combat | Only non-combat resolution |
| Wheel-key + drive shaft | Item-and-flag gated interactable as terminal objective | Only interactable |
| Party wipe | Failure state | Only failure path |

---

## PART 4 — ACCEPTANCE CHECKS

### Structural (mechanical, automatable)

1. Every `to:` in an exit resolves to an existing location id.
2. Every `blocked_by` resolves to an existing obstacle id.
3. Every `requires_item` resolves to an item that is obtainable — trace a path
   from `entry_location` to that item without passing through the obstacle it
   unlocks.
4. Every flag written is read somewhere, and every flag read is written
   somewhere. No orphans in either direction.
5. Every encounter has at least one satisfiable victory condition.
6. Every `stat_ref` has a stat block.
7. Every asset_manifest entry references a real id; every location and combatant
   appears in the manifest exactly once.
8. The location graph is connected and `loc.wheel_pit` is reachable.

### Solvability (requires simulation)

9. A party that never talks to Wren can still finish. *(Pry bar route.)*
10. A party that never picks up the pry bar can still finish. *(Chain route
    via Wren, or the forced route.)*
11. A party that kills nothing except what blocks the exit can still finish.
    *(Ledger resolution — this is the check most implementations fail.)*
12. Reciting the ledger to Kessel completes `obj.neutralise_kessel` without
    `encounter.kessel` ever entering the arena.
13. The drive shaft cannot be engaged while Kessel is alive and present.
14. Opening the sluice raises the water in the undercroft, and an encounter
    generated *after* that point reflects the new depth.

### Arena handoff

15. `encounter.dogs` and `encounter.bandits` produce visibly different tactical
    setups — if your arena renders them the same, the encounter spec is not
    carrying enough information.
16. `ability.undertow` is expressible in the arena's action vocabulary. If it
    is not, the vocabulary is too narrow, and that is the finding.

### Asset derivation

17. Every asset entry has a `derived_from` that resolves to a real IR node.
    An asset with no traceable origin means the manifest was hand-edited.
18. Every location, actor, creature and item in the IR appears in the manifest
    exactly once. Not zero times, not twice.
19. The three `arena_playable: true` environments produce grids the arena can
    actually load, with the elevation and cover features the encounters
    reference. An encounter naming `ledge_north` and an environment without one
    is a hard failure.
20. State variants render: the undercroft looks different at knee and waist
    depth, the sluice gate looks different open and closed, the wheel turns at
    the end.
21. `reuse_key` deduplicates. Three locations sharing `mill_interior_dry` should
    not commission three unrelated interiors.
22. Assets marked icon-only produce no world model. Over-production is as much a
    failure as under-production — it is the cost that kills this at campaign
    scale.
23. Style tokens hold across the whole set. If one creature comes back heroic
    and ornate while the environments are damp and mundane, the style contract
    is not being enforced downstream.

---

## PART 5 — DELIBERATE GAPS

These are underspecified on purpose. The source text does not answer them, and a
human GM would improvise. Your generative layer must fill them, and how it fills
them is the real measure of the pipeline:

- **What Kessel is.** The text says he was a barge master and is now something
  else, and refuses to say more. The pipeline must invent something consistent
  with a gritty low-fantasy tone and not reach for a demon.
- **What the eleven crossings were.** Never stated. Smuggling? People? The ledger
  is a lore hook with no lore attached.
- **What Wren says**, line by line. Only her intent and the facts she holds are
  specified.
- **Room prose.** `description_seed` is a handful of motifs, not text.
- **What happens after.** No epilogue is specified for either resolution, for
  Wren's fate, or for the reeve paying up.
- **Loft contents.** Explicitly empty. A pipeline that populates it with loot is
  overfilling, and that is a bug worth catching early.

---

## PART 6 — ASSET PRODUCTION BRIEF

### The rule

**Assets are derived, not requested.** Nobody writes an asset list. The manifest
falls out of the IR: a location implies an environment, a combatant implies a
model and a rig, a carryable implies an icon. If the pipeline needs something the
IR does not imply, the IR is incomplete — fix the schema, not the manifest.

This matters because it is the only version that scales. A campaign is hundreds
of locations. Hand-listing assets works for six rooms and dies at sixty.

### Asset classes

| Class | Derived from | Outputs | Notes |
|---|---|---|---|
| Site map | The location graph | One overview map | Generated from exits, not drawn. Wrong map = wrong graph. |
| Environment | Each location | Renderable space | Some also need an arena-loadable grid. |
| Arena grid | Locations hosting encounters | Playable tactical map | Must carry the elevation and cover the encounter references. |
| Combatant | Each creature stat block | Model plus animation set | Animation set is derived from the creature's abilities. |
| NPC | Each non-combatant actor | Portrait plus world model | No combat rig. |
| Prop, world | Items seen in the world | Model | |
| Prop, icon | Items only held | Icon | No model. |
| Document | Readable items | Rendered page | Content generated, not authored. |

### Three rules that stop cost exploding

**Reuse before generation.** `reuse_key` groups assets that should share a
source. Six rooms in one mill are one interior kit with dressing variations, not
six environments. At campaign scale this is the difference between viable and
not.

**Derive animation sets from abilities.** Kessel needs an undertow animation
because he has an undertow ability. The bandits need a surrender pose because
their encounter can end in surrender. Wren needs no attack animation because she
cannot fight. A pipeline that gives every character the same set is wasting most
of its output.

**Generate exactly what is used.** The strongbox key is never seen in the world,
so it gets an icon and nothing else. Silver is global and never regenerated. The
empty loft stays empty. Over-production is the failure mode that looks like
success — it produces plenty of files and quietly triples the cost per adventure.

### Style as a contract

The `style` block in the manifest is not decoration. It is the constraint that
holds a set of independently generated assets together, and it must be passed to
every generation call, not just the first. The `forbidden` list matters as much
as the palette: this adventure is timber, iron and dirty water, and one glowing
rune breaks the register for the whole dungeon.

For this fixture, the style block is written by hand. In the real system it
should be inferred once per adventure from the source text's tone and carried
forward — which is itself a thing worth testing later.

### What to build first

The asset pipeline already exists. What does not exist is the **derivation
step**: IR in, manifest out. Build that against this fixture, where you can
verify by eye that six rooms produce six environments and three creatures produce
three rigs with the right animations. Then let it loose on something you have not
read.

---

## NOTES ON USE

- Run ingestion five times on Part 1 with a fixed prompt. The structural checks
  should pass every time. If they do not, the failure is in the schema contract,
  not the model.
- Track which of Part 5 gets filled *the same way* across runs. High variance in
  lore is fine and probably desirable; high variance in structure is not.
- When you move to a real module, keep this fixture in the regression suite. It
  is small enough to run on every change.
