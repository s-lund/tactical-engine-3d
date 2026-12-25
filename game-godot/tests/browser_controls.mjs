// The controls of the browser version without a browser, for tests/same_choices.mjs: its own components and its own useArenaInput, drawn into plain objects.
// Everything comes from map-visualizer/ as it is; the part of app/page.tsx that puts the controls together is read out of the file.  Nothing there is changed.
//   look(state) tells for one state of the game which buttons there are, which can be pressed and what each of them sends, for every open list, height and share;
//   what a right click on every tile and a click on every portrait does; what the keys do, step by step; what is said about each target; and every text on the screen.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { all, clean, draw, Fragment, h, load, options, pieces_of, text, ts, web } from "./mini_react.mjs";

// ---------------------------------------------------------------- the page
const page = readFileSync(join(web, "app/page.tsx"), "utf8"), tree = ts.createSourceFile("page.tsx", page, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX), pieces = {};
(function find(n) {
  const open = ts.isJsxSelfClosingElement(n) ? n : ts.isJsxElement(n) ? n.openingElement : null, name = open?.tagName.getText();
  if (["BattleHUD", "CombatDecision", "InitiativeTie", "PartyPortraitBar"].includes(name)) pieces[name] = n.getText();
  else if (name === "section" && /aria-label="Party deployment"/.test(open.getText())) pieces.Deployment = n.getText();
  ts.forEachChild(n, find);
})(tree);
const parts = Object.assign({}, ...await Promise.all(["BattleHUD", "CombatDecision", "Initiative", "PartyPortraitBar", "FlightMovement"].map((f) => load(`components/${f}.tsx`))));
const { useArenaInput } = await load("app/hooks/useArenaInput.ts"), { buildTargetPreviewSummary } = await load("lib/targetPreview.ts"), focusLib = await load("lib/arena-focus.ts"), { routeArenaTileClick } = await load("lib/arena-pointer.ts");
const make = Object.fromEntries(Object.entries(pieces).map(([k, source]) => [k, new Function("env", `with (env) { return (${ts.transpileModule(`(${source})`, { compilerOptions: { ...options, module: ts.ModuleKind.CommonJS }, fileName: "p.tsx" }).outputText.replace(/^"use strict";/, "").trim().replace(/;$/, "")}); }`)]));

const nothing = () => {};
let sent = [], looked;
function App({ state, only }) {
  const runAction = (a) => sent.push(a), arena = useArenaInput({ search: "", state, playback: null, busyPlayback: false, exploring: false, quietCast: false, objectRound: false, runAction, setError: nothing, pending: false, modalOpen: !!(state.pending_decision || state.initiative_ties?.length) });
  App.arena = arena;
  if (only === "keys") return null;
  const selected = arena.selected, env = {
    ...parts, ...arena, __h: h, __f: Fragment, state, campaign: null, adventure: Boolean(state.world), runAction, playUiSfx: nothing, setError: nothing, setSaveNotice: nothing, setLevelNotice: nothing, setAdvancingId: nothing, runCampaignIntent: nothing, setConceding: nothing, markAutoSkipped: nothing, returnToMenu: nothing, handleCancelMove: nothing,
    setInspectedId: (id) => { looked = id; arena.setInspectedId(id); }, quietCast: false, objectRound: false, busyPlayback: false, exploring: false, pending: false, booting: false, error: null, attackable: state.attackable_unit_ids ?? [], actionAvailable: selected?.action_available ?? false,
    controlsHeight: 0, setControlsHeight: nothing, battleSupplies: null, roundControls: null, moving: false, fighting: false, canCancel: false, autoSkipKey: null, autoEndTurnNotice: null,
  };
  return [state.party?.length && h("party", null, make.PartyPortraitBar(env)), state.pending_decision && h("modal", null, make.CombatDecision(env)), state.initiative_ties?.length ? [h("modal", null, make.InitiativeTie(env)), h(parts.InitiativeOrder, { state })] : state.deployment_pending ? make.Deployment(env) : make.BattleHUD(env)];
}
const event = { target: { value: "" }, preventDefault: nothing, stopPropagation: nothing, currentTarget: {} };
const press = (f, value) => { sent = []; looked = "same"; f?.({ ...event, target: { value } }); return { sends: sent, looks: looked }; };
/** Every button: what it is called, whether it can be pressed, what it sends.  The choices of a list count as buttons. */
function buttons(nodes) {
  const r = [];
  for (const b of all(nodes, (n) => n.tag === "button" || n.tag === "select" || n.tag === "option")) {
    if (b.tag === "option") continue;
    const off = !!(b.props.disabled || b.props["aria-disabled"]);
    if (b.tag === "button") r.push({ name: (b.props["aria-label"] ?? text(b)).replace(/\s+/g, " ").trim(), off, ...(off ? { sends: [], looks: "same" } : press(b.props.onClick)) });
    else for (const o of all([b], (n) => n.tag === "option")) r.push({ name: text(o), off, list: b.props["aria-label"], ...(off || b.props["aria-label"] !== "Spell slot" ? { sends: [], looks: "same" } : press(b.props.onChange, String(o.props.value))) });
  }
  return r;
}
const words = (nodes) => all(nodes, () => true).flatMap((n) => [n.props["aria-label"], n.props.title, n.props.alt]).filter(Boolean).join(" ") + " " + nodes.map(text).join(" ");
const answer = (state, height, x, y) => { const a = { actions: [], inspect: "same", say: null }; routeArenaTileClick({ state, busyPlayback: false, exploring: false, combatActions: state.combat_actions ?? [], flightHeight: height, quietCast: false }, x, y, { runAction: (v) => a.actions.push(v), setInspectedId: (v) => (a.inspect = v), setError: (v) => (a.say = v) }); return a; };
const tiles = (state, f) => { const r = []; for (let y = 0; y < state.height; y++) for (let x = 0; x < state.width; x++) r.push(f(x, y)); return r; };

