"""Real level-up, combat and exploration journeys for the spell closeouts (TKT-114, TKT-115)."""
from __future__ import annotations

import random
from functools import lru_cache

from adventure.world import WorldSession
from models import (
    CastAction, CharacterDraft, ConfirmDeploymentAction, DecideAction, InitiativeOrderAction,
    LevelUpAction, MovePlayback, SelectAction, SettleCombatAction, SettleMoveAction, WorldSnapshot,
)
from srd.character import finalize_character
from srd.spell_access import always_prepared

# Fixed, because unit ids order the roster and so decide which roll lands on whom.
CASTER_ID = "00000000-0000-4000-8000-000000000001"
ALLY_ID = "00000000-0000-4000-8000-000000000002"

FULL_CASTERS = ("wizard", "druid", "cleric", "bard", "sorcerer", "warlock")


class FixedRandom(random.Random):
    """Middling damage; every d20 shows `d20`, so by default hostile saves fail."""

    def __init__(self, d20: int = 1) -> None:
        super().__init__(0)
        self.d20 = d20

    def __reduce__(self):
        # Answering a prompt replays from a deep copy; Random's own copy would forget `d20`.
        return type(self), (self.d20,), self.getstate()

    def randint(self, low, high):
        return self.d20 if high == 20 else (low + high) // 2


def advancement(world, unit_id):
    return next(view for view in world.to_state().advancement if view.unit_id == unit_id)


def level_choices(view):
    return {c.id: list(c.recommended) for c in view.choices if not c.optional and not c.requires_option}


def select_spell(view, old, kit, spell):
    """The recommended level-up selection with `spell` swapped in through a legal choice."""
    selection = view.spells.recommended.model_copy(deep=True)
    # A Land druid's chosen land grants its spells outside the preparation limit.
    if spell in always_prepared(kit, view.target_level, selection.land):
        return selection
    if kit == "wizard" and spell not in selection.spellbook + selection.savant:
        learned = [x for x in selection.spellbook if x not in old.spellbook][-1]
        selection.spellbook[selection.spellbook.index(learned)] = spell
        if learned in selection.prepared:
            selection.prepared[selection.prepared.index(learned)] = spell
    if spell not in selection.prepared:
        fresh = [x for x in selection.prepared if x not in old.prepared]
        selection.prepared[selection.prepared.index((fresh or selection.prepared)[-1])] = spell
    return selection


def _level_up(world, unit_id, level, kit="", spell=None):
    view = advancement(world, unit_id)
    assert view.can_confirm and view.target_level == level, (view.reason, view.target_level, level)
    selection = None
    if view.spells is not None:
        old = world._resource_units()[unit_id].spell_selection
        selection = (select_spell(view, old, kit, spell) if spell
                     else view.spells.recommended.model_copy(deep=True))
    world.apply(LevelUpAction(unit_id=unit_id, target_level=level, revision=view.revision,
                              selection=selection, choices=level_choices(view)))


def restore(blob, caster, ally):
    return WorldSession(party=[caster.model_copy(deep=True), ally.model_copy(deep=True)],
                        snapshot=WorldSnapshot.model_validate_json(blob))


def save(world):
    return world.snapshot().model_dump_json(), *(slot.record.model_copy(deep=True) for slot in world.party_slots)


@lru_cache(maxsize=None)
def _recommended(kit, level):
    """A caster and an ally raised to `level` with every recommended choice."""
    if level > 1:
        blob, caster, ally = _recommended(kit, level - 1)
        world = restore(blob, caster, ally)
        world.party_level = level
        _level_up(world, caster.id, level)
        _level_up(world, ally.id, level)
        return save(world)
    caster = finalize_character(CharacterDraft(
        name="Caster", species_id="human", background_id="criminal", class_id=kit,
        divine_order="thaumaturge" if kit == "cleric" else "",
        primal_order="magician" if kit == "druid" else ""), character_id=CASTER_ID)
    ally = finalize_character(CharacterDraft(
        name="Ally", species_id="human", background_id="soldier", class_id="fighter"),
        character_id=ALLY_ID)
    return save(WorldSession(party=[caster, ally]))


def recommended_world(kit, level):
    blob, caster, ally = _recommended(kit, level)
    return restore(blob, caster, ally), caster.id, ally.id


