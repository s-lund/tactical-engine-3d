// The story screens of the browser version without a browser, for tests/same_story.mjs: WorldHUD with SiteMap, EquipmentPanel and CombatLogPanel, LocationViewport, the portraits and the question when every hero is down,
// put together by the pieces that are read out of map-visualizer/app/page.tsx.  Nothing there is changed.
//   look(state) tells every button with what it sends (also when it is locked), every choice of a list, every picture and every text; the same while the game is busy; the large map; the question about conceding, there and back.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { all, clean, draw, Fragment, h, load, options, pieces_of, settle, text, ts, web } from "./mini_react.mjs";

const page = readFileSync(join(web, "app/page.tsx"), "utf8"), tree = ts.createSourceFile("page.tsx", page, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX), pieces = {};
(function find(n) {
  const open = ts.isJsxSelfClosingElement(n) ? n : ts.isJsxElement(n) ? n.openingElement : null, name = open?.tagName.getText();
  if (["WorldHUD", "LocationViewport", "PartyPortraitBar"].includes(name)) pieces[name] = n.getText();
  else if (name === "section" && /aria-label="Defeat"/.test(open.getText())) pieces.Defeat = n.getText();
  ts.forEachChild(n, find);
})(tree);
const defeat = page.slice(page.indexOf("const isCampaignDefeat ="), page.indexOf("const advancingView =")), art = page.match(/const exploreArt = (.*);/)[1];
const js = (source) => ts.transpileModule(source, { compilerOptions: { ...options, module: ts.ModuleKind.CommonJS }, fileName: "p.tsx" }).outputText.replace(/^"use strict";/, "").trim();
const make = Object.fromEntries(Object.entries(pieces).map(([k, source]) => [k, new Function("env", `with (env) { return (${js(`(${source})`).replace(/;$/, "")}); }`)]));
const defeats = new Function("env", `with (env) { ${js(defeat)}; return { isCampaignDefeat, defeatLabel, defeatConfirmation, defeatPrompt }; }`), arts = new Function("env", `with (env) { return ${js(art).replace(/;$/, "")}; }`);
const parts = Object.assign({}, ...await Promise.all(["WorldHUD", "LocationViewport", "PartyPortraitBar"].map((f) => load(`components/${f}.tsx`)))), assets = await load("lib/assets.ts");
const { useState } = globalThis.__hooks, nothing = () => {};
if (Object.keys(pieces).length !== 4 || !defeat) throw new Error("app/page.tsx has changed: not every piece was found, only " + Object.keys(pieces));

let sent = [], menus = 0, saves = 0;
function App({ state, busy, notice, saving }) {
  const [conceding, setConceding] = useState(false), exploring = state.mode === "explore";
  const env = { ...parts, ...assets, __h: h, __f: Fragment, state, campaign: null, saves: [], exploring, pending: busy, booting: false, busyPlayback: false, saveBusy: saving, saveNotice: notice, controlsHeight: 0, conceding, setConceding, quietCast: false, objectRound: false, targeting: null,
    runAction: (a) => sent.push(a), setSaveNotice: nothing, setError: nothing, setLevelNotice: nothing, setAdvancingId: nothing, handlePortraitSelect: (id) => sent.push({ select: id }), handleSaveGame: () => saves++, returnToMenu: () => menus++, runCampaignIntent: nothing };
  Object.assign(env, defeats(env));
  env.exploreArt = arts(env);
  return [env.defeatLabel && h("defeat", null, make.Defeat(env)), exploring && h("place", null, make.LocationViewport(env)), h("story", null, make.WorldHUD(env)), h("party", null, make.PartyPortraitBar(env))];
}
const event = { target: { value: "" }, preventDefault: nothing }, line = (t) => String(t).replace(/\s+/g, " ").trim();
/** What a press would send, whether it is locked or not. */
const press = (f, value) => { sent = []; f?.({ ...event, target: { value } }); return sent.map((a) => a.action_id ?? a); };
function buttons(nodes) {
  const r = [];
  for (const b of all(nodes, (n) => n.tag === "button" || n.tag === "select")) {
    const off = !!(b.props.disabled || b.props["aria-disabled"]);
    if (b.tag === "button") r.push({ name: line(b.props["aria-label"] ?? text(b)), off, sends: press(b.props.onClick) });
    else for (const o of all([b], (n) => n.tag === "option")) if (String(o.props.value) !== String(b.props.value)) r.push({ name: `${line(b.props["aria-label"])}: ${line(text(o))}`, off, sends: press(b.props.onChange, String(o.props.value)) });
  }
  return r;
}
const inside = (nodes, tag) => all(nodes, (n) => n.tag === tag);
const click = (nodes, name) => all(nodes, (n) => n.tag === "button" && line(n.props["aria-label"] ?? text(n)) === name)[0]?.props.onClick(event);

