"""BM18 exploration healing: Healing Word, Cure Wounds and Potion of Healing.

Spells → Healing Word, Cure Wounds; Equipment → Potion of Healing; Life Domain →
Disciple of Life; Playing the Game → Damage and Healing, rules/SRD_CC_v5.2.pdf
(see NOTICE). Setup that edits HP, slots or stashes directly is SYNTHETIC and
labelled; every heal itself is a real service call or campaign transaction.
"""
import random

import pytest

import gear
from adventure import district_healing as healing
from adventure.campaign_store import CampaignStore
from adventure.district import IntentError
from models import ItemStack, StashItem
from srd.abilities import spellcasting_modifier
from srd.dice import ScriptedRng
from test_bm15_player_integration import player_session
from test_campaign_api import client  # noqa: F401 (fixture)

POTION = StashItem(id='item.potion_healing', name='Potion of Healing', type='consumable')


def party_state(tmp_path):
    return player_session(tmp_path).state


def test_cure_wounds_spends_one_first_level_slot_and_one_round(tmp_path):
    state = party_state(tmp_path)
    ada, dawn = state.party.units['ada'], state.party.units['dawn']
    ada.hp = 2  # SYNTHETIC injury.
    before_slots, before_round = dawn.spell_slots_1, state.elapsed_rounds
    outcome = healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', ScriptedRng([3, 4]))
    expected = min(3 + 4 + spellcasting_modifier(dawn), ada.hp_max - 2)
    assert outcome.healed == expected and ada.hp == 2 + expected
    assert dawn.spell_slots_1 == before_slots - 1
    assert state.elapsed_rounds == before_round + healing.HEAL_ROUNDS == before_round + 1
    assert state.party.records['ada'].hp == ada.hp  # Durable record follows the unit.
    assert outcome.line.startswith('Dawn casts Cure Wounds on Ada: 2d8')


def test_heal_is_capped_at_the_hit_point_maximum(tmp_path):
    state = party_state(tmp_path)
    ada = state.party.units['ada']
    ada.hp = ada.hp_max - 1  # SYNTHETIC injury.
    outcome = healing.heal(state, 'bright', 'dawn', 'healing_word', 'ada', ScriptedRng([4, 4]))
    assert outcome.healed == 1 and ada.hp == ada.hp_max
    assert 'HP restored' in outcome.line


def test_life_domain_adds_two_plus_slot_level_to_slotted_heals_only(tmp_path):
    state = party_state(tmp_path)
    dawn, ada = state.party.units['dawn'], state.party.units['ada']
    dawn.class_level, dawn.subclass = 3, 'life_domain'  # SYNTHETIC level-3 Life cleric.
    ada.hp = 1
    outcome = healing.heal(state, 'bright', 'dawn', 'healing_word', 'ada', ScriptedRng([1, 1]))
    assert outcome.healed == 1 + 1 + spellcasting_modifier(dawn) + 3  # Disciple of Life: 2 + 1.
    ada.hp = 1
    state.party.records['dawn'].stash.append(POTION.model_copy())  # SYNTHETIC potion.
    outcome = healing.heal(state, 'bright', 'dawn', 'potion_healing', 'ada', ScriptedRng([1, 1]))
    assert outcome.healed == 1 + 1 + 2  # A potion is not a spell cast with a slot.


@pytest.mark.parametrize('setup,message', [
    (lambda s: setattr(s.party.units['dawn'], 'spell_slots_1', 0), 'No 1st-level slots remaining.'),
    (lambda s: None, 'That creature is already at full Hit Points.'),
    (lambda s: setattr(s.party.units['dawn'], 'hp', 0), 'Dawn cannot act.'),
    (lambda s: setattr(s.party.units['ada'], 'dead', True), 'Ada is dead.'),
])
def test_refusals_change_nothing(tmp_path, setup, message):
    state = party_state(tmp_path)
    if message != 'That creature is already at full Hit Points.':
        state.party.units['ada'].hp = 1  # SYNTHETIC injury.
    setup(state)
    before = state.model_copy(deep=True)
    assert healing.reason(state, 'bright', 'dawn', 'cure_wounds', 'ada') == message
    with pytest.raises(ValueError, match=message.split('.')[0]):
        healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', random.Random(1))
    assert state == before


