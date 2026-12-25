// Full pixel decoding through the same locked Sharp dependency used by Next.
const fs = require('fs');
const os = require('os');
const path = require('path');
const sharp = require('../map-visualizer/node_modules/sharp');

const root = path.resolve(__dirname, '..');
const SHARP_OPTS = { failOn: 'warning', limitInputPixels: 268402689 };

async function runPool(items, concurrency, worker) {
  let nextIndex = 0;
  const count = Math.max(1, Math.min(concurrency, items.length));
  await Promise.all(
    Array.from({ length: count }, async () => {
      while (true) {
        const idx = nextIndex++;
        if (idx >= items.length) return;
        await worker(items[idx]);
      }
    }),
  );
}

async function decodeBuffer(file, buffer) {
  try {
    await sharp(buffer, SHARP_OPTS).raw().toBuffer();
    return null;
  } catch (error) {
    return `${file}: ${error.message}\n`;
  }
}

async function decodeFile(file) {
  try {
    const buffer = await fs.promises.readFile(file);
    return await decodeBuffer(file, buffer);
  } catch (error) {
    return `${file}: ${error.message}\n`;
  }
}

async function main() {
  const cpus = typeof os.availableParallelism === 'function'
    ? os.availableParallelism()
    : os.cpus().length;
  const concurrency = Math.max(1, Math.min(cpus || 4, 8));
  // Avoid libvips internal oversubscription when decoding multiple images in parallel.
  sharp.concurrency(1);

  const explicitFiles = process.argv.slice(2);
  let total = 0;
  let failures = 0;

  if (explicitFiles.length) {
    total = explicitFiles.length;
    await runPool(explicitFiles, concurrency, async (file) => {
      const err = await decodeFile(file);
      if (err) {
        failures++;
        process.stderr.write(err);
      }
    });
  } else {
    const manifest = JSON.parse(fs.readFileSync(path.join(root, 'assets_index.json'), 'utf8'));
    const keys = Object.keys(manifest);
    for (const key of keys) {
      if (path.isAbsolute(key) || key.split('/').includes('..') || /[\\:]/.test(key)) {
        throw Error('Unsafe asset path: ' + key);
      }
    }
    total = keys.length * 2;
    await runPool(keys, concurrency, async (key) => {
      const srcFile = path.join(root, 'assets', key);
      const pubFile = path.join(root, 'map-visualizer/public/assets', key);
      const [srcRes, pubRes] = await Promise.allSettled([
        fs.promises.readFile(srcFile),
        fs.promises.readFile(pubFile),
      ]);

      if (srcRes.status === 'fulfilled' && pubRes.status === 'fulfilled'
          && srcRes.value.equals(pubRes.value)) {
        // Identical bytes produce identical libvips pixel decode results.
        const err = await decodeBuffer(srcFile, srcRes.value);
        if (err) {
          failures += 2;
          process.stderr.write(err);
          process.stderr.write(`${pubFile}: ${err.slice(srcFile.length + 2)}`);
        }
        return;
      }

      if (srcRes.status === 'rejected') {
        failures++;
        process.stderr.write(`${srcFile}: ${srcRes.reason.message}\n`);
      } else {
        const err = await decodeBuffer(srcFile, srcRes.value);
        if (err) {
          failures++;
          process.stderr.write(err);
        }
      }

      if (pubRes.status === 'rejected') {
        failures++;
        process.stderr.write(`${pubFile}: ${pubRes.reason.message}\n`);
      } else {
        const err = await decodeBuffer(pubFile, pubRes.value);
        if (err) {
          failures++;
          process.stderr.write(err);
        }
      }
    });
  }

  console.log(`Full image decode: ${total - failures}/${total} passed`);
  process.exitCode = failures ? 1 : 0;
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