export function look(state) {
  const w = state.world, r = {}, said = new Set();
  const show = (more = {}) => settle(h(App, { state, busy: false, notice: null, saving: false, ...more }));
  clean();
  let now = show();
  pieces_of(now, said);
  // pressing a button on the map also closes the large one, so everything is asked again from the beginning afterwards
  r.buttons = buttons(inside(now, "story"));
  r.party = inside(now, "party").flatMap((n) => all([n], (b) => b.tag === "button" && b.props["aria-label"])).map((b) => [b.props["aria-label"], !!b.props.disabled, / portrait$/.test(b.props["aria-label"]) ? null : line(text(b)), b.props.title ?? null]);
  r.picture = { key: inside(now, "place").length && arts({ exploring: true, state, ...assets }) ? w.location_art : null, dark: inside(now, "place").length ? /brightness\(0\.15\)/.test(JSON.stringify(inside(now, "place"))) : false };
  r.pictures = { people: w.dialogue && assets.npcPortraitUrl(w.dialogue.speaker_name) ? [w.dialogue.speaker_name] : [], pages: assets.documentPageUrl(w.document_page) ? [w.document_page] : [], items: w.inventory.filter((i) => assets.itemIconUrl(i.id)).map((i) => i.id),
    icons: state.mode === "explore" ? [...new Set(w.actions.filter((a) => a.verb === "utility_spell" && a.id.startsWith("spell-w5:")).map((a) => a.id.split(":")[1]).filter((id) => assets.knownAbilityIcon(id)))] : [] };
  const shown = all(inside(now, "story"), (n) => n.tag === "img" && n.props.src && !/h-16 w-24/.test(n.props.className)).length;      // without the small picture of the place
  r.images = shown;
  clean(); now = show();
  if (inside(now, "story").some((n) => all([n], (b) => b.props["aria-label"] === "Expand site map").length)) {
    click(now, "Expand site map");
    now = show();
    const dialog = inside(now, "dialog");
    r.large = buttons(dialog);
    pieces_of(dialog, said);
  }
  if (r.large) {      // what is said about each place under the mouse
    r.told = {};
    for (const [i, node] of w.site_map.nodes.entries()) {      // by their order, because two unexplored places have the same name
      clean(); now = show();
      all(now, (n) => n.tag === "button" && n.props.onMouseEnter)[i].props.onMouseEnter(event);
      now = show();
      r.told[node.id] = all(now, (n) => n.props["aria-live"] === "polite" && n.props["aria-atomic"]).flatMap((n) => all([n], (x) => x.tag === "p")).map((n) => line(text(n)))[0];
    }
  }
  clean(); now = show({ busy: true });
  r.busy = buttons([...inside(now, "story"), ...inside(now, "defeat")]).map((b) => [b.name, b.off, b.sends]);
  clean(); now = show({ saving: true, notice: "Saved." });
  r.saving = inside(now, "story").flatMap((n) => all([n], (b) => b.tag === "button" && /^Sav/.test(text(b)))).map((b) => [line(text(b)), !!b.props.disabled])[0];
  clean(); now = show();
  r.defeat = null;
  if (inside(now, "defeat").length) {
    r.defeat = { first: { text: line(text(all(inside(now, "defeat"), (n) => n.tag === "p")[0])), buttons: buttons(inside(now, "defeat")) } };
    clean(); now = show();
    click(inside(now, "defeat"), state.accept_defeat.label); now = show();
    r.defeat.sure = { text: line(text(all(inside(now, "defeat"), (n) => n.tag === "p")[0])), buttons: ["Confirm", "Cancel"].map((name) => { clean(); show(); let v = show(); click(inside(v, "defeat"), state.accept_defeat.label); v = show(); sent = []; click(inside(v, "defeat"), name); const sends = sent; v = show(); return { name, sends, back: !/Confirm/.test(inside(v, "defeat").map(text).join(" ")) }; }) };
    pieces_of(inside(now, "defeat"), said);
    said.add(r.defeat.sure.text);
  }
  r.said = [...said];
  clean();
  return r;
}
