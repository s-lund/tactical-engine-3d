# Equipment and reward ownership

An equipped item must reference owned carried stock; adding weight for equipped slots
would count it twice. Each preset validates ownership independently, since the same
physical item may be referenced by both alternative sets. Gear changes overlay only
gear-derived stats and preserve spent resources and active AC adjustments.

Arena cleanup destroys enemy units, so salvage must be captured before `clear_arena`.
Recovery uses declared physical gear, not AC or attack-name guesses (Skeleton has
natural defense, and a Cultist Fanatic's Pact Blade is not dropped equipment).

Making the story-key strongbox require a one-shot Perception roll risked a progression
lock. A separate optional cache carries that check; reliable story-key routes remain.
Noise now changes Kessel's entry behavior, so quiet-route regressions use the key.

Rules: Equipment; Rules Glossary → Carrying Capacity / Breaking Objects;
Playing the Game → D20 Tests, `rules/SRD_CC_v5.2.pdf`. See repo-root NOTICE.
