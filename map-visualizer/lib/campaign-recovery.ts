/**
 * Turns the backend's assessed recovery options into the load-screen choices.
 * Availability and reasons stay backend-owned; see docs/live-combat-checkpoints.md.
 */

import type { CampaignSummary } from "./campaign";
import type { RecoveryOption, ResumeRequest } from "./generated-api";

export interface RecoveryChoices {
  live: RecoveryOption | null;
  precombat: RecoveryOption | null;
  /** A plain resume is offered only when the backend lists no before-combat rewind. */
  plainResume: boolean;
}

export function recoveryChoices(row: CampaignSummary): RecoveryChoices {
  const options = row.recovery_options ?? [];
  const live = options.find(option => option.kind === "live_checkpoint") ?? null;
  const precombat = options.find(option => option.kind === "precombat" && option.available) ?? null;
  return { live, precombat, plainResume: !precombat };
}

/** Echoes the listed revision (and checkpoint) so a stale listing is refused. */
export function recoveryRequest(option: RecoveryOption): ResumeRequest {
  return option.kind === "live_checkpoint"
    ? { recovery: "live_checkpoint", revision: option.revision, checkpoint_id: option.checkpoint_id }
    : { recovery: "precombat", revision: option.revision };
}
