"""Registration checks for authored reward and obstacle contracts."""
from adventure.ir import AdventureIR
import gear


def validate_rewards(ir: AdventureIR) -> None:
    problems = []
    if not ir.adventure.reward_review.strip():
        problems.append('adventure.reward_review must describe pacing, party fit, alternatives and progression')
    encounters = {e.id for e in ir.encounters}
    for encounter in ir.encounters:
        for actor in encounter.combatants:
            if actor.recoverable_gear is not None and any(i not in gear.WEIGHTS for i in actor.recoverable_gear):
                problems.append(f'{encounter.id}: recoverable gear needs supported items and weights')
    for c in ir.containers:
        if any(i not in gear.WEIGHTS for i in c.gear_pool):
            problems.append(f'{c.id}: unsupported equipment in regional reward pool')
        if c.gear_pool and not c.reward_note:
            problems.append(f'{c.id}: explain the equipment reward')
        if c.trap_damage and not c.trap_warning:
            problems.append(f'{c.id}: trap consequence preview is required')
        if any(i not in encounters for i in c.noise_encounters):
            problems.append(f'{c.id}: noise refers to an unknown encounter')
        if c.perception_dc:
            for item in c.contents:
                definition = next((i for i in ir.items if i.id == item), None)
                if definition and definition.type in {'key','quest_item'}:
                    problems.append(f'{c.id}: put essential keys/story items on a reliable route, not a one-shot Perception roll')
    if problems:
        raise ValueError('Reward review failed: ' + '; '.join(problems))
