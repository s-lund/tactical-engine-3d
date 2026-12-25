# Botanical solid-object top support

This additive technical source maps the user's accepted solid-cabinet support
rule to the existing measured declaration. Source-v6 and all earlier sources
retain their bytes and authority.

The source cabinet remains `object.bmb.herbarium_cabinet` at `(5,10)`, one
five-foot cell, ground support/feet 0, body 5, solid, with the existing container,
HP, contents and noise owner. Its target sample offset 5 and intersection-based
cover remain unchanged. No new object, location, clue, reward, operation, flag,
creature, encounter, body extension or terrain surface is authored here.

The user accepted standing on the cabinet's actual top. The reviewed bounded
runtime policy derives that top only from a live actual owned measured object
placement, `State` HP greater than zero and `solid: true`. The entire supported
creature footprint must fit one genuine uniform top with legal body/ceiling and
shared-space admission. The cabinet's top is absolute height 5 feet. Creatures
never become support surfaces. A projection flag or arbitrary metadata copy
cannot create support.

The strict spatial interface uses frozen `ObjectSupportRef`
with required `object_id` (nonempty string), `placement_sha256` (64 lowercase
hex characters), and `top_feet` (strict integer, at least 5 and a multiple of
5). This is a runtime spatial identity, not another Candidate8 authoring
field. Its serialized values alone cannot bind a live height. An actual
Game registry separately binds the exact current supported Unit. Unit grid `z`
remains 0, ground mode remains ground and ground flight-altitude sentinel remains
0; physical feet come from the validated receipt and its current source. No
second roster, HP owner, geometry or resource store is created. The encounter's
existing `ArenaGeometry` and Grid remain unchanged.

A destroyed/removed/non-solid support cannot retain a live support grant. A
genuinely registered top occupant retains its previous actual physical feet
until the real fall callback settles source loss; it is not silently flattened
onto the ground. The fall chooses the highest genuine uniform full-footprint
terrain or live solid-object top at or below those prior feet. Actual contacts,
occupancy and current source identities still apply. For the five-foot cabinet drop, the
printed ten-foot Falling damage unit does not roll dice or create damage-derived
Prone; this does not bypass other actual conditions or shared-space checks.

This policy does not grant free upward walking. A support top is a legal
candidate only through the actual released movement/landing consumer and its
real cost, height, source, sight/path and full-body guards. No regional shortcut,
entrance reset, cross-room move, invented climb link or unresolved ordinary
egress choice is implied. Ordinary local descent and egress remain required
final gameplay consumers. The quiet first-entry southern formation, charged
approach and persistent actual origins remain Source-v5/v6 authority.

Strict authoring remains the two existing Candidate8 lists: `object_placements`
and `measured_scenes`. Authors do not add a `top_support`, readiness, capability
or runtime resource field. The source geometry is sufficient input for the
actual engine policy; static declarations alone never register a supported
hero or admit movement, persistence, falling or spell targeting.

The spatial interface exports `actual_current_body(game, unit)`, returning the
actual `FlightBody`, and `actual_current_feet(game, unit)`, returning absolute
feet. `actual_support_distance_feet(game, a, b)` uses the released minimum
footprint-pair maximum metric with those actual feet.
`actual_support_clear_path(game, observer, target)` uses the released five-foot
geometric samples and total blockers with genuine support/body facts. It does
not decide visibility, darkness, invisibility, Fear, target eligibility or
resource costs. These functions read the actual Game/Unit/source owners; their
names do not authorize copied bodies, guessed positions or a new resource store.

Ordinary supported-top sight, attacks, spell targets, explicit landing, local
descent, saving and replay each require their actual current geometry and source
owner. Their actual eligibility, cost and resource rules still apply. A spatial
reference alone cannot admit an action or manufacture a replacement support.
The accepted fallback policy is at or below prior feet, with exact current
full-footprint support and body admission.

Authority: the user accepted the top-support choice; Root approved this bounded
physical mapping. SRD 5.2 Falling/Flying uses the canonical
`rules/SRD_CC_v5.2.pdf`; this note does not infer body height from SRD Size.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
