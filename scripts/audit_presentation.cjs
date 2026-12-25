// Read-only coverage using the same locked Sharp dependency as Next's asset decoder.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const sharp = require('../map-visualizer/node_modules/sharp');
const root = path.resolve(__dirname, '..');
const kinds = ['fighter','mage','cleric','elf_rogue','ranger','elf_mage','barbarian',
  'river_bandit','bandit_short_sword','kessel','zombie','ghoul','burial_skeleton',
  'cultist','cultist_fanatic','specter','scavenger_dog','scavenger_dog_lean',
  'scavenger_dog_brindle','goblin_spear','goblin_shaman','goblin_club_shield','wight',
  'giant_spider_natural','awakened_tree_natural'];

async function main() {
  const manifest = JSON.parse(fs.readFileSync(path.join(root,'assets_index.json'),'utf8'));
  const bindings = new Map();
  for (const [file,meta] of Object.entries(manifest)) for (const b of meta.frontend_bindings ?? []) {
    if (['IDLE','POSES'].includes(b.group)) bindings.set(`${b.id}/${b.pose ?? 'idle'}`,file);
  }
  const errors = [];
  for (const kind of kinds) for (const pose of ['idle','attack','defend','hit','downed']) {
    const key = `${kind}/${pose}`, file = bindings.get(key);
    if (!file) { errors.push(`${key}: missing binding`); continue; }
    const source = path.join(root,'assets',file);
    const metadata = await sharp(source).metadata();
    if (metadata.width !== 2048 || metadata.height !== 256) { errors.push(`${key}: invalid dimensions`); continue; }
    const hashes = new Set(await Promise.all(Array.from({length:8},async (_,i)=> {
      const pixels = await sharp(source).extract({left:i*256,top:0,width:256,height:256}).raw().toBuffer();
      return crypto.createHash('sha256').update(pixels).digest('hex');
    })));
    if (hashes.size !== 8) errors.push(`${key}: only ${hashes.size} distinct directions`);
  }
  // A radial swarm has no singular facing but needs a distinct defeated pile.
  if (!bindings.get('rat_swarm/downed') || bindings.get('rat_swarm/downed') === bindings.get('rat_swarm/idle')) {
    errors.push('rat_swarm/downed: missing defeated pile');
  }
  errors.forEach(e=>console.error(e));
  console.log(`Presentation coverage: ${errors.length ? 'FAIL' : 'PASS'} (${kinds.length} directional identities)`);
  process.exitCode = errors.length ? 1 : 0;
}
main().catch(error=>{console.error(error);process.exitCode=1;});
