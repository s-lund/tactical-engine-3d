# Paid casting needs its own turn ledger

Observed by Root in ordinary Revivify integration: accepting the paid Action
cast left paid Bonus Action Mass Healing Word enabled on the same turn.
Spellcasting → One Spell with a Spell Slot per Turn, printed p105 in
`rules/SRD_CC_v5.2.pdf`, prohibits the second slot payment to cast.

The prior `Unit.leveled_spell_this_turn` marks a broader Quickened Spell
predicate (Sorcerer → Metamagic Options → Quickened Spell, p67). Free Divine
Smite marks it; free Hunter's Mark did not. Reusing that flag as blanket paid
admission incorrectly denies a free leveled cast followed by ordinary paid
casting or Shield, and misses distinct off-turn payment ownership.

Proposed fix: a strict live GameSession ledger records caster → actual paid
rank on the current actor's turn, gates backend admission before rolls/costs,
and resets all casters at each true individual/side turn boundary. Free class
casting and retained source activations do not record payment; Font conversion
is not casting. Shield records a paid reaction on the current turn. Quickened
retains its separate level-1+ restriction; Hunter's Mark free now marks that
broader rule correctly. Whole Game/Work/replay deepcopy carries the ledger.

Portable Unit models are unchanged, avoiding a fabricated save migration for
ephemeral combat economy. Durable recovery uses existing precombat checkpoints
and creates a fresh ledger. Quiet actions create a separate fresh simulation
for their clocked round; no generic playback/refusal reset is permitted.

Root adopted the reviewed exact v1 source. The single leased normal-source
focus retained 132 passes, four failures, zero skips; all 6,898 repository byte
pins stayed unchanged. Both Revivify/Mass Healing Word atomic orders, 18 actual
production-hook cases and four presentation cases passed. Complete logs/argv
and the two pre-collection uv launcher failures remain under this worker's
ignored `tmp/spell-slot-turn/focus-v1*` evidence.

The failures exposed three distinct issues. A real side turn clears selection,
so the next cast needs SelectAction. A natural-1 incoming attack never triggers
Shield even with a high bonus, so the test must supply an actual hit. Finally,
Quickened's row rejected readiness after a free level-1+ cast but its normal
ready intent bypassed the shared guard. v2 proposes admission before readiness
mutation, while retaining the free/paid distinction. The older free Hunter test
must assert the broader level marker true and paid ledger empty; its original
free-use, resource, concentration and Action/Bonus checks remain.

Root reviewed/joined the separate exact v2 corrections before the revision run.
The same 136-case normal-source suite passed with zero errors/failures/skips;
all 6,898 non-ignored repository file pins stayed unchanged. JUnit and complete
argv/output/exits/source pins remain in `tmp/spell-slot-turn/focus-v2/`. Both
leases were released, and all earlier failed/launcher evidence remains intact.
No Root source was edited by this worker; no Action was refilled to bypass a
real boundary. Worker publication is limited to the five owned new files;
shared resolver/fixture proposals and combined full/sole-owner visual checks
stay with Root. Actions is waived/disabled for the session.

The subsequent full-v1 gate failed five legacy spell diagnostics:
3,996 passed, five failed, three existing skips, with unchanged 6,899 inputs.
Four flows attempted another paid cast on the same turn (some manually refilled
Action/broad flags); repeated Shield of Faith also exhausted Bonus. The correct
p105 paid guard therefore became visible before older expectations. Preserve
the assertions, prove atomic refusal and use actual turn consumers for the
later casting. A real retained Spiritual Weapon activation isolates the Bonus
prohibition without another slot payment (p165); Quickened remains separately
restricted after level 1+ casting (p67), all in `rules/SRD_CC_v5.2.pdf`.

The first normal staged revision retained 99 passes, two failures and no skips.
The optional-check wrapper intentionally deep-copies the Game graph on refusal;
local Unit/source references can then be stale even when value snapshots agree.
Fly's actual-body guard correctly rejected the old actor, and F3's old actor
failed the concentration-clock check. Reacquire caster, target and retained
source references from current game.units after refusal comparisons, before
turn consumers and final behavioral assertions. No rollback/runtime change is
needed. Six reference lines repair this while retaining all 267 assertion ASTs.

The fresh normal four-module focus passed all 101 cases with zero failures,
errors or skips in 25.12 seconds. Every one of 6,899 input pins remained exact;
raw manifest SHA
`665af18ddbdd850cde8f78c133c8e6febdf2c909a7666afac0466837116e7226`.
Root full-v1, worker focus-v3 failures, focus-v4 success and complete review/run
evidence are retained; no history was replaced. Owned processes exited and the
lease was released. Root adopted the exact four test successors after the green
focus; full-v2 `--browser` is pending and must finish before joined acceptance.
No worker Root source edit, backend full/browser run or Actions occurred.
The prior owned-five publication remains `f51df257eec954d9ce565e8db11576999539809e`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
