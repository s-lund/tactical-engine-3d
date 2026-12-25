import assert from "node:assert/strict";
import { initGame } from "./api";

async function test() {
  const storage = new Map<string, string>();
  const previousStorage = Object.getOwnPropertyDescriptor(globalThis, "sessionStorage");
  const previousChannel = Object.getOwnPropertyDescriptor(globalThis, "BroadcastChannel");
  const originalFetch = globalThis.fetch;
  Object.defineProperty(globalThis, "sessionStorage", { configurable: true, value: {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => storage.set(key, value),
  } });
  Object.defineProperty(globalThis, "BroadcastChannel", { configurable: true, value: undefined });
  let posts = 0;
  let failRead = false;
  globalThis.fetch = async (_input, init) => {
    if (init?.method !== "POST" && failRead) throw new TypeError("connection interrupted");
    if (init?.method === "POST") posts++;
    return new Response(JSON.stringify({ scenario_id: posts ? "sandbox" : null,
      session_instance: "engine", state_revision: posts }), {
      headers: { "X-Game-Incarnation": "engine", "X-State-Revision": String(posts) },
    });
  };
  try {
    const first = initGame("?check=action_surge");
    const second = initGame("?check=action_surge");
    assert.equal(first, second, "Concurrent effect initialization must share one request");
    await first;
    assert.equal(posts, 1);
    failRead = true;
    await assert.rejects(initGame("?check=action_surge"), /connection interrupted/);
    assert.equal(posts, 1, "A failed resume read must never reset the existing game");
  } finally {
    globalThis.fetch = originalFetch;
    if (previousStorage) Object.defineProperty(globalThis, "sessionStorage", previousStorage);
    else Reflect.deleteProperty(globalThis, "sessionStorage");
    if (previousChannel) Object.defineProperty(globalThis, "BroadcastChannel", previousChannel);
    else Reflect.deleteProperty(globalThis, "BroadcastChannel");
  }
  console.log("Initialization coalescing and failed-resume assertions passed");
}
void test().catch((error) => { console.error(error); process.exitCode = 1; });
