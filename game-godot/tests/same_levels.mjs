// Do heroes of all twelve classes rise in Godot with the same choices, limits and results as in the browser version?
//   node game-godot/tests/same_levels.mjs <Godot program> [seed]
// Starts a rules server of its own (folder for heroes: temporary) with a hero of each class who has the experience for level 4, in three parties.  Each party goes to Hollowbeck twice.
// Once with the browser's own components (PartyPortraitBar, LevelUpPanel, SpellChoicesPanel with SpellPicker, put together by the pieces of map-visualizer/app/page.tsx): level by level everything is chosen by chance, also there and back again, put off and taken up, with a paid night after each level, after which spells are prepared anew.
// Then tests/same_levels.gd does the same with the real controls of the Godot version and compares before and after every choice what is offered, chosen and locked, every text, what is sent, and what the server makes of it.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { all, clean, Fragment, h, load, options, pieces_of, settle, text, ts, web } from "./mini_react.mjs";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), godot = process.argv[2], TOP = 4, ENOUGH = 2700;
let seed = Number(process.argv[3] ?? 1);
const chance = () => { seed = (seed * 48271 + 11) % 2147483647; return seed / 2147483647; }, one = (list) => list[Math.floor(chance() * list.length)];
const temp = mkdtempSync(join(tmpdir(), "godot-levels-")), data = join(temp, "data"), sleep = (ms) => new Promise((r) => setTimeout(r, ms)), tell = join(temp, "tell.json");
const python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync);
const server = spawn(python, [join(game, "server/serve.py"), "--backend", process.env.BACKEND ?? join(project, "engine-backend"), "--data", data, "--tell", tell, "--parent", String(process.pid), "--log", join(temp, "log.txt")], { stdio: "ignore" });
for (let n = 0; n < 600 && !existsSync(tell); n++) await sleep(100);
await sleep(100);
const url = `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;

// ---------------------------------------------------------------- the browser version
const page = readFileSync(join(web, "app/page.tsx"), "utf8"), hook = readFileSync(join(web, "app/hooks/useCampaignOrchestration.ts"), "utf8");
const js = (source) => ts.transpileModule(source, { compilerOptions: { ...options, module: ts.ModuleKind.CommonJS }, fileName: "p.tsx" }).outputText.replace(/^"use strict";/, "").trim().replace(/;$/, "");
const cut = (source, from, to) => { const a = source.indexOf(from), b = source.indexOf(to, a); if (a < 0 || b < 0) throw new Error("the browser version has changed: " + from); return source.slice(a, b); };
const who = new Function("env", `with (env) { ${js(cut(page, "const advancingView =", "return ("))}; return { advancingView, advancingMember }; }`);
const over = new Function("env", `with (env) { return (${js(`(<>${cut(page, "{levelNotice && (", "{exploring ? (")}</>)`)}); }`);
const bar = new Function("env", `with (env) { return (${js(`(${cut(page, "<PartyPortraitBar", ") : null}")})`)}); }`);
const after = new Function("env", `with (env) { ${js(cut(hook, 'if (action.type === "level_up") {', "} catch (err)"))} }`);
const parts = Object.assign({}, ...await Promise.all(["PartyPortraitBar", "LevelUpPanel", "SpellChoicesPanel"].map((f) => load(`components/${f}.tsx`))));
const { useState } = globalThis.__hooks, nothing = () => {}, line = (t) => String(t).replace(/\s+/g, " ").trim();
let state = null, wish = null, busy = false, set = null, now = [];
function App() {
  const [advancingId, setAdvancingId] = useState(null), [error, setError] = useState(null), [levelNotice, setLevelNotice] = useState(null);
  const env = { ...parts, __h: h, __f: Fragment, state, exploring: state.mode === "explore", pending: busy, booting: false, busyPlayback: false, objectRound: false, quietCast: false, targeting: null, advancingId, setAdvancingId, error, setError, levelNotice, setLevelNotice, runAction: (a) => (wish = a), handlePortraitSelect: nothing };
  set = env;
  Object.assign(env, who(env));
  return [h("over", null, over(env)), h("bar", null, bar(env))];
}
const app = h(App, {}), draw = () => (now = settle(app)), of = (tag) => all(now, (n) => n.tag === tag);
const event = (more = {}) => ({ preventDefault: nothing, target: { value: "", checked: false, ...more } }), named = (b) => line(b.props["aria-label"] ?? text(b));
const button = (name, from = now) => all(from, (n) => n.tag === "button" && named(n) === name)[0], press = (name) => { const b = button(name); if (!b || b.props.disabled) throw new Error(`cannot press ${name}`); b.props.onClick(event()); draw(); };
const dialog = () => of("dialog")[0], tabs = () => all(now, (n) => n.tag === "div" && n.props["aria-label"] === "Spell lists").flatMap((n) => n.inside), TAB = (t) => line(text(t)).replace(/ \d+\/\d+$/, "");
/** Everything to choose from: [list, name, chosen, cannot be chosen, do it]. */
function controls() {
  const r = [];
  for (const f of all(now, (n) => n.tag === "fieldset")) {
    const legend = line(text(all([f], (n) => n.tag === "legend")[0])).replace(/ (·|—) \d+\/\d+$/, "").toLowerCase();
    for (const l of all([f], (n) => n.tag === "label")) {
      const i = all([l], (n) => n.tag === "input")[0], name = i.props["aria-label"]?.split(/: (.*)/)[1] ?? line(text(l)), first = /^Choose now/.test(name);
      r.push([first ? "choose now" : legend, (first ? legend : name).toLowerCase(), !!i.props.checked, !!i.props.disabled, () => i.props.onChange(event({ checked: !i.props.checked }))]);
    }
  }
  for (const s of of("select")) for (const o of all([s], (n) => n.tag === "option")) if (o.props.value) r.push([s.props["aria-label"].toLowerCase(), line(text(o)).toLowerCase(), o.props.value === s.props.value, !!s.props.disabled, () => s.props.onChange(event({ value: o.props.value }))]);
  return r;
}
const mine = (c) => c.slice(0, 4), lists = () => all(now, (n) => n.tag === "button" && /^(Level up|Character choices for|Progression for) /.test(n.props["aria-label"] ?? ""));
/** All that is there, with every list of spells opened; the last one stays open. */
function look() {
  const said = new Set(), found = new Map(), take = () => { for (const c of controls()) found.set(c[0] + "|" + c[1], mine(c)); pieces_of(of("over"), said); };
  take();
  const names = tabs().map((t) => line(text(t)));
  if (names.length > 1) for (const i of names.keys()) { tabs()[i].props.onClick(event()); draw(); take(); }
  const d = dialog(), b = (name) => all(of("over"), (n) => n.tag === "button" && !["Spell lists"].includes(n.props.role)).filter((n) => named(n) === name).map((n) => !!n.props.disabled)[0];
  return { levels: lists().map((n) => [n.props["aria-label"], line(text(n)), n.props.title, !!n.props.disabled]), sheet: d ? d.props["aria-label"] : null, lists: [...found.values()], tabs: names,
    buttons: ["Decide later", "Close", "Continue to choices", "Apply choices", "Applying…", "Confirm choices", "Cancel", "1 · Review gains", "2 · Make choices", ...[2, 3, 4, 5].map((n) => `Confirm level ${n}`)].map((n) => [n, b(n)]).filter((x) => x[1] !== undefined), wait: all(of("over"), (n) => n.tag === "button").map(named).find((n) => /^Choose spells — /.test(n)) ?? null, said: [...said] };
}

// ---------------------------------------------------------------- a party
let choices = 0, rises = 0, refused = 0;
const KINDS = [["fighter", "human", "sage"], ["wizard", "gnome", "sage"], ["cleric", "dwarf", "acolyte"], ["rogue", "elf", "criminal"], ["sorcerer", "dragonborn", "soldier"], ["bard", "tiefling", "criminal"], ["paladin", "orc", "soldier"], ["druid", "halfling", "acolyte"], ["ranger", "elf", "criminal"], ["warlock", "human", "soldier"], ["barbarian", "goliath", "soldier"], ["monk", "halfling", "criminal"]];
const NAMES = ["Aud", "Berin Olt", "Cala", "Dorrit", "Eskil Vane", "Fenna", "Garrick", "Hale", "Ivo", "Jorunn", "Kesh", "Liss"], counts = (s) => ({ advancement: s.advancement, spell_choices: s.spell_choices, party: s.party, told: s.world.log_new, money: s.world.currency_display, day: s.world.clock_day, xp: s.world.party_xp });
class Player {
  session = randomUUID(); incarnation = ""; revision = "0";
  async ask(path, body, method = "POST") {
    const r = await fetch(url + path, { method, headers: { "X-Game-Session": this.session, "Content-Type": "application/json", ...(method === "POST" && { "X-Request-Id": randomUUID(), "X-Game-Incarnation": this.incarnation, "If-Match": this.revision }) }, ...(method === "POST" && { body: JSON.stringify(body ?? {}) }) }), j = await r.json();
    this.incarnation = r.headers.get("X-Game-Incarnation") ?? this.incarnation; this.revision = r.headers.get("X-State-Revision") ?? this.revision;
    if (!r.ok) throw Object.assign(new Error(`${path}: ${JSON.stringify(j.detail)}`), { why: j.detail });
    return j;
  }
}
async function play(kinds, steps) {
  const p = new Player(), ids = [], note = (...what) => steps.push({ do: what, want: look() });
  await p.ask("/game/state", null, "GET");
  const offers = await p.ask("/meta/character-options", null, "GET");
  for (const [class_id, species_id, background_id] of kinds) {
    const kind = offers.species.find((s) => s.id === species_id), lineage = (kind.lineages?.length ? kind.lineages : kind.ancestries)?.[0]?.id;
    const made = await p.ask("/characters", { name: NAMES[KINDS.findIndex((k) => k[0] === class_id)], class_id, species_id, background_id, size: kind.sizes[0], ...(lineage && { lineage }) }), file = join(data, "characters", made.id + ".json"), stored = JSON.parse(readFileSync(file, "utf8"));
    stored.xp = ENOUGH;
    if (class_id === "fighter") { delete stored.magic_initiate; delete stored.granted_abilities; }      // from before one could choose the spells of a background: they are still open
    writeFileSync(file, JSON.stringify(stored));
    ids.push(made.id);
  }
  const twin = await p.ask("/parties", { name: "The Twins", character_ids: ids }), party = await p.ask("/parties", { name: "The Wayfarers", character_ids: ids });
  state = await p.ask(`/parties/${party.id}/adventures`, { scenario_id: "hollowbeck", revision: party.revision });
  clean(); draw();
  note("begin");
  async function send(name) {
    wish = null;
    press(name);
    const action = wish;
    if (!action) throw new Error(`${name} sends nothing`);
    busy = true; draw(); const wait = look(); busy = false;
    let next;
    try { next = await p.ask("/game/action", { action }); } catch (e) {      // both versions let one choose what the rules do not allow, for instance more new spells than may be replaced; the server says so
      if (typeof e.why !== "string") throw e;
      refused++;
      set.setError(e.why); draw();
      steps.push({ do: ["send", name], sent: action, wait, refused: e.why, want: look() });
      return false;
    }
    state = next; set.setError(null); after({ ...set, action, next }); draw();
    steps.push({ do: ["send", name], sent: action, wait, state: counts(state), want: look() });
    return true;
  }
  async function world(id) { state = await p.ask("/game/action", { action: { type: "world", action_id: id } }); draw(); steps.push({ do: ["world", id], state: counts(state), want: look() }); }
  const open = () => { const r = new Map(); for (const [i, t] of tabs().entries()) { tabs()[i].props.onClick(event()); draw(); for (const c of controls()) r.set(c[0] + "|" + c[1], c); } if (!tabs().length) for (const c of controls()) r.set(c[0] + "|" + c[1], c); return [...r.values()]; };
  function pick(list, name) {
    const find = () => controls().find((c) => c[0] === list && c[1] === name);
    let c = find();
    for (const i of tabs().keys()) { if (c) break; tabs()[i].props.onClick(event()); draw(); c = find(); }
    if (!c || c[3]) throw new Error(`${list} / ${name} cannot be chosen`);
    c[4](); choices++; draw();
    note("pick", list, name);
  }
  const by_chance = (n) => { for (; n > 0; n--) { const may = open().filter((c) => !c[3]); if (!may.length) return; const c = one(may.filter((c, _, l) => c[0] === l[Math.floor(chance() * l.length)][0])) ?? one(may); pick(c[0], c[1]); } };
  /** Until it may be confirmed. */
  function complete(name) {
    for (let n = 0; button(name).props.disabled; n++) {
      if (n > 60) throw new Error(`${named(dialog())}: never complete`);
      const short = new Set([...tabs().map((t) => line(text(t))), ...all(now, (x) => x.tag === "legend").map((l) => line(text(l)).replace(/ (·|—) (?=\d)/, " "))].map((t) => /^(.*) (\d+)\/(\d+)$/.exec(t)).filter((m) => m && +m[2] < +m[3]).map((m) => m[1].toLowerCase()));
      const all_ = open(), may = all_.filter((c) => !c[3] && !c[2] && (short.has(c[0]) || c[0] === "circle of the land"));
      if (may.length) { const c = one(may); pick(c[0], c[1]); } else if (n % 3 === 2 && button("Use recommended choices")) { press("Use recommended choices"); note("press", "Use recommended choices"); }
      else { const out = all_.filter((c) => c[2] && !c[3] && !["choose now"].includes(c[0])); if (!out.length) throw new Error("nothing more to choose, and not complete"); const c = one(out); pick(c[0], c[1]); }
    }
  }
  async function spells() {      // what opens by itself
    while (dialog() && /^Spell choices/.test(dialog().props["aria-label"])) {
      note("spells");
      by_chance(Math.floor(chance() * 5));
      if (chance() < .3) { press("Cancel"); note("press", "Cancel"); const n = all(of("over"), (x) => x.tag === "button").map(named).find((x) => /^Choose spells/.test(x)); press(n); note("press", n); }
      complete("Confirm choices");
      if (!await send("Confirm choices")) { press("Use recommended choices"); note("press", "Use recommended choices"); if (!await send("Confirm choices")) throw new Error("even what is recommended is refused"); }
    }
  }
  const label = (id) => lists().map((n) => n.props["aria-label"]).find((t) => t.endsWith(" " + state.party.find((m) => m.id === id).name));
  await world("talk:actor.bettan"); await world("dialogue:opt.accept"); await world("dialogue:opt.leave_terms");
  await spells();
  for (let level = 1; level <= TOP; level++) {
    for (const id of ids) {
      const view = () => state.advancement.find((v) => v.unit_id === id);
      press(label(id)); note("open", id);
      if (!view().ready) { press("Close"); note("press", "Close"); continue; }
      if (chance() < .25 && button("Continue to choices")) { press("2 · Make choices"); note("press", "2 · Make choices"); by_chance(2); press("1 · Review gains"); note("press", "1 · Review gains"); press("Decide later"); note("press", "Decide later"); await spells(); press(label(id)); note("open", id); }
      const goal = view().target_level > view().current_level ? `Confirm level ${view().target_level}` : "Apply choices";
      if (button("Continue to choices")) { press("Continue to choices"); note("press", "Continue to choices"); by_chance(2 + Math.floor(chance() * 5)); }
      if (goal === "Apply choices" && !all(now, (n) => n.tag === "input" && n.props.checked).length) { const c = controls().find((c) => c[0] === "choose now"); if (c) pick(c[0], c[1]); }
      complete(goal);
      if (!await send(goal)) {      // once more with what is recommended
        press("Decide later"); note("press", "Decide later"); await spells(); press(label(id)); note("open", id);
        if (button("Continue to choices")) { press("Continue to choices"); note("press", "Continue to choices"); }
        complete(goal);
        if (!await send(goal)) throw new Error("even what is recommended is refused");
      }
      rises++;
      if (level % 2) { press("Dismiss level-up notification"); note("press", "Dismiss level-up notification"); }
      await spells();
    }
    if (level < TOP) { await world("service:svc.rest"); await spells(); }
  }
  const low = state.party.map((m) => state.advancement.find((v) => v.unit_id === m.id)).filter((v) => v.current_level < 3);
  if (low.length) throw new Error("did not reach level 3: " + low.map((v) => v.name));
  return { party: twin.id, revision: twin.revision, steps, kinds: kinds.map((k) => k[0]) };
}
const cases = [], began = Date.now(), runs = [], sums = {};
let bad = 0, out = "";
/** The Godot half of a party, while the next one is played here. */
const compare = (i) => new Promise((done) => {
  writeFileSync(join(temp, `case${i}.json`), JSON.stringify({ url, case: cases[i] }));
  const run = spawn(godot, ["--headless", "--path", game, "res://tests/same_levels.tscn", "--", join(temp, `case${i}.json`)]);
  let mine = "";
  for (const s of [run.stdout, run.stderr]) s.on("data", (d) => (mine += d));
  run.on("close", (code) => {
    const sum = /^SUM (.*)$/m.exec(mine);
    if (code !== 0 || !sum) bad++;
    for (const [k, v] of Object.entries(sum ? JSON.parse(sum[1]) : {})) sums[k] = k.startsWith("slowest") ? Math.max(sums[k] ?? 0, v) : (sums[k] ?? 0) + v;
    out += mine.replace(/^SUM.*$/m, "");
    done();
  });
});
for (const i of [0, 1, 2]) { const steps = []; try { cases.push(await play(KINDS.slice(i * 4, i * 4 + 4), steps)); runs.push(compare(cases.length - 1)); } catch (e) { bad++; console.log(`FAULT in the browser part, ${KINDS.slice(i * 4, i * 4 + 4).map((k) => k[0])} after ${steps.length} looks (${steps.at(-1)?.do}): ${process.env.TRACE ? e.stack : e.message}`); } }
console.log(`browser: ${cases.length * 4} heroes, ${rises} times something confirmed, ${refused} times refused by the server, ${choices} choices, ${cases.reduce((n, c) => n + c.steps.length, 0)} looks, ${((Date.now() - began) / 1000).toFixed(1)} s`);
if (process.argv[4]) writeFileSync(process.argv[4], JSON.stringify({ url, cases }));
await Promise.all(runs);
const lines = [...new Set(out.split(/\r?\n/).filter((l) => l.trim() && !/^Godot Engine|leaked|cleanup|still in use|core.io.resource|_free_rids/.test(l)))];
bad += /SCRIPT ERROR/.test(out);
console.log([...lines.slice(0, 60), ...(lines.length > 60 ? [`… ${lines.length - 60} more`] : [])].join("\n"));
console.log(`compared: ${Object.entries(sums).map(([k, v]) => `${k} ${v}`).join(", ")}; ${bad ? "NOT THE SAME" : "all the same"}`);
server.kill();
await sleep(300);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(bad ? 1 : 0);
