# G0-CS/S v2 — actual caster continuation hooks

Coordinator release, 3 October 2026, before consumer code. BM25q implements the
reserved `game_l2.py` and new `game_c5_casters.py`; root owns shared dispatch,
catalog, slots, generic rolls and optional replay. Source: Sorcerer/Sear Undead,
Sorcerous Burst and the named spells in [SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
The original source and existing G0 helper signatures remain unchanged.

`_resolve_c5_caster_ability(caster, ability, targets) -> GameState | None` is
called explicitly before the old `_resolve_ability` dispatch/Metamagic begin;
GameSession's own methods take precedence over mixins. Returning None preserves
unrelated dispatch. Original generic attack/save consumers receive one named
`c5_cantrips.damage_count` call before critical doubling. Acid Splash's original
area count and Sacred Flame's original save count receive the same scoped call.
Spare the Dying uses its immutable effective definition for both target preview
and actual resolution, without changing the catalog's base definition.

`_c5_burst_damage_faces(caster, ability, *, faces, die, dice, hit) -> list[int]`
is called after kept Empowered faces and before sum, Cutting Words and `_hurt`.
It acts only on an actual hit from Sorcerous Burst, with d8 faces. Every original
or added eight allows an optional extra d8, capped by the actual spellcasting
modifier for the entire casting. Skip stops further optional additions, retaining
already rolled damage. No extra critical doubling or base die recount occurs.
The selected one of seven printed damage types is retained through ordinary
Shield/Seeking continuations and typed harm; Transmuted derives from that actual
original type. No default Fire replaces an explicit source choice.

Existing `feature_choices.choose` optional replay keys are `c5_sear` (Use adds
one common Sear damage roll; Skip still completes Turn), `c5_burst_type` (source
type before any attack/spend; Skip cancels the cast), and `c5_burst_extra` (Use/Skip
after original faces). Root enables actual optional replay for the named casts,
even without another eligible actor, and maps their icons. Answers replay the
same baseline/RNG; stale answers fail and no external write occurs mid-choice.

`GameSession._hurt(..., preserve_turn: bool = False) -> int` gains one additive
keyword. Only actual Sear damage to its own originally failed Turn targets passes
True. The ordinary damage pipeline, defenses, death and concentration consumers
still run. All other damage retains the ordinary Turn-ending behavior.

This releases concrete implementation interfaces, not completed live, visual,
persistence or earned-player gates. Actual changed consumer code needs separate
review, meaningful real-engine checks and exact-commit hosted Verify.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
