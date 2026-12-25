# Native Web owner and replay projection

The source is Giant Spider, printed p351 of `rules/SRD_CC_v5.2.pdf`, with
Saving Throws, Restrained and Breaking Objects. Web is an Action with a DC13
Dexterity save, not an attack roll. Its own AC10/HP5 object ends only its own
restraint on destruction; source death, a generic rounds=0 timer and Spell Web's
escape/burning timer do not supply native lifecycle rules. See `NOTICE`.

Preparation found two real ownership boundaries. A copied campaign Work must
bind the actual copied State again before gameplay. The existing GameSession
optional roll wrapper also deep-copies and restores its own dictionary; without
an outer binding seam, replay can mutate a second copied native HP table and
replace the RNG object independently of Work.rng.

The owned mixin scopes the actual caller State while normal GameSession.apply
performs optional replay. Native tables roll back with speculative decisions or
errors; completed mutations remain visible to normal outgoing validation and
campaign compare-and-swap. The replay RNG state returns to the same Work.rng
object without extra rolls. The proposed shared wrapper puts this consumer
ahead of GameSession's own apply/HP methods; adding it only as a base is
insufficient. The ignored API packet tests actual Inspiration Use/Skip, request
replay, stale revisions and failed campaign CAS.

MonsterWebState is the sole HP owner. The typed scenery projection is rebuilt
from it and checked before damage; one damage call applies printed defenses
once and updates that record once. Distinct native source IDs survive together,
and tombstones prevent ID reuse. Ordinary preparation refuses measured heights
and flight; Root owns measured consumers and production registration/storage.

One diagnostic wall initially exceeded Unit's footprint limit. It was split
into two valid actual scenery pieces. Production footprint limits were unchanged.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
