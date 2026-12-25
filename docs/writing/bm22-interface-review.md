# BM22 interface brief and review

Authoring pass: primary Codex (GPT-6), 1 October 2026. Separate same-agent
editorial/continuity review: primary Codex, 2 October. No independent model.
Inputs: writing guide, BM19 contracts, BM20 drain delivery, accepted BM21 text,
existing campaign/combat HUD. Scope is interface copy; adventure prose and its
review fingerprints remain unchanged.

The player must distinguish a temporarily lowered maximum from missing current
HP, and know which existing rest restores it. Use concise rules terminology,
no new penalty, cure, reward or hidden encounter information. Ordinary heroes
receive no marker. Show it beside the affected party member in exploration and
under their portrait in combat; enemy inspection uses the same full explanation.

Approved wording:

* “Max HP reduced by {reduction} · Long Rest restores it”
* “−{reduction} max HP”
* Accessible explanation: “Hit Point maximum reduced by {reduction} until a Long Rest.”

The parameter is the backend hp_max_reduction; backend hp_max is the current,
already reduced maximum. Review checked the meaning against the existing BM20
resolver and SRD 5.2 Long Rest / Wight (rules/SRD_CC_v5.2.pdf; NOTICE), read the
wording aloud as an editing exercise and inspected its wrapping in the campaign
party rail and live combat HUD at 1366×768. Ember at 19/19 plus a seven-point
marker is clear; other portraits remain unmarked. The title/aria explanation
preserves the restoration detail when the compact form is used.

The development preview's BM22 label identifies this milestone. Existing text
already labels recorded states, disabled travel and seeded encounter outcomes;
it remains accurate. No runtime narration or extra dialogue was authored.

These frontend labels use the existing dynamic interface consumer and are not
extracted into a text catalog. No generic formatter, voice or locale consumer is
claimed. Supported adventure prose still comes from the reviewed catalogs.
