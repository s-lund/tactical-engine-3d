"""Classes → Fighter → Champion, rules/SRD_CC_v5.2.pdf. See NOTICE.

Improved Critical and Remarkable Athlete. Initiative and the optional critical
movement consumer are implemented by game_initiative.py / game_decisions.py.
"""
from srd.classes import kit_of_kind


def is_champion(actor) -> bool:
    kit = getattr(actor, 'class_kit', '') or getattr(actor, 'class_id', '')
    return (kit_of_kind(getattr(actor, 'kind', ''), kit) == 'fighter'
            and getattr(actor, 'class_level', 1) >= 3
            and getattr(actor, 'subclass', '') == 'champion')


def critical_threshold(actor, attack_kind: str) -> int:
    return 19 if is_champion(actor) and attack_kind in {'melee', 'ranged_weapon'} else 20
