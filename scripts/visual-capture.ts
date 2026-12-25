/**
 * Playwright Visual QA Capture & Comparison Composer (Drowned Borderland).
 *
 * Runs directly on Node 24 (`node scripts/visual-capture.ts ...`).
 * Captures fixtures F1–F9 at 1440×900 against isolated disposable services on
 * 127.0.0.1:8089 (backend) and 127.0.0.1:3089 (frontend), enforces 0 console /
 * page / HTTP errors, verifies ?visualQA=1 pixel-identity across repeated runs,
 * measures frame times, and composes labelled BEFORE|AFTER and A|B|C sheets.
 */

import { spawn, spawnSync, type ChildProcess } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const FRONTEND = path.join(ROOT, "map-visualizer");
const BACKEND = path.join(ROOT, "engine-backend");
const FRONTEND_MODULES = path.join(FRONTEND, "node_modules");

const require = createRequire(import.meta.url);
// eslint-disable-next-line @typescript-eslint/no-require-imports
const { chromium } = require(path.join(FRONTEND_MODULES, "playwright-core"));
// eslint-disable-next-line @typescript-eslint/no-require-imports
const sharp = require(path.join(FRONTEND_MODULES, "sharp"));

const VIEWPORT = { width: 1440, height: 900 };
const DEFAULT_BACKEND_PORT = 8089;
const DEFAULT_FRONTEND_PORT = 3089;
const TILE_SIZE = 1.5;
const CAM_DIST = 22;
const CAM_ELEV = 18;

interface FixtureDef {
  id: string;
  label: string;
  check: string;
  yaw?: number;
  openSpells?: boolean;
  hoverTile?: { x: number; y: number; width: number; height: number };
}

const FIXTURES: readonly FixtureDef[] = [
  { id: "F1", label: "F1 · 3x3 Formation Deployment", check: "visual_f1" },
  { id: "F2", label: "F2 · Spirit Guardians + Sleet Storm (Spells)", check: "visual_f2", openSpells: true },
  { id: "F3", label: "F3 · F2 Rotated 90 deg East", check: "visual_f2", yaw: 1, openSpells: true },
  { id: "F4", label: "F4 · Fog Cloud Persistent Field", check: "visual_f4" },
  { id: "F5", label: "F5 · Boulder LOS Shadows + Hollowbeck Shaft", check: "visual_f5" },
  { id: "F6", label: "F6 · Measured Room + 2x2 Giant Spiders", check: "visual_f6" },
  { id: "F7", label: "F7 · Shield Reaction Interrupt", check: "visual_f7" },
  {
    id: "F8",
    label: "F8 · Mid-Move Hover (4+ Tiles)",
    check: "visual_f8",
    hoverTile: { x: 7, y: 8, width: 15, height: 15 },
  },
  { id: "F9", label: "F9 · Combat Aftermath", check: "visual_f9" },
];

function findChromiumExecutable(): string | undefined {
  if (process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH) {
    return process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH;
  }
  const candidates: string[] = [];
  if (process.platform === "win32") {
    const localApp = process.env.LOCALAPPDATA ?? path.join(os.homedir(), "AppData", "Local");
    const root = path.join(localApp, "ms-playwright");
    if (fs.existsSync(root)) {
      const entries = fs
        .readdirSync(root)
        .filter((name) => name.startsWith("chromium-"))
        .sort()
        .reverse();
      for (const dir of entries) {
        candidates.push(
          path.join(root, dir, "chrome-win64", "chrome.exe"),
          path.join(root, dir, "chrome-win", "chrome.exe"),
        );
      }
    }
  } else {
    const cacheDir = path.join(os.homedir(), ".cache", "ms-playwright");
    if (fs.existsSync(cacheDir)) {
      const entries = fs
        .readdirSync(cacheDir)
        .filter((name) => name.startsWith("chromium-"))
        .sort()
        .reverse();
      for (const dir of entries) {
        candidates.push(
          path.join(cacheDir, dir, "chrome-linux", "chrome"),
          path.join(cacheDir, dir, "chrome-mac", "Chromium.app", "Contents", "MacOS", "Chromium"),
        );
      }
    }
  }
  return candidates.find((p) => fs.existsSync(p));
}

