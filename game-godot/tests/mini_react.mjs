// Just enough of React to draw the components of the browser version into plain objects without a browser, for browser_controls.mjs and same_heroes.mjs.
// The components come from map-visualizer/ as they are; nothing there is changed.
import { readFileSync } from "node:fs";
import { createRequire, registerHooks } from "node:module";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

export const web = resolve(dirname(fileURLToPath(import.meta.url)), "../../map-visualizer"), need = createRequire(join(web, "package.json")), ts = need("typescript");
export const options = { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.React, jsxFactory: "__h", jsxFragmentFactory: "__f" };
export const Fragment = Symbol("fragment"), h = (type, props, ...children) => ({ type, props: { ...props, children: children.length > 1 ? children : (children[0] ?? props?.children) }, key: props?.key });
globalThis.__h = h;
globalThis.__f = Fragment;
globalThis.localStorage ??= { getItem: () => null, setItem() {} };
registerHooks({
  resolve(name, context, next) {
    if (name === "react") return { url: "mini:react", shortCircuit: true };
    if (name.startsWith("@/")) name = pathToFileURL(join(web, name.slice(2))).href;
    if (/^(\.|file:)/.test(name) && !/\.(\w{2,4})$/.test(name)) for (const end of [".ts", ".tsx", "/index.ts"]) try { return next(name + end, context); } catch { /* the next one */ }
    return next(name, context);
  },
  load(url, context, next) {
    if (url === "mini:react") return { format: "module", shortCircuit: true, source: Object.keys(hooks).map((k) => `export const ${k} = (...a) => globalThis.__hooks.${k}(...a);`).join("\n") + "\nexport const Fragment = globalThis.__f; export default {};" };
    if (url.startsWith("file:") && /\.tsx?$/.test(url)) return { format: "module", shortCircuit: true, source: ts.transpileModule(readFileSync(fileURLToPath(url), "utf8"), { compilerOptions: options, fileName: fileURLToPath(url) }).outputText };
    return next(url, context);
  },
});

// ---------------------------------------------------------------- just enough of React
let here = null, at = 0, kept = new Map(), drawn = new Set(), waiting = [], dirty = false;
const same = (a, b) => a && b && a.length === b.length && a.every((v, i) => Object.is(v, b[i])), slot = (make) => { const list = here, i = at++; if (!(i in list)) list[i] = make(); return list[i]; };
const memo = (make, on) => { const c = slot(() => ({})); if (!same(c.on, on)) { c.v = make(); c.on = on; } return c.v; };
const hooks = {
  useState(first) { const c = slot(() => ({ v: typeof first === "function" ? first() : first })); c.set ??= (n) => { const v = typeof n === "function" ? n(c.v) : n; if (!Object.is(v, c.v)) dirty = true; c.v = v; }; return [c.v, c.set]; },
  useRef: (first) => slot(() => ({ current: first })),
  useMemo: memo,
  useCallback: (f, on) => memo(() => f, on),
  useEffect(f, on) { const c = slot(() => ({})); if (!same(c.on, on)) { c.on = on; waiting.push(() => { c.end?.(); c.end = f(); }); } },
  startTransition: (f) => f(),
  useLayoutEffect() { slot(() => 0); },
  useSyncExternalStore: (_, now, server) => (server ?? now)(),
  useId: () => "id",
};
globalThis.__hooks = hooks;
export const clean = () => { kept = new Map(); waiting = []; };
function call(f, props, path) {
  const before = [here, at];
  if (!kept.has(path)) kept.set(path, []);
  drawn.add(path);
  here = kept.get(path); at = 0;
  try { return f(props); } finally { [here, at] = before; }
}
/** Plain tags {tag, props, inside: [tags and texts]}; components are called. */
export function draw(e, path = "") {
  if (e == null || typeof e === "boolean") return [];
  if (typeof e !== "object") return [String(e)];
  if (Array.isArray(e)) return e.flatMap((c, i) => draw(c, `${path}/${c?.key ?? i}`));
  if (e.type === Fragment) return draw(e.props.children, path);
  if (typeof e.type === "function") return draw(call(e.type, e.props, `${path}:${e.type.name}${e.key ?? ""}`), `${path}:${e.type.name}${e.key ?? ""}`);
  return [{ tag: e.type, props: e.props, inside: draw(e.props.children, `${path}>${e.type}`) }];
}
export const text = (n) => (typeof n === "string" ? n : n.inside.map(text).join(typeof n.inside[0] === "object" ? " " : ""));
export const all = (nodes, good, out = []) => { for (const n of nodes) if (typeof n === "object") { if (good(n)) out.push(n); all(n.inside, good, out); } return out; };
export const load = (file) => import(pathToFileURL(join(web, file)).href);
/** Draws until nothing changes any more; what a component does after drawing (useEffect) is done here and only here. */
export function settle(e) {
  for (let n = 0; n < 100; n++) {
    dirty = false;
    drawn = new Set();
    const now = draw(e), todo = waiting;
    for (const [path, list] of kept) if (!drawn.has(path)) { kept.delete(path); for (const c of list) c?.end?.(); }      // what is not there any more forgets everything
    waiting = [];
    for (const f of todo) f();
    if (!dirty && !waiting.length) return now;
  }
  throw new Error("The component changes without end.");
}
/** Every single piece of text on the screen, also what a screen reader says and what appears under the mouse. */
export function pieces_of(nodes, into) {
  let run = "";
  const end = () => { const t = run.replace(/\s+/g, " ").trim(); if (t) into.add(t); run = ""; };
  for (const n of nodes) if (typeof n === "string") run += n; else {
    end();
    for (const k of ["aria-label", "title", "alt", "placeholder"]) if (n.props[k]) into.add(String(n.props[k]).replace(/\s+/g, " ").trim());
    pieces_of(n.inside, into);
  }
  end();
}
