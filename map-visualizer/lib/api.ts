import type {
  ActionRequest,
  ApiRoutes,
  CombatRequest,
  CreateRequest,
  GameStartRequest,
  HandoverConfirm,
  HandoverPreview,
  HandoverPreviewRequest,
  HTTPValidationError,
  IntentRequest,
  LiveCombatAutosaveRequest,
  PartyAdventureRequest,
  PartyCreateRequest,
  PartyRenameRequest,
  ResumeRequest,
  SaveRequest,
  ValidationError,
} from "./generated-api";
import type {
  CampaignIntent,
  CampaignManualSave,
  CampaignShopView,
  CampaignSummary,
  CampaignView,
  QuietMovementView,
} from "./campaign";
import type {
  CharacterDraft,
  CharacterOptions,
  CharacterRecord,
  SaveSummary,
  SavedParty,
  ScenarioView,
} from "./frame";
import type { GameAction, GameState, UnitKind } from "./types";
import { validateSpellMetadata } from "./spellMetadata";
import { SessionTransport, tabSessionId } from "./sessionTransport";

export type { ApiRoutes, HTTPValidationError, ValidationError };

type AppearanceRow = {
  kind: UnitKind;
  label: string;
  idle_url: string;
  portrait_url: string;
};

type CharacterPreviewResponse = {
  record: CharacterRecord;
  armor_class: number | null;
};

export async function fetchParties(): Promise<SavedParty[]> {
  return parseJson<SavedParty[]>(
    await sessionFetch(`${API_BASE}/parties`, { cache: "no-store" }),
  );
}

export async function createParty(name: string, characterIds: string[]): Promise<SavedParty> {
  const payload: PartyCreateRequest = { name, character_ids: characterIds };
  return parseJson<SavedParty>(
    await sessionFetch(`${API_BASE}/parties`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}

export async function renameParty(party: SavedParty, name: string): Promise<SavedParty> {
  const payload: PartyRenameRequest = { name, revision: party.revision };
  return parseJson<SavedParty>(
    await sessionFetch(`${API_BASE}/parties/${party.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}

export async function startPartyAdventure(party: SavedParty, scenarioId: string): Promise<GameState> {
  const payload: PartyAdventureRequest = { scenario_id: scenarioId, revision: party.revision };
  return parseState(
    await sessionFetch(`${API_BASE}/parties/${party.id}/adventures`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}

export async function importPartySave(saveId: string): Promise<GameState> {
  return parseState(
    await sessionFetch(`${API_BASE}/saves/${saveId}/import-party`, { method: "POST" }),
  );
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";
const CAMPAIGN_ACTION_TIMEOUT_MS = 120_000;
const transport = new SessionTransport(API_BASE, tabSessionId);
const sessionFetch = (input: string, init?: RequestInit, timeoutMs?: number) =>
  transport.request(input, init, timeoutMs);
let latestState: GameState | null = null;
const retiredSessions = new Set<string>();

export async function fetchSpellOptions(classId: string, divineOrder = "", primalOrder = "") {
  const params = new URLSearchParams({ class_id: classId, divine_order: divineOrder, primal_order: primalOrder });
  return validateSpellMetadata(
    await parseJson<unknown>(
      await sessionFetch(`${API_BASE}/meta/spell-options?${params}`, { signal: AbortSignal.timeout(10000) }),
    ),
  );
}

export async function previewCharacter(draft: CharacterDraft): Promise<CharacterPreviewResponse> {
  return parseJson<CharacterPreviewResponse>(
    await sessionFetch(`${API_BASE}/characters/preview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(draft),
      signal: AbortSignal.timeout(10000),
    }),
  );
}

export async function fetchAppearances(): Promise<AppearanceRow[]> {
  return parseJson<AppearanceRow[]>(
    await sessionFetch(`${API_BASE}/meta/appearances`, { signal: AbortSignal.timeout(10000) }),
  );
}

export function formatApiErrorDetail(detail: unknown, fallback = "Request failed"): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item && typeof item.msg === "string") {
          return item.msg;
        }
        return "Invalid input";
      })
      .join("; ");
  }
  if (detail && typeof detail === "object" && "message" in detail && typeof detail.message === "string") {
    return detail.message;
  }
  return fallback;
}