function stopTree(proc: ChildProcess | null): void {
  if (!proc || proc.pid == null || proc.exitCode !== null) return;
  if (process.platform === "win32") {
    spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], {
      stdio: "ignore",
      windowsHide: true,
    });
  } else {
    try {
      process.kill(-proc.pid, "SIGTERM");
    } catch {
      proc.kill("SIGTERM");
    }
  }
}

async function waitForHttp(url: string, timeoutMs = 120_000, proc?: ChildProcess): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  let lastError = "not ready";
  while (Date.now() < deadline) {
    if (proc && proc.exitCode !== null) {
      throw new Error(`Service exited prematurely with code ${proc.exitCode} while waiting for ${url}`);
    }
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(4000) });
      if (res.ok) return;
      lastError = `HTTP ${res.status}`;
    } catch (err) {
      lastError = err instanceof Error ? err.message : String(err);
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}: ${lastError}`);
}

interface RunningServices {
  backendUrl: string;
  frontendUrl: string;
  cleanup: () => void;
}

async function startIsolatedServices(
  backendPort: number,
  frontendPort: number,
): Promise<RunningServices> {
  const tmpRoot = path.join(ROOT, "tmp");
  fs.mkdirSync(tmpRoot, { recursive: true });
  const scratch = fs.mkdtempSync(path.join(tmpRoot, "tactical-visual-qa-"));
  const dataDir = path.join(scratch, "data");
  const copiedFrontend = path.join(scratch, "frontend");
  fs.mkdirSync(dataDir, { recursive: true });

  const skipNames = new Set([
    "node_modules",
    ".next",
    ".git",
    "tsconfig.tsbuildinfo",
    "next-env.d.ts",
    "raw_frames",
    "source_renders",
  ]);
  fs.cpSync(FRONTEND, copiedFrontend, {
    recursive: true,
    filter: (src) => {
      const base = path.basename(src);
      return !skipNames.has(base) && !base.startsWith(".env");
    },
  });

  const linkedModules = path.join(copiedFrontend, "node_modules");
  try {
    if (process.platform === "win32") {
      const res = spawnSync("cmd", ["/c", "mklink", "/J", linkedModules, FRONTEND_MODULES], {
        stdio: "pipe",
        windowsHide: true,
      });
      if (res.status !== 0) {
        throw new Error(`Failed to link node_modules junction: ${res.stderr?.toString()}`);
      }
    } else {
      fs.symlinkSync(FRONTEND_MODULES, linkedModules, "dir");
    }
  } catch (err) {
    fs.rmSync(scratch, { recursive: true, force: true });
    throw err;
  }

  const backendUrl = `http://127.0.0.1:${backendPort}`;
  const frontendUrl = `http://127.0.0.1:${frontendPort}`;
  const backendLog = fs.openSync(path.join(scratch, "backend.log"), "w");
  const frontendLog = fs.openSync(path.join(scratch, "frontend.log"), "w");

  const qaToken = createHash("sha256").update(`${Date.now()}-${Math.random()}`).digest("hex").slice(0, 24);
  const sharedEnv: NodeJS.ProcessEnv = {
    ...process.env,
    ENGINE_DATA_DIR: dataDir,
    NEXT_PUBLIC_API_BASE: backendUrl,
    NEXT_TELEMETRY_DISABLED: "1",
    TACTICAL_QA_TOKEN: qaToken,
    TACTICAL_QA_ORIGIN: frontendUrl,
  };

  const backendProc = spawn(
    "uv",
    [
      "run",
      "--project",
      BACKEND,
      "uvicorn",
      "qa_backend:app",
      "--app-dir",
      path.join(ROOT, "scripts"),
      "--host",
      "127.0.0.1",
      "--port",
      String(backendPort),
    ],
    {
      cwd: ROOT,
      env: sharedEnv,
      stdio: ["ignore", backendLog, backendLog],
      windowsHide: true,
    },
  );

  const nextBin = path.join(FRONTEND_MODULES, "next", "dist", "bin", "next");
  const frontendProc = spawn(
    process.execPath,
    [nextBin, "dev", "--webpack", "--hostname", "127.0.0.1", "--port", String(frontendPort)],
    {
      cwd: copiedFrontend,
      env: sharedEnv,
      stdio: ["ignore", frontendLog, frontendLog],
      windowsHide: true,
    },
  );

  const cleanup = () => {
    stopTree(frontendProc);
    stopTree(backendProc);
    try { fs.closeSync(backendLog); } catch { /* ignore */ }
    try { fs.closeSync(frontendLog); } catch { /* ignore */ }
    for (let attempt = 0; attempt < 6; attempt += 1) {
      try {
        if (process.platform === "win32" && fs.existsSync(linkedModules)) {
          spawnSync("cmd", ["/c", "rmdir", linkedModules], { stdio: "ignore", windowsHide: true });
        }
        fs.rmSync(scratch, { recursive: true, force: true });
        break;
      } catch {
        Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 200);
      }
    }
  };

  try {
    await waitForHttp(`${backendUrl}/_qa/health`, 60_000, backendProc);
    await waitForHttp(frontendUrl, 120_000, frontendProc);
  } catch (err) {
    const bLog = fs.existsSync(path.join(scratch, "backend.log"))
      ? fs.readFileSync(path.join(scratch, "backend.log"), "utf8").slice(-2000)
      : "";
    const fLog = fs.existsSync(path.join(scratch, "frontend.log"))
      ? fs.readFileSync(path.join(scratch, "frontend.log"), "utf8").slice(-2000)
      : "";
    cleanup();
    throw new Error(`${err instanceof Error ? err.message : String(err)}\n--- backend.log ---\n${bLog}\n--- frontend.log ---\n${fLog}`);
  }

  return { backendUrl, frontendUrl, cleanup };
}

