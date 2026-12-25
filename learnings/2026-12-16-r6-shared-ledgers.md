# R6 campaign safety · shared ledgers and export validation

The previous guard compared a subset of active regional keys to the owner. Deleting the owner's witnessed signal-chain fact escaped that check. The next entry into Borders seeded an unheard fact, then copied it over the surviving evidence. In Legacy, clearing the travel maps removed the very signal that selected strict validation. A parked arc could bypass the active check entirely.

Validate the registry each integrated campaign is known to have seeded, using evidence from either copy. Check presence independently of the current arc and of mutable values such as elapsed time. Apply the same rule to the live state before initialization, stored rows, proposed writes and quiet embedded saves. A missing key must be detected before synchronization or a digest failure can hide the cause.

The four explicit store operations previously checked each model in isolation. A transaction could commit both rows atomically and still leave a pair that the next read refused. The regression tests reject the pair, check unchanged database hashes, schema version and previous records, then retry with a valid pair and reopen it.

The campaign-only exporter previously accepted a JSON object with a matching summary ID. Removing only the required origin was sufficient to create an unreadable manual record that still passed preflight. Both exporters now use the same schema check and manual row decoder as the reader. Tests verify refusal before any staging call, including when campaigns are absent.

See the [checkpoint](../docs/restructuring/campaign-safety-checkpoint.md) for results. The gate remains pending independent review.