def test_second_level_slots_do_not_upcast(tmp_path):
    state = party_state(tmp_path)
    dawn = state.party.units['dawn']
    state.party.units['ada'].hp = 1
    dawn.spell_slots_1, dawn.spell_slots_2, dawn.spell_slots_2_max = 0, 1, 1  # SYNTHETIC.
    assert healing.reason(state, 'bright', 'dawn', 'healing_word', 'ada') == 'No 1st-level slots remaining.'


def test_healing_word_needs_light_or_darkvision_but_touch_does_not(tmp_path):
    state = party_state(tmp_path)
    dawn = state.party.units['dawn']
    state.party.units['ada'].hp = 1
    assert healing.reason(state, 'dark', 'dawn', 'healing_word', 'ada') == \
        'Dawn cannot see well enough here to cast Healing Word.'
    assert healing.reason(state, 'dark', 'dawn', 'cure_wounds', 'ada') is None
    assert healing.reason(state, 'dim', 'dawn', 'healing_word', 'ada') is None
    dawn.darkvision_feet = 60  # SYNTHETIC Darkvision.
    assert healing.reason(state, 'dark', 'dawn', 'healing_word', 'ada') is None
    dawn.darkvision_feet = 0
    record = state.party.records['ember']  # SYNTHETIC lit torch, as in test_district_services.
    record.carried.append(ItemStack(id='torch', name='Torch'))
    gear.normalize(record)
    record.equipped.weapon_sets[0].main_hand = 'torch'
    record.equipped.weapon_sets[0].off_hand = None
    record.light_state = {'lit': 'torch', 'fuel': {'torch': 5}}
    assert healing.reason(state, 'dark', 'dawn', 'healing_word', 'ada') is None
    dawn.conditions.append('blinded')
    assert healing.reason(state, 'bright', 'dawn', 'healing_word', 'ada') is not None


def test_potion_from_a_downed_heroes_stash_wakes_the_drinker_and_is_spent_once(tmp_path):
    state = party_state(tmp_path)
    ada = state.party.units['ada']
    ada.hp, ada.death_failures, ada.conditions = 0, 2, ['prone', 'downed']  # SYNTHETIC dying.
    state.party.records['ada'].stash.append(POTION.model_copy())  # SYNTHETIC potion on Ada.
    assert healing.potion_owner(state, 'shade', 'ada') == 'ada'
    outcome = healing.heal(state, 'bright', 'shade', 'potion_healing', 'ada', ScriptedRng([2, 3]))
    assert outcome.healed == 7 and ada.hp == 7
    assert ada.death_failures == 0 and not ada.stable and 'downed' not in ada.conditions
    assert state.party.records['ada'].stash == []
    assert outcome.line == ('Shade gives Ada a Potion of Healing: 2d4+2 = 2+3+2 = 7 HP '
                            '(7/12 HP). Ada regains consciousness.')
    assert healing.reason(state, 'bright', 'shade', 'potion_healing', 'ada') is not None  # No potion left.


def test_healer_uses_their_own_potion_first_and_may_drink(tmp_path):
    state = party_state(tmp_path)
    for key in ('ada', 'shade'):
        state.party.records[key].stash.append(POTION.model_copy())  # SYNTHETIC potions.
    state.party.units['shade'].hp = 1
    assert healing.potion_owner(state, 'shade', 'shade') == 'shade'
    outcome = healing.heal(state, 'bright', 'shade', 'potion_healing', 'shade', ScriptedRng([1, 1]))
    assert outcome.line.startswith('Shade drinks a Potion of Healing')
    assert [len(state.party.records[k].stash) for k in ('ada', 'shade')] == [1, 0]


def test_projection_lists_only_injured_living_targets_and_conscious_healers(tmp_path):
    state = party_state(tmp_path)
    assert healing.options(state, 'bright') == []
    state.party.units['ada'].hp = 0  # SYNTHETIC: Ada is down and cannot heal anyone.
    state.party.records['ada'].stash.append(POTION.model_copy())
    rows = healing.options(state, 'bright')
    assert {row[2] for row in rows} == {'ada'}
    assert 'ada' not in {row[0] for row in rows}
    assert {(row[0], row[1]) for row in rows} >= {('dawn', 'cure_wounds'), ('dawn', 'healing_word'),
                                                  ('shade', 'potion_healing')}
    state.mode = 'combat'
    assert healing.options(state, 'bright') == []