function sha256File(filePath: string): string {
  return createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function escapeXml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function composeVerticalStack(
  panels: { label: string; imagePath: string }[],
  title: string,
  outPath: string,
): Promise<void> {
  if (panels.length === 0) throw new Error("No panels to compose");
  const metas = await Promise.all(panels.map((p) => sharp(p.imagePath).metadata()));
  const panelW = metas[0].width ?? VIEWPORT.width;
  const panelH = metas[0].height ?? VIEWPORT.height;
  const headerH = 56;
  const gap = 10;
  const slotH = headerH + panelH;
  const totalW = panelW;
  const totalH = panels.length * slotH + (panels.length - 1) * gap;

  const headerParts: string[] = [];
  const composites: { input: Buffer | string; top: number; left: number }[] = [];

  panels.forEach((panel, i) => {
    const y = i * (slotH + gap);
    if (i > 0) {
      headerParts.push(`<rect x="0" y="${y - gap}" width="${totalW}" height="${gap}" fill="#3A3128"/>`);
    }
    headerParts.push(
      `<rect x="0" y="${y}" width="${totalW}" height="${headerH}" fill="#15120F"/>`,
      `<line x1="0" y1="${y + headerH - 1}" x2="${totalW}" y2="${y + headerH - 1}" stroke="#3A3128" stroke-width="2"/>`,
      `<text x="20" y="${y + 22}" fill="#9C8F76" font-family="Georgia, serif" font-size="14">${escapeXml(title)}</text>`,
      `<text x="20" y="${y + 44}" fill="#D9CDB1" font-family="Georgia, serif" font-size="20" font-weight="700">${escapeXml(panel.label)}</text>`,
    );
    composites.push({
      input: panel.imagePath,
      top: y + headerH,
      left: 0,
    });
  });

  const svg = Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${totalW}" height="${totalH}">${headerParts.join("")}</svg>`,
  );

  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  await sharp({
    create: {
      width: totalW,
      height: totalH,
      channels: 4,
      background: { r: 14, g: 13, b: 12, alpha: 1 },
    },
  })
    .composite([{ input: svg, top: 0, left: 0 }, ...composites])
    .png()
    .toFile(outPath);
}

interface CaptureResult {
  id: string;
  file: string;
  sha256: string;
  consoleErrors: string[];
  pageErrors: string[];
  httpErrors: string[];
}