async function parseError(response: Response): Promise<string> {
  let detail = response.statusText;
  try {
    const body = (await response.json()) as Partial<HTTPValidationError> & { detail?: unknown };
    detail = formatApiErrorDetail(body.detail, detail);
  } catch {
    /* ignore */
  }
  return detail;
}

async function parseState(response: Response): Promise<GameState> {
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  const next = (await response.json()) as GameState;
  if (latestState && next.session_instance && retiredSessions.has(next.session_instance)) return latestState;
  if (latestState && latestState.session_instance === next.session_instance &&
      (latestState.state_revision ?? -1) > (next.state_revision ?? 0)) return latestState;
  if (latestState?.session_instance && latestState.session_instance !== next.session_instance) {
    retiredSessions.add(latestState.session_instance);
  }
  latestState = next;
  return next;
}

async function parseJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as T;
}

export async function fetchCampaigns(): Promise<CampaignSummary[]> {
  return parseJson<CampaignSummary[]>(await sessionFetch(`${API_BASE}/campaigns`));
}

export async function fetchActiveCampaign(): Promise<CampaignView | null> {
  return parseCampaign(await sessionFetch(`${API_BASE}/campaigns/active`));
}

export async function fetchQuietMovement(id: string, hero: string): Promise<QuietMovementView | null> {
  const query = new URLSearchParams({ hero });
  return parseJson<QuietMovementView | null>(
    await sessionFetch(`${API_BASE}/campaigns/${id}/quiet-movement?${query}`, undefined, CAMPAIGN_ACTION_TIMEOUT_MS),
  );
}

export async function fetchCampaignMerchant(id: string, shopId?: string): Promise<CampaignShopView | null> {
  const qs = shopId ? `?${new URLSearchParams({ shop_id: shopId })}` : "";
  return parseJson<CampaignShopView | null>(
    await sessionFetch(`${API_BASE}/campaigns/${id}/merchant${qs}`, undefined, CAMPAIGN_ACTION_TIMEOUT_MS),
  );
}

let campaignResponse: { incarnation: string; revision: number; value: CampaignView | null } | null = null;
const retiredCampaignSessions = new Set<string>();
async function parseCampaign(response: Response): Promise<CampaignView | null> {
  const value = await parseJson<CampaignView | null>(response);
  const incarnation = response.headers.get("X-Game-Incarnation") ?? value?.session_instance ?? "";
  const revision = Number(response.headers.get("X-State-Revision") ?? value?.state_revision ?? 0);
  if (campaignResponse && (retiredCampaignSessions.has(incarnation) ||
    (campaignResponse.incarnation === incarnation && campaignResponse.revision > revision))) return campaignResponse.value;
  if (campaignResponse && campaignResponse.incarnation !== incarnation) retiredCampaignSessions.add(campaignResponse.incarnation);
  campaignResponse = { incarnation, revision, value };
  return value;
}

async function parseCampaignMutation(response: Response): Promise<CampaignView> {
  const value = await parseCampaign(response);
  if (!value) throw new Error("The active expedition changed. Open Load game to resume it.");
  return value;
}

