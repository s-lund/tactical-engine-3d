import assert from "node:assert/strict";
import type { CampaignSummary } from "./campaign";
import { recoveryChoices, recoveryRequest } from "./campaign-recovery";
import type { RecoveryOption } from "./generated-api";
import { fetchActiveCampaign, fetchQuietMovement, loadCampaignManualSave, sendCampaignIntent } from "./api";
import { describeHealingServiceCost, nextRoomMapSelection, type CampaignIntent, type CampaignView, type RoomMapSelection } from "./campaign";

function testRecoveryChoices() {
  const precombat: RecoveryOption = { kind: "precombat", available: true, revision: 4, rewinds_combat: true };
  const live: RecoveryOption = {
    kind: "live_checkpoint", available: true, revision: 4, rewinds_combat: false,
    checkpoint_id: "00000000-0000-0000-0000-000000000001", status: "available",
  };
  const row = (recovery_options: RecoveryOption[]): CampaignSummary =>
    ({ id: "expedition", hero_names: [], interrupted_combat: false, recovery_options });

  assert.deepEqual(recoveryChoices(row([])), { live: null, precombat: null, plainResume: true });
  assert.deepEqual(recoveryChoices(row([live, precombat])), { live, precombat, plainResume: false });
  const stale: RecoveryOption = { ...live, available: false, status: "stale", reason: "Stale." };
  assert.deepEqual(recoveryChoices(row([stale])), { live: stale, precombat: null, plainResume: true },
    "A stale saved fight in exploration leaves the normal resume reachable");
  assert.deepEqual(recoveryRequest(live),
    { recovery: "live_checkpoint", revision: 4, checkpoint_id: live.checkpoint_id });
  assert.deepEqual(recoveryRequest(precombat), { recovery: "precombat", revision: 4 });
}

