// Does the same choice lead to the same hero in Godot as in the browser version?
//   node game-godot/tests/same_heroes.mjs <Godot program> [seed]
// Starts a rules server of its own (folder for heroes: temporary).  The browser's own creator (CharacterCreator.tsx with SpellPicker, ScoreAllocation, AppearancePicker, CharacterSummary) runs through tests/mini_react.mjs and makes a hero of each class:
// species, background and portrait are given, everything else is chosen by chance, also there and back again.  Before and after every choice it is noted what is offered, what is chosen, what cannot be chosen, whether Next is allowed, and every text.
// tests/same_heroes.gd makes the same choices with the real controls of the Godot version and compares all of it, then what is sent, then what the server has stored.
// After that both show the menus with the same heroes, parties and saves.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), godot = process.argv[2];
let seed = Number(process.argv[3] ?? 1);
const chance = () => { seed = (seed * 48271 + 11) % 2147483647; return seed / 2147483647; }, one = (list) => list[Math.floor(chance() * list.length)];
const temp = mkdtempSync(join(tmpdir(), "godot-heroes-")), sleep = (ms) => new Promise((r) => setTimeout(r, ms)), tell = join(temp, "tell.json"), log = join(temp, "log.txt");
const python = [join(project, "engine-backend/.venv/Scripts/python.exe"), join(project, "engine-backend/.venv/bin/python")].find(existsSync);
const server = spawn(python, [join(game, "server/serve.py"), "--backend", process.env.BACKEND ?? join(project, "engine-backend"), "--data", join(temp, "data"), "--tell", tell, "--parent", String(process.pid), "--log", log], { stdio: "ignore" });
for (let n = 0; n < 600 && !existsSync(tell); n++) await sleep(100);
await sleep(100);
const url = `http://127.0.0.1:${JSON.parse(readFileSync(tell, "utf8")).port}`;

// ---------------------------------------------------------------- the browser version
process.env.NEXT_PUBLIC_API_BASE = url;      // read when lib/api.ts is loaded
const store = new Map();
globalThis.sessionStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => void store.set(k, String(v)), removeItem: (k) => void store.delete(k) };
let open = 0, posted = null;
const real = globalThis.fetch;
globalThis.fetch = async (where, init) => {
  open++;
  if (init?.method === "POST" && String(where).endsWith("/characters")) posted = JSON.parse(init.body);
  try { const r = await real(where, init), whole = await r.arrayBuffer(); return new Response(whole, { status: r.status, headers: r.headers }); } finally { open--; }
};
const { all, clean, h, load, pieces_of, settle, text } = await import("./mini_react.mjs");
const { CharacterCreator } = await load("components/CharacterCreator.tsx"), line = (t) => String(t).replace(/\s+/g, " ").trim();
let made = null, now = [];
const app = h(CharacterCreator, { onBack() {}, onCreated: (r) => (made = r) });
async function quiet() {      // until every answer is there and nothing changes any more
  for (let still = 0; still < 3; ) { now = settle(app); await new Promise(setImmediate); still = open ? 0 : still + 1; }
}

