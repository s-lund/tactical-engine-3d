# An ability lookup replaced already synchronized grant storage

The original quiet Fly cases for Twinned, Extended, Distant and Quickened Spell
failed at initial preview, before choosing a modifier. `granted_ability_ids_for`
calls `srd.c1_choices.sync`; its Sorcerer branch rebuilt `granted_abilities` on
every lookup even when the resulting ordered list was unchanged. The complete
observation correctly refused the replacement of an actual Unit's child list.

Compute the same ordered grants and assign only when their contents change.
This retains genuine choice replacement while making synchronized reads
storage-idempotent. The observation proof remains unchanged. Two real paid Fly
fixture regressions establish repeated grant-read/resource/RNG equality and
continued refusal of an equal copied grant list. Original quiet Fly and class
consumer assertions remain unchanged.

Mechanical scope remains Metamagic Options, Sorcerer, `rules/SRD_CC_v5.2.pdf`;
this repair changes storage behavior only. See `NOTICE` for SRD attribution.

Local verification: all 66 cases passed in 148.78 seconds across
`test_bm28_support_frame_observation.py`, `test_bm29_quiet_fly_consumer.py` and
`test_c1_sorcerer_paladin_ranger.py`. The latter two modules were unmodified.
Private log and JUnit evidence remain in coordinator directory
`metamagic-idempotent-grants-19nov-v1`. This focused result does not certify
the full release or player/visual acceptance. Hosted Actions were waived.