async function dismissCreditsIfPresent(
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  page: any,
): Promise<void> {
  const continueBtn = page.getByRole("button", { name: "Continue", exact: true });
  const appeared = await continueBtn
    .waitFor({ state: "visible", timeout: 20_000 })
    .then(() => true)
    .catch(() => false);
  if (appeared) {
    await continueBtn.click();
  }
}

async function captureOneFixture(
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  browser: any,
  frontendUrl: string,
  fixture: FixtureDef,
  outFile: string,
  options: { lookPreset?: string | null; visualQA?: boolean; extraQuery?: string },
): Promise<CaptureResult> {
  const context = await browser.newContext({
    viewport: VIEWPORT,
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const httpErrors: string[] = [];

  page.on("console", (msg: { type: () => string; text: () => string }) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err: Error) => {
    pageErrors.push(err.message);
  });
  page.on("response", (res: { status: () => number; url: () => string }) => {
    if (res.status() >= 400) {
      httpErrors.push(`${res.status()} ${res.url()}`);
    }
  });

  try {
    const params = new URLSearchParams({ check: fixture.check });
    if (options.visualQA !== false) params.set("visualQA", "1");
    if (fixture.yaw != null) params.set("yaw", String(fixture.yaw));
    if (options.lookPreset) params.set("look", options.lookPreset);
    if (options.extraQuery) {
      for (const [k, v] of new URLSearchParams(options.extraQuery).entries()) {
        params.set(k, v);
      }
    }

    const url = `${frontendUrl}/?${params.toString()}`;
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45_000 });
    await dismissCreditsIfPresent(page);

    try {
      await page.waitForSelector('canvas[data-scene-ready="true"][data-playback="idle"]', {
        timeout: 45_000,
      });
    } catch (waitErr) {
      const canvasState = await page
        .evaluate(() => {
          const c = document.querySelector("canvas");
          return {
            hasCanvas: Boolean(c),
            dataset: c ? { ...c.dataset } : null,
            bodyText: document.body.innerText.slice(0, 300),
          };
        })
        .catch(() => null);
      throw new Error(
        `${fixture.id} timed out waiting for scene ready: ${waitErr instanceof Error ? waitErr.message : String(waitErr)}\ncanvasState=${JSON.stringify(canvasState)}\nconsoleErrors=${JSON.stringify(consoleErrors)}\npageErrors=${JSON.stringify(pageErrors)}\nhttpErrors=${JSON.stringify(httpErrors)}`,
      );
    }
    const assetErrors = await page.locator("canvas").getAttribute("data-asset-errors");
    if (assetErrors && assetErrors !== "[]") {
      throw new Error(`${fixture.id} asset errors: ${assetErrors}`);
    }

    if (fixture.openSpells) {
      const spellsBtn = page.getByRole("button", { name: /^Spells \d+$/ });
      if (await spellsBtn.isVisible({ timeout: 5_000 }).catch(() => false)) {
        if ((await spellsBtn.getAttribute("aria-expanded")) !== "true") {
          await spellsBtn.click();
          await page.waitForSelector("#combat-action-panel", { timeout: 5_000 });
        }
      }
    }

    if (fixture.hoverTile) {
      const canvas = page.locator("canvas");
      const box = await canvas.boundingBox();
      if (!box) throw new Error(`${fixture.id}: missing canvas bounding box`);
      const yawSteps = Number((await canvas.getAttribute("data-yaw")) ?? "0");
      const zoom = Number((await canvas.getAttribute("data-zoom")) ?? "24");
      const yaw = yawSteps * (Math.PI / 2) + Math.PI / 4;
      const wx = (fixture.hoverTile.x - (fixture.hoverTile.width - 1) / 2) * TILE_SIZE;
      const wz = (fixture.hoverTile.y - (fixture.hoverTile.height - 1) / 2) * TILE_SIZE;
      const screenX = box.x + box.width / 2 + zoom * (Math.cos(yaw) * wx - Math.sin(yaw) * wz);
      const screenY =
        box.y +
        box.height / 2 +
        zoom * (CAM_ELEV / Math.hypot(CAM_DIST, CAM_ELEV)) * (Math.sin(yaw) * wx + Math.cos(yaw) * wz);
      await page.mouse.move(screenX, screenY);
    }

    // Wait for web fonts and a few animation frames so hover/drawer/occlusion settle deterministically.
    await page.evaluate(async () => {
      if (document.fonts?.ready) await document.fonts.ready;
      await new Promise<void>((resolve) =>
        requestAnimationFrame(() =>
          requestAnimationFrame(() =>
            requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
          ),
        ),
      );
    });

    fs.mkdirSync(path.dirname(outFile), { recursive: true });
    await page.screenshot({ path: outFile });

    if (consoleErrors.length || pageErrors.length || httpErrors.length) {
      throw new Error(
        `${fixture.id} runtime errors: console=${JSON.stringify(consoleErrors)} page=${JSON.stringify(pageErrors)} http=${JSON.stringify(httpErrors)}`,
      );
    }

    return {
      id: fixture.id,
      file: outFile,
      sha256: sha256File(outFile),
      consoleErrors,
      pageErrors,
      httpErrors,
    };
  } finally {
    await context.close();
  }
}