const RENAMED = { "indexed art": "portrait" }, STEP = () => line(text(all(now, (n) => n.tag === "h1")[0])).replace("Create character — ", "");
/** Everything to choose from: {title of the list: [[name, chosen, cannot be chosen, what to do]]}. */
function controls() {
  let ticks = 0;
  const r = {}, add = (list, ...what) => (r[list.toLowerCase()] ??= []).push(what);
  (function walk(nodes, title, box) {
    for (const n of nodes) {
      if (typeof n !== "object") continue;
      const p = n.props, first = n.inside.find((x) => typeof x === "string");
      if (n.tag === "select") {
        const name = p["aria-label"]?.replace(/^Magic Initiate.*spellcasting/i, "Spellcasting") ?? title;
        for (const o of all([n], (x) => x.tag === "option")) add(RENAMED[name.toLowerCase()] ?? name, line(text(o)), String(o.props.value) === String(p.value), !!o.props.disabled, () => p.onChange({ target: { value: o.props.value } }));
      } else if (n.tag === "input" && ["checkbox", "radio"].includes(p.type)) {
        const [list, name] = p["aria-label"]?.split(/: (.*)/) ?? [box, title];
        if (name !== "Request custom art") add(list, name, !!p.checked, !!p.disabled, () => p.onChange({ target: { checked: !p.checked } }));
      } else if (n.tag === "button" && p["aria-pressed"] !== undefined && STEP() === "Background") add("background", p["aria-label"], p["aria-pressed"], false, p.onClick);
      else if (n.tag === "button" && /^(In|De)crease /.test(p["aria-label"] ?? "")) add("scores", p["aria-label"], false, !!p.disabled, p.onClick);
      else walk(n.inside, n.tag === "label" ? line(n.inside.some((x) => x.tag === "input") ? text(n) : first ?? "") : title,
        n.tag === "fieldset" && /^\s*Weapon Mastery/.test(text(n)) ? "mastery" : STEP() === "Skills" && n.inside.length && n.inside.every((x) => x.tag === "label") ? (ticks++ ? "expertise" : "skill") : box);
    }
  })(now, "", "missile");
  return r;
}
const button = (name) => all(now, (n) => n.tag === "button" && (n.props["aria-label"] ?? line(text(n))) === name)[0];
const tabs = () => all(now, (n) => n.tag === "div" && n.props["aria-label"] === "Spell lists").flatMap((n) => n.inside);
/** All of a step at once, with every list of spells opened. */
async function look() {
  const said = new Set(), lists = {}, take = () => { Object.assign(lists, Object.fromEntries(Object.entries(controls()).map(([k, l]) => [k, l.map((c) => c.slice(0, 3))]))); pieces_of(now, said); };
  take();
  const names = tabs().map((t) => line(text(t)));
  if (names.length > 1) for (const [i] of names.entries()) { tabs()[i].props.onClick(); await quiet(); take(); }
  return { step: STEP(), lists, tabs: names, next: !(button("Next") ?? button("Create")).props.disabled, said: [...said] };
}
const cases = [];
let steps, choices = 0;
async function note(what) { steps.push({ do: what, want: await look() }); }
async function pick(list, name) {
  let c = controls()[list]?.find((c) => c[0] === name);
  for (let i = 0; !c && i < tabs().length; i++) { tabs()[i].props.onClick(); await quiet(); c = controls()[list]?.find((c) => c[0] === name); }
  if (!c || c[2]) throw new Error(`${STEP()}: ${list} / ${name} cannot be chosen`);
  c[3](); choices++;
  await quiet();
  await note(["pick", list, name]);
}
async function press(name) {
  button(name).props.onClick();
  await quiet();
  await note(["press", name]);
}
/** Everything that can be chosen now, in all lists of spells. */
async function open_() { const r = []; const view = await look(); for (const [list, l] of Object.entries(view.lists)) for (const c of l) if (!c[2]) r.push([list, c[0], c[1]]); return r; }
const left = () => Number(/(-?\d+) \/ \d+ points/.exec(line(now.map(text).join(" ")))[1]);

async function hero(wish) {
  clean(); store.clear(); made = null; posted = null; steps = [];
  await quiet();
  await note(["open"]);
  all(now, (n) => n.tag === "input")[0].props.onChange({ target: { value: wish.name } });
  await quiet();
  await note(["name", wish.name]);
  await press("Next");
  for (let i = 0; i < 40 && STEP() !== "Confirm"; i++) {
    const step = STEP(), first = { Species: ["species", wish.species], Class: ["class", wish.class], Background: ["background", wish.background] }[step];
    if (first) {
      const other = one(controls()[first[0]].filter((c) => c[0] !== first[1] && !c[2]));      // first something else, then what is meant: what stays behind of the other?
      await pick(first[0], other[0]);
      await pick(...first);
    }
    const free = (await open_()).filter(([list]) => list !== first?.[0]);
    for (let n = Math.min(6, free.length); n > 0; n--) {
      const may = (await open_()).filter(([list]) => list !== first?.[0]);
      if (may.length) { const lists = [...new Set(may.map((c) => c[0]))], list = one(lists), [, name] = one(may.filter((c) => c[0] === list)); await pick(list, name); }
    }
    while (step === "Class" && controls().mastery?.some((c) => !c[2] && !c[1])) await pick("mastery", one(controls().mastery.filter((c) => !c[2] && !c[1]))[0]);      // Next is allowed without it, but the server wants them all
    if (step === "Scores" && chance() < .3) await press("Reset to class suggestion");
    for (let n = 0; button("Next").props.disabled && n < 60; n++) {      // until it is complete
      const may = await open_(), up = may.filter((c) => /^Increase/.test(c[1])), down = may.filter((c) => /^Decrease/.test(c[1]));
      if (step === "Scores") { await pick(...(up.length && left() > 0 ? one(up) : one(down)).slice(0, 2)); if (n > 40) await press("Reset to class suggestion"); continue; }
      const view = await look();
      const more = may.filter((c) => !c[2] && !["spellcasting ability", "keen senses", "thieves’ cant — additional language"].includes(c[0]) && !(step === "Skills" && c[0] === "expertise" && !view.lists.expertise.some((e) => e[1])));
      if (more.length) await pick(...one(more).slice(0, 2));
      else if (step === "Spells") { await press(n % 2 && button("Use recommended Magic Initiate") ? "Use recommended Magic Initiate" : "Use recommended choices"); }
      else throw new Error(`${step}: nothing more to choose, and not complete`);
    }
    if (step === "Equipment" && wish.pack) { await pick("class package", `Package ${wish.pack}`); await pick("background package", controls()["background package"][wish.gold ? 1 : 0][0]); }
    if (i % 3 === 2) { await press("Previous"); await press("Next"); }
    await press("Next");
  }
  if (wish.portrait) await pick("portrait", wish.portrait);
  button("Create").props.onClick();
  await quiet();
  if (!made) throw new Error(`${wish.class}: not stored: ${now.map(text).join(" ")}`);
  cases.push({ wish, steps, sent: posted, stored: made });
}