async function test() {
  testRecoveryChoices();
  const originalFetch = globalThis.fetch;
  const previousChannel = Object.getOwnPropertyDescriptor(globalThis, "BroadcastChannel");
  Object.defineProperty(globalThis, "BroadcastChannel", { configurable: true, value: undefined });
  const pending: ((response: Response) => void)[] = [];
  const response = (id: string | null, revision: number, incarnation = "first") => new Response(JSON.stringify(
    id ? { id, state_revision: revision, session_instance: incarnation } : null), {
    headers: { "X-Game-Incarnation": incarnation, "X-State-Revision": String(revision) },
  });
  const seenInits: (RequestInit | undefined)[] = [];
  globalThis.fetch = async (input, init) => {
    if (String(input).endsWith("/game/state")) return response(null, 0);
    seenInits.push(init);
    return new Promise<Response>(resolve => pending.push(resolve));
  };
  const dispatch = async () => {
    const count = pending.length;
    const request = fetchActiveCampaign();
    while (pending.length === count) await new Promise(resolve => setTimeout(resolve, 0));
    return { request };
  };
  try {
    const oldMenu = await dispatch();
    const newState = await dispatch();
    pending[1](response("expedition", 5));
    assert.equal((await newState.request)?.state_revision, 5);
    pending[0](response(null, 2));
    assert.equal((await oldMenu.request)?.id, "expedition", "Old empty menu response cannot erase a later expedition");
    const oldServer = await dispatch();
    const restarted = await dispatch();
    pending[3](response(null, 0, "restarted"));
    assert.equal(await restarted.request, null);
    pending[2](response("expedition", 6));
    assert.equal(await oldServer.request, null, "A retired server cannot resurrect its old arena");
    const originalTimeout = AbortSignal.timeout;
    let quietTimeoutMs: number | null = null;
    AbortSignal.timeout = (ms: number) => {
      quietTimeoutMs = ms;
      return originalTimeout(ms);
    };
    try {
      const quietReq = fetchQuietMovement("expedition", "hero-1");
      while (pending.length < 5) await new Promise(resolve => setTimeout(resolve, 0));
      pending[4](new Response(JSON.stringify(null), { status: 200 }));
      assert.equal(await quietReq, null);
      assert.equal(quietTimeoutMs, 120_000, "Quiet room projection must use the 120s campaign action timeout");
      quietTimeoutMs = null;
      const loadReq = loadCampaignManualSave("save-1");
      while (pending.length < 6) await new Promise(resolve => setTimeout(resolve, 0));
      pending[5](response("expedition", 7, "restarted"));
      assert.equal((await loadReq).state_revision, 7);
      assert.equal(quietTimeoutMs, 120_000, "Manual campaign save load must use the 120s campaign action timeout");
      quietTimeoutMs = null;
      const precombatReq = loadCampaignManualSave("save-1", "precombat");
      while (pending.length < 7) await new Promise(resolve => setTimeout(resolve, 0));
      assert.equal(seenInits[6]?.body, JSON.stringify({ recovery: "precombat" }));
      pending[6](response("expedition", 8, "restarted"));
      assert.equal((await precombatReq).state_revision, 8);
      assert.equal(quietTimeoutMs, 120_000, "Manual precombat fallback load must use the 120s campaign action timeout");
      quietTimeoutMs = null;
      const arcIntent: CampaignIntent = {
        type: "regional_arc",
        arc: "borders",
        method: "travel_regional",
        params: { leg_id: "leg.bm.0913_to_0912" },
      };
      const arcReq = sendCampaignIntent({ id: "expedition", revision: 8 } as CampaignView, arcIntent);
      while (pending.length < 8) await new Promise(resolve => setTimeout(resolve, 0));
      pending[7](response("expedition", 9, "restarted"));
      assert.equal((await arcReq).state_revision, 9);
      assert.equal(quietTimeoutMs, 120_000, "Regional arc intents must use the 120s campaign action timeout");
    } finally {
      AbortSignal.timeout = originalTimeout;
    }
    const openRoom: RoomMapSelection = { room: "expedition:loc.bmb.herbarium", hero: "dawn", action: "action.bmb.cabinet.attack" };
    assert.deepEqual(
      nextRoomMapSelection(openRoom, { combat: null, view: { mode: "explore" } }),
      openRoom,
      "Room map stays open across quiet exploration updates in the same room",
    );
    assert.equal(
      nextRoomMapSelection(openRoom, { combat: {} as never, view: { mode: "combat" } }),
      null,
      "Entering combat (e.g. noise-triggered spiders) must clear stale Room map UI state",
    );
    assert.equal(
      nextRoomMapSelection(openRoom, { combat: null, view: { mode: "defeated" } }),
      null,
      "Leaving exploration mode must clear stale Room map UI state",
    );
    const healers = [
      { unit: { id: "dawn", spell_slots_1: 0, spell_slots_1_max: 4, spell_slots_2: 2, spell_slots_2_max: 2 } },
      { unit: { id: "ember", spell_slots_1: 0, spell_slots_1_max: 0 } },
    ];
    assert.deepEqual(
      describeHealingServiceCost(
        {
          id: "heal:ember:healing_word:dawn:free",
          label: "Healing Word — Ember heals Dawn (Free cast)",
          enabled: true,
          reason: null,
          intent: { type: "heal", hero: "ember", ability: "healing_word", target: "dawn", slot_level: null },
        },
        healers,
      ),
      { kind: "free", badge: "Free cast", detail: "No slot spent · 1 round" },
    );
    assert.deepEqual(
      describeHealingServiceCost(
        {
          id: "heal:dawn:cure_wounds:ember:slot2",
          label: "Cure Wounds — Dawn heals Ember (Level 2 slot)",
          enabled: true,
          reason: null,
          intent: { type: "heal", hero: "dawn", ability: "cure_wounds", target: "ember", slot_level: 2 },
        },
        healers,
      ),
      { kind: "slot", badge: "Level 2 slot", detail: "2/2 L2 left · 1 round" },
    );
    assert.deepEqual(
      describeHealingServiceCost(
        {
          id: "heal:dawn:potion_healing:ember",
          label: "Potion of Healing — Dawn gives one to Ember",
          enabled: true,
          reason: null,
          intent: { type: "heal", hero: "dawn", ability: "potion_healing", target: "ember" },
        },
        healers,
      ),
      { kind: "potion", badge: "Potion", detail: "1 potion · 1 round" },
    );
    assert.deepEqual(
      describeHealingServiceCost(
        {
          id: "heal:dawn:cure_wounds:ember",
          label: "Cure Wounds — Dawn heals Ember",
          enabled: false,
          reason: "No spell slots remaining.",
          intent: { type: "heal", hero: "dawn", ability: "cure_wounds", target: "ember", slot_level: null },
        },
        healers,
      ),
      { kind: "slot", badge: "Spell slot", detail: null },
    );
    assert.equal(
      describeHealingServiceCost(
        {
          id: "rest:short",
          label: "Short Rest",
          enabled: true,
          reason: null,
          intent: { type: "rest", kind: "short" },
        },
        healers,
      ),
      null,
    );
  } finally {
    globalThis.fetch = originalFetch;
    if (previousChannel) Object.defineProperty(globalThis, "BroadcastChannel", previousChannel);
    else Reflect.deleteProperty(globalThis, "BroadcastChannel");
  }
  console.log("Campaign delayed-response and restart assertions passed");
}
void test().catch(error => { console.error(error); process.exitCode = 1; });
