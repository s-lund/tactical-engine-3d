# F1: supported quartet build contract

Published 16 September 2026. This defines reproducible **bounded builds** for
Drowned Mill and Hollowbeck. F1's configuration contract and
[F2 reward access](f2-adventure-rewards.md), [F3 bounded spell paths](f3-class-spell-paths.md),
[F4 adventure limitations](f4-adventure-limitations.md) and [F5 normal-UI journeys](f5-journeys.md)
are delivered. [F6 release evidence and limits](f6-release-evidence.md) consolidate
the bounded acceptance. F5 records both fresh adventure
orders, earned continuations, exact checkpoint comparisons and remaining recovery
ergonomics; it does not certify every feature combination or full class rules.
A valid build is not a certified playthrough.

The exact creation payloads and sequential choices are in
[focused-party-builds.json](focused-party-builds.json). The named party is
**Focused quartet**. Create all four characters at level one, save them and
select them into the party through the normal UI. Enter the JSON's explicit
choices rather than relying on changing recommendation order. The JSON is a
reference for UI entry and future QA, not a save file or an automatic game import.

## Starting builds

All four are Medium Humans with no lineage, using 27-point buy and both starting
equipment packages **A**. Scores below include the stated background increases;
the JSON records the pre-increase values. No bonus money, item, XP or ability
grant is needed. Reuse the existing class appearances; artwork is not ancestry,
equipment or class authority. The all-Human choice is a reproducible baseline,
not certification of full Human species features (see the audit below).

| Character | Class → L3 subclass | Background / origin feat | STR / DEX / CON / INT / WIS / CHA | Class choices |
| --- | --- | --- | --- | --- |
| Ada | Fighter → Champion | Soldier / Savage Attacker | 17 / 14 / 14 / 8 / 10 / 12 | Defense; Greatsword, Shortbow, Javelin mastery |
| Ember | Sorcerer → Draconic Sorcery | Criminal / Alert | 10 / 14 / 16 / 8 / 12 / 15 | L2 Empowered and Quickened Spell |
| Dawn | Cleric → Life Domain | Soldier / Savage Attacker | 13 / 14 / 15 / 10 / 15 / 8 | Protector Divine Order |
| Shade | Rogue → Thief | Criminal / Alert | 12 / 17 / 14 / 14 / 10 / 8 | Shortsword and Dagger mastery; Stealth and Sleight of Hand Expertise |

Soldier/Criminal intentionally avoid the unimplemented Magic Initiate origin
feats attached to Acolyte/Sage. The casters start with 15 in their casting score;
this is legal in the current creator and not a claim of optimal difficulty.
F5 records observed encounter and resource pressure, including zero Mill XP and
subclasses becoming available only after Hollowbeck settlement; rewards are unchanged.

| Character | Resulting skills | Tool proficiencies | Languages |
| --- | --- | --- | --- |
| Ada | Athletics, Intimidation, Perception, Survival | Gaming Set | Common, Dwarvish, Goblin |
| Ember | Sleight of Hand, Stealth, Arcana, Persuasion, Perception | Thieves' Tools | Common, Draconic, Elvish |
| Dawn | Athletics, Intimidation, Insight, Religion, Perception | Gaming Set | Common, Dwarvish, Elvish |
| Shade | Sleight of Hand, Stealth, Acrobatics, Investigation, Insight, Deception, Perception | Thieves' Tools | Common, Dwarvish, Elvish, Thieves' Cant, Goblin (additional Rogue choice) |

Human Perception follows the existing creator mapping; Ada's overlapping class
choice does not grant an additional replacement proficiency. This is a retained
creator limitation, not a new species adaptation. Language/tool storage does not
promise a dialogue or item consumer for every proficiency.

Equipment: Ada starts equipped with Chain Mail/Greatsword; Ember with Spear and
no armor; Dawn with Chain Shirt, Shield and Mace; Shade with Leather/Shortsword.
Class extras and background gear stay in their ordinary carried inventory.
Soldier supplies Shortbow/Javelin or other carried weapons only as the existing
packages specify; no extra weapon is granted by choosing mastery. Shade carries
Thieves' Tools and a Dagger; Ember also carries Thieves' Tools from Criminal.
Use normal equipment controls to configure alternate weapon sets from owned
items. Avoid untrained armor; all starting equipped armor is class-appropriate.
The JSON's package choices, rather than this summary, determine quantities/gold.

