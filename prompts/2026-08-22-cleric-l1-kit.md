# Prompt log — Level 1 Dwarf Acolyte Cleric kit

Date: 2026-08-22

Implement the full level 1 Dwarf Acolyte Cleric (Divine Order: Protector) kit in tactical-engine.

Skills: ability-creation + reference.md; visualizer-playwright after player-visible changes; asset-creation for HUD icons and grid VFX.

Canonical rules: `rules/README.md` pin → `rules/SRD_CC_v5.2.pdf`. NOTICE / CC-BY-4.0. No D&D or Wizards branding.

Grill answers locked: Protector (not Thaumaturge extra cantrip); recommended cantrips Guidance / Sacred Flame / Thaumaturgy; Magic Initiate unwired; duration clock = End Turn cycles, tick at start of caster’s side (Bless/Guidance 10, Shield of Faith 100; Guiding Bolt Advantage this player side + next); Bless click-up-to-three-then-confirm; Bonus Action for Shield of Faith.

Do not implement Life Domain or Channel Divinity.

Ship: Mace (no Sap); Protector flag; cantrips; Bless, Cure Wounds, Guiding Bolt, Shield of Faith; Fire Bolt regroup to Spells / Abilities.

Backend owns targeting lists, playback, enabled/reason/detail, icon key.
