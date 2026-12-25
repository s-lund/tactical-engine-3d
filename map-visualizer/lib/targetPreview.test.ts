import assert from "node:assert/strict";

import {
  buildTargetPreviewSummary,
  clampHoverCardPosition,
  formatDeathSaveCallout,
} from "./targetPreview";

// 1. Standard melee weapon preview with cover, advantage, and vulnerability
{
  const summary = buildTargetPreviewSummary({
    unit_id: "gob-1",
    hit_chance: 84,
    attack_bonus: 5,
    target_ac: 15,
    attack_name: "Greatsword",
    advantage: true,
    disadvantage: false,
    cover_degree: "half",
    cover_bonus: 2,
    damage_formula: "2d6+3",
    damage_type: "slashing",
    damage_min: 10,
    damage_max: 30,
    damage_trait: "vulnerable",
  });
  assert.equal(summary.mode, "attack");
  assert.equal(summary.primaryNumber, "84%");
  assert.equal(summary.primaryCaption, "TO HIT");
  assert.equal(summary.primaryTone, "high");
  assert.equal(summary.rollSummary, "d20+5 vs AC 15");
  assert.equal(summary.effectLine, "2d6+3 slashing");
  assert.equal(summary.rangeLabel, "10–30 dmg");
  assert.deepEqual(
    summary.badges.map((b) => b.label),
    ["Advantage", "Half Cover (+2)", "Vulnerable (2×)"],
  );
}

// 2. Rogue unarmed default weapon preview with Sneak Attack formula & Resistance
{
  const summary = buildTargetPreviewSummary({
    unit_id: "gob-1",
    hit_chance: 60,
    attack_bonus: 5,
    target_ac: 14,
    attack_name: "Dagger",
    damage_formula: "1d4+3",
    damage_type: "piercing",
    damage_min: 2,
    damage_max: 6,
    damage_trait: "resistant",
    sneak_applied: false,
    sneak_formula: "+1d6",
  });
  assert.equal(summary.primaryNumber, "60%");
  assert.equal(summary.primaryTone, "medium");
  assert.equal(summary.rangeLabel, "2–6 dmg");
  assert.ok(summary.badges.some((b) => b.label === "Sneak +1d6"));
  assert.ok(summary.badges.some((b) => b.label === "Resistant (½)"));
}

// 3. Save spell (Fireball) with fail % and half-on-save
{
  const summary = buildTargetPreviewSummary({
    unit_id: "gob-1",
    hit_chance: 0,
    attack_name: "Fireball",
    save_ability: "DEX",
    save_dc: 14,
    save_fail_chance: 55,
    save_half_on_success: true,
    damage_formula: "8d6",
    damage_type: "fire",
    damage_min: 8,
    damage_max: 48,
  });
  assert.equal(summary.mode, "save");
  assert.equal(summary.primaryNumber, "55%");
  assert.equal(summary.primaryCaption, "FAIL SAVE");
  assert.equal(summary.rollSummary, "DEX DC 14 · Half on save");
  assert.equal(summary.effectLine, "8d6 fire");
  assert.equal(summary.rangeLabel, "8–48 dmg");
}

// 4. Auto-hit spell (Magic Missile)
{
  const summary = buildTargetPreviewSummary({
    unit_id: "gob-1",
    hit_chance: 100,
    attack_bonus: 0,
    attack_name: "Magic Missile",
    damage_formula: "3×(1d4+1)",
    damage_type: "force",
    damage_min: 6,
    damage_max: 15,
  });
  assert.equal(summary.mode, "auto_hit");
  assert.equal(summary.primaryNumber, "100%");
  assert.equal(summary.primaryCaption, "AUTO HIT");
  assert.equal(summary.rollSummary, "Automatic hit");
  assert.equal(summary.rangeLabel, "6–15 dmg");
}

// 5. Healing spell (Cure Wounds)
{
  const summary = buildTargetPreviewSummary({
    unit_id: "mage-1",
    hit_chance: 0,
    attack_name: "Cure Wounds",
    heal_formula: "2d8+3",
    heal_min: 5,
    heal_max: 19,
  });
  assert.equal(summary.mode, "heal");
  assert.equal(summary.primaryNumber, "HEAL");
  assert.equal(summary.rangeLabel, "5–19 HP");
}

// 6. Viewport clamping flips left near right edge and respects top/bottom safe zones
{
  const rightSide = clampHoverCardPosition(1360, 420, 252, 140, 1440, 900);
  assert.equal(rightSide.placement, "left");
  assert.ok(rightSide.left + 252 <= 1440 - 14);

  const nearTop = clampHoverCardPosition(400, 10, 252, 140, 1440, 900);
  assert.equal(nearTop.top, 74);

  const nearBottom = clampHoverCardPosition(400, 880, 252, 140, 1440, 900);
  assert.ok(nearBottom.top + 140 <= 900 - 138);
}

// 7. Death save callout formatting
{
  const revived = formatDeathSaveCallout({
    seq: 1,
    unit_id: "fighter-1",
    unit_name: "Fighter",
    outcome: "revived",
    roll: 20,
    successes: 0,
    failures: 0,
    text: "Fighter: rolls 20 on a death save and regains 1 Hit Point.",
  });
  assert.equal(revived.text, "NAT 20! +1 HP");
  assert.equal(revived.critical, true);
  assert.equal(revived.tone, "gold");

  const critFail = formatDeathSaveCallout({
    seq: 2,
    unit_id: "fighter-1",
    unit_name: "Fighter",
    outcome: "critical_failure",
    roll: 1,
    successes: 1,
    failures: 2,
    text: "Fighter: death save 1: 1 successes, 2 failures.",
  });
  assert.equal(critFail.text, "CRIT FAIL ✕✕");
  assert.equal(critFail.tone, "hurt");
  assert.ok(critFail.sublabel?.includes("1/3 ✓"));
  assert.ok(critFail.sublabel?.includes("2/3 ✕"));
}

console.log("targetPreview.test.ts: PASS");