## Spell and advancement recipe

Retain existing choices unless the following table specifies additions or a new
list. Levels must be reviewed **2 → 3 → 4**; subclasses arrive at L3. Level four
is tested separately when not earned during an adventure. Do not award XP to make
a journey reach its subclass or feat earlier.

| Level | Ember: selected spells | Dawn: selected spells |
| --- | --- | --- |
| 1 cantrips | Fire Bolt, Ray of Frost, Shocking Grasp, Sorcerous Burst | Guidance, Sacred Flame, Spare the Dying |
| 1 prepared | Magic Missile, Shield | Bless, Cure Wounds, Healing Word, Guiding Bolt |
| 2 | Add Mage Armor, Burning Hands | Add Shield of Faith |
| 3 | Add Web, Misty Step | Prepare Healing Word, Guiding Bolt, Shield of Faith, Hold Person, Spiritual Weapon, Protection from Evil and Good |
| 4 | Add Acid Splash cantrip and Mirror Image | Add Thaumaturgy cantrip and Protection from Poison |

At L3 Life separately grants Aid, Bless, Cure Wounds and Lesser Restoration;
these do not consume Dawn's six ordinary preparation choices. Draconic separately
lists Alter Self, Chromatic Orb, Command and Dragon's Breath. **Command and Alter Self now have F3 consumers**, with explicit appearance,
swimming and hand-inventory boundaries in the F3 record. The other two also
have existing consumers. Keep their documented context restrictions; these grants
are no longer missing spell paths.

At L4 choose Strength +2 for Ada, Charisma +2 for Ember, Wisdom +2 for Dawn and
Dexterity +2 for Shade. Ada adds Flail mastery. Retain Defense and the two selected
Metamagic options. Keep mastery selections at rest; use the same listed Cleric
preparation after resting. Existing recovery and spell-replacement rules remain
authoritative, including no Sorcerer spell replacement merely for resting.

**Thaumaturgy is presentation-only.** Dawn needs a fourth cantrip at L4; the
current live Cleric list does not provide a fourth mechanically complete choice.
Its configured action/feedback does not create story effects. This known W4/C2
boundary is retained explicitly; it must not be reported as full Cleric coverage.

## Supported alternatives and unavailable choices

The JSON is the baseline for F5, not a global class restriction. Other saved
characters and choices remain intact. Alternative builds require their own
journey evidence; a catalog-enabled spell alone does not establish readiness.

