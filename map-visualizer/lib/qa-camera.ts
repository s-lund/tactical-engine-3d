/** Debug camera input only. No game coordinates or legal targets are derived. */
export function yawFromSearch(search: string): number {
  const raw = new URLSearchParams(search).get("yaw");
  const value = raw === null ? 0 : Number(raw);
  return Number.isInteger(value) ? ((value % 4) + 4) % 4 : 0;
}
