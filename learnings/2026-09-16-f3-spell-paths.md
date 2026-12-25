# F3: spell access needs targeting, timing and presentation consumers

Source: Command / Alter Self / Savage Attacker, `rules/SRD_CC_v5.2.pdf`;
attribution and license: [NOTICE](../NOTICE).

Command was missing and Alter Self disabled despite Draconic grant metadata.
Added resolvers using shared decisions, saves, concentration, movement playback
and attack resolution. Command is consumed once at the target's next turn,
before normal AI standing/retrieval. Movement retains Opportunity Attacks.

The first HUD check found that one-target Command had no Confirm control:
confirmation was inferred from a target count greater than one. A backend
`cast_requires_confirmation` field now exposes the actual resolver contract.
Twinned upcast previews also need the selected paid slot before applying
Metamagic, rather than applying it to the base spell definition.

Alter Self's custom status row initially omitted the deduplication marker, so
the generic concentration row reused its ID. The browser console exposed the
duplicate key; one backend row now supplies the form and remaining duration.

Natural Unarmed Strikes revealed that Savage Attacker treated all melee
profiles as weapons. The named feat requires a weapon, so unarmed profiles now
skip that reroll while retaining their normal attack/critical resolution.

Do not broaden optional-choice replay to every unrelated action merely because
a character has Alter Self access. Enable its transaction for the actual spell
choice intents; otherwise unrelated legacy callers retain stale unit references
after rejected requests.

49 focused F3 tests and isolated HUD QA complement root verification. They do
not complete F5 journeys. Future guard reactions are authored adventure data,
explicitly tracked in W4 and the F3 record, not inferred from spell names.
