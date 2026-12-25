import assert from "node:assert/strict";
import { SessionTransport } from "./sessionTransport";

async function tests() {
  const seen: Headers[] = [];
  let failed = false;
  const transport = new SessionTransport("http://engine", async () => "tab-one", async (_url, init) => {
    const headers = new Headers(init?.headers);
    seen.push(headers);
    if (init?.method === "POST" && !failed) { failed = true; throw new TypeError("lost response"); }
    return new Response("{}", { headers: { "X-Game-Incarnation": "process-one", "X-State-Revision": init?.method === "POST" ? "1" : "0" } });
  });
  await transport.request("http://engine/game/action", { method: "POST", body: "same body" });
  assert.equal(seen.length, 3);
  assert.equal(seen[1].get("X-Game-Session"), "tab-one");
  assert.equal(seen[1].get("If-Match"), "0");
  assert.equal(seen[1].get("X-Request-Id"), seen[2].get("X-Request-Id"));
  await transport.request("http://engine/game/action", { method: "POST", body: "next body" });
  assert.equal(seen[3].get("If-Match"), "1");
  assert.notEqual(seen[2].get("X-Request-Id"), seen[3].get("X-Request-Id"));

  let readCount = 0;
  const delayed: { complete?: (value: Response) => void } = {};
  const captured: Headers[] = [];
  const ordered = new SessionTransport("http://engine", async () => "tab-two", async (_url, init) => {
    captured.push(new Headers(init?.headers));
    if (init?.method !== "POST" && ++readCount === 2) return new Promise((resolve) => { delayed.complete = resolve; });
    return new Response("{}", { headers: { "X-Game-Incarnation": "process-two", "X-State-Revision": init?.method === "POST" ? "2" : "0" } });
  });
  const initialPost = ordered.request("http://engine/game/action", { method: "POST" });
  await initialPost;
  const oldRead = ordered.request("http://engine/game/state");
  await ordered.request("http://engine/game/action", { method: "POST" });
  delayed.complete?.(new Response("{}", { headers: { "X-Game-Incarnation": "process-two", "X-State-Revision": "0" } }));
  await oldRead;
  await ordered.request("http://engine/game/action", { method: "POST" });
  assert.equal(captured[captured.length - 1]?.get("If-Match"), "2");
  let incarnation = "old-process";
  const restartHeaders: Headers[] = [];
  const restarted = new SessionTransport("http://engine", async () => "tab-three", async (_url, init) => {
    restartHeaders.push(new Headers(init?.headers));
    return new Response("{}", { headers: { "X-Game-Incarnation": incarnation, "X-State-Revision": "0" } });
  });
  await restarted.request("http://engine/game/state");
  incarnation = "new-process";
  await restarted.request("http://engine/game/state");
  incarnation = "old-process"; // A late response from before the restart.
  await restarted.request("http://engine/game/state");
  await restarted.request("http://engine/game/action", { method: "POST" });
  assert.equal(restartHeaders.at(-1)?.get("X-Game-Incarnation"), "new-process");

  // Saving and immediately travelling must serialize against the completed
  // save revision. Retrying the dispatched travel still uses identical headers.
  const queuedHeaders: Headers[] = [];
  let releaseSave!: (response: Response) => void;
  let announceSave!: () => void;
  const saveStarted = new Promise<void>((resolve) => { announceSave = resolve; });
  let travelAttempts = 0;
  const queued = new SessionTransport("http://engine", async () => "tab-queued", async (url, init) => {
    const headers = new Headers(init?.headers);
    if (String(url).endsWith("/saves")) {
      queuedHeaders.push(headers);
      announceSave();
      return new Promise<Response>((resolve) => { releaseSave = resolve; });
    }
    if (init?.method === "POST") {
      queuedHeaders.push(headers);
      if (++travelAttempts === 1) throw new TypeError("Travel response lost");
    }
    return new Response("{}", { headers: { "X-Game-Incarnation": "queue-process", "X-State-Revision": "0" } });
  });
  const save = queued.request("http://engine/saves", { method: "POST" });
  await saveStarted;
  const travel = queued.request("http://engine/game/action", { method: "POST", body: "travel" });
  // Let request() enqueue before the save resolves.
  await new Promise((resolve) => setTimeout(resolve, 0));
  assert.equal(queuedHeaders.length, 1);
  releaseSave(new Response("{}", { headers: { "X-Game-Incarnation": "queue-process", "X-State-Revision": "1" } }));
  await Promise.all([save, travel]);
  assert.deepEqual(queuedHeaders.map(h => h.get("If-Match")), ["0", "1", "1"]);
  assert.equal(queuedHeaders[1].get("X-Request-Id"), queuedHeaders[2].get("X-Request-Id"));
  console.log("Session transport retry/revision assertions passed");
}
void tests().catch((error) => { console.error(error); process.exitCode = 1; });
