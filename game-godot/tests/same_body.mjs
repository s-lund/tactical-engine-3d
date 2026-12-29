// Does a hero's figure come out the same in Godot as in the workshop's character creator?
//   node game-godot/tests/same_body.mjs <Godot program> [--styles]
// The workshop's own figure.js and heads.js (workshop-3d/, not in Git) dress a few heroes here in Node, without pictures.  Every point of skin, clothes, face, eyes, hair, beard and cords goes into a file,
// with the triangles that are left.  tests/same_body.gd makes the same heroes with scripts/hero_shape.gd and compares: how far apart the points are, which triangles and strands are left out.
import { registerHooks } from "node:module";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, ".."), shop = join(project, "workshop-3d"), three = join(project, "map-visualizer/node_modules/three"), url = (f) => pathToFileURL(f).href;
// the workshop reads its files over the net and draws them: here they come from the disk, without pictures
const loader = `import { GLTFLoader as Real } from "real-gltf"; import { readFileSync } from "node:fs";
export class GLTFLoader { async loadAsync(u) {
  const b = readFileSync(${JSON.stringify(shop + "/")} + u.split("?")[0]), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(20 + n + 8);
  for (const m of j.materials ?? []) { delete m.normalTexture; delete m.occlusionTexture; delete m.emissiveTexture; delete m.extensions; delete m.pbrMetallicRoughness?.baseColorTexture; delete m.pbrMetallicRoughness?.metallicRoughnessTexture; }
  delete j.images; delete j.textures; delete j.samplers;
  let s = Buffer.from(JSON.stringify(j)); s = Buffer.concat([s, Buffer.alloc((4 - s.length % 4) % 4, 32)]); const h = Buffer.alloc(20), c = Buffer.alloc(8); h.write("glTF", 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + s.length + bin.length, 8); h.writeUInt32LE(s.length, 12); h.write("JSON", 16); c.writeUInt32LE(bin.length, 0); c.write("BIN\\0", 4);
  const all = Buffer.concat([h, s, c, bin]); return new Real().parseAsync(all.buffer.slice(all.byteOffset, all.byteOffset + all.length), ""); } }`;
registerHooks({
  resolve(s, c, next) {
    if (s === "three") return { url: url(three + "/build/three.module.js"), shortCircuit: true };
    if (s === "three/addons/loaders/GLTFLoader.js") return { url: "data:text/javascript," + encodeURIComponent(loader), shortCircuit: true };
    if (s === "real-gltf") return { url: url(three + "/examples/jsm/loaders/GLTFLoader.js"), shortCircuit: true };
    if (s.startsWith("three/addons/")) return { url: url(three + "/examples/jsm/" + s.slice(13)), shortCircuit: true };
    if (s === "./heads.js") return { url: url(shop + "/dressing-room/heads.js"), shortCircuit: true, format: "module" };
    return next(s, c);
  },
  load(u, c, next) { return u.includes("/workshop-3d/") || u.includes("/examples/jsm/") ? next(u, { ...c, format: "module" }) : next(u, c); },
});
globalThis.fetch = async (u) => { const t = readFileSync(join(shop, u === "skin.json" ? "character-creator/skin.json" : u.split("?")[0]), "utf8"); return { ok: true, json: async () => JSON.parse(t) }; };
globalThis.self ??= globalThis;