def test_campaign_heal_commits_once_survives_restart_and_rejects_stale_replay(tmp_path):
    from campaign_packages import registered_districts
    from campaign_player import PlayerCampaignSession, project
    session = player_session(tmp_path)
    session._work.state.party.units['ada'].hp = 3  # SYNTHETIC injury.
    revision = session.state.revision
    control = next(c for c in project(session).services
                   if c.id == 'heal:dawn:cure_wounds:ada')
    assert control.enabled and control.icon == 'cure_wounds'
    assert control.label == 'Cure Wounds — Dawn heals Ada'
    session._work.state.party.units['dawn'].hp = 5  # SYNTHETIC injury.
    assert next(c.label for c in project(session).services
                if c.id == 'heal:dawn:healing_word:dawn') == 'Healing Word — Dawn (self)'
    session._work.state.party.units['dawn'].hp = 10
    session.heal('dawn', 'cure_wounds', 'ada', expected_revision=revision)
    healed = session.state
    assert healed.revision == revision + 1 and healed.party.units['ada'].hp > 3
    assert healed.party.units['dawn'].spell_slots_1 == 1
    messages = [m.text for m in project(session).view.messages]
    assert messages[0].startswith('Dawn casts Cure Wounds on Ada')
    with pytest.raises(IntentError, match='stale_revision'):
        session.heal('dawn', 'cure_wounds', 'ada', expected_revision=revision)
    assert session.state == healed  # No double spend.
    resumed = PlayerCampaignSession.resume(CampaignStore(tmp_path), session.instance_id, session.ir,
                                           catalog=session.catalog, bindings=session.bindings,
                                           districts=registered_districts())
    assert resumed.state.party.units['ada'].hp == healed.party.units['ada'].hp
    assert resumed.state.party.units['dawn'].spell_slots_1 == 1
    assert resumed.state.elapsed_rounds == healed.elapsed_rounds


def test_refused_campaign_heal_keeps_the_revision(tmp_path):
    session = player_session(tmp_path)
    revision = session.state.revision
    with pytest.raises(ValueError, match='full Hit Points'):
        session.heal('dawn', 'cure_wounds', 'ada', expected_revision=revision)
    assert session.state.revision == revision


def test_api_dispatches_heal_and_refuses_before_any_commit(client):
    from test_campaign_api import current, intent, start
    from test_session_runtime import Tab
    tab = Tab(client)
    start(tab)
    before = current(tab)
    assert not any(s['intent']['type'] == 'heal' for s in before['services'])  # Nobody is injured.
    body = {'type': 'heal', 'hero': 'x', 'ability': 'cure_wounds', 'target': 'y'}
    heroes = [row['record']['id'] for row in before['party']]
    cleric = next(row['record']['id'] for row in before['party'] if row['unit']['class_kit'] == 'cleric')
    refused = intent(tab, {**body, 'hero': cleric, 'target': heroes[0]}, status=400)
    assert refused['detail'] == 'That creature is already at full Hit Points.'
    intent(tab, {**body, 'ability': 'lay_on_hands'}, status=422)
    assert current(tab)['revision'] == before['revision']


def test_bm18_release_supersedes_bm17_and_only_adds_the_intent_model():
    import json
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / 'scripts'))
    import check_freeze_release
    folder = root / 'docs/adventures/blackmarsh'
    bm18 = json.loads((folder / 'candidate-contract-v3-bm18-release.json').read_text(encoding='utf-8'))
    bm17 = json.loads((folder / 'candidate-contract-v3-bm17-release.json').read_text(encoding='utf-8'))
    assert bm18['supersedes'].endswith('candidate-contract-v3-bm17-release.json')
    added = {r['path'] for r in bm18['released']} - {r['path'] for r in bm17['released']}
    assert added == {'engine-backend/campaign_api_models.py'}
    target = 'docs/adventures/blackmarsh/candidate-contract-v3-freeze.json'
    latest = [path for path in sorted(folder.glob('*-release.json'))
              if json.loads(path.read_text(encoding='utf-8')).get('freeze') == target][-1]
    assert 'engine-backend/campaign_api_models.py' in check_freeze_release.check(latest)

