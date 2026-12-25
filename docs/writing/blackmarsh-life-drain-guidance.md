# Lower Works Life Drain guidance

## Brief

Add concise interface guidance to the existing Binding Room and Castellan
confirmations and to Supplies & rest when a surviving hero has a reduced Hit
Point maximum. The base confirm text already identifies these creatures and
the chance to withdraw. The addition should communicate lethal maximum loss,
the different defenses against each attack, and the actual Long Rest route.
It should follow the existing confirmation disclosure and make no promises
about resurrection, encounter outcomes or access changes.

Sources are the current BM23 package, its
[manuscript](../adventures/blackmarsh/UNDERCASTLE_L2.md),
[contracts](../adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md) and
[earned route evidence](../adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md).
SRD 5.2 sections are Monsters → Specter and Wight, Playing the Game → Hit
Point Maximum of 0, and Rules Glossary → Long Rest. See repository `NOTICE`.

## Writing and review

Codex wrote the interface guidance and reviewed it in a separate continuity
pass. The Binding warning names the on-hit effect and effective defenses.
The Castellan warning names the Constitution save and melee distance instead
of implying Armor Class or Dodge prevents a saving-throw attack. Both say
death follows a maximum of 0. Recovery copy addresses surviving heroes and
selects “here” when the current room offers a Long Rest. It otherwise points
to the inn and leaves rest price and waiting on the existing control.

The additions are interface guidance in `CampaignHUD.tsx`. The confirmed
adventure text and its reviewed catalog remain the existing source of the
dialog's main content. This interface slot is outside the runtime text
catalog resolver. The visualizer uses the backend-provided confirmation ID,
party maximum reduction and rest profile. The backend owns combat odds and
route availability.

## Browser check

Loaded the earned Binding Room checkpoint at 1366 × 768 and inspected the
confirmation. Cancel left the fight available. Loaded the drained checkpoint
at 1920 × 1080 and inspected the inn direction in Supplies & rest. Used the
eight offered exits to reach Scholar’s Inn, then inspected the local Long
Rest direction and price at 3440 × 1440. The ordinary Long Rest cost 1 gp,
restored Ada from 10/10 to 28/28 and Dawn from 17/17 to 24/24, and removed the
guidance when no reduction remained.

Resumed a disposable Castellan diagnostic expedition, opened Attack the
castellan and inspected the warning at 1920 × 1080. The dialog named the
Constitution save, melee reach and death at maximum HP 0. Cancel left the
encounter available.
