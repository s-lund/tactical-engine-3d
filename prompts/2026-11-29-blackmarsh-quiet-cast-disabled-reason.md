# Blackmarsh quiet-cast availability message

## Brief

During earned Blackmarsh rest verification, the Supplies & rest drawer showed
`measured_quiet_current_source_frame_required` under disabled Fly at the
Raised Apron. The player needs one short sentence explaining the location
requirement. The sentence applies to a quiet cast on unmeasured ground, at a
rest area and on revisits. It should name accurate map behavior and reveal no
areas, routes or quests. The backend owns spell availability.

## Writing and review

The assigned Codex worker wrote the line for the disabled control, using the
repository writing guide and the existing quiet scene admission rule.

> Casting this spell outside combat requires a tactical map with elevations.

The Blackmarsh coordinator independently reviewed the wording and continuity.
The review confirmed that the line names the tactical map and elevation
requirement, applies to either quiet spell that reports this condition, and
avoids promising a cast once a map exists. Other prerequisites have their own
existing reasons. The copy lives in the player service projection, which is a
dynamic Python message without a catalog consumer. Quiet cast intent failures
continue to report their original diagnostic.

The projection regression passed. It checks the enabled control in a measured
room and the disabled control beside Short Rest at an unmeasured hub, including
a revisit. Root static verification also passed, including the text audit. The
coordinator owns the drawer wrapping and visual check in the integrated replay.