# --- TKT-61: paid exploration slot (Spellcasting → Using a Higher-Level Spell Slot) ---

def _injured_ada_and_caster(tmp_path, *, slots=None, hp=1, hp_max=300):
    state = party_state(tmp_path)
    ada, dawn = state.party.units['ada'], state.party.units['dawn']
    ada.hp_max, ada.hp = hp_max, hp  # SYNTHETIC injury and roomy maximum.
    for rank, count in (slots or {}).items():  # SYNTHETIC slots.
        setattr(dawn, f'spell_slots_{rank}', count)
        setattr(dawn, f'spell_slots_{rank}_max', max(count, getattr(dawn, f'spell_slots_{rank}_max', 0)))
    return state, ada, dawn


@pytest.mark.parametrize('ability,die', [('cure_wounds', 8), ('healing_word', 4)])
@pytest.mark.parametrize('rank', [1, 2, 6])
def test_paid_rank_rolls_two_dice_per_rank_with_modifier_and_one_round(tmp_path, ability, die, rank):
    # Cure Wounds: 2d8 +2d8 per level above 1; Healing Word: 2d4 +2d4 per level above 1.
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={1: 2, 2: 1, 6: 1})
    before = {r: getattr(dawn, f'spell_slots_{r}') for r in (1, 2, 3, 4, 5, 6)}
    round_before, record_hp = state.elapsed_rounds, state.party.records['ada'].hp
    outcome = healing.heal(state, 'bright', 'dawn', ability, 'ada', ScriptedRng([die] * (2 * rank)),
                           slot_level=rank)
    expected = 2 * rank * die + spellcasting_modifier(dawn, ability)
    assert outcome.healed == expected and ada.hp == 1 + expected
    after = {r: getattr(dawn, f'spell_slots_{r}') for r in (1, 2, 3, 4, 5, 6)}
    assert after == {**before, rank: before[rank] - 1}  # Only the chosen slot is spent.
    assert state.elapsed_rounds == round_before + 1
    assert f'{2 * rank}d{die}' in outcome.line
    assert ('using a level' in outcome.line) == (rank > 1)


def test_paid_rank_heal_is_capped_and_wakes_a_dying_hero(tmp_path):
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={2: 1}, hp=0, hp_max=9)
    ada.death_failures, ada.conditions = 2, ['prone', 'downed']  # SYNTHETIC dying.
    outcome = healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', ScriptedRng([8, 8, 8, 8]),
                           slot_level=2)
    assert outcome.healed == 9 and ada.hp == ada.hp_max == 9  # Capped, not 32+.
    assert ada.death_failures == 0 and 'downed' not in ada.conditions
    assert 'regains consciousness' in outcome.line
    assert state.party.records['ada'].hp == 9


def test_explicit_paid_cast_spends_only_that_slot_even_with_a_free_use(tmp_path):
    from models import MagicInitiateGrant
    from srd.magic_initiate import free_use_key, set_grants
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={1: 2, 2: 1})
    set_grants(dawn, [MagicInitiateGrant(spell_list='cleric', ability='wisdom',
                                         cantrips=['guidance', 'sacred_flame'],
                                         level_1_spell='cure_wounds')])  # SYNTHETIC grant.
    key = free_use_key('cleric')
    dawn.feature_uses[key] = 1
    healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', ScriptedRng([1, 1]), slot_level=1)
    assert (dawn.spell_slots_1, dawn.feature_uses[key]) == (1, 1)  # Slot paid; free use kept.
    healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', ScriptedRng([1, 1, 1, 1]), slot_level=2)
    assert (dawn.spell_slots_1, dawn.spell_slots_2, dawn.feature_uses[key]) == (1, 0, 1)
    # An omitted slot keeps the legacy behaviour: the free use goes first, with no slot spent.
    healing.heal(state, 'bright', 'dawn', 'cure_wounds', 'ada', ScriptedRng([1, 1]))
    assert (dawn.spell_slots_1, dawn.feature_uses[key]) == (1, 0)