const { Figure } = await import(url(shop + "/character-creator/figure.js")), F = await Figure.open();
F.paint = function () { this.edged ??= 1; };      // colours need a window
const hero = (type, face, height, build, outfit, hair, beard, sliders = {}, extra = {}) => ({ version: 1, body: { type, height, build }, head: { face, hair, beard, colour: "#7c4a30", sliders, ...extra }, skin: "#d3a585", eyes: "#6b4224", outfit, headgear: false, weapon: null });
const ELF = { ear_point: 1, eye_tilt: .4 };
const heroes = {
  "Linen, long hair, great beard": hero("male", "male", 0, 0, null, "long", "great", { jaw: .5, face_long: .3, chin_out: .4, cheekbones: .4 }),
  "Dwarf in mail, braids": hero("dwarf", "dwarf", .2, .5, "mail_gambeson", "braids", "great", { jaw: .4, age: 1 }),
  "Small fighter in chain shirt, shoulder-long hair": hero("female", "female", -.4, -.3, "tunic_mail", "shoulder", null, { cheekbones: .3, ...ELF }),
  "Tall monk, one braid": hero("female", "female", .5, .2, "monk", "braid", null),
  "Tall thin elf in robes": hero("male", "male", 1, -1, "as_mage", "long", null, { ...ELF, age: -1, nose_wide: -.4 }),
  "Small strong barbarian, ponytail, stubble": hero("male", "male", -1, 1, "as_barbarian", "ponytail", "stubble", { brow_ridge: 1, lips: -1 }),
  "Woman with a man's face in studded leather": hero("female", "male", .7, .9, "studded", "swept", "stubble", { head_wide: 1, face_full: 1 }),
  "Thin rogue in leather, braids of a dwarf's face": hero("male", "dwarf", .3, -.7, "as_elf_rogue", "braids", "great"),
  "Orc warrior with prominent tusks and strong jaw": hero("male", "male", .35, .55, "as_barbarian", "undercut", "goatee", { brow_ridge: .65, jaw: .6, underbite: .65, nose_flat: .45, chin_out: .5, mouth_wide: .4, ear_point: .45 }, { tusks: "prominent" }),
  "Tiefling mage with swept horns and parted hair": hero("female", "female", .1, -.2, "as_mage", "parted", null, { head_wide: .3, face_long: .2, brow_ridge: .3, ear_point: .65, eye_tilt: .35 }, { horns: "swept_back", horn_colour: "#2c2a2e" }),
};
// Exercise the entire picker, including styles that are not in a hero preset.
if (process.argv.includes("--styles")) {
  const { hair, beards, faces } = F.heads.list;
  for (const [face, info] of Object.entries(faces)) {
    const cuts = Object.keys(hair), whiskers = info.beards ? Object.keys(beards) : [];
    for (let i = 0; i < Math.max(cuts.length, whiskers.length); ++i) {
      const cut = cuts[i] ?? null, beard = whiskers[i] ?? null;
      if (cut && !hair[cut].files[face]) throw Error(`Missing hair ${cut} on ${face}`);
      if (beard && !beards[beard].files[face]) throw Error(`Missing beard ${beard} on ${face}`);
      heroes[`${face}, ${cut}, ${beard}`] = hero(face, face, 0, 0, null, cut, beard, { jaw: .25, cheekbones: .4 });
    }
  }
}
const temp = mkdtempSync(join(tmpdir(), "godot-body-")), chunks = [], told = [];
let size = 0;
const put = (a, ints = false) => { const b = ints ? Int32Array.from(a) : Float32Array.from(a), at = [size, b.byteLength]; chunks.push(Buffer.from(b.buffer)); size += b.byteLength; return at; };
const mesh = (name, m, many) => ({ name, v: put(m.geometry.attributes.position.array), n: put(m.geometry.attributes.normal.array), ix: put([...m.geometry.index.array].slice(0, many), true) });
for (const [name, c] of Object.entries(heroes)) {
  const t = performance.now();
  await F.show(c, c.outfit !== null);
  const on = F.heads.on;
  told.push({ name, ms: performance.now() - t, look: { body: c.body.type, face: c.head.face, height: c.body.height, build: c.body.build, sliders: c.head.sliders, hair: c.head.hair, beard: c.head.beard, hair_colour: "#7c4a30", skin: c.skin, eyes: c.eyes, ...(c.head.tusks ? { tusks: c.head.tusks } : {}), ...(c.head.horns ? { horns: c.head.horns, horn_colour: c.head.horn_colour ?? "#2c2a2e" } : {}) }, outfit: c.outfit ?? "", joints: F.B.bones.flatMap((b) => F.heads.joint(F.p, b).toArray()),
    body: mesh("Body", F.p.skin[0]), worn: [...F.worn].filter(([k]) => k).flatMap(([k, ms]) => ms.map((m) => mesh(k, m))),
    head: mesh("Head", on.head), eyes: mesh("Eyes", on.eyes), strands: on.strands.map((m) => mesh("strands", m, m.geometry.drawRange.count)), roots: on.roots.map((m) => mesh("roots", m)), ties: on.solids.map((m) => mesh("tie", m)), atts: (on.atts ?? []).map((m) => mesh(m.name, m)) });
}
writeFileSync(join(temp, "bodies.bin"), Buffer.concat(chunks));
writeFileSync(join(temp, "bodies.json"), JSON.stringify(told));
console.log(`${told.length} heroes from the workshop, ${(size / 1e6).toFixed(0)} MB`);
const r = spawnSync(process.argv[2], ["--headless", "--path", game, "res://tests/same_body.tscn", "--", temp], { stdio: "inherit" });
rmSync(temp, { recursive: true, force: true });
process.exit(r.status ?? 1);