export function look(state, { lists = true, keys = 24 } = {}) {
  clean();
  const show = () => draw(h(App, { state })), r = { answers: tiles(state, (x, y) => answer(state, null, x, y)), panels: {}, heights: {}, portraits: {}, right: [], keys: [], targets: {} }, said = new Set();
  let now = show();
  const modal = all(now, (n) => n.tag === "modal");
  const click = (name, tag = "button") => { const b = all(now, (n) => n.tag === tag && (n.props["aria-label"] ?? text(n)).replace(/\s+/g, " ").trim().startsWith(name))[0]; b?.props.onClick(event); now = show(); return !!b; };
  const party = all(now, (n) => n.tag === "party"), rest = modal.length ? modal : now.filter((n) => n.tag !== "party");
  r.words = words(now);
  pieces_of(now, said);
  r.panels[""] = buttons(rest);
  for (const p of buttons(party)) if (/ portrait$/.test(p.name)) r.portraits[p.name] = p.off;
  if (!modal.length && lists) {
    for (const tab of ["Actions", "Abilities", "Spells"]) if (click(tab)) {
      r.panels[tab] = buttons(now.filter((n) => n.tag !== "party"));
      r.words += words(now);
      pieces_of(now, said);
      click("Close panel");
    }
    for (const height of [...new Set((state.flight_moves ?? []).map((m) => m.height_feet))]) {
      App.arena.setFlightHeight(height); now = show();
      click("Close panel");      // pressing every button has opened a list
      r.heights[height] = { buttons: buttons(now.filter((n) => n.tag !== "party")), answers: tiles(state, (x, y) => answer(state, height, x, y)) };
      r.words += words(now);
      pieces_of(now, said);
    }
    if (Object.keys(r.heights).length) { App.arena.setFlightHeight(null); now = show(); }
  }
  if (state.pending_decision?.allocations?.length) for (const [what, value] of [["none", () => "0"], ["most", (a) => String(a.maximum)], ["over", (a) => String(a.maximum + 1)]]) {
    clean(); now = show();
    all(now, (n) => n.tag === "input").forEach((n, i) => { n.props.onChange({ ...event, target: { value: value(state.pending_decision.allocations[i]), valueAsNumber: Number(value(state.pending_decision.allocations[i])) } }); });
    now = show();
    r.words += words(now);
    pieces_of(now, said);
    r.panels["shares " + what] = buttons(all(now, (n) => n.tag === "modal"));
  }
  if (state.initiative_ties?.length) for (const b of all(now, (n) => n.tag === "button" && /^Move .* earlier$/.test(n.props["aria-label"] ?? "") && !n.props.disabled).slice(-1)) { b.props.onClick(event); now = show(); r.panels["last earlier"] = buttons(all(now, (n) => n.tag === "modal")); }
  r.said = [...said];
  // right clicks: the hook tells the choice through its own state
  clean();
  const arena = () => { draw(h(App, { state, only: "keys" })); return App.arena; };
  r.right = tiles(state, (x, y) => { const a = arena(); a.setInspectedId("before"); sent = []; arena().handleTileRightClick(x, y); const id = arena().inspectedId; return { sends: sent, looks: id === "before" ? "same" : id }; });
  for (const u of state.party ?? []) { const a = arena(); a.setInspectedId("before"); sent = []; arena().handlePortraitSelect(u.id); const id = arena().inspectedId; r.portraits[u.id] = { sends: sent, looks: id === "before" ? "same" : id }; }
  // keys: forward through the stops with Enter on each, some back, others that must do nothing
  clean();
  const stops = focusLib.buildArenaFocusStops(state), n = Math.min(stops.stops?.length ?? 0, keys), go = [...Array(n + 1).fill(["ArrowRight", "Enter"]).flat(), "ArrowLeft", "ArrowLeft", " ", "[", "]", "ArrowDown", "ArrowUp", "x", "Tab"];
  for (const key of go) {
    let used = false;
    sent = [];
    arena().handleMapKeyDown({ key, repeat: false, ctrlKey: false, altKey: false, metaKey: false, shiftKey: false, target: null, preventDefault: () => (used = true) });
    const a = arena();
    r.keys.push({ key, used, tile: a.focusedCoord && [a.focusedCoord.x, a.focusedCoord.y], unit: a.focusedUnitId, sends: sent, says: focusLib.formatArenaFocusAnnouncement(state, a.focusedStop, a.arenaFocusMode) });
  }
  r.hint = focusLib.arenaFocusKeyHint(stops.mode);
  r.mode = stops.mode;
  r.guide = arena().targetingLabel;
  r.chance = arena().toHitLabel;
  for (const t of state.attackable_unit_ids ?? []) r.targets[t.unit_id] = buildTargetPreviewSummary(t);
  return r;
}