const wishes = [["Barbarian", "Goliath", "Soldier", "Barbarian"], ["Bard", "Tiefling", "Acolyte", "Bard"], ["Cleric", "Dwarf", "Sage", "Dwarf Paladin"], ["Druid", "Halfling", "Acolyte", "Woodland Druid"], ["Fighter", "Human", "Criminal", ""], ["Monk", "Gnome", "Criminal", "Monk"],
  ["Paladin", "Dragonborn", "Soldier", ""], ["Ranger", "Elf", "Sage", "Elf Rogue"], ["Rogue", "Elf", "Criminal", ""], ["Sorcerer", "Dragonborn", "Sage", "Sorcerer"], ["Warlock", "Orc", "Acolyte", ""], ["Wizard", "Gnome", "Sage", "Mage"]]
  .map(([k, species, background, portrait], i) => ({ class: k, species, background, portrait, name: ["Aud", "Berin Olt", "Cala", "Dorrit", "Eskil Vane", "Fenna", "Garrick", "Hale", "Ivo", "Jorunn", "Kesh", "Liss"][i], pack: i % 2 ? "A" : "B", gold: i % 3 === 0 }));
let bad = 0;
const began = Date.now();
for (const w of wishes) try { await hero(w); } catch (e) { bad++; console.log("FAULT in the browser part,", e.message); if (process.env.TRACE) console.log(e.stack); }
console.log(`browser: ${cases.length} heroes, ${cases.reduce((n, c) => n + c.steps.length, 0)} looks, ${choices} choices, ${((Date.now() - began) / 1000).toFixed(1)} s`);

