// Does Godot offer and send the same choices as the browser version, in the same state of the game?
//   node game-godot/tests/same_choices.mjs <Godot program> [seconds] [file to keep the states in]
// Starts eight rules servers of its own, one for each player (folders for saves: temporary). They play a sandbox fight, open every demonstration and some named test cases, ready every weapon and spell on the way, and ask the browser's own code (tests/browser_controls.mjs):
// clicks and right clicks on every tile, portraits, every button in every list with what it sends, slots, heights, shares, questions, tied heroes, the keys step by step, what is said about each target.
// tests/same_choices.gd then asks the real controls of the Godot version the same, in several processes side by side.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { look } from "./browser_controls.mjs";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), godot = process.argv[2], limit = Number(process.argv[3] ?? 40) * 1000;
const temp = mkdtempSync(join(tmpdir(), "godot-choices-")), sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync);
const servers = [];
async function serve(i) {      // a server for each player, because one does one thing at a time
  const tell = join(temp, `tell${i}.json`);
  servers.push(spawn(python, [join(game, "tests/serve_cases.py"), "--backend", process.env.BACKEND ?? join(project, "engine-backend"), "--data", join(temp, `data${i}`), "--tell", tell, "--parent", String(process.pid), "--log", join(temp, `log${i}.txt`)], { stdio: "ignore" }));
  for (let n = 0; n < 600 && !existsSync(tell); n++) await sleep(100);
  await sleep(100);
  return `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;
}

const cases = [], start = Date.now();
function player(base) {      // one session; several can play side by side
const session = randomUUID();
let incarnation = "", revision = "0", state = null;
const seenLists = new Set();
async function ask(path, body, method = "POST") {
  const headers = { "X-Game-Session": session, "Content-Type": "application/json" };
  if (method === "POST") Object.assign(headers, { "X-Request-Id": randomUUID(), "X-Game-Incarnation": incarnation, "If-Match": revision });
  const r = await fetch(base + path, { method, headers, body: body && JSON.stringify(body) }), j = await r.json();
  if (!r.ok) return false;
  incarnation = r.headers.get("X-Game-Incarnation"); revision = r.headers.get("X-State-Revision"); state = j;
  return true;
}
const act = (action, pb) => ask("/game/action", { action, ...(pb && { playback_id: pb.id, playback_epoch: state.playback_epoch }) });
function note(from) {
  if (state.playback || state.move_playback) return;
  const lists = `${state.selected_unit_id} ${state.combat_actions?.map((a) => a.id + a.enabled)}`, new_ = !seenLists.has(lists);      // the long lists once for each hero and what they can do
  seenLists.add(lists);
  cases.push({ from, state, want: look(state, { lists: new_ || (state.flight_moves?.length ?? 0) > 0 }) });
}
async function ready(from, most) {      // weapons and spells, each once
  note(from);
  const me = state.selected_unit_id;
  for (const a of me ? state.combat_actions ?? [] : []) {
    if (!a.enabled || !["attack", "spell"].includes(a.group) || ["none", "self"].includes(a.target_filter) || a.id === "thaumaturgy" || most-- <= 0) continue;
    if (!(await act({ type: "arm", unit_id: me, action_id: a.id }))) continue;
    note(`${from}, ${a.id}`);
    for (let n = 0; n < 2 && state.armed_action_id === a.id; n++) {      // as far as before the last click: a slot, an area, targets
      const area = state.area_aim_tiles?.[Math.floor((state.area_aim_tiles?.length ?? 0) / 2)], target = (state.attackable_unit_ids ?? []).find((t) => !(state.selected_target_ids ?? []).includes(t.unit_id));
      if (n === 0 && state.cast_slot_choices?.length > 1 && await act({ type: "cast", unit_id: me, ability_id: a.id, slot_level: state.cast_slot_choices.at(-1) })) note(`${from}, ${a.id}, slot`);
      const more = a.target_filter === "area" ? !state.area_target && area && { target: { x: area.x, y: area.y } } : (state.cast_requires_confirmation || state.cast_target_limit > 1 || ["guidance", "blindness_deafness", "bless"].includes(a.id)) && target && { target_id: target.unit_id };
      if (!more || !(await act({ type: "cast", unit_id: me, ability_id: a.id, ...more }))) break;
      note(`${from}, ${a.id}, aimed ${n + 1}`);
    }
    if (state.armed_action_id) await act({ type: "arm", unit_id: me, action_id: null });
  }
}
/** Flying (heights) and healing to share out begin with one particular cast; whoever can do it does it on themself. */
async function special(from, id) {
  for (const u of state.units.filter((u) => u.controller === "player" && u.hp > 0)) {
    if (state.selected_unit_id !== u.id && !(await act({ type: "select", unit_id: u.id }))) continue;
    if (!state.combat_actions?.some((a) => a.id === id && a.enabled)) continue;
    for (const more of [{}, { target_id: u.id }, { confirm: true }]) {
      if (await act({ type: "cast", unit_id: u.id, ability_id: id, ...more }) && state.playback) await act({ type: `settle_${state.playback.kind ?? "combat"}` }, state.playback);
      if (state.pending_decision || state.flight_moves?.length) break;
    }
    if (state.pending_decision || state.flight_moves?.length) return note(`${from}, ${id}`);
  }
  console.log(`FAULT ${from}: ${id} did not lead anywhere`);
  missed++;
}
async function onward(from, until) {
  const seen = new Set();
  for (let n = 0; n < 400 && Date.now() - start < until; n++) {
    const pb = state.playback ?? state.move_playback, d = state.pending_decision, me = state.units.find((u) => u.id === state.active_unit_id && u.controller === "player" && u.hp > 0);
    if (pb) { if (!(await act({ type: `settle_${pb.kind ?? "move"}` }, pb))) return; continue; }
    if (state.deployment_pending) { note(from); if (!(await act({ type: "confirm_deployment" }))) return; continue; }
    if (state.initiative_ties?.length) { note(from + ", tied"); if (!(await act({ type: "initiative_order", unit_ids: state.initiative_ties[0] }))) return; continue; }
    if (d) { note(`${from}, ${d.label}`); if (!(await act({ type: "decide", decision_id: d.id, option_id: d.options.at(-1).id, ...(d.allocations && { allocations: Object.fromEntries(d.allocations.map((a) => [a.unit_id, a.recommended])) }) }))) return; continue; }
    if (!me) { if (from === "sandbox" && await act({ type: "end_turn" })) continue; const p = state.units.find((u) => u.controller === "player"); if (p && state.selected_unit_id !== p.id && await act({ type: "select", unit_id: p.id })) await ready(from, 5); return; }
    if (state.selected_unit_id !== me.id && !(await act({ type: "select", unit_id: me.id }))) return;
    const turn = `${me.id} ${state.round_number}`;
    if (!seen.has(turn)) { seen.add(turn); await ready(from, from === "sandbox" ? 99 : 5); if (from !== "sandbox") return; }
    const foe = state.attackable_unit_ids?.[0], step = state.reachable_tiles?.[0];
    if (foe && state.combat_actions.some((a) => a.group === "attack" && a.enabled) && await act({ type: "attack", unit_id: me.id, target_id: foe.unit_id })) continue;
    if (step && !seen.has(turn + "w") && seen.add(turn + "w") && await act({ type: "move", unit_id: me.id, target: { x: step.x, y: step.y } })) continue;
    if (!(await act({ type: "end_turn" }))) return;
  }
}
return { ask, onward, special };
}
// test cases with what the demonstrations do not have: shares, sets of weapons, flying, nearly three hundred spells, tied heroes, alerts, many reactions
const named = ["keyboard-parity", "combat-controls", "status-spells", "initiative-ties", "combat-engine-healing", "c1-features", "c5-uncanny", "c5-fly", "c5-aid", "c5-mass-word", "c5-revivify", "action-surge-demo", "barbarian-level-four", "combat-engine-mastery", "reliability-supplies"];
const specials = { "case c5-fly": "fly", "case combat-engine-healing": "lay_on_hands" };
let missed = 0;
const names = [...readFileSync(join(project, "engine-backend/demo_catalog.py"), "utf8").split("SPECIAL_DEMOS = {")[1].split("}")[0].matchAll(/'(\w+)': '/g)].map((m) => m[1]);
const left = [...named.map((n) => "case " + n), ...names], refused = [], many = left.length;
await Promise.all([0, 1, 2, 3, 4, 5, 6, 7].map(async (i) => {
  const p = player(await serve(i));
  await p.ask("/game/state", undefined, "GET");
  if (i === 0) { await p.ask("/game/init?encounter=attacking&approach=S"); await p.onward("sandbox", limit * 0.8); }
  while (left.length && Date.now() - start < limit) {
    const name = left.shift();
    if (await p.ask(name.startsWith("case ") ? "/game/case/" + name.slice(5) : `/game/init?${name}_demo=true`)) { await p.onward(name, limit); if (specials[name]) { await p.ask("/game/case/" + name.slice(5)); await p.special(name, specials[name]); } } else refused.push(name);
  }
}));
for (const s of servers) s.kill();
console.log(`${cases.length} states, ${many - left.length - refused.length} of ${many} demonstrations and test cases${left.length ? ", no time for: " + left.join(" ") : ""}${refused.length ? ", refused: " + refused.join(" ") : ""}, ${((Date.now() - start) / 1000).toFixed(0)} s`);
if (process.argv[4]) writeFileSync(process.argv[4], JSON.stringify(cases));      // to look at single ones: G --headless --path game-godot res://tests/same_choices.tscn -- --cases <file>
const at_once = 8, sums = {};
let bad = 0;
await Promise.all([...Array(at_once).keys()].map((i) => new Promise((done) => {
  const file = join(temp, `cases${i}.json`);
  writeFileSync(file, JSON.stringify(cases.filter((_, n) => n % at_once === i)));
  const r = spawn(godot, ["--headless", "--path", game, "res://tests/same_choices.tscn", "--", "--cases", file]);
  let out = "";
  r.stdout.on("data", (d) => (out += d));
  r.stderr.on("data", (d) => (out += d));
  r.on("close", (code) => {
    const sum = out.match(/^SUM (.*)$/m);
    if (code || !sum) bad++;
    for (const [k, v] of Object.entries(sum ? JSON.parse(sum[1]) : {})) sums[k] = (sums[k] ?? 0) + v;
    console.log(out.split("\n").filter((l) => /FAULT|ERROR|^      |at: /.test(l) && !/leaked|cleanup|_free_rids/.test(l)).slice(0, 40).join("\n"));
    done();
  });
})));
console.log(`compared: ${Object.entries(sums).map(([k, v]) => `${k} ${v}`).join(", ")}${bad ? "; NOT THE SAME" : "; all the same"}`);
await sleep(300);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(bad || missed || refused.length || left.length ? 1 : 0);