def test_disciple_of_life_adds_two_plus_the_paid_rank_only_for_slotted_casts(tmp_path):
    from models import MagicInitiateGrant
    from srd.magic_initiate import free_use_key, set_grants
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={1: 2, 3: 1})
    dawn.class_level, dawn.subclass = 3, 'life_domain'  # SYNTHETIC level-3 Life cleric.
    mod = spellcasting_modifier(dawn, 'healing_word')
    out = healing.heal(state, 'bright', 'dawn', 'healing_word', 'ada', ScriptedRng([1] * 6), slot_level=3)
    assert out.healed == 6 + mod + 5  # 6d4 at rank 3, Disciple of Life 2 + 3.
    set_grants(dawn, [MagicInitiateGrant(spell_list='cleric', ability='wisdom',
                                         cantrips=['guidance', 'sacred_flame'],
                                         level_1_spell='healing_word')])  # SYNTHETIC grant.
    dawn.feature_uses[free_use_key('cleric')] = 1
    ada.hp = 1
    free = healing.heal(state, 'bright', 'dawn', 'healing_word', 'ada', ScriptedRng([1, 1]))
    assert free.healed == 2 + mod  # A free cast has no slot, so no Disciple of Life.
    ada.hp = 1
    paid = healing.heal(state, 'bright', 'dawn', 'healing_word', 'ada', ScriptedRng([1, 1]), slot_level=1)
    assert paid.healed == 2 + mod + 3  # Explicit paid rank 1 is slotted even with a free use.


def test_potions_and_free_casts_stay_separate_from_paid_slots(tmp_path):
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={1: 2, 2: 1})
    state.party.records['dawn'].stash.append(POTION.model_copy())  # SYNTHETIC potion.
    assert healing.reason(state, 'bright', 'dawn', 'potion_healing', 'ada', 1) == \
        'A Potion of Healing is not cast with a spell slot.'
    before = state.model_copy(deep=True)
    with pytest.raises(ValueError, match='not cast with a spell slot'):
        healing.heal(state, 'bright', 'dawn', 'potion_healing', 'ada', random.Random(1), slot_level=1)
    assert state == before
    out = healing.heal(state, 'bright', 'dawn', 'potion_healing', 'ada', ScriptedRng([1, 1]))
    assert out.healed == 4 and (dawn.spell_slots_1, dawn.spell_slots_2) == (2, 1)


@pytest.mark.parametrize('ability,lighting,slot,setup,message', [
    ('cure_wounds', 'bright', 3, lambda s: None, 'Need a 3rd-level slot.'),
    ('cure_wounds', 'bright', 0, lambda s: None, 'Choose a represented spell slot level from 1 to 9.'),
    ('cure_wounds', 'bright', 10, lambda s: None, 'Choose a represented spell slot level from 1 to 9.'),
    ('cure_wounds', 'bright', True, lambda s: None, 'Choose a represented spell slot level from 1 to 9.'),
    ('cure_wounds', 'bright', 2, lambda s: setattr(s.party.units['ada'], 'hp', s.party.units['ada'].hp_max),
     'That creature is already at full Hit Points.'),
    ('cure_wounds', 'bright', 2, lambda s: setattr(s.party.units['ada'], 'dead', True), 'Ada is dead.'),
    ('cure_wounds', 'bright', 2, lambda s: s.party.units['ada'].conditions.append('healing_blocked'),
     'Chill Touch prevents regaining Hit Points.'),
    ('healing_word', 'dark', 2, lambda s: None, 'Dawn cannot see well enough here to cast Healing Word.'),
])
def test_unavailable_paid_ranks_and_blocked_targets_reject_before_any_change(
        tmp_path, ability, lighting, slot, setup, message):
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={1: 2, 2: 1, 3: 0})
    setup(state)
    before = state.model_copy(deep=True)
    assert healing.reason(state, lighting, 'dawn', ability, 'ada', slot) == message
    rng = ScriptedRng([])  # Any die roll would exhaust it and fail loudly.
    with pytest.raises(ValueError, match=message.rstrip('.')):
        healing.heal(state, lighting, 'dawn', ability, 'ada', rng, slot_level=slot)
    assert state == before  # No slots, HP or clock moved.


