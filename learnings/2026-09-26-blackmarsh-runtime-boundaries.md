# Blackmarsh runtime: reuse rules without inheriting fixture policy

BM05b adds a separate district interpreter because legacy WorldSession owns
fixture-specific entry money, quest flags, reward narration and encounters.
Reusing that initialization would leak unrelated state into Blackmarsh. The new
runtime consumes the frozen candidate contract and reuses lower-level checks,
equipment, light, rest and combat consumers without that initialization.

Review caught concrete integration failures before delivery:

- Constructing GameSession with the authoritative RNG consumes discarded sandbox
  placement rolls. Disposable setup now uses a private RNG, then attaches the
  transaction RNG before actual gameplay. Tests prove deterministic expiry/rest
  spends no incidental rolls and arena construction preserves RNG state.
- Advancing both copied exploration units and live combat units would tick effects
  twice. Combat time now advances owned fuel/clock only and refreshes equipment;
  the combat engine owns statuses. The final partial round is charged once.
- Calling a skill resolver without its optional-decision context silently skips
  Tactical Mind/Inspiration. A typed pending decision now retains the unchanged
  baseline and replays Use/Skip through the original resolver before publishing
  attempts, time, effects or resource spending.
- Authoring validation admits absent/multiple/check-based completion callbacks.
  Runtime admission explicitly rejects these unsupported shapes. Frozen schema,
  validator and independent import outputs are unchanged; future contract work
  must version its evidence rather than rewriting those historical results.
- A timed encounter start would copy the arena before portable status expiry.
  This bounded runtime explicitly rejects timed starts and timed/confirmed engine
  callbacks rather than silently losing their costs. The frozen authoring
  validator already rejects check-based starts; no extra workaround is needed.

Other review fixes make salvage actually collectible, prohibit victory rewind,
close rest choices after leaving, allow engine settlement without pretending a
stunned surviving party performed a player action, and preserve empty reward-event
claims. Focused backend tests cover these boundaries; save/restart and actual
player presentation remain separate BM06/BM08 acceptance.

Evidence: [BM05b runtime](../docs/adventures/blackmarsh/BM05B_RUNTIME.md).
