# Blackmarsh: a source inventory does not specify settlements

BM03, 26 September 2026. Authoring a second independent request exposed a
structural weakness before runtime integration: `WorldSession._refresh_quest`
uses the first quest and shared completion flags. The survey can close with
a partial report while its supplies request remains active; a global Boolean
cannot faithfully represent both. `_apply_effects` also labels all payout as
the reeve's silver, despite the portable currency being gp.

Fix at this milestone: make quest states, transaction boundaries, actual item
delivery and once-only reward events explicit in the frozen adaptation and
independent expectations. Runtime correction remains BM05, not silently patched
with a Blackmarsh story-ID branch. [Concrete gaps](../docs/adventures/blackmarsh/ENGINE_GAPS.md).

Two further authoring defects were caught during review: the static lower-room
description would keep showing cleared wreckage, and entry-driven cache checks
could expose a store before the party lights it. The contract now separates
state-selected descriptions, visual inspection eligibility and persisted attempts.
No runtime fix or test is claimed yet.

The canonical text catalog is a generation dependency. Hashing only a manuscript
that refers to that catalog would permit unnoticed input drift. The setting
skill now asks authors to freeze every referenced behavior/text input separately
from the oracle. This is the demonstrated reusable workflow improvement.

Rules audit: SRD 5.2 Monsters → Bandits (page 258), Equipment → Weapons, Playing
the Game → Ability Checks, Character Creation → Level Advancement, Rules
Glossary → Short Rest/Long Rest, `rules/SRD_CC_v5.2.pdf`. Existing shortsword-only
Bandit is an explicit equipment adaptation; it must not masquerade as exact SRD
resolution. Ability and asset pipelines still apply before new implementations.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