def test_cure_wounds_keeps_touch_at_paid_ranks_in_the_dark(tmp_path):
    state, ada, dawn = _injured_ada_and_caster(tmp_path, slots={2: 1})
    assert healing.reason(state, 'dark', 'dawn', 'cure_wounds', 'ada', 2) is None
    out = healing.heal(state, 'dark', 'dawn', 'cure_wounds', 'ada', ScriptedRng([3, 3, 3, 3]), slot_level=2)
    assert out.healed == 12 + spellcasting_modifier(dawn, 'cure_wounds')


def test_district_session_heal_forwards_the_paid_rank(tmp_path):
    session = player_session(tmp_path)
    work = session._work.state
    work.party.units['ada'].hp = 1  # SYNTHETIC injury.
    dawn = work.party.units['dawn']
    dawn.spell_slots_2, dawn.spell_slots_2_max = 1, 1  # SYNTHETIC second-level slot.
    revision = session.state.revision
    session.heal('dawn', 'cure_wounds', 'ada', expected_revision=revision, slot_level=2)
    assert session.state.party.units['dawn'].spell_slots_2 == 0
    assert session.state.party.units['dawn'].spell_slots_1 == 2


# --- TKT-62: expose legal healing ranks through the campaign API ---

def test_tkt62_free_cast_and_paid_ranks_projected_distinctly(tmp_path):
    """Spellcasting → Using a Higher-Level Spell Slot, rules/SRD_CC_v5.2.pdf p. 104."""
    from campaign_player import project
    from models import MagicInitiateGrant
    from srd.magic_initiate import free_use_key, set_grants

    session = player_session(tmp_path)
    state = session._work.state
    ada, dawn = state.party.units['ada'], state.party.units['dawn']
    ada.hp = 1  # SYNTHETIC injury.
    dawn.spell_slots_1, dawn.spell_slots_1_max = 1, 2
    dawn.spell_slots_2, dawn.spell_slots_2_max = 1, 1
    set_grants(dawn, [MagicInitiateGrant(spell_list='cleric', ability='wisdom',
                                         cantrips=['guidance', 'sacred_flame'],
                                         level_1_spell='cure_wounds')])
    dawn.feature_uses[free_use_key('cleric')] = 1

    cw_rows = [s for s in project(session).services
               if s.intent.type == 'heal' and s.intent.hero == 'dawn'
               and s.intent.ability == 'cure_wounds' and s.intent.target == 'ada']
    assert len(cw_rows) == 3
    assert len({r.id for r in cw_rows}) == 3
    assert [r.id for r in cw_rows] == [
        'heal:dawn:cure_wounds:ada:free',
        'heal:dawn:cure_wounds:ada:slot1',
        'heal:dawn:cure_wounds:ada:slot2',
    ]
    assert [r.intent.slot_level for r in cw_rows] == [None, 1, 2]
    assert '(Free cast)' in cw_rows[0].label
    assert '(Level 1 slot)' in cw_rows[1].label
    assert '(Level 2 slot)' in cw_rows[2].label
    assert all(r.enabled for r in cw_rows)

    # Exhaust all slots and free cast -> single refused row with reason.
    dawn.spell_slots_1 = dawn.spell_slots_2 = 0
    dawn.feature_uses[free_use_key('cleric')] = 0
    refused = [s for s in project(session).services
               if s.intent.type == 'heal' and s.intent.hero == 'dawn'
               and s.intent.ability == 'cure_wounds' and s.intent.target == 'ada']
    assert len(refused) == 1 and not refused[0].enabled
    assert refused[0].reason == 'No 1st-level slots remaining.'


def _mutate_durable_campaign(cid: str, mutate) -> None:
    import campaign_api
    import campaign_packages
    from campaign_player import PlayerCampaignSession
    ir, catalog, bindings, _ = campaign_packages.package()
    session = PlayerCampaignSession.resume(
        campaign_api.store(), cid, ir, catalog=catalog, bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )
    session._transaction(session.state.revision, mutate)


