"""Spell Descriptions -> Planar Ally, rules/SRD_CC_v5.2.pdf p. 152."""
from game_ability_dispatch import ResolverEntry
from srd.spells_l4_l6.planar_ally import SPELL_ID


def reject_combat_cast(session, caster, ability, targets, *, aim=None):
    """Keep direct registry dispatch consistent with the disabled combat action."""
    raise ValueError(ability.disabled_reason)


RESOLVERS = (
    ResolverEntry(name=f"c5_l4_l6:{SPELL_ID}", phase="mixin", order=220,
                  match=lambda ability: ability.id == SPELL_ID, resolve=reject_combat_cast,
                  group="c5_l4_l6", catalog_ids=(SPELL_ID,)),
)