// ---------------------------------------------------------------- the menus
const nothing = () => {}, get = async (path) => (await real(url + path, { headers: { "X-Game-Session": "11111111-1111-4111-8111-111111111111" } })).json();
const saves = [{ id: "a", title: "Mill, second try", scenario_id: "drowned_mill", scenario_title: "The Drowned Mill of Ashgate", party_names: ["Aud", "Cala"], updated_at: "", party_name: "The Wayfarers" }, { id: "b", title: "Old one", scenario_id: "drowned_mill", scenario_title: "The Drowned Mill of Ashgate", party_names: [], updated_at: "", unavailable_reason: "This save belongs to another version." }];
const lists = { saves, scenarios: await get("/game/adventures"), heroes: await get("/characters"), parties: [], expeditions: [{ id: "c", party_name: "Lantern company", hero_names: ["Aud", "Ivo"], interrupted_combat: true }], manual: [] };
const roster = lists.heroes, stock = { name: "The Wayfarers", id: "p", money_cp: 1234, members: roster.slice(0, 3), inventory: { "item.wand": 1, rope: 2 }, item_names: { rope: "Rope, 50 feet" }, wand_charges: 3, adventure_history: ["drowned_mill", "hollowbeck"], active_save_id: null, revision: 0 };
lists.parties = [stock];
const parts = Object.assign({}, ...await Promise.all(["StartupCredits", "MainMenu", "ScenarioSelect", "PartySelect", "SavedParties", "LoadGame"].map((f) => load(`components/${f}.tsx`))));
writeFileSync(join(temp, "menus.json"), JSON.stringify(lists));
const screens = {};
async function screen(name, element, folds = []) {
  clean();
  const said = new Set();
  let n = settle(element);
  for (const f of ["", ...folds]) { if (f) { for (const b of all(n, (x) => (x.tag === "button" || x.tag === "summary") && line(text(x)) === f)) b.props.onClick?.({ preventDefault: nothing }); n = settle(element); } pieces_of(n, said); }
  screens[name] = { said: [...said], buttons: all(n, (x) => x.tag === "button").map((b) => [line(b.props["aria-label"] ?? text(b)), !!b.props.disabled]) };
}
const does = Object.fromEntries(["onBack", "onContinue", "onParties", "onLoad", "onCreate", "onNewGame", "onPick", "onToggle", "onStart", "onResume", "onDepart", "onRename"].map((k) => [k, nothing])), chosen = roster.slice(0, 2).map((r) => r.id);
await screen("credits", h(parts.StartupCredits, { ...does, ready: true }));
await screen("menu", h(parts.MainMenu, { ...does, hasSaves: false, error: null, onContinue: undefined }));
await screen("menu, a fight waits", h(parts.MainMenu, { ...does, hasSaves: true, error: "Failed to load menu" }));
await screen("scenario", h(parts.ScenarioSelect, { ...does, scenarios: lists.scenarios, busy: false, error: null }));
await screen("party", h(parts.PartySelect, { ...does, characters: roster, selectedIds: chosen, busy: false, error: null, startLabel: "Start" }), ["Review"]);
await screen("party, to keep", h(parts.PartySelect, { ...does, characters: roster, selectedIds: [], partyName: "", onNameChange: nothing, busy: false, error: null, startLabel: "Save party" }));
await screen("parties", h(parts.SavedParties, { ...does, parties: [stock], scenarios: lists.scenarios, busy: false, error: null }), ["Review", "Rename party"]);
await screen("parties, none", h(parts.SavedParties, { ...does, parties: [], scenarios: lists.scenarios, busy: false, error: null }));
await screen("load", h(parts.LoadGame, { ...does, saves, busy: false, error: null }));
await screen("load, none", h(parts.LoadGame, { ...does, saves: [], busy: false, error: null }));
const notices = readFileSync(join(project, "NOTICE"), "utf8").split(/\r?\n/).filter(Boolean);
writeFileSync(join(temp, "cases.json"), JSON.stringify({ url, cases, lists, screens, notice: notices[0], notices }));
if (process.argv[4]) writeFileSync(process.argv[4], readFileSync(join(temp, "cases.json")));
const together = 4, sums = {};
let out = "";
await Promise.all([...Array(together).keys()].map((i) => new Promise((done) => {
  const run = spawn(godot, ["--headless", "--path", game, "res://tests/same_heroes.tscn", "--", String(i), String(together), join(temp, "cases.json")]);
  let mine = "";
  for (const s of [run.stdout, run.stderr]) s.on("data", (d) => (mine += d));
  run.on("close", (code) => {
    const sum = /^SUM (.*)$/m.exec(mine);
    if (code !== 0 || !sum) bad++;
    for (const [k, v] of Object.entries(sum ? JSON.parse(sum[1]) : {})) sums[k] = k === "slowest_page_ms" ? Math.max(sums[k] ?? 0, v) : (sums[k] ?? 0) + v;
    out += mine.replace(/^SUM.*$/m, "");
    done();
  });
})));
const lines = [...new Set(out.split(/\r?\n/).filter((l) => l.trim() && !/^Godot Engine/.test(l)))];      // the same fault once
bad += /SCRIPT ERROR/.test(out);
console.log([...lines.slice(0, 80), ...(lines.length > 80 ? lines.slice(-1) : [])].join("\n"));
console.log(`compared: ${Object.entries(sums).map(([k, v]) => `${k.replaceAll("_", " ")} ${v}`).join(", ")}; ${bad ? "NOT THE SAME" : "all the same"}`);
server.kill();
await sleep(300);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(bad ? 1 : 0);
