"""Playback transport and queue activation; resolution remains on GameSession."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal, cast
from models import Facing, Vec2, MovePlayback, CombatPlayback, CombatTargetResult, ProjectileSpec, ImpactSpec, CombatDelivery
from game_c5_actions import FeatureMoveAward

@dataclass
class PendingMove:
    free: bool = False
    movement_kind: Literal['ordinary', 'feature', 'forced'] = 'ordinary'
    award: FeatureMoveAward | None = None
    kind: Literal["move"] = "move"
    id: int = 0
    unit_id: str = ""
    path: list[tuple[int, int]] = field(default_factory=list)
    facings: list[str] = field(default_factory=list)
    cancellable: bool = False


@dataclass
class PendingCombat:
    kind: Literal["combat"] = "combat"
    id: int = 0
    attacker_id: str = ""
    defender_id: str = ""
    attacker_facing: Facing = "S"
    defender_facing: Facing = "S"
    outcome: Literal["hit", "miss"] = "miss"
    damage: int = 0
    damage_type: str = ""
    cancellable: bool = False
    resolved: bool = False
    delivery: CombatDelivery = "melee"
    projectile: ProjectileSpec | None = None
    d20: int | None = None
    d20_total: int | None = None
    target_ac: int | None = None
    disadvantage: bool = False
    advantage: bool = False
    critical: bool = False
    attack_name: str = ""
    ability_id: str = ""
    impact: ImpactSpec | None = None
    heal: int = 0
    save_ability: str | None = None
    save_dc: int | None = None
    save_success: bool | None = None
    target_ids: list[str] = field(default_factory=list)
    target_results: list[CombatTargetResult] = field(default_factory=list)
    opportunity: bool = False
    defender_origin: Vec2 | None = None
    defender_origin_height_feet: int | None = None
    # Stat-block Multiattack: a further attack of the same Action (BM12).
    multiattack: bool = False
    # BM20: the stat-block action this planned event uses (empty: current profile).
    block_attack: str = ""


PendingPlayback = PendingMove | PendingCombat


class PlaybackQueueMixin:
    def _validate_queued_walk(self, pending, unit):
        """An interrupt may move, restrain or slow the actor before its next beat."""
        from game_action_dispatch import WALK_QUEUE_VALIDATOR_HOOKS, dispatch_queue_validator

        def _core_validate() -> bool:
            if not self._fear_walk_live(pending, unit):
                return False
            if getattr(pending, 'flight_route', None) is not None:
                return self._validate_queued_flight(pending, unit)
            forced = pending.movement_kind == 'forced'
            if pending.movement_kind == 'feature':
                award = pending.award
                if award is None or award.actor_id != unit.id:
                    return False
                budget = min(award.allowance, self._feature_distance(unit, award.feature)) - award.spent
            else:
                # A bare `free=True` is not a source-owned permission to teleport.
                if pending.free and not forced:
                    return False
                budget = unit.movement_remaining
            last = self._legal_walk_prefix(unit, pending.path, budget, forced=forced,
                                          movement_kind=pending.movement_kind)
            if not forced:
                from game_c5_fear import fear_approach_prefix
                last = min(last, fear_approach_prefix(self, unit, pending.path))
            pending.path=pending.path[:last+1]
            pending.facings=pending.facings[:last]
            return last>0

        return dispatch_queue_validator(
            self, WALK_QUEUE_VALIDATOR_HOOKS, pending, unit, _core_validate
        )

    def _playback_model(self) -> MovePlayback | CombatPlayback | None:
        pending = self._pending
        if pending is None:
            return None
        if isinstance(pending, PendingMove):
            from srd.grapple import held_by
            actor = self.units.get(pending.unit_id)
            companions = {}
            if actor and actor.dragging and pending.movement_kind != 'forced':
                for held in held_by(actor,self.units.values()):
                    dx,dy=held.position.x-actor.position.x,held.position.y-actor.position.y
                    companions[held.id] = [Vec2(x=x+dx,y=y+dy) for x,y in pending.path]
            return MovePlayback(
                height_cancel_required=getattr(pending, 'flight_route', None) is not None,
                altitudes_feet=[p.height_feet for p in pending.flight_route.path]
                    if getattr(pending, 'flight_route', None) is not None
                    else self._measured_ground_playback_heights(pending, actor),
                companions=companions,
                id=pending.id,
                unit_id=pending.unit_id,
                path=[Vec2(x=x, y=y) for (x, y) in pending.path],
                facings=[cast(Facing, facing) for facing in pending.facings],
                cancellable=pending.cancellable,
            )
        if not pending.resolved:
            return None
        return CombatPlayback(
            id=pending.id,
            attacker_id=pending.attacker_id,
            defender_id=pending.defender_id,
            attacker_facing=pending.attacker_facing,
            defender_facing=pending.defender_facing,
            outcome=pending.outcome,
            damage=pending.damage,
            damage_type=pending.damage_type,
            cancellable=False,
            delivery=pending.delivery,
            projectile=pending.projectile,
            impact=pending.impact,
            d20=pending.d20,
            d20_total=pending.d20_total,
            target_ac=pending.target_ac,
            disadvantage=pending.disadvantage,
            advantage=pending.advantage,
            critical=pending.critical,
            attack_name=pending.attack_name,
            ability_id=pending.ability_id,
            heal=pending.heal,
            save_ability=pending.save_ability,
            save_dc=pending.save_dc,
            save_success=pending.save_success,
            target_ids=list(pending.target_ids),
            target_results=list(pending.target_results),
            defender_origin=pending.defender_origin,
            defender_origin_height_feet=pending.defender_origin_height_feet,
        )

    def _require_no_pending(self) -> None:
        if self.pending_decision is not None:
            raise ValueError('Resolve the pending decision before continuing.')
        if self._pending is not None or self._playback_queue:
            raise ValueError("A playback is still playing")

    def _next_playback_id(self) -> int:
        self._playback_seq += 1
        return self._playback_seq

    def _enqueue(self, pending: PendingPlayback) -> None:
        from game_measured_playback import freeze_measured_pending
        freeze_measured_pending(self, pending)
        if self.pending_decision is not None and self._pending is None:
            self._playback_queue.append(pending)
        elif self._pending is None:
            self._pending = pending
            self._activate_pending()
        else:
            self._playback_queue.append(pending)
        finalize_fireball = getattr(self, '_finalize_measured_fireball_enqueue', None)
        if finalize_fireball is not None:
            finalize_fireball(pending)

    def _queue_move(
        self,
        unit_id: str,
        path: list[tuple[int, int]],
        facings: list[str],
        *,
        cancellable: bool,
    ) -> None:
        self._enqueue(
            PendingMove(
                id=self._next_playback_id(),
                unit_id=unit_id,
                path=list(path),
                facings=list(facings),
                cancellable=cancellable,
            )
        )

    def _queue_combat_intent(self, attacker_id: str, defender_id: str) -> None:
        self._enqueue(
            PendingCombat(
                attacker_id=attacker_id,
                defender_id=defender_id,
            )
        )

    def _activate_pending(self) -> None:
        while self._pending is not None:
            pending = self._pending
            if isinstance(pending, PendingMove):
                if pending.id == 0:
                    pending.id = self._next_playback_id()
                unit = self.units.get(pending.unit_id)
                if unit is None or not self._validate_queued_walk(pending,unit):
                    if self._playback_queue:
                        self._pending = self._playback_queue.pop(0)
                        continue
                    self._pending = None
                    return
                return
            if pending.resolved:
                return
            if pending.multiattack:
                pending.defender_id = self._multiattack_target(pending.attacker_id, pending.defender_id)
            if pending.block_attack and pending.defender_id:
                resolved = self._resolve_block_event(pending)
            else:
                resolved = self._try_resolve_combat(
                    pending.attacker_id,
                    pending.defender_id,
                    opportunity=pending.opportunity,
                    multiattack=pending.multiattack,
                ) if pending.defender_id else None
            if resolved is not None:
                self._pending = resolved
                return
            if self.pending_decision is not None:
                self._pending = None
                return
            if self._playback_queue:
                self._pending = self._playback_queue.pop(0)
            else:
                self._pending = None