async function measureFrameTimes(
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  browser: any,
  frontendUrl: string,
  fixture: FixtureDef,
): Promise<{ fixture: string; frames: number; avgMs: number; p95Ms: number; fps: number }> {
  const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1 });
  const page = await context.newPage();
  try {
    const params = new URLSearchParams({ check: fixture.check });
    if (fixture.yaw != null) params.set("yaw", String(fixture.yaw));
    await page.goto(`${frontendUrl}/?${params.toString()}`, { waitUntil: "domcontentloaded", timeout: 45_000 });
    await dismissCreditsIfPresent(page);
    await page.waitForSelector('canvas[data-scene-ready="true"][data-playback="idle"]', {
      timeout: 45_000,
    });
    const deltas: number[] = await page.evaluate(
      () =>
        new Promise<number[]>((resolve) => {
          const samples: number[] = [];
          let last = performance.now();
          let warmup = 10;
          const tick = (now: number) => {
            const dt = now - last;
            last = now;
            if (warmup > 0) {
              warmup -= 1;
            } else {
              samples.push(dt);
            }
            if (samples.length >= 60) {
              resolve(samples);
              return;
            }
            requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        }),
    );
    const avgMs = deltas.reduce((s, v) => s + v, 0) / deltas.length;
    const sorted = [...deltas].sort((a, b) => a - b);
    const p95Ms = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))];
    return {
      fixture: fixture.id,
      frames: deltas.length,
      avgMs: Number(avgMs.toFixed(2)),
      p95Ms: Number(p95Ms.toFixed(2)),
      fps: Number((1000 / Math.max(0.1, avgMs)).toFixed(1)),
    };
  } finally {
    await context.close();
  }
}

async function verifyTunePanel(
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  browser: any,
  frontendUrl: string,
): Promise<void> {
  const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1 });
  const page = await context.newPage();
  const errors: string[] = [];
  page.on("console", (msg: { type: () => string; text: () => string }) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  page.on("pageerror", (err: Error) => errors.push(err.message));
  try {
    await page.goto(`${frontendUrl}/?check=visual_f1&tune=1`, {
      waitUntil: "domcontentloaded",
      timeout: 45_000,
    });
    await dismissCreditsIfPresent(page);
    await page.waitForSelector('[data-testid="tune-frame-stats"]', { timeout: 20_000 });
    await page.waitForSelector('canvas[data-scene-ready="true"]', { timeout: 30_000 });
    if (errors.length > 0) {
      throw new Error(`?tune=1 produced runtime errors: ${JSON.stringify(errors)}`);
    }
  } finally {
    await context.close();
  }
}

