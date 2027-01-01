// Takes triangles away with the simplifier that comes with three.js.   node slim_cut.mjs <simplifier.js> <work folder>
// Reads in.json and in.bin, writes out.bin (triangle numbers of every part, one after another) and out.json (how many each part has).
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const { MeshoptSimplifier: M } = await import(pathToFileURL(process.argv[2]));
await M.ready;
const work = process.argv[3];
const job = JSON.parse(readFileSync(work + '/in.json'));
const raw = readFileSync(work + '/in.bin');
const buf = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength);
const out = [], sizes = [];
for (const p of job.prims) {
  const pos = new Float32Array(buf, p.pos, p.nv * 3), att = new Float32Array(buf, p.att, p.nv * p.na), ix = new Uint32Array(buf, p.ix, p.ni);
  const [r] = M.simplifyWithAttributes(ix, pos, 3, att, p.na, p.w, new Uint8Array(buf, p.lock, p.nv), 3, p.err, ['ErrorAbsolute']);
  out.push(Buffer.from(r.buffer, r.byteOffset, r.byteLength));
  sizes.push(r.length);
}
writeFileSync(work + '/out.bin', Buffer.concat(out));
writeFileSync(work + '/out.json', JSON.stringify(sizes));