def test_tkt62_higher_slot_projection_api_roundtrip_legacy_and_reload(client):
    """TKT-62 AC1 & AC2: exhausted L1 slots still project usable higher slots, commit, and survive reload."""
    from test_campaign_api import current, intent, start
    from test_session_runtime import Tab

    tab = Tab(client)
    started = start(tab)
    cid = started['id']
    cleric_id = next(p['record']['id'] for p in started['party'] if p['unit']['class_kit'] == 'cleric')
    target_id = next(p['record']['id'] for p in started['party'] if p['record']['id'] != cleric_id)

    def _seed(work):
        cleric = work.state.party.units[cleric_id]
        target = work.state.party.units[target_id]
        rec = work.state.party.records[target_id]
        target.hp_max = rec.hp_max = 60
        target.hp = rec.hp = 1  # SYNTHETIC injury.
        cleric.spell_slots_1, cleric.spell_slots_1_max = 0, 2
        cleric.spell_slots_2, cleric.spell_slots_2_max = 1, 1
        cleric.spell_slots_3, cleric.spell_slots_3_max = 1, 1

    _mutate_durable_campaign(cid, _seed)
    assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    view = current(tab)
    heal_services = [s for s in view['services'] if s['intent']['type'] == 'heal']
    ids = [s['id'] for s in heal_services]
    assert len(ids) == len(set(ids))  # Every heal row has a unique ID.

    # Exhausted L1 slots -> L2 and L3 rows are enabled for both Cure Wounds and Healing Word.
    cw_l2 = next(s for s in heal_services if s['id'] == f'heal:{cleric_id}:cure_wounds:{target_id}:slot2')
    hw_l3 = next(s for s in heal_services if s['id'] == f'heal:{cleric_id}:healing_word:{target_id}:slot3')
    assert cw_l2['enabled'] and cw_l2['intent']['slot_level'] == 2 and '(Level 2 slot)' in cw_l2['label']
    assert hw_l3['enabled'] and hw_l3['intent']['slot_level'] == 3 and '(Level 3 slot)' in hw_l3['label']

    round_before = view['view']['elapsed_rounds']
    # Round-trip projected Level 2 Cure Wounds intent directly through the API.
    committed = intent(tab, cw_l2['intent'])
    assert committed['view']['elapsed_rounds'] == round_before + 1
    assert any('Cure Wounds' in m['text'] and 'using a level 2 slot' in m['text']
               for m in committed['view']['messages'])
    cleric_after = next(p['unit'] for p in committed['party'] if p['record']['id'] == cleric_id)
    target_after = next(p['unit'] for p in committed['party'] if p['record']['id'] == target_id)
    assert cleric_after['spell_slots_1'] == 0
    assert cleric_after['spell_slots_2'] == 0
    assert cleric_after['spell_slots_3'] == 1
    assert target_after['hp'] > 1

    # Reload campaign in a fresh client session from durable storage and verify slot pool, HP and clock match.
    tab_reloaded = Tab(client)
    reloaded = tab_reloaded.post(f"/campaigns/{cid}/resume", {})
    assert reloaded.status_code == 200
    reloaded_data = reloaded.json()
    cleric_rel = next(p['unit'] for p in reloaded_data['party'] if p['record']['id'] == cleric_id)
    target_rel = next(p['unit'] for p in reloaded_data['party'] if p['record']['id'] == target_id)
    assert cleric_rel['spell_slots_1'] == 0
    assert cleric_rel['spell_slots_2'] == 0
    assert cleric_rel['spell_slots_3'] == 1
    assert target_rel['hp'] == target_after['hp']
    assert reloaded_data['view']['elapsed_rounds'] == round_before + 1

    # Legacy request omitting slot_level still parses and spends a 1st-level slot when available.
    def _restore_l1(work):
        work.state.party.units[cleric_id].spell_slots_1 = 1
        work.state.party.units[target_id].hp = 1
        work.state.party.records[target_id].hp = 1

    _mutate_durable_campaign(cid, _restore_l1)
    assert tab_reloaded.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    legacy_after = intent(tab_reloaded, {'type': 'heal', 'hero': cleric_id, 'ability': 'healing_word', 'target': target_id})
    cleric_legacy = next(p['unit'] for p in legacy_after['party'] if p['record']['id'] == cleric_id)
    assert cleric_legacy['spell_slots_1'] == 0
    assert cleric_legacy['spell_slots_3'] == 1