def level_six_world(kit):
    return recommended_world(kit, 6)


@lru_cache(maxsize=None)
def _learned(kit, spell, level, learn_at):
    if level == learn_at:
        world, caster_id, ally_id = recommended_world(kit, level - 1)
    else:
        blob, caster, ally = _learned(kit, spell, level - 1, learn_at)
        world, caster_id, ally_id = restore(blob, caster, ally), caster.id, ally.id
    world.party_level = level
    _level_up(world, caster_id, level, kit, spell)
    _level_up(world, ally_id, level)
    return save(world)


def learned_world(kit, spell, level=7, learn_at=7):
    """A world whose caster picked `spell` in the level `learn_at` level-up."""
    blob, caster, ally = _learned(kit, spell, level, learn_at)
    return restore(blob, caster, ally), caster.id, ally.id


def step(world, state, answers=(), prompts=None):
    """Answer one prompt (preferring `answers`) or settle one playback, as the client does."""
    decision = state.pending_decision
    if decision is not None:
        options = [o for o in decision.options if getattr(o, "enabled", True)]
        pick = next((o for o in options if o.id in answers), options[0])
        if prompts is not None:
            prompts.append((decision.label, pick.id))
        return world.apply(DecideAction(decision_id=decision.id, option_id=pick.id))
    if state.initiative_ties:
        return world.apply(InitiativeOrderAction(unit_ids=list(state.initiative_ties[0])))
    return world.apply(
        SettleMoveAction() if isinstance(state.playback, MovePlayback) else SettleCombatAction())


def drain(world, state, answers=()):
    prompts = []
    for _ in range(30):
        if state.pending_decision is None and not state.initiative_ties and state.playback is None:
            return state, prompts
        state = step(world, state, answers, prompts)
    raise AssertionError(f"prompts never settled: {prompts[-3:]}")


def enter_fight(world, caster_id, *, foe_hp=200, d20=1):
    # Initiative and the enemies' opening moves roll before the caster's turn.
    world.game.rng = random.Random(0)
    world.do("travel:loc.grain_store")
    state = world.to_state()
    assert state.mode == "combat"
    if state.deployment_pending:
        state = world.apply(ConfirmDeploymentAction())
    drain(world, state)
    game = world.game
    game.rng = FixedRandom(d20)
    start_turn(world, caster_id)
    for foe in foes(world):
        foe.hp = foe.hp_max = foe_hp
    game._refresh_visibility()
    return world.apply(SelectAction(unit_id=caster_id))


def start_turn(world, caster_id):
    game = world.game
    caster = game.units[caster_id]
    game.initiative_order = [caster_id, *(i for i in game.initiative_order if i != caster_id)]
    game.initiative_index = 0
    game.active_unit_id = game.selected_unit_id = caster_id
    game.active_side = "player"
    caster.action_available = caster.bonus_available = True
    game._recompute_reachable(caster)
    return caster


def foes(world):
    return [u for u in world.game.units.values() if u.controller == "ai" and not u.dead]


def cast(world, caster_id, spell, slot, *, targets=None, answers=()):
    """Arm, aim or pick targets from what the server offers, confirm, and settle."""
    pool = f"spell_slots_{slot}"
    before = getattr(world.game.units[caster_id], pool)

    def waiting(state):
        return getattr(world.game.units[caster_id], pool) == before and state.pending_decision is None

    def intent(**fields):
        return world.apply(CastAction(unit_id=caster_id, ability_id=spell, slot_level=slot, **fields))

    state = intent()
    if waiting(state):
        if state.area_aim_tiles:
            spots = [(u.position.x, u.position.y) for u in foes(world)]
            aim = min(state.area_aim_tiles,
                      key=lambda p: min(abs(p.x - x) + abs(p.y - y) for x, y in spots))
            state = intent(target=aim)
            if waiting(state):
                state = intent(target=aim, confirm=True)
        else:
            legal = [row.unit_id for row in state.attackable_unit_ids]
            picks = targets or legal[:1] or [caster_id]
            for pick in picks:
                state = intent(target_id=pick)
            if waiting(state):
                state = intent(confirm=True)
    return drain(world, state, answers)
