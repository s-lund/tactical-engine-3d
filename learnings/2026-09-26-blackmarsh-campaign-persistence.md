# Campaign saves need complete owners and complete nested records

BM06 extends the district interpreter without changing frozen import inputs or
legacy Mill/Hollowbeck saves. One SQLite transaction owns the current party,
campaign progress, RNG and historical pre-combat checkpoint. Separate sites are
projections of that owner, never independently reloadable bags.

Failures found and corrected:

- Checking stored revision only at publication missed speculative optional-check
  prompts. A stale handle could show a Tactical Mind decision before publication.
  The interpreter now has a pre-intent hook as well as its pre-publication hook;
  campaigns check durable revision before speculation and CAS again at commit.
- Model defaults are useful for live constructors but unsafe for versioned save
  admission. A missing nested cache `collected` field reset it to false, permitting
  duplicate loot. Complete snapshots now compare their entire nested shape with
  the validated serialized form, including caches, item stacks, statuses and RNG.
  Missing fields fail without rewriting storage; migrations must be explicit.
- The canonical IR fingerprint alone missed replacement of a derived action or
  route dictionary entry. Campaign intents also verify the indexes against the
  pinned definition. Character/unit identity, class and HP consistency are
  checked without reconstructing or refilling their spent resources.
- The salvage admission check initially treated the authored recoverable-gear
  list as a quantity mapping. Actual combat exposed the mismatch. It now counts
  list occurrences for dead actors only and requires a resolved combat outcome.

Pending check closures and arenas are not save formats. Pending exploration has
not committed its roll or costs; restart resumes that baseline. Confirmed combat
durably records the whole pre-combat checkpoint before deployment can be shown.
Restart requires explicit recovery, with a newer revision and the original RNG.
Defeat retains its checkpoint; victory retires it. Exploration defeat without a
combat checkpoint is saved without inventing resurrection or a rewind.

SQLite BEGIN IMMEDIATE plus a revision compare-and-swap guards independent
processes. A fault after SQL but before commit rolls back both the row and live
publication. After commit, only non-fallible object assignments remain. Tests
inject failures at encounter start and the real combat callback, then retry;
the reward, party, clock, arena and RNG stay consistent.

Reviewer: separate inherited-primary persistence audit; implementation/fixes and
retained tests: primary agent. No weaker model or normal-UI journey is claimed.
Existing SRD 5.2 resource/combat rules are reused from `rules/SRD_CC_v5.2.pdf`;
see [NOTICE](../NOTICE). This increment adds persistence, not new rule resolution.