def test_tkt62_api_rejects_forged_rank_potion_rank_stale_revision_and_stale_target(client):
    """TKT-62 AC2: forged rank, potion+rank, repeated revision, and stale target reject without spending."""
    from test_campaign_api import current, intent, start
    from test_session_runtime import Tab

    tab = Tab(client)
    started = start(tab)
    cid = started['id']
    cleric_id = next(p['record']['id'] for p in started['party'] if p['unit']['class_kit'] == 'cleric')
    target_id = next(p['record']['id'] for p in started['party'] if p['record']['id'] != cleric_id)

    def _seed(work):
        cleric = work.state.party.units[cleric_id]
        target = work.state.party.units[target_id]
        target.hp = work.state.party.records[target_id].hp = 1
        cleric.spell_slots_1, cleric.spell_slots_1_max = 1, 2
        cleric.spell_slots_2, cleric.spell_slots_2_max = 1, 1
        work.state.party.records[cleric_id].stash.append(POTION.model_copy())

    _mutate_durable_campaign(cid, _seed)
    assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    before = current(tab)
    rev = before['revision']

    # Forged ranks fail strict Pydantic validation (422).
    for bad_rank in (0, 10, -1, '2', True, 1.5):
        intent(tab, {'type': 'heal', 'hero': cleric_id, 'ability': 'cure_wounds',
                     'target': target_id, 'slot_level': bad_rank}, status=422)

    # Unavailable rank fails domain check (400) without spending.
    unavail = intent(tab, {'type': 'heal', 'hero': cleric_id, 'ability': 'cure_wounds',
                           'target': target_id, 'slot_level': 4}, status=400)
    assert '4th-level' in unavail['detail']

    # Potion with a rank fails domain check (400) without spending potion or slots.
    pot_err = intent(tab, {'type': 'heal', 'hero': cleric_id, 'ability': 'potion_healing',
                           'target': target_id, 'slot_level': 2}, status=400)
    assert 'Potion of Healing' in pot_err['detail']

    # Unknown / stale target fails (400) without spending.
    intent(tab, {'type': 'heal', 'hero': cleric_id, 'ability': 'cure_wounds',
                 'target': 'nonexistent-hero', 'slot_level': 2}, status=400)

    mid = current(tab)
    assert mid['revision'] == rev
    cleric_mid = next(p for p in mid['party'] if p['record']['id'] == cleric_id)
    assert cleric_mid['unit']['spell_slots_1'] == 1 and cleric_mid['unit']['spell_slots_2'] == 1
    assert len(cleric_mid['record']['stash']) == 1

    # Commit one valid Level 2 heal, then replay the same revision -> 409 stale_revision without double spend.
    valid = {'type': 'heal', 'hero': cleric_id, 'ability': 'cure_wounds', 'target': target_id, 'slot_level': 2}
    res_ok = tab.post(f"/campaigns/{cid}/intent",
                      {'revision': rev, 'intent': valid})
    assert res_ok.status_code == 200
    assert res_ok.json()['revision'] == rev + 1

    res_stale = tab.post(f"/campaigns/{cid}/intent",
                         {'revision': rev, 'intent': valid})
    assert res_stale.status_code == 409

    # Target healed to full HP -> stale target rejected (400) without spending L1 slot.
    def _top_off(work):
        t = work.state.party.units[target_id]
        t.hp = work.state.party.records[target_id].hp = t.hp_max

    _mutate_durable_campaign(cid, _top_off)
    assert tab.post(f"/campaigns/{cid}/resume", {}).status_code == 200
    full_err = intent(tab, {'type': 'heal', 'hero': cleric_id, 'ability': 'cure_wounds',
                            'target': target_id, 'slot_level': 1}, status=400)
    assert 'full Hit Points' in full_err['detail']
    after_full = current(tab)
    cleric_final = next(p['unit'] for p in after_full['party'] if p['record']['id'] == cleric_id)
    assert cleric_final['spell_slots_1'] == 1
    assert cleric_final['spell_slots_2'] == 0
