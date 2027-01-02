// The campaign screens of the browser version without a browser, for tests/same_campaign.mjs: CampaignHUD with DistrictScene and every panel that opens from it, QuietRoom, the workspaces of the regions, the controls of a round outside a fight, the services and the banner of a region during one (read out of map-visualizer/app/page.tsx), CampaignSaves, CampaignManualSaves and CampaignSaveGame.  Nothing there is changed.
//   look({campaign, room}) tells every button with what it sends (also when it is locked) and what is asked before, every choice of a list, and every text; the same while the game is busy.  saves(rows, manual) does it for the lists of saves.
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { join } from "node:path";
import { all, clean, Fragment, h, load, options, pieces_of, settle, text, ts, web } from "./mini_react.mjs";

registerHooks({      // the 3D scene cannot be drawn here; what it is given is looked at instead
  resolve: (name, context, next) => (name === "@/components/BattleScene" ? { url: "mini:scene", shortCircuit: true } : next(name, context)),
  load: (url, context, next) => (url === "mini:scene" ? { format: "module", shortCircuit: true, source: "export const BattleScene = (props) => globalThis.__h('scene', props);" } : next(url, context)),
});
export const ask_server = globalThis.fetch;      // for whoever really wants an answer
globalThis.fetch = (url, ...more) => (/quiet-movement/.test(String(url)) ? new Promise(() => {}) : ask_server(url, ...more));      // the room map of another hero stays on its way
const page = readFileSync(join(web, "app/page.tsx"), "utf8");
const js = (source) => ts.transpileModule(source, { compilerOptions: { ...options, module: ts.ModuleKind.CommonJS }, fileName: "p.tsx" }).outputText.replace(/^"use strict";/, "").trim();
const between = (a, b) => { const i = page.indexOf(a), j = page.indexOf(b, i); if (i < 0 || j < 0) throw new Error(`app/page.tsx has changed: "${a}" was not found`); return page.slice(i, j); };
const rounds = new Function("env", `with (env) { ${js(between("const arcCombatBanner =", "const battleSupplies =") + between("const battleSupplies =", "const roundControls =") + between("const roundControls =", "const isCampaignDefeat ="))}; return { battleSupplies, roundControls }; }`);
const [{ CampaignHUD }, { ArcCombatOverlayBanner }, { QuietRoom }, { CampaignSaves }, { CampaignManualSaves, CampaignSaveGame }] = await Promise.all(["components/CampaignHUD.tsx", "components/regions/shared.tsx", "components/QuietRoom.tsx", "components/CampaignSaves.tsx", "components/CampaignManualSaves.tsx"].map(load));

const nothing = () => {}, line = (t) => String(t).replace(/\s+/g, " ").trim(), event = (value) => ({ target: { value, checked: value }, preventDefault: nothing });
const tagged = (nodes, tag, label) => all(nodes, (n) => n.tag === tag && (label === undefined || n.props["aria-label"] === label));
let sent = [];
const name_of = (b) => line(b.props["aria-label"] ?? text(b)), off = (b) => !!(b.props.disabled || b.props["aria-disabled"]);
const take = () => { const r = sent; sent = []; return r; };

/** Presses every button of a part once, each time from the beginning when something has opened.  begin() shows the screen anew, part(screen) finds the part, again() draws it once more. */
function pressed(begin, again, part, skip = () => false) {
  const r = [];
  let now = begin(), fresh = true;
  const many = tagged(part(now), "button").length;
  for (let i = 0; i < many; i++) {
    if (!fresh) now = begin();
    const b = tagged(part(now), "button")[i], one = { name: name_of(b), off: off(b) };
    if (skip(one.name)) continue;
    take();
    b.props.onClick?.(event());
    one.sends = take();
    fresh = false;
    if (!one.sends.length) {
      const asks = tagged(again(), "dialog", "Confirm action")[0];
      if (asks) {
        one.asks = tagged([asks], "p").map((p) => line(text(p)));
        tagged([asks], "button").find((x) => name_of(x) === "Confirm").props.onClick(event());
        one.sends = take();
      }
    }
    r.push(one);
  }
  return r;
}
/** The choices of every list, with what each of them would send. */
const lists = (nodes) => tagged(nodes, "select").map((s) => ({ name: line(s.props["aria-label"]), off: off(s), now: String(s.props.value ?? ""), options: tagged([s], "option").map((o) => { take(); s.props.onChange(event(String(o.props.value ?? line(text(o))))); return { name: line(text(o)), value: String(o.props.value ?? line(text(o))), sends: take() }; }) }));
const said_in = (nodes) => { const into = new Set(); pieces_of(nodes, into); return [...into]; };