| Choice family | F1 boundary / existing player-facing path |
| --- | --- |
| Fighter styles / mastery | Existing Archery, Defense, Great Weapon Fighting and Two-Weapon Fighting are live alternatives. Use owned, trained weapons from the backend choice pool; no uncatalogued weapons implied. Baseline stays Defense. |
| L4 feats | ASI is the baseline. Existing Alert, Savage Attacker, Skilled and qualifying Grappler are alternatives subject to backend prerequisites; no repeat of nonrepeatable origin feats. Magic Initiate is absent from L4 choices and explained in advancement limitations. |
| Metamagic | Nine options have consumers for supported spells. Baseline is Empowered/Quickened; legal one-option replacements remain available at later levels. Subtle is selectable but the choice label and runtime disabled reason explain the missing component consumer; exclude it from the supported baseline. Empowered/Seeking are roll-triggered decisions, not missing features because their direct activation is disabled. |
| Cleric/Sorcerer spell lists | [C2's full inventory](c2-spell-inventory.md) records every eligible class-list entry through L4, including missing/disabled entries. Use the baseline lists above for readiness. Existing alternatives such as Sorcerer Sleep/Fog Cloud or Cleric Inflict Wounds retain their normal legal replacement paths; F1 does not certify their full story effects. |
| Creator and level-up spell choices | `spell_access.choice_view` supplies per-option limitations; `SpellPicker` displays them and lists missing automatic grants separately. Catalog-missing ordinary spells are not selectable. Disabled catalog entries can still be stored, with warnings; selection does not imply usable resolution. |
| Recommendations | Newly filled recommendations prefer entries without a disabled reason; preserved old selections may still contain unfinished spells. Presentation-only cantrips are also enabled entries. The explicit JSON recipe avoids treating the generic recommendation button as this party preset. |
| Runtime reasons | Existing ability enablement reports disabled consumers, spent resources, unavailable targets and contextual restrictions. Command and Alter Self have cast controls and tested consumers in F3. Stored access alone is still not proof of an implemented effect for other catalog entries. |

No UI or resolver change is needed to publish this contract. This F1 change
audits the existing disclosure paths and tests their backend projections; it
does not claim a new inspected browser journey. Presentation-only and species
limitations remain explicit here even where existing generic UI wording is less
specific. F6's release record reviews these disclosures against the final supported set.

## Off-list and retained-boundary audit

- **Origins:** Criminal Alert and Soldier Savage Attacker have consumers.
  Acolyte's Cleric Magic Initiate and Sage's Wizard Magic Initiate are stored,
  not implemented; the creator marks their origin feat accordingly. They remain
  selectable but are outside this baseline. No free spell selections/casts or
  recovery are inferred from those stored feat IDs. General Magic Initiate
  choices remain C1/C2, including the Druid list when implemented.
- **Species:** Human's existing automatic Perception is used. Full Human
  Resourceful/Versatile and free choice of its skill are not certified by this
  contract; no extra origin feat or Inspiration is granted here. Other species
  are outside the baseline: stored lineages/ancestries do not prove species spell
  grants, innate casting resources or all traits. In particular, choosing an Elf,
  Gnome or Tiefling does not establish functioning off-list lineage spells.
- **Class grants:** audit the four Life and four Draconic grants above separately
  from class lists. Protector avoids the extra-cantrip choice, not the need to
  audit Cleric spells. Champion/Thief grant no selected spell list in this build.
  No multiclass or alternate-subclass access is implied.
- **Items:** owned potions use the existing consumable path. Hollowbeck's wand
  has one bearer chosen during exploration, with no class or attunement gate.
  Charges persist through transfer, saves and the next adventure. An eligible
  Thief bearer can use Fast Hands; the feature does not itself grant a wand.
  Scroll casting/transcription and arbitrary item powers are not implied by loot.
- **Story utility:** F4 implements owned torches, lamps and hooded lanterns,
  their starting-pack supplies, fuel, hands, darkness and the tavern's existing
  kindling fire; see [the contract](f4-adventure-limitations.md). Light, Mage Hand,
  Detect Magic and similar spells remain W4 where no authored consumer exists. No free-text GM
  adjudication is promised. Keep declared lock/trap/pocket opportunities and
  bounded climbing/five-foot hops; no general heights/falling/traversal.
- **Combat and saves:** retain the approved directional Sneak Attack adaptation.
  Refresh preserves a live session, while a backend restart returns to a completed
  checkpoint. Unresolved decisions and live combat are not new disk-save promises.
  Full draw/stow, armor timing and untrained-armor consequences remain W7.
  The bounded equipment interface prevents equipping untrained armor.

## Evidence

[Contract tests](../engine-backend/tests/test_focused_party_contract.py) create
all four exact drafts, round-trip their saved record format and validate every
listed L2/L3/L4 choice through the existing advancement/spell APIs. They check
subclass identity, legal selected spell access, Thieves' Tools, off-list grant
limitations, recommendation behavior and preservation of a stored disabled spell.
These tests deliberately do not complete an adventure, spend combat resources or
certify balance. F5 owns those checks; F6 owns final release evidence.

Local verification: all seven focused contract tests passed. Root
`scripts/verify.py` passed with **1,042 backend tests and three existing skips**,
frontend TypeScript/lint/assertions, generated inventories, skill mirrors and
816 image decodes. Documentation links and `git diff --check` passed. No runtime
or player-visible code changed, so no new manual visual acceptance is claimed.
The authorized push runs the existing Verify workflow, including browser suites;
its exact commit/run result is reported in the task handoff.

Sources: existing implementation and its linked C1/C2 delivery records;
Character Creation, Character Origins, Classes and Feats in
`rules/SRD_CC_v5.2.pdf`. No new rule or adaptation is introduced by this recipe.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
