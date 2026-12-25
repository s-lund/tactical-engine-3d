// Does Godot send the same choice as the browser version, for every tile of the same state?
//   node game-godot/tests/same_choices.mjs <Godot program> [seconds]
// Starts a rules server of its own (folder for saves: temporary), plays a sandbox fight and opens every demonstration, readies every weapon and spell on the way,
// asks the browser's own code (map-visualizer/lib/arena-pointer.ts) about each tile and hands both to tests/same_choices.gd.
import { spawn, spawnSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), godot = process.argv[2], limit = Number(process.argv[3] ?? 40) * 1000;
registerHooks({ resolve: (name, context, next) => name.startsWith(".") && !/\.\w+$/.test(name) ? next(name + ".ts", context) : next(name, context) });
const { routeArenaTileClick } = await import(pathToFileURL(join(project, "map-visualizer/lib/arena-pointer.ts")).href);

const temp = mkdtempSync(join(tmpdir(), "godot-choices-")), tell = join(temp, "tell.json");
const python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync);
const server = spawn(python, [join(game, "server/serve.py"), "--backend", join(project, "engine-backend"), "--data", join(temp, "data"), "--tell", tell, "--parent", String(process.pid), "--log", join(temp, "log.txt")], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 300 && !existsSync(tell); i++) await sleep(100);
await sleep(100);
const base = `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;

const cases = [], start = Date.now();
function player() {      // one session; several can play side by side
const session = randomUUID();
let incarnation = "", revision = "0", state = null;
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
  const answers = [];
  for (let y = 0; y < state.height; y++) for (let x = 0; x < state.width; x++) {
    const a = { actions: [], inspect: null, say: null };
    routeArenaTileClick({ state, busyPlayback: false, exploring: false, combatActions: state.combat_actions ?? [], flightHeight: null, quietCast: false }, x, y,
      { runAction: (v) => a.actions.push(v), setInspectedId: (v) => (a.inspect = v), setError: (v) => (a.say = v) });
    answers.push(a);
  }
  cases.push({ from, state, answers });
}
async function ready(from, most) {      // weapons and spells, each once
  note(from);
  const me = state.selected_unit_id;
  for (const a of me ? state.combat_actions ?? [] : []) {
    if (!a.enabled || !["attack", "spell"].includes(a.group) || ["none", "self"].includes(a.target_filter) || a.id === "thaumaturgy" || most-- <= 0) continue;
    if (!(await act({ type: "arm", unit_id: me, action_id: a.id }))) continue;
    note(`${from}, ${a.id}`);
    if (state.armed_action_id) await act({ type: "arm", unit_id: me, action_id: null });
  }
}
async function onward(from, until) {
  const seen = new Set();
  for (let n = 0; n < 400 && Date.now() - start < until; n++) {
    const pb = state.playback ?? state.move_playback, d = state.pending_decision, me = state.units.find((u) => u.id === state.active_unit_id && u.controller === "player" && u.hp > 0);
    if (pb) { if (!(await act({ type: `settle_${pb.kind ?? "move"}` }, pb))) return; continue; }
    if (state.deployment_pending) { note(from); if (!(await act({ type: "confirm_deployment" }))) return; continue; }
    if (state.initiative_ties?.length) { if (!(await act({ type: "initiative_order", unit_ids: state.initiative_ties[0] }))) return; continue; }
    if (d) { if (!(await act({ type: "decide", decision_id: d.id, option_id: d.options.at(-1).id, ...(d.allocations && { allocations: Object.fromEntries(d.allocations.map((a) => [a.unit_id, a.recommended])) }) }))) return; continue; }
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
return { ask, onward };
}
const names = [...readFileSync(join(project, "engine-backend/demo_catalog.py"), "utf8").split("SPECIAL_DEMOS = {")[1].split("}")[0].matchAll(/'(\w+)': '/g)].map((m) => m[1]);
const left = [...names], refused = [];
await Promise.all([0, 1, 2, 3].map(async (i) => {
  const p = player();
  await p.ask("/game/state", undefined, "GET");
  if (i === 0) { await p.ask("/game/init?encounter=attacking&approach=S"); await p.onward("sandbox", limit * 0.8); }
  while (left.length && Date.now() - start < limit) {
    const name = left.shift();
    if (await p.ask(`/game/init?${name}_demo=true`)) await p.onward(name, limit); else refused.push(name);
  }
}));
server.kill();
const file = join(temp, "cases.json");
writeFileSync(file, JSON.stringify(cases));
console.log(`${cases.length} states, ${names.length - left.length - refused.length} of ${names.length} demonstrations${left.length ? ", no time for: " + left.join(" ") : ""}${refused.length ? ", refused: " + refused.join(" ") : ""}, ${((Date.now() - start) / 1000).toFixed(0)} s`);
const r = spawnSync(godot, ["--headless", "--path", game, "--script", "res://tests/same_choices.gd", "--", "--cases", file], { encoding: "utf8", maxBuffer: 1 << 28 });
if (r.error) throw r.error;
console.log(r.stdout.split("\n").filter((l) => /ok|FAULT|good|ERROR|same|at:/.test(l)).join("\n"), r.stderr);
await sleep(300);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(r.status);
