# C1: durable choices and passive migration

Source: Classes / Feats (Weapon Mastery, Alert, Grappler, Life Domain,
Draconic Sorcery, Evoker), `rules/SRD_CC_v5.2.pdf`; attribution in NOTICE.

The user retained directional Sneak Attack, required authored narrative
climbing/jumping opportunities, and allowed legacy choices to be postponed.

Three integration issues surfaced:

1. Adventure reconstruction restores a separate saved HP bag after building the
   character. That overwrote the newly calculated Draconic HP bonus. Restore the
   saved migration marker at that boundary, then apply the passive once and
   update the HP bag. Regression coverage checks damage preservation and repeat
   checkpoint reconstruction, including zero HP.
2. Existing fixture helpers assumed Initiative flowed directly to ties or a
   turn. Alert now correctly introduces an optional decision first. General
   helpers explicitly Skip optional decisions; the tie-only fixture omits Alert.
3. Same-level mastery review accidentally closed the independent spell-rest
   window. Keep it open unless gaining a level or applying spell choices. A
   Paladin regression checks that both legal rest choices remain available.

The browser also exposed confusing same-level advancement wording. Pending
reviews now say Character choices, and the completion notification describes
applied choices without claiming another level. Conditional Skilled fields are
submitted only when selected, and hidden fields cannot enable an empty review.

This is an increment. Remaining C1 work is explicitly tracked in
`docs/c1-class-features.md` and PLAN.md.