function hud(c, busy = false) {
  const walks = !!(c.room_map_available || c.quiet_movement);
  let walk = walks;
  const draws = () => settle(h(CampaignHUD, { data: c, busy, error: null, onIntent: (i) => sent.push(i), onMenu: () => sent.push("menu"), onRoomMap: walk ? (hero, action) => sent.push({ room: hero ?? null, action: action ?? null }) : undefined }));
  const begin = (...steps) => { clean(); let now = draws(); for (const f of steps) { f(now); now = draws(); } take(); return now; };
  const opens = (title) => (now) => tagged(now, "button").find((b) => name_of(b) === title).props.onClick(event());
  const turns = (list, value) => (now) => tagged(now, "select", list)[0].props.onChange(event(value));
  const main = (now) => now.flatMap((n) => [{ ...n, inside: n.inside.filter((x) => x.tag !== "dialog") }]), dialog = (title) => (now) => tagged(now, "dialog", title);
  const PANELS = ["Commissions", "Supplies & rest", "Utility spells", "Equipment & carried items", "Regional arcs", "Trade"];
  clean(); take(); draws();
  const greets = take(), first = begin(), r = { greets, said: said_in(main(first)), lists: lists(main(first)).map(({ options, ...l }) => ({ ...l, options: options.map((o) => [o.value, o.name]) })), panels: {} };
  const press = (from) => pressed(from, draws, main, (n) => PANELS.includes(n) || /^(Expand site map|Close$|Close (?!document|the ))/.test(n));
  // Without a room map page.tsx gives no onRoomMap: what needs the map is shown locked and sends nothing.  What it is for is asked of the same component with a map; whether it is locked stays as it was.
  const presses = (from) => {
    const r = press(from);
    if (walks || !c.view.actions.some((a) => a.room_map)) return r;
    walk = true;
    const told = press(from).filter((b) => b.sends[0]?.action && "room" in b.sends[0]);
    walk = false;
    for (const b of r) if (b.off && !b.sends.length) b.sends = told.find((t) => t.name === b.name)?.sends ?? [];
    return r;
  };
  r.buttons = presses(begin);
  r.opens = tagged(main(first), "button").filter((b) => PANELS.includes(name_of(b))).map((b) => [name_of(b), off(b)]);
  const art = all(first, (n) => n.props["data-district-background"] !== undefined)[0];
  const scene = all(first, (n) => n.props["data-arc-scene-art"] !== undefined)[0];      // a region has a picture of its own, and a dossier with pages
  r.picture = scene?.props.src ?? art?.props.style?.backgroundImage ?? null;
  if (scene) for (const t of tagged(main(first), "button").filter((b) => b.props["aria-pressed"] !== undefined)) { const now = begin((n) => tagged(main(n), "button").find((b) => b.props["aria-pressed"] !== undefined && name_of(b) === name_of(t)).props.onClick(event())); r.said.push(...said_in(main(now))); (r.pages ??= []).push(name_of(t)); }
  r.people = all(first, (n) => n.props["data-actor-portrait"] ?? n.props["data-arc-portrait"]).map((n) => n.props["data-actor-portrait"] ?? n.props["data-arc-portrait"]);
  const acting = r.lists.find((l) => l.name === "Acting hero");
  r.others = {};
  if (acting && !busy) for (const [id] of acting.options) if (id !== acting.now) r.others[id] = presses(() => begin(turns("Acting hero", id)));
  for (const [title] of r.opens) {
    const label = title.startsWith("Trade") ? "Trade" : title, part = dialog(label), open = opens(title), now = begin(open), p = { said: label === "Trade" || label === "Equipment & carried items" ? [] : said_in(part(now)) };
    r.panels[label] = p;
    if (label === "Equipment & carried items") {
      p.heroes = {};
      for (const row of c.equipment) {
        const seen = begin(open, (n) => tagged(part(n), "nav", "Equipment hero")[0].inside.find((b) => name_of(b).startsWith(row.name)).props.onClick(event()));
        const eq_lists = lists(part(seen)).filter((l) => l.name !== "Order by" && l.name !== "Use item target").map((l) => ({ ...l, name: l.name.replace(/^List transfer /, "Transfer ") }));
        p.heroes[row.id] = {
          lists: eq_lists,
          buttons: tagged(part(seen), "button").filter((b) => !b.props["aria-pressed"] && b.props["aria-pressed"] !== false && name_of(b) !== "Close" && !String(b.props["data-testid"] ?? "").startsWith("equipment-carried-grid")).map((b) => { take(); b.props.onClick(event()); return { name: name_of(b), off: off(b), sends: take() }; }),
          carried: row.carried.map((i) => [i.id, i.name, i.qty, i.rarity ?? "mundane", i.category ?? "gear", i.charges ?? null]),
        };
      }
      continue;
    }
    if (label === "Trade") {
      p.lists = [];
      p.buttons = [];
      const shop = c.merchant ?? c.view.shop ?? null;
      const m_tabs = tagged(part(now), "button").filter((b) => String(b.props["data-testid"] ?? "").startsWith("merchant-tab-")).map((b) => String(b.props["data-testid"]).replace("merchant-tab-", ""));
      const h_tabs = all(part(now), (n) => n.tag === "div" && n.props["aria-label"] === "Choose hero").flatMap((d) => tagged([d], "button")).map((b) => name_of(b));
      const inv_tabs = all(part(now), (n) => n.tag === "div" && n.props["aria-label"] === "Merchant inventory tabs").flatMap((d) => tagged([d], "button")).map((b) => name_of(b));
      const confirm_btn = tagged(part(now), "button").find((b) => b.props["data-testid"] === "confirm-barter-btn");
      p.trade = {
        shop_id: shop?.id ?? "",
        merchants: m_tabs,
        heroes: h_tabs,
        tabs: inv_tabs,
        offer_count: shop?.offers?.length ?? 0,
        buyback_count: shop?.buyback?.length ?? 0,
        party_gold: c.view.currency_gp,
        merchant_gold: shop?.gold_gp ?? null,
        confirm_initially_off: confirm_btn ? off(confirm_btn) : true,
      };
      if (!busy && shop) {
        const buy_offer = (shop.offers ?? []).find((o) => !o.locked_reason && (o.stock === null || o.stock === undefined || o.stock > 0));
        const active_hero = c.eligible_heroes?.[0]?.id ?? c.equipment?.[0]?.id ?? "";
        const sell_row = (shop.sales ?? []).find((s) => s.hero === active_hero && s.available > 0);
        const actions = [];
        const blockedHint = /\((Unequip|Unattune|Cannot be sold|Out of stock|Requires )/;
        if (buy_offer) {
          actions.push((n) => tagged(part(n), "button").find((b) => b.props["data-testid"] === `barter-merchant-grid-tile-${buy_offer.item}` && !blockedHint.test(String(b.props.title ?? "")))?.props.onClick?.(event()));
        }
        if (sell_row) {
          actions.push((n) => tagged(part(n), "button").find((b) => b.props["data-testid"] === `barter-hero-grid-tile-${sell_row.item}` && !blockedHint.test(String(b.props.title ?? "")))?.props.onClick?.(event()));
        }
        if (actions.length) {
          const staged = begin(open, ...actions);
          const cbtn = tagged(part(staged), "button").find((b) => b.props["data-testid"] === "confirm-barter-btn");
          take();
          if (cbtn && !off(cbtn)) cbtn.props.onClick?.(event());
          p.trade.sample = {
            buy_offer: buy_offer?.id ?? null,
            sell_item: sell_row ? { hero: sell_row.hero, item: sell_row.item, quality: sell_row.quality ?? null, instance_id: sell_row.instance_id ?? null } : null,
            off: cbtn ? off(cbtn) : true,
            sends: take(),
          };
        }
      }
      continue;
    }
    p.lists = lists(part(now));
    p.buttons = pressed(() => begin(open), draws, part, (n) => n === "Close");
  }
  clean();
  return r;
}

function room(c, view, of, busy = false, error = null) {
  let left = 0;
  const draws = () => settle(h(QuietRoom, { campaign: c, initial: c.quiet_movement ?? view ?? null, initialHero: of.hero, initialAction: of.action ?? undefined, busy, error, rotationSteps: 0, onIntent: (i) => sent.push(i), onClose: () => left++, onRotate: () => sent.push("rotate") }));
  const begin = (...steps) => { clean(); let now = draws(); for (const f of steps) { f(now); now = draws(); } take(); return now; };
  const now = begin(), scene = tagged(now, "scene")[0], r = { said: said_in(now), layers: {} };
  const skip = (n) => /^(Back to scene|Rotate|Close)/.test(n);
  r.back = off(tagged(now, "button").find((b) => name_of(b) === "Back to scene"));
  if (!scene) return r;
  r.lists = lists(now).map(({ options, ...l }) => ({ ...l, options: options.map((o) => [o.value, o.name]) }));
  scene.props.onPlaybackComplete();
  r.settles = take();
  r.buttons = [];
  for (const [i, b] of tagged(now, "button").entries()) {
    const name = name_of(b), one = { name, off: off(b) };
    if (skip(name)) continue;
    const at = begin();
    tagged(at, "button")[i].props.onClick(event());
    one.sends = take();
    if (!one.sends.length) {
      const asks = tagged(draws(), "section", "Confirm attack")[0];
      if (asks) { one.asks = tagged([asks], "p").map((p) => line(text(p))); tagged([asks], "button").find((x) => name_of(x) === "Confirm attack").props.onClick(event()); one.sends = take(); }
    }
    r.buttons.push(one);
  }
  const heights = r.lists.find((l) => l.name === "Movement height");
  for (const [layer] of heights?.options ?? []) {
    const turn = (n) => tagged(n, "select", "Movement height")[0].props.onChange(event(layer)), tiles = tagged(begin(turn), "scene")[0].props.movementTiles.map((t) => [t.x, t.y]);
    const rows = (c.quiet_movement ?? view).destinations, some = [0, 1, tiles.length >> 1, tiles.length - 1, ...tiles.keys()].filter((i, n, l) => i >= 0 && i < tiles.length && l.indexOf(i) === n && (n < 4 || rows.some((d) => d.target.x === tiles[i][0] && d.target.y === tiles[i][1] && d.web_approaches?.length))).slice(0, 8);
    r.layers[layer] = { tiles, chosen: some.map((i) => {
      const seen = begin(turn, (n) => tagged(n, "scene")[0].props.onTileClick(...tiles[i]));
      return { tile: tiles[i], buttons: tagged(seen, "button").filter((b) => !skip(name_of(b))).map((b) => { take(); b.props.onClick(event()); return { name: name_of(b), off: off(b), sends: take() }; }).filter((b) => b.sends.length) };
    }) };
  }
  void left;
  clean();
  return r;
}

/** What page.tsx puts beside a fight or a round of the campaign. */
function round(c, busy = false) {
  const quietCast = c.quiet_cast ?? null, objectRound = c.object_round ?? null, state = quietCast?.game ?? objectRound?.game ?? c.combat;
  const env = { __h: h, __f: Fragment, campaign: c, state, quietCast, objectRound, quietCastLabel: quietCast?.game.combat_actions?.find((a) => a.id === quietCast.ability_id)?.label, pending: busy, busyPlayback: false, ArcCombatOverlayBanner, runCampaignIntent: (i) => sent.push(i) };
  const { battleSupplies, roundControls } = rounds(env), of = (nodes) => tagged(nodes, "button").map((b) => { take(); b.props.onClick(event()); return { name: name_of(b), off: off(b), sends: take() }; });
  clean();
  const supplies = settle(h(Fragment, null, battleSupplies)), controls = settle(h(Fragment, null, roundControls));
  return { said: [...said_in(supplies), ...said_in(controls)], supplies: of(supplies), controls: of(controls), defeat: c.combat && c.view.accept_defeat ? { label: c.view.accept_defeat.label.text, really: c.view.accept_defeat.confirmation?.text ?? "" } : null };
}

export function look({ campaign, room: of }) {
  if (campaign.quiet_cast || campaign.object_round || campaign.combat) return { kind: "round", ...round(campaign), busy: round(campaign, true) };
  if (campaign.quiet_movement?.pending || of?.hero && (campaign.room_map_available || campaign.quiet_movement)) return { kind: "room", ...room(campaign, of.view, of), busy: room(campaign, of.view, of, true) };
  return { kind: "place", ...hud(campaign), busy: hud(campaign, true) };
}

export function saves({ rows, manual, busy = false, pendingId = null, problem = null, active = null }) {
  clean();
  const app = () => settle([h(CampaignManualSaves, { rows: manual, busy, onLoad: (id) => sent.push({ load: id }), onLoadPrecombat: (id) => sent.push({ load: id, recovery: "precombat" }) }), h(CampaignSaves, { rows, busy, pendingId, problem, onResume: (id, how) => sent.push({ resume: id, how }), onAutosave: (id, on) => sent.push({ autosave: id, on }), activeCombatId: active ?? undefined, onContinue: active ? () => sent.push("continue") : undefined })]);
  const now = app(), articles = tagged(now, "article").map((a) => ({ said: said_in([a]), buttons: tagged([a], "button").map((b) => { take(); b.props.onClick(event()); return { name: name_of(b), off: off(b), sends: take() }; }), box: tagged([a], "input").map((b) => { take(); b.props.onChange(event(!b.props.checked)); return { on: b.props.checked, off: off(b), sends: take() }; })[0] ?? null }));
  const said = said_in(now);
  const form = (typed, more = {}) => { clean(); const d = () => settle(h(CampaignSaveGame, { busy: false, error: null, onBack: () => sent.push("back"), onSave: (name) => { sent.push({ save: name }); return Promise.resolve(false); }, ...more })); let v = d(); if (typed) { tagged(v, "input")[0].props.onChange(event(typed)); v = d(); } return { said: said_in(v), buttons: tagged(v, "button").map((b) => { take(); b.props.onClick?.(event()); return { name: name_of(b), off: off(b), sends: take() }; }) }; };
  const r = { articles, said, form: { empty: form(""), typed: form("  By the gate "), busy: form("By the gate", { busy: true }), refused: form("By the gate", { error: "The save could not be written." }) } };
  clean();
  return r;
}
