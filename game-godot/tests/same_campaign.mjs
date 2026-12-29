// Does Godot show, offer and send the same in the Blackmarsh campaign as the browser version, at every step of the way?
//   node game-godot/tests/same_campaign.mjs <Godot program> [seconds] [files with the steps of games that were played, from --record, with commas] [file to keep the states in]
// Starts fifty-four players, each with a rules server of its own (folders for saves: temporary): a new party goes the way of the first commission, one goes by chance, one loses the fights, one takes them up, a party of level 5 goes to the undercastle and to the room map of the herbarium, and forty-eight go through the regions that Godot can play: each part once along its errands and once by chance, Legacy also by way of the castle's commissions and against the coven.
// WAYS=6,7 plays only those.
// The browser's own components (tests/browser_campaign.mjs) and the real controls of the Godot version (tests/same_campaign.gd) get every state that comes up, and all of it is compared: buttons, whether they are locked, what is asked before, what they send, lists, pictures, tiles, what is said; and the lists of saves in every shape they can have.
import { execFileSync, fork, spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { ask_server, look, saves } from "./browser_campaign.mjs";

const here = dirname(fileURLToPath(import.meta.url)), game = resolve(here, ".."), project = resolve(game, ".."), godot = process.argv[2], limit = Number(process.argv[3] ?? 45) * 1000;
const temp = mkdtempSync(join(tmpdir(), "godot-campaign-")), sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const backend = process.env.BACKEND ?? join(project, "engine-backend"), python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync), servers = [];
async function serve(i, level) {
  const tell = join(temp, `tell${i}.json`), data = join(temp, `data${i}`);
  if (level) execFileSync(python, [join(here, "campaign_party.py"), data, String(level), "sorcerer", backend]);
  servers.push(spawn(python, [join(game, "server/serve.py"), "--backend", backend, "--data", data, "--tell", tell, "--parent", String(process.pid), "--log", join(temp, `log${i}.txt`)], { stdio: "ignore" }));
  for (let n = 0; n < 900 && !existsSync(tell); n++) await sleep(100);
  await sleep(100);
  return `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;
}

const READY = JSON.parse(readFileSync(join(game, "scripts/region.gd"), "utf8").match(/^const READY[^=]*= (\[.*?\])/m)[1]), land = (c) => (READY.includes(c.regional_arcs?.active_arc) ? c.regional_arcs[c.regional_arcs.active_arc] : null);
const cases = [], seen = new Set(), ends = [], faults = [], refused = [];
const same = (c, of) => JSON.stringify([{ ...c.view, revision: 0 }, c.services, c.equipment, c.party.map((p) => [p.record.xp, p.unit.hp, p.unit.conditions]), c.spell_choices?.length, c.combat && [c.combat.round_number, c.combat.active_unit_id, !!c.combat.pending_decision], c.quiet_movement && [c.quiet_movement.hero, c.quiet_movement.pending], c.quiet_cast?.round_revision, c.object_round?.round_revision, land(c), c.regional_arcs?.active_combat, of.hero, !!of.view, of.action]);
function note(from, campaign, of = {}) {
  if (campaign.regional_arcs?.active_arc && campaign.regional_arcs.active_arc !== "none" && !land(campaign)) return null;      // a region that Godot cannot play yet
  const arena = campaign.quiet_cast?.game ?? campaign.object_round?.game ?? campaign.combat;
  if (arena?.playback || arena?.move_playback) return null;
  const key = same(campaign, of);
  if (seen.has(key)) return null;
  seen.add(key);
  const want = look({ campaign, room: of });
  cases.push({ from, campaign, room: of, want });
  return want;
}

const rows = [], manual = [];
/** goals: ids of actions, people and exits; "?" before one: only if it is offered.  chance: how often something else is tried.  fights: "lose" or "win".  leaves: withdraws in that round, where the server lets the party go. */
async function play(base, i, { name, level, goals = [], chance: aside = 0.2, fights = "lose", leaves = 0, rooms = false, region = null, part = null }) {
  let seed = 7919 * (i + 3), inc = "", rev = "0", v = null, at = 0, steps = 0, nights = 0;
  const session = randomUUID(), chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647, one = (l) => l[Math.floor(chance() * l.length)], start = Date.now(), left = () => Date.now() - start < limit;
  const head = () => ({ "X-Game-Session": session, "Content-Type": "application/json", "X-Request-Id": randomUUID(), "X-Game-Incarnation": inc, "If-Match": rev });
  const heard = (r) => { inc = r.headers.get("X-Game-Incarnation") ?? inc; rev = r.headers.get("X-State-Revision") ?? rev; };
  const get = async (path) => { const r = await ask_server(base + path, { headers: { "X-Game-Session": session }, signal: AbortSignal.timeout(120000) }); heard(r); return r.ok ? r.json() : null; };
  let why = null;
  const ask = async (path, body, method = "POST") => { const r = await ask_server(base + path, { method, headers: head(), body: JSON.stringify(body ?? {}), signal: AbortSignal.timeout(120000) }), j = await r.json(); heard(r); if (!r.ok) { why = j.detail; return null; } if (j.view && j.maps) v = j; return j; };
  const intend = async (intent, id = intent.type) => { const r = await ask(`/campaigns/${v.id}/intent`, { revision: v.revision, intent }); if (!r) refused.push(`${id}: ${typeof why === "string" ? why : "invalid"}`); return r; };
  const fight = (action, pb, epoch) => ask(`/campaigns/${v.id}/combat`, { revision: v.revision, action, ...(pb && { playback_id: pb.id, playback_epoch: epoch }) });
  await get("/game/state");
  if (level) await ask(`/campaigns/${(await get("/campaigns"))[0].id}/resume`, {});
  else {
    const ids = [];
    for (const [n, class_id, species_id, background_id] of [["Ada", "fighter", "dwarf", "soldier"], ["Dawn", "cleric", "human", "acolyte"], ["Ember", "sorcerer", "human", "sage"], ["Shade", "rogue", "human", "criminal"]]) { const h = await ask("/characters", { name: n, class_id, species_id, background_id }); if (h) ids.push(h.id); else faults.push(`${name}: no ${class_id}: ${JSON.stringify(why)}`); }
    const party = await ask("/parties", { name: "The Wayfarers", character_ids: ids });
    await ask("/campaigns", { party_id: party.id, party_revision: party.revision, scenario_id: "blackmarsh_opening" });
  }
  if (!v) { faults.push(`${name}: the campaign does not begin: ${JSON.stringify(why)}`); return; }
  const tried = {}, spent = {};
  const may_go = (i) => i.type !== "regional_arc" || i.arc !== "hub" || !/^enter_/.test(i.method) || region && i.method === `enter_${region}` && (i.params?.slice ?? null) === part;      // into its own region, and not into the other part of it
  const fought = async () => {
    const shown = new Set();
    let asked = false;      // the server offers to withdraw from the fight against the coven and refuses it
    while (v.combat && left()) {
      const g = v.combat, pb = g.playback ?? (g.move_playback && { ...g.move_playback, kind: "move" });
      if (pb) { if (!await fight({ type: `settle_${pb.kind}` }, pb, g.playback_epoch)) return false; continue; }
      const k = `${g.deployment_pending} ${g.round_number} ${g.active_unit_id} ${!!g.pending_decision}`;
      if (!shown.has(k) && (shown.size < 8 || v.view.accept_defeat)) { shown.add(k); note(`${name}, fight`, v); }
      if (v.view.accept_defeat) return intend({ type: "accept_defeat", confirmed: true });
      if (g.deployment_pending) { await fight({ type: "confirm_deployment" }); continue; }
      if (g.initiative_ties?.length) { await fight({ type: "initiative_order", unit_ids: g.initiative_ties[0] }); continue; }
      const d = g.pending_decision;
      if (d) { await fight({ type: "decide", decision_id: d.id, option_id: d.options.at(-1).id, ...(d.allocations && { allocations: Object.fromEntries(d.allocations.map((a) => [a.unit_id, a.recommended])) }) }); continue; }
      if (v.regional_arcs?.active_combat?.can_withdraw && !asked && (leaves ? g.round_number >= leaves : shown.size > 3 && chance() < 0.12)) { asked = true; if (await intend({ type: "regional_arc", arc: v.regional_arcs.active_combat.arc, method: "retreat_active_combat", params: {} })) return true; continue; }
      const me = g.units.find((u) => u.id === g.active_unit_id && u.controller === "player" && u.hp > 0);
      if (!me || fights === "lose") { if (!await fight({ type: "end_turn" })) return false; continue; }
      if (g.selected_unit_id !== me.id) { await fight({ type: "select", unit_id: me.id }); continue; }
      const t = `${g.round_number} ${me.id}`, apart = (p, f) => Math.max(Math.abs(p.x - f.position.x), Math.abs(p.y - f.position.y));
      if ((spent[t] = (spent[t] ?? 0) + 1) > 6) { await fight({ type: "end_turn" }); continue; }
      const help = v.services.find((x) => x.enabled && !spent[x.id + t]);      // a service in the middle of a fight
      if (help && chance() < 0.3) { spent[help.id + t] = 1; await intend(help.intent, help.id); continue; }
      const foes = g.units.filter((u) => u.controller === "ai" && u.hp > 0 && !u.concealed), hits = g.combat_actions?.some((a) => a.group === "attack" && a.enabled), foe = hits && (g.attackable_unit_ids ?? []).find((x) => foes.some((f) => f.id === x.unit_id));
      if (foe && await fight({ type: "attack", unit_id: me.id, target_id: foe.unit_id })) continue;
      const far = (p) => Math.min(99, ...foes.map((f) => apart(p, f))), step = [...(g.reachable_tiles ?? [])].sort((a, b) => far(a) - far(b))[0];
      if (hits && foes.length && step && far(step) < far(me.position) && await fight({ type: "move", unit_id: me.id, target: { x: step.x, y: step.y } })) continue;
      await fight({ type: "end_turn" });
    }
    return true;
  };
  const walked = async () => {      // the room map: another hero, and a way as far as its first step (the server needs long for each)
    for (const hero of [v.party[0].unit.id, v.party[3].unit.id]) {
      note(`${name}, loading`, v, { hero, action: null });
      const view = await get(`/campaigns/${v.id}/quiet-movement?hero=${hero}`);
      if (!view) { faults.push(`${name}: no room map`); return; }
      note(`${name}, room`, v, { hero, action: null, view });
      const near = view.destinations.filter((d) => d.cost_squares <= 2 && d.duration_rounds === 1)[0];
      if (!near || hero === v.party[0].unit.id) continue;
      await intend({ type: "quiet_move_begin", hero, target: near.target });
      for (let n = 0; v.quiet_movement?.pending && n < 2; n++) {
        note(`${name}, walking`, v, { hero, action: null });
        const m = v.quiet_movement, pb = m.game.playback ?? m.game.move_playback;
        if (!await intend({ type: "quiet_move_continue", transaction_id: m.pending.transaction_id, movement_revision: m.pending.movement_revision, action: pb ? { type: pb.kind === "combat" ? "settle_combat" : "settle_move" } : { type: "decide", decision_id: m.game.pending_decision.id, option_id: m.game.pending_decision.options[0].id }, ...(pb && { playback_id: pb.id }), playback_epoch: m.game.playback_epoch })) return;
      }
    }
  };
  const casts = async () => {
    const x = v.services.find((s) => s.intent.type === "quiet_cast_begin" && s.enabled);
    if (!x) return;
    await intend(x.intent, x.id);
    if (!v.quiet_cast) return;
    note(`${name}, casting`, v);
    await intend({ type: "quiet_cast_cancel", transaction_id: v.quiet_cast.transaction_id, round_revision: v.quiet_cast.round_revision });
  };
  while (left()) {
    if (v.combat) { if (!await fought()) { faults.push(`${name}: the fight does not go on: ${JSON.stringify(why)}`); break; } continue; }
    const w = v.view, want = note(name, v);
    steps++;
    if (w.mode === "defeated") { if (!v.can_recover || !await intend({ type: "recover" })) break; continue; }
    if (v.spell_choices[0]) { const c = v.spell_choices[0]; if (!await intend({ type: "spell_choices", action: { type: "spell_choices", unit_id: c.unit_id, revision: c.revision, selection: c.recommended } })) break; continue; }
    if (w.document && chance() < 0.8) { await intend({ type: "close_document" }); continue; }
    if (w.pending_check) { await intend(chance() < 0.2 ? { type: "cancel" } : { type: "decide_check", decision: w.pending_check.id, option: one(w.pending_check.options) }); continue; }
    if (rooms && v.room_map_available && !tried.room) { tried.room = 1; await casts(); await walked(); break; }
    const offers = [...w.speakers.map((a) => [a, { type: "talk", actor: a }]), ...w.actions.filter((a) => !a.room_map).map((a) => [a.id, { type: "execute", action: a.id, ...(a.confirmation && { confirmed: true }), ...(a.hero_required && { hero: one(v.eligible_heroes)?.id }) }]), ...w.exits.map((e) => [e.id, { type: "travel", route: e.id, ...(e.confirmation && { confirmed: true }) }])], by = new Map(offers), far = land(v), arc = (a) => [a.id, { type: "regional_arc", arc: a.arc, method: a.method, params: a.params }];
    if (far) { by.clear(); for (const a of [...far.actions, ...far.local_exits ?? [], ...far.travel_legs ?? []]) if (a.enabled) by.set(...arc(a)); by.set("home", { type: "regional_arc", arc: "hub", method: "return_to_castle", params: {} }); }
    else for (const a of v.regional_arcs?.available_arcs ?? []) if (a.launch_intent) by.set(a.id, a.launch_intent);
    if (!far) for (const h of v.regional_arcs?.hub_hooks ?? []) if (h.enabled) by.set(...arc(h));
    const goal = goals[at]?.replace(/^\?/, "");
    if (goal && (region && at === 0 || chance() >= aside)) {
      const to = by.get(goal) ?? (goal.endsWith(":") ? [...by].find(([id]) => id.startsWith(goal))?.[1] : null) ?? by.get(w.exits.find((e) => e.destination === goal)?.id);
      if (to || goals[at][0] === "?" || w.location === goal) { at++; if (to && !await intend(to, goal)) continue; continue; }
    }
    // something the browser version offers, whatever was tried least of all
    const all = want ?? look({ campaign: v, room: {} }), many = [...all.buttons, ...Object.values(all.panels).flatMap((p) => p.buttons ?? Object.values(p.heroes).flatMap((h) => [...h.buttons, ...h.lists.flatMap((l) => l.options.map((o) => ({ off: l.off, sends: o.value === l.now ? [] : o.sends })))]))].filter((b) => !b.off && b.sends?.[0]?.type && may_go(b.sends[0]) && !(b.sends[0].type === "rest" && b.sends[0].kind === "long" && nights > 2) && !/abandon|attack/.test(b.sends[0].action ?? "")), kind = (b) => [b.sends[0].type, b.sends[0].action ?? b.sends[0].operation ?? b.sends[0].ability ?? b.sends[0].route ?? "", b.sends[0].method ? b.sends[0].method + JSON.stringify(b.sends[0].params ?? {}) : ""].join(" ").trim();
    const away = goal ? many.filter((b) => b.sends[0].type !== "travel") : many, from = away.length ? away : many;
    if (!from.length) { faults.push(`${name}: nothing to do at ${w.location}`); break; }
    const least = Math.min(...from.map((b) => tried[kind(b)] ?? 0)), next = one(from.filter((b) => (tried[kind(b)] ?? 0) <= least));
    tried[kind(next)] = (tried[kind(next)] ?? 0) + 1;
    if (next.sends[0].kind === "long") nights++;
    await intend(next.sends[0], kind(next));
  }
  if (rooms && !tried.room && v.room_map_available) { await casts(); await walked(); }
  ends.push(`${name}: as far as ${v.view.location} in ${steps} steps, goal ${at} of ${goals.length}`);
  await ask(`/campaigns/${v.id}/saves`, { name: `Before ${name}`, revision: v.revision });
  rows.push(...(await get("/campaigns")) ?? []);
  manual.push(...(await get("/campaign-saves")) ?? []);
}

const talk = ["loc.bm.temple", "?actor.bm.mara", "action.bm.accept_survey", "action.bm.accept_supplies", "?action.bm.history", "action.bm.leave_temple", "loc.bm.harbor", "loc.bm.inn", "?actor.bm.oren", "action.bm.read_note", "?action.bm.leave_inn", "loc.bm.harbor", "loc.bm.landing"];
const straight = ["loc.bm.temple", "?actor.bm.mara", "action.bm.accept_survey", "action.bm.leave_temple", "loc.bm.harbor", "loc.bm.landing", "action.bm.attack_scavengers"];
const ways = [{ name: "the first commission", goals: [...talk, "?actor.bm.tavin", "action.bm.agree_scavengers", "loc.bm.tower", "loc.bm.beacon"], chance: 0.25 }, { name: "by chance", chance: 1 }, { name: "a lost fight", goals: [...straight, "?action.bm.attack_scavengers"], chance: 0 },
  { name: "a fight", goals: straight, chance: 0, fights: "win" }, { name: "level 5, town", level: 5, goals: ["loc.bmu.dax", "?actor.bmu.wenna"], chance: 0.8 }, { name: "level 5, herbarium", level: 5, goals: ["loc.bmu.gate", "?actor.bmu.ilvaren", "action.bmb.survey.accept", "?action.bmu.leave_gate", "loc.bmb.apron", "loc.bmb.fork", "loc.bmb.herbarium"], chance: 0.05, rooms: true },
  ...regions()];
/** The errands of a region, each fight settled the short way. */
function regions() {
  const enter = (id) => [`blackmarsh_borders_${id}`], b1 = (...l) => l.map((x) => (/^(leg|local):|^home$/.test(x) ? "?" + x : "?b1:" + x)), b2 = (...l) => l.map((x) => (/^(leg|local):|^home$/.test(x) ? "?" + x : "?b2:" + x));
  const isle = ["leg:leg.bm.0913_to_0912:fwd", "accept_signal", "local:loc.bmb1.signal_tower", "light_signal", "deter_shore", "local:loc.bmb1.fishing_dock", "settle_signal", "leg:leg.bm.0913_to_0912:rev"], keep = ["leg:leg.bm.0913_to_1113:fwd", "hear_r10", "muster", "local:loc.bmb1.inuacus_hall", "question_causari", "report_slant", "local:loc.bmb1.inuacus_gate", "leg:leg.bm.0913_to_1113:rev"];
  const caravan = ["leg:leg.bm.0913_to_0407:fwd", "local:loc.bmb1.blackoak_hall", "accept_caravan", "local:loc.bmb1.blackoak_gate", "home"], hollow = ["leg:leg.bm.0407_to_0702:fwd", "local:loc.bmb1.caravan_wagons", "quick_troll_wagons", "ledger", "strongbox", "local:loc.bmb1.caravan_hollow", "quick_prowlers", "drive_carrion", "local:loc.bmb1.caravan_wagons", "local:loc.bmb1.caravan_ridge", "leg:leg.bm.0407_to_0702:rev", "local:loc.bmb1.blackoak_hall", "settle_caravan"];
  const march = ["leg:leg.bm.0913_to_0407:fwd", "local:loc.bmb1.blackoak_hall", "accept_sigrun", "local:loc.bmb1.blackoak_gate", "leg:leg.bm.0407_to_0107:fwd", "quick_s1", "local:loc.bmb2.march_baggage", "sabotage_s2", "local:loc.bmb2.march_command", "parley_s3", "local:loc.bmb2.march_baggage", "local:loc.bmb2.march_ridge", "leg:leg.bm.0407_to_0107:rev", "local:loc.bmb1.blackoak_hall", "settle_sigrun", "local:loc.bmb1.blackoak_gate"];
  const ruin = ["leg:leg.bm.0407_to_0309:fwd", "plaque", "local:loc.bmb2.keep_alembic_wing", "quick_jellies", "local:loc.bmb2.keep_great_hall", "quick_pudding", "local:loc.bmb2.keep_alembic_wing", "local:loc.bmb2.keep_portico", "leg:leg.bm.0407_to_0309:rev"], court = ["leg:leg.bm.0913_to_0407:rev", "leg:leg.bm.0913_to_1316:fwd", "local:loc.bmb2.jorvik_market", "inspect_market", "envoy", "local:loc.bmb2.jorvik_manor", "accord", "combat_maracan"];
  const all = { "errands of Borders, part 1": ["slice1", 6, [...b1(...isle, ...keep, ...caravan), ...enter("slice1"), ...b1(...hollow)]], "errands of Borders, part 2": ["slice2", 7, [...b2(...march), "?home", ...enter("slice2"), ...b2(...ruin, ...court)]], "Borders by chance, part 1": ["slice1", 6, []], "Borders by chance, part 2": ["slice2", 7, []] };
  // Legacy begins in the castle, has one part and a chain of its own there
  const l1 = (...l) => l.map((x) => (/^(hub|leg_travel):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?l1:" + x)), to = (...l) => l.map((x) => "leg_travel:loc." + x), legacy = ["blackmarsh_legacy_slice1"];
  const pact = [...to("bml.coven_landing", "bml.coven_shrine"), "parley", ...to("bml.coven_landing", "bm.temple", "bmu.gate", "bml.bluff_overlook"), "observe", ...to("bml.gatehouse")];
  const conclave = {
    "errands of Legacy": [...legacy, ...l1("offer", "accept", "scroll:daylight", ...pact, "shutter:shutter.bml.gatehouse:", "shutter:shutter.bml.gatehouse:", "ward:encounter.bml.gatehouse", "quick:encounter.bml.gatehouse", "retreat_bluff", "bluff_short_rest", ...to("bml.gatehouse", "bml.scriptorium"), "shutter:shutter.bml.scriptorium:", "quick:encounter.bml.scriptorium", "doc_ledger", "home", ...legacy, ...to("bml.gatehouse", "bml.barracks"), "ward:encounter.bml.barracks", "quick:encounter.bml.barracks", ...to("bml.sanctum"), "shutter:shutter.bml.sanctum:", "quick:encounter.bml.darkheart", "doc_orders", "retreat_bluff", ...to("bmu.gate"), "deliver_ledger", "deliver_orders", ...to("bm.temple"), "settle_full", "temple_restore:", ...to("bm.inn"), "inn_long_rest")],
    "Legacy by way of the castle": ["?loc.bm.temple", ...l1("hub:legacy:offer", "hub:legacy:accept", "hub:legacy:open", ...pact, "quick:encounter.bml.gatehouse", ...to("bml.scriptorium"), "combat:encounter.bml.scriptorium", ...to("bmu.gate", "bm.temple"), "temple_restore:", ...to("bml.coven_landing", "bml.coven_shrine"), "coven_restore:", ...to("bml.coven_landing", "bm.temple", "bmu.gate", "bml.bluff_overlook", "bml.gatehouse", "bml.barracks"), "ward:encounter.bml.barracks", "combat:encounter.bml.barracks", "home")],
    "Legacy against the coven": [...legacy, ...l1("offer", "accept", ...to("bml.coven_landing", "bml.coven_shrine"), "combat_coven", ...to("bml.coven_landing", "bm.temple", "bmu.gate", "bml.bluff_overlook"), "observe", ...to("bml.gatehouse"), "quick:encounter.bml.gatehouse", "retreat_bluff", ...to("bmu.gate", "bm.temple"), "settle_partial")],
    "Legacy by chance": [...legacy] };
  const bmo = (...l) => l.map((x) => (/^(bmo:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?bmo:" + x)), bmoTo = (...l) => l.map((x) => "bmo:travel:loc.bmo." + x);
  const ost = {
    "errands of Ostrobard, part 1": ["slice1", 6, ["hub:ostrobard:enter", ...bmo("1305:banquet_heroic", "1305:refute_r20", "buy:rednut_lure_basket", "buy:pyrocantha_salve", "prep:pyrocantha", ...bmoTo("wedmor_1002"), "1002:herders", "1002:roundup", "buy:salted_rations_pack", ...bmoTo("centaur_range_1103"), "1103:parley", ...bmoTo("wedmor_1002"), "1002:settle_herd", "home", "blackmarsh_ostrobard_slice1", ...bmoTo("muncaester_1305", "egberts_farm_1503"), "1503:survey", "1503:lure", ...bmoTo("muncaester_1305"), "1305:debrief")]],
    "errands of Ostrobard, part 2": ["slice2", 9, ["blackmarsh_ostrobard_slice2", ...bmo("1302:brief", "1302:combat", "1302:patrol", "1302:cold_iron", ...bmoTo("ethanfeld_1506"), "1506:brief", "1506:volley", "buy:dragonbane_signal_flares", "buy:feather_fall_token", "prep:feather", "home", "blackmarsh_ostrobard_slice2", ...bmoTo("roc_kill_1706"), "1706:recon", "1706:flare", "1706:stealth", ...bmoTo("ethanfeld_1506", "muncaester_1305"), "1305:banquet_measured", "1305:debrief", "rest:short")]],
    "Ostrobard by chance, part 1": ["slice1", 6, ["blackmarsh_ostrobard_slice1"]],
    "Ostrobard by chance, part 2": ["slice2", 9, ["blackmarsh_ostrobard_slice2"]],
  };
  const rv = (...l) => l.map((x) => (/^(rv_travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?rv:" + x)), rvTo = (...l) => l.map((x) => "rv_travel:loc.bmr." + x);
  const raven = {
    "errands of Raven, part 1": ["slice1", 7, ["hub:raven:enter", ...rv("s1_offer", "s1_accept", "shop:oil_bundle_10", "shop:alchemists_fire", "shop:torch_bundle_10", "shop:potion_of_healing", ...rvTo("rinisar_ridge"), "obs_1905", ...rvTo("rinisar_camp"), "sabotage_split", "sabotage_rout", "doc_rinisar", "cache:cache.bmr.rinisar_quarter_chest", "home", "blackmarsh_raven_slice1", ...rvTo("rinisar_ridge", "hydra_approach"), "obs_1701", ...rvTo("hydra_cave"), "retreat_hydra", ...rvTo("hydra_cave"), "seal_hydra", "seal_hydra", ...rvTo("hydra_approach", "wessex_keep"), "deliver_rinisar", "s1_settle_full", "s1_settle_partial", "short_rest")]],
    "errands of Raven, part 2": ["slice2", 9, ["blackmarsh_raven_slice2", ...rv("s2_offer", "s2_accept", ...rvTo("bateater_hollow"), "parley_1911", "parley_1911", "combat_1911", ...rvTo("tribute_gate", "tribute_hall"), "steal_ledger", "steal_ledger", "blackmail_kinkaris", "claim_ledger", "cache:cache.bmr.tribute_strongbox", ...rvTo("tribute_gate", "bloodcrusher_ledge"), "ally_suduk", ...rvTo("taldane_ridge"), "obs_2306", "home", "blackmarsh_raven_slice2", ...rvTo("bloodcrusher_ledge", "tribute_gate", "raven_ravines"), "split_council", "split_council", ...rvTo("raven_stockade"), "revolt:smuggle_iron", "revolt:smuggle_iron", "revolt:cut_overseer_chains", "revolt:cut_overseer_chains", "revolt:rig_watch_bell", "revolt:rig_watch_bell", ...rvTo("raven_ravines", "elana_sanctum"), "combat_1807", "truce_1807", "doc_scytheback", "cache:cache.bmr.elana_armory_coffer", ...rvTo("raven_ravines", "tribute_gate", "bateater_hollow", "wessex_keep"), "deliver_scytheback", "s2_settle_full", "s2_settle_partial")]],
    "Raven by chance, part 1": ["slice1", 7, ["blackmarsh_raven_slice1"]],
    "Raven by chance, part 2": ["slice2", 9, ["blackmarsh_raven_slice2"]],
  };
  const vs = (...l) => l.map((x) => (/^(vs_travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?vs:" + x)), vsTo = (...l) => l.map((x) => "vs_travel:leg.bmv." + x);
  const vasan = {
    "errands of Vasan, part 1": ["slice1", 7, ["hub:vasan:enter", ...vs("bjarni", "provisions", ...vsTo("2411_to_2706"), "crab_sport", "crab_sport", "cache:cache.bmv.crab_wreck", ...vsTo("2706_to_2411"), "home", "blackmarsh_vasan_slice1", ...vsTo("2411_to_2707"), "omen:severed_seal_2505", "omen:red_tide_1406", "omen:failing_heart_2704", ...vsTo("2707_to_2411", "2411_to_1515"), "tavis", "tavis_restore", "tavis_scroll:lesser_restoration", "tavis_scroll:daylight", ...vsTo("1515_to_2015"), "cove_sabotage", "cove_bluff", ...vsTo("2015_to_1406"), "egil_evade", "egil_evade", "egil_truce", ...vsTo("1406_to_2411"), "short_rest")]],
    "errands of Vasan, part 2": ["slice2", 9, ["blackmarsh_vasan_slice2", ...vs("ragnar_parley", "cache:cache.bmv.taldane_armory", "home", "hub:vasan:signet_inquire", "hub:vasan:signet_haggle", "hub:vasan:signet_redeem", "blackmarsh_vasan_slice2", "deliver_signet", "holmgang:encounter.bmv.taldane_ragnar", ...vsTo("2505_to_2704"), "stabilize", "broker", ...vsTo("2704_to_2509"), "gamla_parley", "gamla_parley", ...vsTo("2509_to_moot"), "settle:daretop_accord", "settle:ragnar_retained", "settle:contested_standoff", "short_rest")]],
    "Vasan by chance, part 1": ["slice1", 7, ["blackmarsh_vasan_slice1"]],
    "Vasan by chance, part 2": ["slice2", 9, ["blackmarsh_vasan_slice2"]],
  };
  const sb = (...l) => l.map((x) => (/^(sb:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?sb:" + x)), sbTo = (...l) => l.map((x) => "sb:travel:loc.bmsb." + x);
  const sbay = {
    "errands of Smoking Bay, part 1": ["slice1", 9, ["hub:smoking_bay:enter", ...sb("craft:potion_water_breathing", ...sbTo("neptar_grotto"), "prep:wb_potion", "1107:pledge", ...sbTo("maelstrom_0909"), "0909:stealth", ...sbTo("imperial_fleet_1112"), "1112:stealth", ...sbTo("harbor_viz_club"), "viz:join_club_invite", "viz:sell_mazardan", "craft:trident_of_the_reef_plus1", "craft:cloak_of_the_tides", "home", "blackmarsh_smoking_bay_slice1", ...sbTo("imperial_fleet_1112", "ochre_lagoon_1816"), "1816:salvage", ...sbTo("ochre_ship_2618"), "2618:accord", "rest:short")]],
    "errands of Smoking Bay, part 2": ["slice2", 11, ["blackmarsh_smoking_bay_slice2", ...sb("2114:wait_moon", "2114:escort", ...sbTo("viz_pillars_2410"), "prep:wb_ritual", "2410:infuse2", ...sbTo("azure_grottos_2416"), "2416:trial", "2416:treaty", ...sbTo("viz_pillars_2410"), "2410:infuse2", "2410:infuse2", "home", "blackmarsh_smoking_bay_slice2", ...sbTo("azure_grottos_2416", "crystalline_2714"), "2714:survey", "2714:seal_pillars", ...sbTo("azure_grottos_2416", "dragon_turtle_1914"), "1914:withdraw", "1914:tribute", "rest:short")]],
    "Smoking Bay by chance, part 1": ["slice1", 9, ["blackmarsh_smoking_bay_slice1"]],
    "Smoking Bay by chance, part 2": ["slice2", 11, ["blackmarsh_smoking_bay_slice2"]],
  };
  const dm = (...l) => l.map((x) => (/^(bmdm:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?bmdm:" + x)), dmTo = (...l) => l.map((x) => "bmdm:travel:loc.bmdm." + x);
  const dmount = {
    "errands of Dragon Mountain, part 1": ["slice1", 10, ["hub:dragon_mountain:enter", ...dm("1506:brief", "buy:fire_resistance_draught", "buy:silvered_anchor_bolts", "buy:cliff_piton_kit", "buy:smoke_ward_incense", "buy:dragonbane_rations", "prep:fire_res", "prep:anchor_bolts", ...dmTo("ruined_settlement_1902"), "1902:survey", "1902:stealth_mines", "home", "blackmarsh_dragon_mountain_slice1", ...dmTo("scytheback_caverns_2105"), "2105:scout", "2105:disrupt_pact", ...dmTo("ethanfeld_1506"), "1506:debrief_slice1", "rest:short")]],
    "errands of Dragon Mountain, part 2": ["slice2", 11, ["blackmarsh_dragon_mountain_slice2", ...dm("1307:parley", ...dmTo("mountain_slopes_1309"), "1309:ascend", "1309:combat_flyers", "1309:stealth_viz", ...dmTo("wizards_isle_1309"), "1309:test_riddle", "home", "blackmarsh_dragon_mountain_slice2", "1309:escort_accord", "1506:debrief_arc", "rest:short")]],
    "Dragon Mountain by chance, part 1": ["slice1", 10, ["blackmarsh_dragon_mountain_slice1"]],
    "Dragon Mountain by chance, part 2": ["slice2", 11, ["blackmarsh_dragon_mountain_slice2"]],
  };
  const ww = (...l) => l.map((x) => (/^(bmww:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?bmww:" + x)), wwTo = (...l) => l.map((x) => "bmww:travel:loc.bmww." + x);
  const wwilds = {
    "errands of Western Wilds, part 1": ["slice1", 7, ["hub:western_wilds:enter", ...ww("0217:brief", "buy:fey_iron_bell", "buy:bolzak_trail_rations", ...wwTo("boar_valley_0318"), "0318:bypass", ...wwTo("oldan_hold_0217", "pendar_crags_0211"), "0211:scout", "0211:usurper", "home", "blackmarsh_western_wilds_slice1", ...wwTo("kobold_grove_0413"), "0413:observe", "0413:truce", ...wwTo("nixie_islands_0415"), "0415:survey", "0415:escort", ...wwTo("lake_king_court_0515"), "0515:audience", "0515:reunite", ...wwTo("oldan_hold_0217"), "0217:sell_viz", "0217:banquet", "rest:short")]],
    "errands of Western Wilds, part 2": ["slice2", 10, ["blackmarsh_western_wilds_slice2", ...ww("0105:study", "0105:accord", ...wwTo("oldan_hold_0217"), "buy:thunder_chime_bomb", "buy:silvered_rope_pitons", "buy:acid_ward_elixir", "prep:thunder_bomb", "commission:gamli_viz_alloy_edge", "home", "blackmarsh_western_wilds_slice2", ...wwTo("ruchill_burn_0616"), "0616:survey", "viz:cast_ff", "0616:cross", "0616:combat", "0616:stealth", ...wwTo("oldan_hold_0217"), "0217:sell_viz", "commission:bolzak_acid_mantle", ...wwTo("black_dragon_fen_0214"), "prep:acid_res", "0214:recon", "0214:tribute", ...wwTo("oldan_hold_0217"), "0217:debrief_arc", "rest:short")]],
    "Western Wilds by chance, part 1": ["slice1", 7, ["blackmarsh_western_wilds_slice1"]],
    "Western Wilds by chance, part 2": ["slice2", 10, ["blackmarsh_western_wilds_slice2"]],
  };
  const sf = (...l) => l.map((x) => (/^(sf:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?sf:" + x)), sfTo = (...l) => l.map((x) => "sf:travel:loc.bmsf." + x);
  const sfront = {
    "errands of Southern Frontier, part 1": ["slice1", 7, ["hub:southern_frontier:enter", ...sf("1518:brief", "1518:audit_maracan", "buy:giant_bane_caltrops", "buy:frontier_rations", "prep:giant_bane_caltrops", ...sfTo("hill_giant_steading_1217"), "1217:scout", "1217:stampede", "home", "blackmarsh_southern_frontier_slice1", ...sfTo("smuggler_isles_1306"), "1306:survey", "1306:truce", ...sfTo("norbury_castle_1518"), "1518:seal_charter", "rest:short")]],
    "errands of Southern Frontier, part 2": ["slice2", 9, ["blackmarsh_southern_frontier_slice2", ...sf("buy:fire_ward_oil", "buy:marsh_wader_stakes", "buy:silvered_moon_oil", "prep:fire_ward_oil", ...sfTo("chimera_island_1014"), "1014:observe", "1014:fight", "1014:smoke", "home", "blackmarsh_southern_frontier_slice2", ...sfTo("shelleater_clans_1609"), "prep:marsh_wader_stakes", "1609:scout", "1609:arbitrate", ...sfTo("weretiger_monolith_1709"), "1709:study_stone", "1709:wait_moon", "1709:watch_rites", "prep:silvered_moon_oil", "1709:accord", ...sfTo("norbury_castle_1518"), "1518:debrief", "rest:short")]],
    "Southern Frontier by chance, part 1": ["slice1", 7, ["blackmarsh_southern_frontier_slice1"]],
    "Southern Frontier by chance, part 2": ["slice2", 9, ["blackmarsh_southern_frontier_slice2"]],
  };
  const gw = (...l) => l.map((x) => (/^(gw:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?gw:" + x)), gwTo = (...l) => l.map((x) => "gw:travel:loc.bmgw." + x);
  const gshire = {
    "errands of Greywoods & Shire, part 1": ["slice1", 6, ["hub:greywoods_shire:enter", ...gw("0610:brief", "buy:holbein_alkali_lime", "buy:ashdown_antivenom", "buy:shire_provisions", "0610:mediate", ...gwTo("strangeholms_0409"), "0409:consult", "prep:holbein_alkali_lime", "0409:seal_seepage", "home", "blackmarsh_greywoods_shire_slice1", ...gwTo("ashdown_0608"), "0608:brief", "prep:ashdown_antivenom", "0608:muster", ...gwTo("greenton_sack_0610"), "0610:seal_warrant", "rest:short")]],
    "errands of Greywoods & Shire, part 2": ["slice2", 8, ["blackmarsh_greywoods_shire_slice2", ...gw("0804:audience", "0804:enter_temple", "0804:zenith_blessing", "0804:return_towers", "0804:viz_pact", "home", "blackmarsh_greywoods_shire_slice2", ...gwTo("greenton_sack_0610"), "buy:grey_ash_ward", ...gwTo("stardell_falls_0804", "planar_fire_breach_0605"), "0605:scout", "prep:stardell_viz_flask", "prep:grey_ash_ward", "0605:fight", "0605:sluice", ...gwTo("rednut_snake_dens_0302"), "0302:survey", "0302:convoy", ...gwTo("stardell_falls_0804"), "0804:debrief", "rest:short")]],
    "Greywoods & Shire by chance, part 1": ["slice1", 6, ["blackmarsh_greywoods_shire_slice1"]],
    "Greywoods & Shire by chance, part 2": ["slice2", 8, ["blackmarsh_greywoods_shire_slice2"]],
  };
  const nw = (...l) => l.map((x) => (/^(nw:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?nw:" + x)), nwTo = (...l) => l.map((x) => "nw:travel:loc.bmnw." + x);
  const nwilds = {
    "errands of Northeast Wilds, part 1": ["slice1", 7, ["hub:northeast_wilds:enter", ...nw("2306:scout", "buy:pixie_honey_bells", "buy:cold_iron_pitch", "buy:wild_north_rations", "2306:parley", ...nwTo("pixie_village_2203"), "2203:observe", "prep:cold_iron_pitch", "2203:riddles", "home", "blackmarsh_northeast_wilds_slice1", ...nwTo("crimson_hills_2306"), "2306:seal_warrant", "rest:short")]],
    "errands of Northeast Wilds, part 2": ["slice2", 10, ["blackmarsh_northeast_wilds_slice2", ...nw("2201:inspect", "2201:wait_full_moon", "2201:consecrate", "home", "blackmarsh_northeast_wilds_slice2", ...nwTo("crimson_hills_2306"), "buy:silvered_moon_salts", "buy:pixie_honey_bells", "buy:alkali_ant_balm", "buy:cold_iron_pitch", ...nwTo("ant_warrens_2401"), "2401:survey", "2401:enter_chamber", "prep:silvered_moon_salts", "prep:pixie_honey_bells", "prep:alkali_ant_balm", "prep:cold_iron_pitch", "2401:return_valley", "2401:enter_chamber", "2401:fight_queen", "2401:cull_pollen", "2401:assay_cube", ...nwTo("black_stone_castle_2201"), "2201:debrief", "rest:short")]],
    "Northeast Wilds by chance, part 1": ["slice1", 7, ["blackmarsh_northeast_wilds_slice1"]],
    "Northeast Wilds by chance, part 2": ["slice2", 10, ["blackmarsh_northeast_wilds_slice2"]],
  };
  const ci = (...l) => l.map((x) => (/^(ci:travel|hub):|^home$|^blackmarsh_/.test(x) ? "?" + x : "?ci:" + x)), ciTo = (...l) => l.map((x) => "ci:travel:loc.bmci." + x);
  const cintrigue = {
    "errands of Castle Intrigue, part 1": ["slice1", 7, ["hub:castle_intrigue:enter", ...ci("merry_legs:brief", "merry_legs:eavesdrop", ...ciTo("abrams_caravan_quarter"), "abrams:audit", "abrams:charter", ...ciTo("driftwood_isle"), "driftwood:search", ...ciTo("thornbrush_island"), "thornbrush:calm", ...ciTo("abrams_caravan_quarter", "temple_of_thoth"), "thoth:seal", "buy:antitoxin_tonic", "buy:thoth_sun_lens", "prep:antitoxin_tonic", "home", "blackmarsh_castle_intrigue_slice1", ...ciTo("emporium_arcane"), "emporium:thil", "buy:alchemist_tinder", "buy:vault_anchor_ward", ...ciTo("honorable_men_cellar"), "cellar:parley", ...ciTo("abrams_caravan_quarter", "sandstone_island"), "sandstone:infiltrate", ...ciTo("abrams_caravan_quarter", "emporium_arcane"), "emporium:sell_viz", ...ciTo("temple_of_thoth"), "thoth:decipher", ...ciTo("merry_legs_hall"), "rest:short")]],
    "errands of Castle Intrigue, part 2": ["slice2", 9, ["blackmarsh_castle_intrigue_slice2", ...ci("vault:unseal", ...ciTo("temple_of_thoth"), "buy:antitoxin_tonic", "buy:thoth_sun_lens", ...ciTo("emporium_arcane"), "emporium:thil", "buy:alchemist_tinder", "buy:vault_anchor_ward", ...ciTo("deep_vault_gallery"), "prep:antitoxin_tonic", "prep:thoth_sun_lens", "prep:vault_anchor_ward", "prep:alchemist_tinder", "gallery:fight", "gallery:passphrase", "home", "blackmarsh_castle_intrigue_slice2", ...ciTo("deep_vault_scriptorium"), "scriptorium:survey", "scriptorium:mirrors", ...ciTo("deep_vault_crucible"), "crucible:inspect", "crucible:stabilize", "accord:council_and_thoth", ...ciTo("deep_vault_scriptorium", "deep_vault_gallery", "merry_legs_hall"), "rest:short")]],
    "Castle Intrigue by chance, part 1": ["slice1", 7, ["blackmarsh_castle_intrigue_slice1"]],
    "Castle Intrigue by chance, part 2": ["slice2", 9, ["blackmarsh_castle_intrigue_slice2"]],
  };
  return [...Object.entries(all).map(([name, [part, level, goals]]) => ({ name, level, region: "borders", part, goals: [...enter(part), ...goals], chance: goals.length ? 0.1 : 0.9, fights: "win" })), ...Object.entries(conclave).map(([name, goals]) => ({ name, level: 8, region: "legacy", goals, chance: goals.length > 1 ? 0.06 : 0.9, ...(name.includes("castle") ? { fights: "lose", leaves: 4 } : { fights: "win" }) })), ...Object.entries(ost).map(([name, [part, level, goals]]) => ({ name, level, region: "ostrobard", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Ostrobard, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(raven).map(([name, [part, level, goals]]) => ({ name, level, region: "raven", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Raven, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(vasan).map(([name, [part, level, goals]]) => ({ name, level, region: "vasan", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Vasan, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(sbay).map(([name, [part, level, goals]]) => ({ name, level, region: "smoking_bay", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Smoking Bay, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(dmount).map(([name, [part, level, goals]]) => ({ name, level, region: "dragon_mountain", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Dragon Mountain, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(wwilds).map(([name, [part, level, goals]]) => ({ name, level, region: "western_wilds", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Western Wilds, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(sfront).map(([name, [part, level, goals]]) => ({ name, level, region: "southern_frontier", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Southern Frontier, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(gshire).map(([name, [part, level, goals]]) => ({ name, level, region: "greywoods_shire", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Greywoods & Shire, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(nwilds).map(([name, [part, level, goals]]) => ({ name, level, region: "northeast_wilds", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Northeast Wilds, part 2") ? { leaves: 2 } : {}) })), ...Object.entries(cintrigue).map(([name, [part, level, goals]]) => ({ name, level, region: "castle_intrigue", part, goals, chance: goals.length > 1 ? 0.08 : 0.9, fights: "win", ...(name.includes("errands of Castle Intrigue, part 2") ? { leaves: 2 } : {}) }))];      // whoever only ends turns against a wraith comes away with fewer hit points to have
}
const alone = process.argv.indexOf("--way");
if (alone > 0) {      // one player in a process of its own
  const way = ways[process.argv[alone + 1]];
  await play(await serve(0, way.level), Number(process.argv[alone + 1]), way);
  for (const s of servers) s.kill();
  writeFileSync(process.argv[alone + 2], JSON.stringify({ cases, ends, faults, refused, rows, manual }));
  await sleep(400);
  rmSync(temp, { recursive: true, force: true, maxRetries: 8 });
  process.exit(0);
}
const start = Date.now();
const only = process.env.WAYS?.split(",").map(Number);
const queue = ways.map((way, i) => [way, i]).filter(([, i]) => !only || only.includes(i));
await Promise.all([...Array(Math.min(12, queue.length)).keys()].map(async () => {
  while (queue.length) {
    const [way, i] = queue.shift();
    await new Promise((done) => {
      const file = join(temp, `way${i}.json`);
      let said = "";
      const f = fork(fileURLToPath(import.meta.url), [godot, String(limit / 1000), "--way", String(i), file], { silent: true });
      for (const s of [f.stdout, f.stderr]) s.on("data", (d) => (said += d));
      f.on("close", () => {
        if (!existsSync(file)) faults.push(`${way.name}: broke off: ${said.slice(-600)}`);
        else { const r = JSON.parse(readFileSync(file, "utf8")); for (const [to, from] of [[ends, r.ends], [faults, r.faults], [refused, r.refused], [rows, r.rows], [manual, r.manual], [cases, r.cases]]) for (const x of from) to.push(x); console.log(`${((Date.now() - start) / 1000).toFixed(0)} s: ${r.ends.join(", ")}, ${r.cases.length} states`); }
        done();
      });
    });
  }
}));
const walked = cases.length;
for (const file of (process.argv[4] ?? "-").split(",")) if (file && file !== "-") for (const l of readFileSync(file, "utf8").split("\n")) if (l) { let c; try { c = JSON.parse(l); } catch { continue; } note("a game that was played", c.campaign, c.room ?? {}); }
// the lists of saves: as the server gave them, and in every shape they can have
const live = { kind: "live_checkpoint", available: true, revision: 7, checkpoint_id: "check-1", reason: null }, before = { kind: "precombat", available: true, revision: 7, checkpoint_id: null, reason: null };
const shapes = rows.length ? [[], [live], [before], [live, before], [{ ...live, available: false, reason: "The server has changed since this fight was saved." }, before], [{ ...live, available: false, reason: null }], [{ ...before, available: false, reason: "No checkpoint." }]].flatMap((o, i) => [true, false].map((on) => ({ ...rows[0], id: `row-${i}-${on}`, interrupted_combat: o.length > 0, recovery_options: o, live_combat_autosave: on }))).concat([{ ...rows[0], id: "row-x", party_name: "", unavailable_reason: "This expedition needs a newer version." }]) : [];
if (!rows.length || !manual.length) faults.push("no expedition and no save was listed");
const lists = [...rows, ...shapes], names = [...manual, ...(manual[0] ? [{ ...manual[0], id: "save-x", name: "An old one", unavailable_reason: "This save was made by another version.", can_load: false, can_load_precombat: false }, { ...manual[0], id: "save-older-fight", name: "Older combat save", mode: "combat", unavailable_reason: "This saved fight or decision needs an earlier rules version of the engine. You can still load from before it started.", can_load: false, can_load_precombat: true }, ...["combat", "defeated"].map((mode) => ({ ...manual[0], id: "save-" + mode, mode }))] : [])];
for (const more of [{}, { busy: true, pendingId: lists[0]?.id }, { problem: { id: lists[0]?.id, message: "Could not resume expedition." } }, { active: lists[0]?.id }]) { const c = { rows: lists, manual: names, busy: false, pendingId: null, problem: null, active: null, ...more }; cases.push({ from: `saves ${Object.keys(more)}`, ...c, want: saves(c) }); }
console.log(`${cases.length} states${walked < cases.length - 4 ? `, ${cases.length - 4 - walked} of them from games that were played` : ""}, ${((Date.now() - start) / 1000).toFixed(0)} s${refused.length ? `; refused by the server: ${[...new Set(refused)].slice(0, 12).join(", ")}` : ""}${faults.length ? "\nFAULT " + faults.join("\nFAULT ") : ""}`);
if (process.argv[5]) writeFileSync(process.argv[5], JSON.stringify(cases));      // to look at single ones: Godot --headless --path game-godot res://tests/same_campaign.tscn -- --cases <file>
const at_once = 12, sums = {};
let bad = 0;
await Promise.all([...Array(at_once).keys()].map((i) => new Promise((done) => {
  const file = join(temp, `cases${i}.json`);
  writeFileSync(file, JSON.stringify(cases.filter((_, n) => n % at_once === i)));
  const r = spawn(godot, ["--headless", "--path", game, "res://tests/same_campaign.tscn", "--", "--cases", file]);
  let out = "";
  for (const s of [r.stdout, r.stderr]) s.on("data", (d) => { out += d; if (/Failed to load script/.test(out)) r.kill(); });
  r.on("close", (code) => {
    const sum = out.match(/^SUM (.*)$/m);
    if (code || !sum) bad++;
    for (const [k, v] of Object.entries(sum ? JSON.parse(sum[1]) : {})) sums[k] = (sums[k] ?? 0) + v;
    const lines = out.split("\n").filter((l) => /FAULT|ERROR|^      |at: /.test(l) && !/leaked|cleanup|_free_rids|still in use|core.io.resource/.test(l)).slice(0, 40).join("\n");
    if (lines) console.log(lines);
    if (!sum) console.log(`FAULT part ${i} broke off with ${code}:\n${out.split("\n").slice(-12).join("\n")}`);
    done();
  });
})));
console.log(`compared: ${Object.entries(sums).map(([k, v]) => `${k} ${v}`).join(", ")}${bad ? "; NOT THE SAME" : "; all the same"}`);
await sleep(400);
rmSync(temp, { recursive: true, force: true, maxRetries: 8 });
process.exit(bad || faults.length ? 1 : 0);
