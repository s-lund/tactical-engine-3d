/** Transport metadata only. All gameplay and legal targets remain backend-owned. */
let tabPromise: Promise<string> | null = null;

export function tabSessionId(): Promise<string> {
  if (tabPromise) return tabPromise;
  tabPromise = new Promise((resolve) => {
    let candidate: string | null = null;
    try { candidate = sessionStorage.getItem("tactical-session-v1"); } catch { /* Optional storage. */ }
    let id = candidate ?? crypto.randomUUID();
    let ready = false;
    const probe = crypto.randomUUID();
    const channel = typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("tactical-tabs-v1");
    const finish = () => {
      if (ready) return;
      ready = true;
      try { sessionStorage.setItem("tactical-session-v1", id); } catch { /* Optional storage. */ }
      resolve(id);
    };
    if (channel) {
      channel.onmessage = ({ data }) => {
        if (data?.type === "probe" && data.id === id && data.probe !== probe) {
          channel.postMessage({ type: "occupied", probe: data.probe });
        }
        if (!ready && data?.type === "occupied" && data.probe === probe) id = crypto.randomUUID();
      };
      if (typeof window !== "undefined") window.addEventListener("pagehide", () => channel.close(), { once: true });
    }
    // A duplicated tab may inherit sessionStorage; a reload has no live responder.
    if (candidate && channel) {
      channel.postMessage({ type: "probe", id, probe });
      setTimeout(finish, 150);
    } else finish();
  });
  return tabPromise;
}

export class SessionTransport {
  private initialized: Promise<void> | null = null;
  private revision = 0;
  private incarnation = "";
  private retiredIncarnations = new Set<string>();
  private queue: Promise<unknown> = Promise.resolve();

  constructor(private base: string, private id: () => Promise<string>, private fetcher: typeof fetch = (input, init) => fetch(input, init)) {}

  private observe(response: Response) {
    const incarnation = response.headers.get("X-Game-Incarnation");
    const revision = Number(response.headers.get("X-State-Revision"));
    if (incarnation && Number.isFinite(revision)) {
      if (this.retiredIncarnations.has(incarnation)) return;
      if (incarnation !== this.incarnation) {
        if (this.incarnation) this.retiredIncarnations.add(this.incarnation);
        this.revision = revision;
      }
      else this.revision = Math.max(this.revision, revision);
      this.incarnation = incarnation;
    }
  }

  private ensure(): Promise<void> {
    if (!this.initialized) {
      this.initialized = this.id().then(async (id) => {
        const response = await this.fetcher(`${this.base}/game/state`, {
          headers: { "X-Game-Session": id }, cache: "no-store", signal: AbortSignal.timeout(10000),
        });
        if (!response.ok) throw new Error("Could not connect to the game session.");
        this.observe(response);
      }).catch((error) => { this.initialized = null; throw error; });
    }
    return this.initialized;
  }

  async request(input: string, init: RequestInit = {}, timeoutMs = 15_000): Promise<Response> {
    await this.ensure();
    const headers = new Headers(init.headers);
    headers.set("X-Game-Session", await this.id());
    const mutation = !["GET", "HEAD", "OPTIONS"].includes(init.method ?? "GET") &&
      !input.endsWith("/characters/preview");
    if (mutation) {
      headers.set("X-Request-Id", crypto.randomUUID());
      headers.set("X-Game-Incarnation", this.incarnation);
      headers.set("If-Match", String(this.revision));
    }
    const run = async () => {
      // Earlier mutations in this tab's queue may advance the revision while
      // this request waits (for example Save followed by travel). Bind it at
      // dispatch, but never move an old queued intent across a server restart.
      if (mutation && headers.get("X-Game-Incarnation") === this.incarnation) {
        headers.set("If-Match", String(this.revision));
      }
      let response: Response;
      const attempt = () => this.fetcher(input, { ...init, headers, cache: "no-store",
        signal: init.signal ?? AbortSignal.timeout(timeoutMs) });
      try { response = await attempt(); }
      catch (error) {
        if (!mutation || init.signal?.aborted) throw error;
        // Reuse the exact request ID/body/revision after an uncertain transport failure.
        response = await attempt();
      }
      this.observe(response);
      return response;
    };
    if (!mutation) return run();
    const result = this.queue.then(run, run);
    this.queue = result.catch(() => undefined);
    return result;
  }
}
