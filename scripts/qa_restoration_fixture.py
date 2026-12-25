"""Disposable rest-control setup; never imported by production main:app.

Sorcerous Restoration p66, rules/SRD_CC_v5.2.pdf; NOTICE. Synthetic L5 and
spent points are diagnostic inputs. Rest time and choices remain actual UI work.
"""
import random


def seed(missing):
    from adventure import district_state as d
    from campaign_api import store, activate
    from campaign_packages import package, registered_districts
    from campaign_player import PlayerCampaignSession, project
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    assert type(missing) is int and missing in (1, 2, 5)
    record = finalize_character(CharacterDraft(name='Ember', species_id='human',
        background_id='sage', class_id='sorcerer'))
    record.class_level, record.xp = 5, 6500
    record.subclass, record.draconic_hp_levels = 'draconic_sorcery', 5
    unit = unit_from_character(record, (0, 0), 'N', unit_id=record.id)
    record.hp, record.hp_max = unit.hp, unit.hp_max
    unit.feature_uses['sorcery_points'] = 5 - missing
    unit.spell_slots_3 = 0
    ir, catalog, bindings, _ = package()
    session = PlayerCampaignSession.create(store(), ir,
        d.Party(records={record.id: record}, units={unit.id: unit}, currency_gp=record.gold_gp),
        catalog=catalog, bindings=bindings, districts=registered_districts(),
        party_name='Disposable Restoration controls', rng=random.Random(7))
    activate(session)
    return project(session)
