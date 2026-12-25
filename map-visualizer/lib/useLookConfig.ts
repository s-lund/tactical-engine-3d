"use client";

import { useMemo, useSyncExternalStore } from "react";
import {
  getLookStoreVersion,
  resolveAmbientProfileId,
  resolveLookConfig,
  subscribeLookConfig,
  type AmbientProfileId,
  type LookConfig,
} from "@/lib/look.config";

function getServerSnapshot(): number {
  return 0;
}

/**
 * React hook returning the active LookConfig for the current arena context,
 * preset (`?look=`), ambient profile, and live `?tune=1` overrides.
 */
export function useLookConfig(context?: {
  locationArt?: string | null;
  encounterId?: string | null;
  scenarioId?: string | null;
  hasMeasuredRoom?: boolean;
  profileId?: AmbientProfileId;
  search?: string;
}): LookConfig {
  const version = useSyncExternalStore(
    subscribeLookConfig,
    getLookStoreVersion,
    getServerSnapshot,
  );
  const resolvedProfile =
    context?.profileId ??
    resolveAmbientProfileId({
      locationArt: context?.locationArt,
      encounterId: context?.encounterId,
      scenarioId: context?.scenarioId,
      hasMeasuredRoom: context?.hasMeasuredRoom,
      search: context?.search,
    });
  const search = context?.search;
  return useMemo(() => {
    void version;
    return resolveLookConfig({ profileId: resolvedProfile, search });
  }, [version, resolvedProfile, search]);
}
