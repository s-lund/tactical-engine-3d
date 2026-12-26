// Does Godot show, offer and send the same in an adventure as the browser version, at every step of the way?
//   node game-godot/tests/same_story.mjs <Godot program> [seconds] [file with the steps of a game that was played, from --record] [file to keep the states in]
// Starts nine players, each with a rules server of its own (folders for saves: temporary).  On each a player goes through an adventure: The Drowned Mill by both ways, by chance, and with every fight lost; Hollowbeck by chance and to each of its four endings, with new levels on the way.  Side by side they talk, search, cast, change equipment, take loot, rest, fight, go down and give up.
// The browser's own components (tests/browser_story.mjs) and the real controls of the Godot version (tests/same_story.gd) get every state that comes up, and all of it is compared: buttons, whether they are locked, what they send, lists, pictures, what is said about each place, every text.
import { fork, spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { look } from "./browser_story.mjs";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), godot = process.argv[2], limit = Number(process.argv[3] ?? 25) * 1000;
const temp = mkdtempSync(join(tmpdir(), "godot-story-")), sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync), servers = [];
async function serve(i) {
  const tell = join(temp, `tell${i}.json`);
  servers.push(spawn(python, [join(game, "server/serve.py"), "--backend", process.env.BACKEND ?? join(project, "engine-backend"), "--data", join(temp, `data${i}`), "--tell", tell, "--parent", String(process.pid), "--log", join(temp, `log${i}.txt`)], { stdio: "ignore" }));
  for (let n = 0; n < 600 && !existsSync(tell); n++) await sleep(100);
  await sleep(100);
  return `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;
}

const cases = [], seen = new Map(), ends = [], faults = [], start = Date.now();
function note(from, state) {
  if (state.playback || state.move_playback || !state.world) return;
  const key = JSON.stringify([state.world, state.mode, state.party, state.accept_defeat, state.can_save, state.advancement]);
  if (seen.has(key)) return seen.get(key);
  const want = look(state);
  seen.set(key, want);
  cases.push({ from, state, want });
  return want;
}
async function play(base, i, { name, scenario, goals = [], loses = false, aside = 0.25 }) {
  let seed = 7919 * (i + 1), incarnation = "", revision = "0", state = null, steps = 0, fell = 0, risen = 0, why = "";
  const session = randomUUID(), chance = () => (seed = (seed * 48271) % 2147483647) / 2147483647, one = (l) => l[Math.floor(chance() * l.length)];
  async function ask(path, body) {
    const r = await fetch(base + path, { method: "POST", headers: { "X-Game-Session": session, "Content-Type": "application/json", "X-Request-Id": randomUUID(), "X-Game-Incarnation": incarnation, "If-Match": revision }, body: JSON.stringify(body ?? {}) }), j = await r.json();
    incarnation = r.headers.get("X-Game-Incarnation") ?? incarnation; revision = r.headers.get("X-State-Revision") ?? revision;
    if (r.ok && j.state_revision !== undefined) state = j;
    if (!r.ok) why = `${r.status} ${JSON.stringify(j).slice(0, 300)}`;
    return r.ok ? j : null;
  }
  const act = (action, pb) => ask("/game/action", { action, ...(pb && { playback_id: pb.id, playback_epoch: state.playback_epoch }) });
  const kinds = [["fighter", "dwarf"], ["cleric", "elf"], ["wizard", "human"], ["druid", "gnome"], ["rogue", "halfling"], ["paladin", "human"]], ids = [];
  await fetch(base + "/game/state", { headers: { "X-Game-Session": session } }).then((r) => { incarnation = r.headers.get("X-Game-Incarnation"); revision = r.headers.get("X-State-Revision"); });
  for (const n of [0, 1, 2, 3]) {
    const [class_id, species_id] = kinds[(n + i) % kinds.length], h = await ask("/characters", { name: ["Ada", "Bryn", "Cael", "Dunja Eisenherz-Wolkenstein"][n], class_id, species_id, background_id: "soldier" }) ?? await ask("/characters", { name: ["Ada", "Bryn", "Cael", "Dunja Eisenherz-Wolkenstein"][n], class_id, species_id: "human", background_id: "soldier" });
    if (h) ids.push(h.id); else faults.push(`${name}: no ${class_id}`);
  }
  const party = await ask("/parties", { name: "The Wayfarers", character_ids: ids });
  if (!await ask(`/parties/${party.id}/adventures`, { scenario_id: scenario, revision: party.revision })) { faults.push(`${name}: does not start`); return; }
  let at = 0;
  goals = goals.map((g) => [...g]);      // the same way may be gone more than once
  const pace = {};
  while (Date.now() - start < limit) {
    const pb = state.playback ?? state.move_playback, w = state.world;
    if (pb) { if (!await act({ type: `settle_${pb.kind ?? "move"}` }, pb)) break; continue; }
    if (state.mode === "explore") {
      const seen_ = note(name, state), waits = state.spell_choices?.[0], rises = state.advancement?.find((v) => v.ready && v.can_confirm && v.target_level > v.current_level);
      steps++;
      // spells after a night and new levels as they are recommended; tests/same_levels.mjs looks at the choices themselves
      if (waits) { if (!await act({ type: "spell_choices", unit_id: waits.unit_id, revision: waits.revision, selection: waits.recommended })) { faults.push(`${name}: the recommended spells are refused`); return; } continue; }
      if (rises && goals.length && !w.dialogue) { risen++; if (!await act({ type: "level_up", unit_id: rises.unit_id, target_level: rises.target_level, revision: rises.revision, choices: Object.fromEntries((rises.choices ?? []).map((g) => [g.id, g.recommended])), ...(rises.spells && { selection: rises.spells.recommended }) })) { faults.push(`${name}: the recommended level is refused: ${why}`); return; } continue; }
      if (w.quests[0]?.complete || w.quests[0]?.failed) { ends.push(`${name}: ${w.quests[0].complete ? "complete" : "failed"} after ${steps} steps${risen ? `, ${risen} new levels` : ""}`); return; }
      const can = w.actions.filter((a) => a.enabled).map((a) => a.id), menu = w.utility_prompt ? [...w.utility_prompt.options.filter((o) => o.enabled).map((o) => o.id), w.utility_prompt.cancel_action_id] : null;
      if (menu) { if (!await act({ type: "world", action_id: one(menu) }) && !await act({ type: "world", action_id: w.utility_prompt.cancel_action_id })) break; continue; }
      const goal = goals.slice(at).find((g) => g.some((id) => can.includes(id)));
      let id;
      if (!goal || chance() < aside) {
        const last = seen_.buttons.filter((b) => !b.off && typeof b.sends[0] === "string").map((b) => b.sends[0]), kind = (x) => x.split(":").slice(0, 2).join(":"), all = [...new Set(last.map(kind))], least = Math.min(...all.map((k) => pace[k] ?? 0));      // of everything there is to press, a kind of thing that was pressed least so far
        const k = one(all.filter((k) => (pace[k] ?? 0) <= least + 1));
        pace[k] = (pace[k] ?? 0) + 1;
        id = one(last.filter((x) => kind(x) === k));
      } else { id = goal.find((x) => can.includes(x)); if (!/^(solve|open)/.test(id)) at = goals.indexOf(goal) + 1; }
      if (!id) { faults.push(`${name}: nothing to do at ${w.location_id}`); return; }
      if (!await act({ type: "world", action_id: id })) { refused.push(id); if (goal?.includes(id)) at = goals.indexOf(goal) + 1; }
      continue;
    }
    const d = state.pending_decision, me = state.units.find((u) => u.id === state.active_unit_id && u.controller === "player" && u.hp > 0), turn = `${state.round_number} ${state.active_unit_id}`;
    if (state.accept_defeat) { note(name + ", every hero down", state); fell++; if (fell > 2) loses = false; if (!await act({ type: "accept_defeat", confirmed: true })) break; if (state.world.quests[0]?.failed) continue; if (loses) at = goals.length; continue; }
    if (state.deployment_pending) { note(name + ", placing", state); if (!await act({ type: "confirm_deployment" })) break; continue; }
    if (state.initiative_ties?.length) { if (!await act({ type: "initiative_order", unit_ids: state.initiative_ties[0] })) break; continue; }
    if (d) { note(name + ", question", state); if (!await act({ type: "decide", decision_id: d.id, option_id: d.options.at(-1).id, ...(d.allocations && { allocations: Object.fromEntries(d.allocations.map((a) => [a.unit_id, a.recommended])) }) })) break; continue; }
    if (!me || loses) { if (!await act({ type: "end_turn" })) break; continue; }
    if (state.selected_unit_id !== me.id && !await act({ type: "select", unit_id: me.id })) break;
    if (!pace["f " + turn]) { pace["f " + turn] = 1; note(name + ", fight", state); const light = state.world.actions.filter((a) => a.enabled); if (light.length && chance() < 0.3) { await act({ type: "world", action_id: one(light).id }); continue; } }
    const near = (p, f) => Math.max(Math.abs(p.x - f.position.x), Math.abs(p.y - f.position.y)), foes = state.units.filter((u) => u.controller === "ai" && u.hp > 0), hits = state.combat_actions?.some((a) => a.group === "attack" && a.enabled);
    const foe = hits && (state.attackable_unit_ids ?? []).filter((t) => foes.some((f) => f.id === t.unit_id)).sort((a, b) => foes.find((f) => f.id === a.unit_id).hp - foes.find((f) => f.id === b.unit_id).hp)[0];
    if (foe && await act({ type: "attack", unit_id: me.id, target_id: foe.unit_id })) continue;
    const far = (p) => Math.min(...foes.map((f) => near(p, f))), step = [...(state.reachable_tiles ?? [])].sort((a, b) => far(a) - far(b))[0];
    if (hits && foes.length && step && far(step) < far(me.position) && await act({ type: "move", unit_id: me.id, target: { x: step.x, y: step.y } })) continue;
    if (!await act({ type: "end_turn" })) break;
  }
  ends.push(`${name}: as far as ${state.world.location_id} in ${steps} steps`);
}
const refused = [];
const floor = "travel:loc.mill_floor", gate = "travel:loc.sluice_gate", recite = [["talk:actor.wren"], ["dialogue:opt.promise_escort"], ["travel:loc.loft"], [floor], ["travel:loc.grain_store"], ["take:item.pry_bar"], [gate], ["examine:obstacle.sluice"], ["solve:obstacle.sluice:sol.chain"], ["travel:loc.millers_room"], ["search:actor.dead_miller"], ["search:container.strongbox"], ["open:container.strongbox:key"],
  ["open:container.emergency_cache:open"], ["read:item.ledger"], [gate], ["travel:loc.undercroft"], ["travel:loc.wheel_pit"], ["recite:res.ledger"], ["interact:interactable.drive_shaft"]];
const fight = [["talk:actor.wren"], ["dialogue:opt.offer_food"], ["travel:loc.grain_store"], [gate], ["solve:obstacle.sluice:sol.chain", "solve:obstacle.sluice:sol.lever", "solve:obstacle.sluice:sol.force"], ["travel:loc.undercroft"], ["travel:loc.wheel_pit"], ["engage:encounter.kessel"], ["interact:interactable.drive_shaft"]];
const street = ["travel:loc.street"], at = (place, ...ids) => [[`travel:loc.${place}`], ...ids.map((x) => [].concat(x))], hire = [["talk:actor.bettan"], ["dialogue:opt.accept"], ["dialogue:opt.leave_terms"]];
const seek = [["talk:actor.kellow"], ["dialogue:opt.buy_drink"], ["dialogue:opt.leave_after"], street, ...at("smithy", "talk:actor.hallam", "dialogue:opt.take_tools", "dialogue:opt.back_hallam", "dialogue:opt.leave_hallam"), street, ...at("grounds"), ...at("desecrated_row", "examine:clue.tailings"), ["travel:loc.grounds"], street, ...at("chapel", "talk:actor.ilve", "dialogue:opt.ask_name", "dialogue:opt.leave_named", "service:svc.healing"), street, ...at("m1"), ...at("m2", ["solve:obstacle.roof_gap:sol.crowbar", "solve:obstacle.roof_gap:sol.shore"]), ...at("m3"), ...at("m5")];
const home = [["travel:loc.m3"], ["travel:loc.m2"], ["travel:loc.m1"], street, ["travel:loc.tavern"], ["return-prisoners"], ["settle"]], free = ["tam", "sela", "ned", "hessian"].map((x) => [`free:actor.${x}`]), down = [...at("m6"), ...at("m7", "talk:actor.vale")], up = [["travel:loc.m6"], ["travel:loc.m5"]];
const ways = [{ name: "mill, the ledger", scenario: "drowned_mill", goals: recite, aside: 0 }, { name: "mill, the fight", scenario: "drowned_mill", goals: fight, aside: 0.15 }, { name: "mill, by chance", scenario: "drowned_mill", goals: recite, aside: 0.7 }, { name: "mill, losing", scenario: "drowned_mill", goals: [["travel:loc.grain_store"], [gate]], loses: true, aside: 0.4 },
  { name: "hollowbeck, by chance", scenario: "hollowbeck", aside: 1 }, { name: "hollowbeck, the fight", scenario: "hollowbeck", aside: 0.05, goals: [...hire, ...seek, ["engage:encounter.pen_guard"], ...free, ...down, ["dialogue:opt.refuse"], ...up, ...home] },
  { name: "hollowbeck, his terms", scenario: "hollowbeck", aside: 0, goals: [...hire, ...seek, ["bribe:encounter.pen_guard"], ...free, ...down, ["dialogue:opt.accept_terms"], ...up, ...home] }, { name: "hollowbeck, only one", scenario: "hollowbeck", aside: 0, goals: [...hire, ...seek, ["bribe:encounter.pen_guard"], free[0], ...home] },
  { name: "hollowbeck, too late", scenario: "hollowbeck", aside: 0, goals: [...hire, ...Array(14).fill(["service:svc.rest"])] }];
const alone = process.argv.indexOf("--way");
if (alone > 0) {      // one player in a process of its own
  await play(await serve(0), Number(process.argv[alone + 1]), ways[process.argv[alone + 1]]);
  for (const s of servers) s.kill();
  writeFileSync(process.argv[alone + 2], JSON.stringify({ cases, ends, faults, refused }));
  await sleep(300);
  rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
  process.exit(0);
}
await Promise.all(ways.map((way, i) => new Promise((done) => {
  const file = join(temp, `way${i}.json`);
  fork(fileURLToPath(import.meta.url), [godot, String(limit / 1000), "--way", String(i), file]).on("close", () => {
    if (!existsSync(file)) faults.push(`${way.name}: broke off`);
    else { const r = JSON.parse(readFileSync(file, "utf8")); ends.push(...r.ends); faults.push(...r.faults); refused.push(...r.refused); for (const c of r.cases) cases.push(c); }
    done();
  });
})));
const walked = cases.length;
if (process.argv[4] && process.argv[4] !== "-") for (const l of readFileSync(process.argv[4], "utf8").split("\n")) if (l) note("the game that was played", JSON.parse(l));
console.log(`${ends.join("\n")}\n${cases.length} states${cases.length > walked ? `, ${cases.length - walked} of them from the game that was played` : ""}, ${((Date.now() - start) / 1000).toFixed(0)} s${refused.length ? `; refused by the server: ${[...new Set(refused)].join(" ")}` : ""}${faults.map((f) => "\nFAULT " + f).join("")}`);
if (process.argv[5]) writeFileSync(process.argv[5], JSON.stringify(cases));      // to look at single ones: Godot --headless --path game-godot res://tests/same_story.tscn -- --cases <file>
const at_once = 8, sums = {};
let bad = 0;
await Promise.all([...Array(at_once).keys()].map((i) => new Promise((done) => {
  const file = join(temp, `cases${i}.json`);
  writeFileSync(file, JSON.stringify(cases.filter((_, n) => n % at_once === i)));
  const r = spawn(godot, ["--headless", "--path", game, "res://tests/same_story.tscn", "--", "--cases", file]);
  let out = "";
  r.stdout.on("data", (d) => (out += d));
  r.stderr.on("data", (d) => (out += d));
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
await sleep(300);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(bad || faults.length ? 1 : 0);
