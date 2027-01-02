"""Combat runtime mixin for SRD 5.2 Epic Boon Feats (Level 19+).

Canonical source: Feats → Epic Boon Feats (p. 88), Rules Glossary →
Teleportation (p. 190), Invisible (p. 184), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE.

Owns:
- Boon of Dimensional Travel (`Blink Steps`): auto-prompted map-tile
  `PendingDecision` after Magic actions and after the final strike of an Attack
  action, plus free HUD button mid-Extra-Attack that ends remaining strikes;
  full teleport side-effects (teleport blocks, Grapple escape, Web/Moonbeam
  hazards, Warding Bond / Silence sync, lighting & area refresh).
- Boon of the Night Spirit (`Merge with Shadows`): authoritative Dim/Dark
  check, permanent source-owned Invisible status (no fake timer), and clean
  termination helper on any action, Bonus Action, or Reaction.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from models import DecisionOption, GameState, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import get_ability
from srd.epic_boons import (
    blink_steps_tiles,
    end_merge_with_shadows,
    has_boon_of_dimensional_travel,
    has_merge_with_shadows,
    unit_in_dim_or_dark,
)
from srd.feature_rules import has_feat, incapacitated
from srd.grapple import refresh_grapples
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


class EpicBoonMixin:
    """Authoritative GameSession hooks for the 7 SRD 5.2 Epic Boon Feats."""

    # ------------------------------------------------------------------
    # Boon of the Night Spirit: Merge with Shadows (SRD 5.2 p. 88)
    # ------------------------------------------------------------------

    def _end_merge_with_shadows(self: GameSession, unit: Unit | None, reason: str = "") -> bool:
        """End Merge with Shadows immediately after taking an action, Bonus Action, or Reaction."""
        if unit is None:
            return False
        return end_merge_with_shadows(
            unit,
            log_fn=lambda msg: self._push_log("buff", actor=unit.name, text=msg),
            reason=reason,
        )

    def _resolve_merge_with_shadows(
        self: GameSession, caster: Unit, ability: Any
    ) -> GameState:
        """Epic Boon: Boon of the Night Spirit → Merge with Shadows (SRD 5.2 p. 88).

        Bonus Action while within Dim Light or Darkness: gain the Invisible
        condition until immediately after taking an action, Bonus Action, or
        Reaction (no round timer; persists even upon stepping into Bright Light).
        """
        if not has_feat(caster, "boon_of_the_night_spirit"):
            raise ValueError("Requires the Boon of the Night Spirit feat.")
        if not unit_in_dim_or_dark(caster, session=self):
            raise ValueError("Merge with Shadows requires Dim Light or Darkness.")
        if has_merge_with_shadows(caster):
            raise ValueError("You are already merged with the shadows.")
        self._spend_cast(caster, ability)
        remove_status(caster, spell="merge_with_shadows", source=caster.id)
        caster.status_sources.append({
            "spell": "merge_with_shadows",
            "source": caster.id,
            "side": caster.controller,
            "conditions": ["invisible", "merge_with_shadows"],
            "rounds": 0,
            "permanent": True,
        })
        sync_status(caster)
        self._disarm()
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=(
                f"{caster.name} merges with the shadows (Invisible until taking "
                "an action, Bonus Action, or Reaction)."
            ),
        )
        pos = Vec2(x=caster.position.x, y=caster.position.y)
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="merge_with_shadows",
                origin=pos,
                target=pos,
            ),
        )
        return self.to_state()

    # ------------------------------------------------------------------
    # Boon of Dimensional Travel: Blink Steps (SRD 5.2 p. 88)
    # ------------------------------------------------------------------

    def _blink_steps_tiles(self: GameSession, caster: Unit) -> list[Vec2]:
        """Legal unoccupied visible spaces within 30 feet for Blink Steps."""
        return blink_steps_tiles(self, caster)

    def _arm_blink_steps(
        self: GameSession, unit: Unit, *, auto_prompt: bool
    ) -> None:
        """Arm Blink Steps after an Attack or Magic action on `unit`'s turn."""
        if not has_boon_of_dimensional_travel(unit):
            return
        if unit.hp <= 0 or unit.dead or incapacitated(unit):
            return
        unit.feature_uses["blink_steps_ready"] = 1
        if auto_prompt:
            unit.feature_uses["blink_steps_auto"] = 1

    def _maybe_offer_blink_steps(self: GameSession, unit: Unit | None) -> bool:
        """Auto-prompt Blink Steps tile picker immediately after Magic action or final Attack strike."""
        if (
            unit is None
            or unit.controller != "player"
            or self.combat_over
            or self.pending_decision is not None
            or self._pending is not None
            or self._playback_queue
        ):
            return False
        if not unit.feature_uses.get("blink_steps_auto", 0):
            return False
        unit.feature_uses.pop("blink_steps_auto", None)
        if not unit.feature_uses.get("blink_steps_ready", 0):
            return False
        if not has_boon_of_dimensional_travel(unit) or unit.hp <= 0 or unit.dead or incapacitated(unit):
            unit.feature_uses.pop("blink_steps_ready", None)
            return False
        tiles = self._blink_steps_tiles(unit)
        if not tiles:
            unit.feature_uses.pop("blink_steps_ready", None)
            return False
        options = [
            DecisionOption(
                id=f"tile_{tile.x}_{tile.y}",
                label=f"({tile.x}, {tile.y})",
                target=tile,
            )
            for tile in tiles
        ]
        self._offer_decision(
            unit,
            "Blink Steps",
            (
                f"{unit.name} can teleport up to 30 feet to an unoccupied space they can see "
                "(Boon of Dimensional Travel). Choose a highlighted square or Skip."
            ),
            kind="blink_steps",
            options=options,
            data={"unit_id": unit.id},
        )
        return True

    def _decide_blink_steps(
        self: GameSession, caster: Unit, option: Any, data: dict, action: Any
    ) -> GameState:
        """Resolve the auto-prompted Blink Steps tile-picker decision."""
        if action.allocations:
            raise ValueError("Blink Steps does not allocate resources.")
        self.pending_decision = None
        self._decision_data = {}
        caster.feature_uses.pop("blink_steps_auto", None)
        if option.id == "skip":
            caster.feature_uses.pop("blink_steps_ready", None)
            return self._finish_player_after_action(caster)
        tile = option.target
        if tile is None:
            raise ValueError("Choose an unoccupied visible space within 30 feet.")
        return self._execute_blink_steps(caster, get_ability("blink_steps"), tile)

    def _resolve_blink_steps(
        self: GameSession, caster: Unit, ability: Any, tile: Vec2 | None
    ) -> GameState:
        """Manual HUD invocation of Blink Steps (e.g., mid-Extra-Attack).

        Per A3: using Blink Steps while Extra Attack strikes remain teleports
        immediately and ends the remaining Attack-action strikes.
        """
        if not has_boon_of_dimensional_travel(caster):
            raise ValueError("Requires the Boon of Dimensional Travel feat.")
        if not caster.feature_uses.get("blink_steps_ready", 0):
            raise ValueError("Take the Attack or Magic action on your turn first to trigger Blink Steps.")
        if tile is None:
            raise ValueError("Choose an unoccupied visible space within 30 feet.")
        return self._execute_blink_steps(caster, ability, tile)

    def _execute_blink_steps(
        self: GameSession, caster: Unit, ability: Any, tile: Vec2
    ) -> GameState:
        """Validate, teleport, and apply all SRD 5.2 teleportation side-effects."""
        legal = {(t.x, t.y) for t in self._blink_steps_tiles(caster)}
        dest = (tile.x, tile.y)
        if dest not in legal:
            raise ValueError("Cannot teleport there — choose an unoccupied visible space within 30 feet.")
        caster.feature_uses.pop("blink_steps_ready", None)
        caster.feature_uses.pop("blink_steps_auto", None)
        # Per A3: teleporting immediately after an Attack action ends any remaining Extra Attack strikes.
        if caster.id in self._attack_actions:
            self._attack_actions.pop(caster.id, None)
        self._disarm()
        self.show_deployment_zone = False

        from game_spells_l7_l9 import check_teleport_blocked
        tp_blocked = check_teleport_blocked(self, caster, dest)
        if tp_blocked:
            self._push_log("spell", actor=caster.name, attack_name=ability.label, text=tp_blocked)
            return self.to_state()

        prev_pos = Vec2(x=caster.position.x, y=caster.position.y)
        previous_cells = set(caster.occupied_cells())
        caster.position = Vec3(x=tile.x, y=tile.y, z=caster.position.z)
        # Escapes Grapple if moved out of grappler's reach (SRD 5.2 Rules Glossary → Grappled).
        refresh_grapples(self.units.values())
        self._web_enter(caster, previous_cells)
        self._sync_warding_bonds()
        self._sync_silence_units()
        for source in list(self.units.values()):
            for area in list(source.area_effects):
                if area.ability_id == "moonbeam":
                    area_cells = {(t.x, t.y) for t in area.tiles}
                    if set(caster.occupied_cells()).intersection(area_cells) and not previous_cells.intersection(area_cells):
                        self._trigger_moonbeam(source, area, caster)
        self._refresh_area_projection()
        self._recompute_reachable(caster)
        dest_pos = Vec2(x=tile.x, y=tile.y)
        self._push_log(
            "buff",
            actor=caster.name,
            attack_name=ability.label,
            text=f"{caster.name} teleports to ({tile.x}, {tile.y}) with Blink Steps (Boon of Dimensional Travel).",
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset="blink_steps",
                origin=prev_pos,
                target=dest_pos,
            ),
        )
        return self.to_state()
