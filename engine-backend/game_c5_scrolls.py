"""Combat mixin for reading carried Spell Scrolls (SRD 5.2 pp. 241–242).

Canonical source: Magic Items → Spell Scroll, rules/SRD_CC_v5.2.pdf pp. 241–242;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from models import DecisionOption, GameState, Unit
from srd.abilities import ABILITIES, get_ability
from srd.c5_scrolls import (
    consume_unit_scroll,
    resolve_scroll_cast_check,
    scroll_cast_eligibility,
    scroll_stats,
    unit_scrolls,
)
from srd.dice import Dice

if TYPE_CHECKING:
    from game import GameSession


class _ScrollFizzled(Exception):
    """Internal control-flow signal: a higher-level Spell Scroll check failed."""


class C5ScrollMixin:
    """Allows reading eligible carried Spell Scrolls in combat without spending a spell slot."""

    def _resolve_cast_scroll(self: GameSession, caster: Unit) -> GameState:
        scrolls = unit_scrolls(caster)
        if not scrolls:
            raise ValueError("No Spell Scrolls carried.")
        options: list[DecisionOption] = []
        for sid, qty in sorted(scrolls.items()):
            ok, _reason, needs_check = scroll_cast_eligibility(caster, sid)
            ab = ABILITIES.get(sid)
            if not ok or ab is None or ab.disabled_reason or ab.cost == "reaction":
                continue
            lvl, _rarity, dc, atk = scroll_stats(sid)
            if ab.cost == "action" and not caster.action_available:
                continue
            if ab.cost == "bonus" and not caster.bonus_available:
                continue
            check_note = f", check DC {10 + lvl}" if needs_check else ""
            qty_note = f" ×{qty}" if qty > 1 else ""
            options.append(
                DecisionOption(
                    id=sid,
                    label=f"{ab.label}{qty_note} (L{lvl}, DC {dc} / +{atk}{check_note})",
                )
            )
        if not options:
            raise ValueError("No eligible Spell Scrolls can be cast right now.")
        self._offer_decision(
            caster,
            "Cast Spell Scroll",
            f"Choose a carried Spell Scroll for {caster.name} to read (consumes scroll, no slot spent):",
            kind="cast_scroll_pick",
            options=options,
            data={},
        )
        return self.to_state()

    def _decide_cast_scroll_pick(self: GameSession, caster: Unit, option, data, action) -> GameState:
        self.pending_decision = None
        self._decision_data = {}
        if option.id == "skip":
            return self.to_state()
        sid = option.id
        scrolls = unit_scrolls(caster)
        if scrolls.get(sid, 0) <= 0:
            raise ValueError("That Spell Scroll is no longer carried.")
        ok, reason, needs_check = scroll_cast_eligibility(caster, sid)
        if not ok:
            raise ValueError(reason or "Cannot read this scroll.")
        ab = get_ability(sid)
        lvl, _rarity, dc, atk = scroll_stats(sid)

        # Store active scroll state so targeting, slot bypass, and DC/attack bonus use scroll rules.
        caster.spell_modifiers["active_scroll"] = {
            "spell_id": sid,
            "level": lvl,
            "dc": dc,
            "attack_bonus": atk,
            "needs_check": needs_check,
            "temporary_grant": sid not in caster.granted_abilities,
        }
        if sid not in caster.granted_abilities:
            caster.granted_abilities = [*caster.granted_abilities, sid]

        # Self-targeted scrolls resolve immediately; targeted/area scrolls arm cleanly for player aiming!
        if ab.target_filter == "self":
            from models import CastAction
            return self._cast(CastAction(unit_id=caster.id, ability_id=sid))

        self.armed_action_id = sid
        self.selected_target_ids = []
        self.cast_slot_level = lvl
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} unfurls Spell Scroll ({ab.label}) — choose a target (Cancel keeps the scroll).",
        )
        return self.to_state()

    def _clear_active_scroll(self: GameSession, caster: Unit) -> None:
        """Clean up an unspent armed scroll if cancelled or finished."""
        meta = caster.spell_modifiers.pop("active_scroll", None)
        if isinstance(meta, dict) and meta.get("temporary_grant"):
            sid = str(meta.get("spell_id", ""))
            if sid:
                caster.granted_abilities = [a for a in caster.granted_abilities if a != sid]

    def _consume_active_scroll_if_matching(
        self: GameSession,
        caster: Unit,
        ability,
        *,
        action_already_spent: bool = False,
    ) -> tuple[bool, bool]:
        """If `ability` is being cast from `active_scroll`, consume scroll & run check if needed.

        Returns (was_scroll, cast_succeeded). If cast_succeeded is False, the higher-level
        scroll fizzled (scroll destroyed, action spent, spell does not take effect).
        """
        meta = caster.spell_modifiers.get("active_scroll")
        if not isinstance(meta, dict) or meta.get("spell_id") != ability.id:
            return False, True
        sid = str(meta["spell_id"])
        needs_check = bool(meta.get("needs_check"))
        if not consume_unit_scroll(caster, sid):
            self._clear_active_scroll(caster)
            raise ValueError("Spell Scroll is no longer carried.")
        if needs_check:
            ok, total, dc = resolve_scroll_cast_check(caster, sid, Dice(self.rng))
            if not ok:
                if not action_already_spent:
                    if ability.cost == "action":
                        self._consume_action(caster, magic=True)
                    elif ability.cost == "bonus" and caster.bonus_available:
                        caster.bonus_available = False
                self._clear_active_scroll(caster)
                self._push_log(
                    "check",
                    actor=caster.name,
                    text=f"{caster.name} fails the Spell Scroll check for {ability.label} ({total} vs DC {dc}); the scroll crumbles to dust!",
                )
                return True, False
            self._push_log(
                "check",
                actor=caster.name,
                text=f"{caster.name} succeeds on the Spell Scroll check for {ability.label} ({total} vs DC {dc})!",
            )
        return True, True

    def _commit_scroll_if_active(self: GameSession, caster: Unit, ability) -> bool:
        """Consume matching active scroll during cast spend; raises _ScrollFizzled on check fail."""
        was_scroll, ok = self._consume_active_scroll_if_matching(
            caster, ability, action_already_spent=True
        )
        if not was_scroll:
            return False
        if not ok:
            self._disarm()
            raise _ScrollFizzled()
        # Keep active_scroll metadata alive until cast completes (for DC/attack bonus lookup),
        # marking it consumed so cleanup removes it after resolution.
        meta = caster.spell_modifiers.get("active_scroll")
        if isinstance(meta, dict):
            meta["consumed"] = True
        return True