export async function previewCampaignHandover(
  party: SavedParty,
  wandBearerId?: string | null,
): Promise<HandoverPreview> {
  const payload: HandoverPreviewRequest = {
    party_id: party.id,
    party_revision: party.revision,
    ...(wandBearerId ? { wand_bearer_id: wandBearerId } : {}),
  };
  return parseJson<HandoverPreview>(
    await sessionFetch(
      `${API_BASE}/campaigns/handover/preview`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function createCampaign(
  party: SavedParty,
  handover?: HandoverConfirm | null,
): Promise<CampaignView> {
  const payload: CreateRequest = {
    party_id: party.id,
    party_revision: party.revision,
    scenario_id: "blackmarsh_opening",
    ...(handover ? { handover } : {}),
  };
  return parseCampaignMutation(
    await sessionFetch(
      `${API_BASE}/campaigns`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function resumeCampaign(id: string, payload: ResumeRequest = {}): Promise<CampaignView> {
  return parseCampaignMutation(
    await sessionFetch(
      `${API_BASE}/campaigns/${id}/resume`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function setLiveCombatAutosave(id: string, enabled: boolean): Promise<CampaignSummary> {
  const payload: LiveCombatAutosaveRequest = { enabled };
  return parseJson<CampaignSummary>(
    await sessionFetch(
      `${API_BASE}/campaigns/${id}/live-combat-autosave`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function sendCampaignIntent(campaign: CampaignView, intent: CampaignIntent): Promise<CampaignView> {
  const payload: IntentRequest = { revision: campaign.revision, intent };
  return parseCampaignMutation(
    await sessionFetch(
      `${API_BASE}/campaigns/${campaign.id}/intent`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function sendCampaignCombat(
  campaign: CampaignView,
  action: GameAction,
  playbackId?: number | null,
  playbackEpoch?: string | null,
): Promise<CampaignView> {
  const payload: CombatRequest = {
    revision: campaign.revision,
    action,
    playback_id: playbackId,
    playback_epoch: playbackEpoch,
  };
  return parseCampaignMutation(
    await sessionFetch(
      `${API_BASE}/campaigns/${campaign.id}/combat`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

/** Values for `name`, including encoded `name%3Dvalue` keys (Chrome/Next leave `=` in the key). */
export function queryValuesFromSearch(search: string, name: string): string[] {
  const raw = search.startsWith("?") ? search.slice(1) : search;
  const params = new URLSearchParams(raw);
  const values: string[] = [];
  const named = params.get(name);
  if (named) values.push(named);
  const prefix = `${name}=`;
  for (const key of params.keys()) {
    if (key.startsWith(prefix)) {
      values.push(key.slice(prefix.length));
    }
  }
  return values;
}

function stripLeadingEquals(raw: string): string {
  let id = raw.trim();
  while (id.startsWith("=")) {
    id = id.slice(1).trim();
  }
  return id;
}

/** Strip doubled `=`, case, and hyphens. Known mill/Hollowbeck aliases collapse. */
export function normalizeAdventureId(raw: string): string | null {
  const id = stripLeadingEquals(raw).replace(/-/g, "_").toLowerCase();
  if (!id) return null;
  if (id === "drowned_mill" || id.includes("drowned_mill")) {
    return "drowned_mill";
  }
  if (id === "hollowbeck" || id === "hollowbeck_digging" || id.includes("hollowbeck")) {
    return "hollowbeck";
  }
  return id;
}

/** Query id for /game/init. Also accepts ?adventure%3Ddrowned_mill and ?adventure=%3DDrowned_mill. */
export function adventureIdFromSearch(search: string): string | null {
  for (const candidate of queryValuesFromSearch(search, "adventure")) {
    const id = normalizeAdventureId(candidate);
    if (id) return id;
  }
  return null;
}

/** Demo id from `?check=`. Also accepts `?check%3Dsacred_flame` and extra `=`. */
export function checkIdFromSearch(search: string): string | null {
  for (const candidate of queryValuesFromSearch(search, "check")) {
    const id = stripLeadingEquals(candidate).replace(/-/g, "_").toLowerCase();
    if (id) return id;
  }
  return null;
}

const initializingGames = new Map<string, Promise<GameState>>();

export function initGame(search?: string): Promise<GameState> {
  const query =
    search ??
    (typeof window !== "undefined" ? window.location.search : "");
  const existing = initializingGames.get(query);
  if (existing) return existing;
  const pending = initializeGame(query).finally(() => initializingGames.delete(query));
  initializingGames.set(query, pending);
  return pending;
}

async function initializeGame(query: string): Promise<GameState> {
  const adventure = adventureIdFromSearch(query);
  const check = checkIdFromSearch(query);
  let sameQuery = false;
  try {
    sameQuery = sessionStorage.getItem("tactical-debug-query") === query;
  } catch { /* Optional storage. */ }
  if (sameQuery) {
    const current = await fetchGameState();
    if (current.scenario_id) return current;
  }
  let extra = "";
  if (adventure) {
    extra = `?adventure=${encodeURIComponent(adventure)}`;
  } else if (check === "projectile") {
    extra = "?projectile_demo=1";
  } else if (check === "downed") {
    extra = "?downed_demo=1";
  } else if (check === "bandit") {
    extra = "?bandit_demo=1";
  } else if (check) {
    extra = `?${encodeURIComponent(check)}_demo=1`;
  }
  const response = await sessionFetch(`${API_BASE}/game/init${extra}`, {
    method: "POST",
  });
  const next = await parseState(response);
  try { sessionStorage.setItem("tactical-debug-query", query); } catch { /* Optional storage. */ }
  return next;
}

export async function fetchGameState(): Promise<GameState> {
  const response = await sessionFetch(`${API_BASE}/game/state`);
  return parseState(response);
}

export async function sendAction(
  action: GameAction,
  playbackId?: number | null,
  playbackEpoch?: string | null,
): Promise<GameState> {
  const payload: ActionRequest & { playback_id?: number | null; playback_epoch?: string | null } = {
    action,
    playback_id: playbackId ?? latestState?.playback?.id ?? latestState?.move_playback?.id,
    playback_epoch: playbackEpoch ?? latestState?.playback_epoch,
  };
  const response = await sessionFetch(`${API_BASE}/game/action`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseState(response);
}

export async function fetchCharacterOptions(): Promise<CharacterOptions> {
  const response = await sessionFetch(`${API_BASE}/meta/character-options`, { signal: AbortSignal.timeout(10000) });
  const options = await parseJson<CharacterOptions>(response);
  if (!Array.isArray(options.classes) || !options.classes.every((klass) => klass.suggested_scores
      && Array.isArray(klass.equipment_details))) {
    throw new Error("Character options are incompatible with this app. Restart the backend with the current code, then retry.");
  }
  return options;
}

export async function fetchScenarios(): Promise<ScenarioView[]> {
  const response = await sessionFetch(`${API_BASE}/game/adventures`);
  return parseJson<ScenarioView[]>(response);
}

export async function fetchCharacters(): Promise<CharacterRecord[]> {
  const response = await sessionFetch(`${API_BASE}/characters`);
  return parseJson<CharacterRecord[]>(response);
}

export async function createCharacter(
  draft: CharacterDraft,
): Promise<CharacterRecord> {
  const response = await sessionFetch(`${API_BASE}/characters`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(draft),
  });
  return parseJson<CharacterRecord>(response);
}

export async function fetchSaves(): Promise<SaveSummary[]> {
  const response = await sessionFetch(`${API_BASE}/saves`);
  return parseJson<SaveSummary[]>(response);
}

export async function startGame(
  scenarioId: string,
  partyIds: string[],
): Promise<GameState> {
  const payload: GameStartRequest = { scenario_id: scenarioId, party_ids: partyIds };
  const response = await sessionFetch(`${API_BASE}/game/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseState(response);
}

export async function loadSave(saveId: string): Promise<GameState> {
  const response = await sessionFetch(`${API_BASE}/saves/${saveId}/load`, {
    method: "POST",
  });
  return parseState(response);
}

export async function writeSave(): Promise<SaveSummary> {
  const response = await sessionFetch(`${API_BASE}/saves`, { method: "POST" });
  return parseJson<SaveSummary>(response);
}

export async function fetchCampaignManualSaves(): Promise<CampaignManualSave[]> {
  return parseJson<ApiRoutes["/campaign-saves"]["GET"]["responses"][200]>(
    await sessionFetch(`${API_BASE}/campaign-saves`, { cache: "no-store" }),
  );
}

export async function saveCampaignGame(campaign: CampaignView, name: string): Promise<CampaignManualSave> {
  const payload: SaveRequest = { name, revision: campaign.revision };
  return parseJson<ApiRoutes["/campaigns/{instance_id}/saves"]["POST"]["responses"][200]>(
    await sessionFetch(
      `${API_BASE}/campaigns/${campaign.id}/saves`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}

export async function loadCampaignManualSave(
  id: string,
  recovery: "default" | "precombat" = "default",
): Promise<CampaignView> {
  const init: RequestInit =
    recovery === "precombat"
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ recovery: "precombat" }),
        }
      : { method: "POST" };
  return parseCampaignMutation(
    await sessionFetch(
      `${API_BASE}/campaign-saves/${id}/load`,
      init,
      CAMPAIGN_ACTION_TIMEOUT_MS,
    ),
  );
}