function parseArgs(argv: string[]) {
  const args = new Map<string, string | boolean>();
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith("--")) continue;
    const key = token.slice(2);
    const next = argv[i + 1];
    if (next && !next.startsWith("--")) {
      args.set(key, next);
      i += 1;
    } else {
      args.set(key, true);
    }
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));

  // Mode 1: Compose before | after comparison sheets from existing folders.
  if (args.has("compare-before") && args.has("compare-after") && args.has("compare-out")) {
    const beforeDir = path.resolve(ROOT, String(args.get("compare-before")));
    const afterDir = path.resolve(ROOT, String(args.get("compare-after")));
    const outDir = path.resolve(ROOT, String(args.get("compare-out")));
    for (const fixture of FIXTURES) {
      const beforeImg = path.join(beforeDir, `${fixture.id}.png`);
      const afterImg = path.join(afterDir, `${fixture.id}.png`);
      if (!fs.existsSync(beforeImg) || !fs.existsSync(afterImg)) continue;
      await composeVerticalStack(
        [
          { label: "BEFORE", imagePath: beforeImg },
          { label: "AFTER", imagePath: afterImg },
        ],
        fixture.label,
        path.join(outDir, `${fixture.id}_compare.png`),
      );
      console.log(`Composed ${fixture.id}_compare.png`);
    }
    return;
  }

  const outDir = path.resolve(ROOT, String(args.get("out") ?? "docs/visual/phase-0/before"));
  const onlyRaw = args.get("only");
  const selectedIds =
    typeof onlyRaw === "string"
      ? new Set(onlyRaw.split(",").map((s) => s.trim().toUpperCase()))
      : null;
  const targetFixtures = selectedIds
    ? FIXTURES.filter((f) => selectedIds.has(f.id))
    : [...FIXTURES];

  const reuse = Boolean(args.get("reuse"));
  const verifyDeterminism = Boolean(args.get("verify-determinism"));
  const runPerf = Boolean(args.get("perf"));
  const checkTune = Boolean(args.get("check-tune"));
  const lookPreset = typeof args.get("look") === "string" ? String(args.get("look")) : null;
  const backendPort = Number(args.get("backend-port") ?? DEFAULT_BACKEND_PORT);
  const frontendPort = Number(args.get("frontend-port") ?? DEFAULT_FRONTEND_PORT);

  const services: RunningServices = reuse
    ? {
        backendUrl: `http://127.0.0.1:${backendPort}`,
        frontendUrl: `http://127.0.0.1:${frontendPort}`,
        cleanup: () => {},
      }
    : await startIsolatedServices(backendPort, frontendPort);

  const executablePath = findChromiumExecutable();
  const browser = await chromium.launch({
    headless: true,
    executablePath,
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
  });

  try {
    // Mode 2: Variant A|B|C sheet capture.
    if (args.has("variants-out") && args.has("presets")) {
      const variantsOut = path.resolve(ROOT, String(args.get("variants-out")));
      const fixtureId = String(args.get("fixture") ?? "F2").toUpperCase();
      const fixture = FIXTURES.find((f) => f.id === fixtureId);
      if (!fixture) throw new Error(`Unknown fixture: ${fixtureId}`);
      const specs = String(args.get("presets"))
        .split(",")
        .map((pair) => {
          const [preset, label] = pair.split(":");
          return { preset: preset.trim(), label: (label ?? preset).trim() };
        });
      const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "tactical-variants-"));
      try {
        const panels: { label: string; imagePath: string }[] = [];
        for (const item of specs) {
          const imgPath = path.join(tmpDir, `${fixture.id}_${item.preset}.png`);
          await captureOneFixture(browser, services.frontendUrl, fixture, imgPath, {
            lookPreset: item.preset,
            visualQA: true,
          });
          panels.push({ label: `${item.label} (?look=${item.preset})`, imagePath: imgPath });
        }
        await composeVerticalStack(panels, fixture.label, variantsOut);
        console.log(`Composed variant sheet: ${variantsOut}`);
      } finally {
        fs.rmSync(tmpDir, { recursive: true, force: true });
      }
      return;
    }

    // Mode 3: Full fixture capture (with optional determinism verification & perf check).
    const results: CaptureResult[] = [];
    for (const fixture of targetFixtures) {
      const file = path.join(outDir, `${fixture.id}.png`);
      const res = await captureOneFixture(browser, services.frontendUrl, fixture, file, {
        lookPreset,
        visualQA: true,
      });
      results.push(res);
      console.log(`Captured ${fixture.id} -> ${path.relative(ROOT, file)} (sha256:${res.sha256.slice(0, 12)})`);
    }

    if (verifyDeterminism) {
      const checkDir = fs.mkdtempSync(path.join(os.tmpdir(), "tactical-det-"));
      try {
        const mismatches: string[] = [];
        for (const first of results) {
          const fixture = targetFixtures.find((f) => f.id === first.id)!;
          const secondFile = path.join(checkDir, `${fixture.id}.png`);
          const second = await captureOneFixture(browser, services.frontendUrl, fixture, secondFile, {
            lookPreset,
            visualQA: true,
          });
          if (second.sha256 !== first.sha256) {
            fs.copyFileSync(secondFile, first.file.replace(/\.png$/, "_run2.png"));
            const a = await sharp(first.file).raw().toBuffer({ resolveWithObject: true });
            const b = await sharp(secondFile).raw().toBuffer({ resolveWithObject: true });
            let diffs = 0;
            let maxDelta = 0;
            let minX = a.info.width;
            let minY = a.info.height;
            let maxX = 0;
            let maxY = 0;
            for (let i = 0; i < a.data.length; i += a.info.channels) {
              const d = Math.max(
                Math.abs(a.data[i] - b.data[i]),
                Math.abs(a.data[i + 1] - b.data[i + 1]),
                Math.abs(a.data[i + 2] - b.data[i + 2]),
              );
              if (d > 0) {
                diffs += 1;
                if (d > maxDelta) maxDelta = d;
                const p = i / a.info.channels;
                const px = p % a.info.width;
                const py = Math.floor(p / a.info.width);
                if (px < minX) minX = px;
                if (py < minY) minY = py;
                if (px > maxX) maxX = px;
                if (py > maxY) maxY = py;
              }
            }
            mismatches.push(
              `${fixture.id}: run1=${first.sha256} run2=${second.sha256} (diffs=${diffs}, maxDelta=${maxDelta}, box=[${minX},${minY},${maxX},${maxY}])`,
            );
          } else {
            console.log(`Determinism PASS: ${fixture.id} byte-identical (${first.sha256.slice(0, 12)})`);
          }
        }
        if (mismatches.length > 0) {
          throw new Error(`Visual QA determinism failed:\n${mismatches.join("\n")}`);
        }
      } finally {
        fs.rmSync(checkDir, { recursive: true, force: true });
      }
    }

    if (checkTune) {
      await verifyTunePanel(browser, services.frontendUrl);
      console.log("Tune panel (?tune=1) PASS: mounted cleanly with 0 errors");
    }

    if (runPerf) {
      const perfTargets = targetFixtures.filter((f) => f.id === "F1" || f.id === "F2" || f.id === "F6");
      const perfRows = [];
      for (const fixture of perfTargets.length ? perfTargets : targetFixtures.slice(0, 2)) {
        const m = await measureFrameTimes(browser, services.frontendUrl, fixture);
        perfRows.push(m);
        console.log(`Perf ${m.fixture}: ${m.fps} fps (avg ${m.avgMs} ms, p95 ${m.p95Ms} ms)`);
      }
      fs.writeFileSync(
        path.join(outDir, "metrics.json"),
        JSON.stringify({ capturedAt: new Date().toISOString(), perf: perfRows }, null, 2) + "\n",
      );
    }

    fs.writeFileSync(
      path.join(outDir, "manifest.json"),
      JSON.stringify(
        {
          capturedAt: new Date().toISOString(),
          viewport: VIEWPORT,
          lookPreset: lookPreset ?? "default",
          fixtures: results.map((r) => ({
            id: r.id,
            file: path.basename(r.file),
            sha256: r.sha256,
          })),
        },
        null,
        2,
      ) + "\n",
    );
  } finally {
    await browser.close();
    services.cleanup();
  }
}

main().catch((err) => {
  console.error(err instanceof Error ? err.stack ?? err.message : String(err));
  process.exitCode = 1;
});
