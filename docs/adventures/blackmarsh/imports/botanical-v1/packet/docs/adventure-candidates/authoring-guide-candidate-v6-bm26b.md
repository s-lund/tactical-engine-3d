# Candidate v6 authoring preparation

Read the supplied [v6 contract](../adventure-candidates-v6-bm26b.md), complete
[schema](v6.schema.json), reviewed botanical source and unchanged earlier
guides. This addendum is internal authoring guidance; it creates no player prose
or gameplay facts. G2 release is pending actual runtime consumer integration.

Use the source's exact owned/imported IDs, prose references, actor outcomes,
resource/clock requirements and mutually exclusive reward variants. Botanical
starts at declared level 4 and continues the full earned BM23 quartet; entry
never grants XP, healing, slots, Rope, spikes or replacement members. Its full
core settlement earns level 5 without needing the distinct optional annex.

Declare new operations as `resolution.kind: hero_operation`, with their closed
typed operation and explicit success/failure Results. Outer duration is 0 because
the actual bound operation owns its time. Selected heroes use
`hero: selected_living_hero`; real personal IDs, chosen attacks, current prepared
revision, retained Web objects and paths come from backend intents/state.
Never author a fixture hero ID, free-form parameter bag, successful roll,
prepared-retry counter, supported flag, flight shortcut or phantom Web.

Respect source action classification. A transported Cast request for Grapple
is an Unarmed Strike of the Attack action. A Magic action cannot consume an
Attack remainder. Extra Attack/Action Surge do not create extra authored rounds;
one started Attack action settles once after its actual strikes/Skip/finish.
Before that settlement no operation Result or queued cabinet noise publishes.
An actual failed attack spends its action; a malformed or refused intent does
not roll, tick time, spend resources or alter HP.

Cabinet `key_item`, its exact `key_source.item`, container, HP owner and previewed
noise encounter must agree. An unrelated existing source is not a cabinet key.
The actual selected hero must personally carry that key. Opening leaves optional
contents for separate collection. Its new
damage operation cannot be replaced by frozen v5's no-roll force. Iron Spikes
and Rope are personal stacks, never quest sources. Genuine new preparation
permits a new repair attempt; a global once-only action or changed wording cannot
stand in for a preparation revision. All reward claims remain once per instance.

Emit complete arena surfaces and blocked cells, with no duplicates or overlap.
Full Large 2×2/Huge 3×3 footprints must fit one support height, avoid each other,
and avoid the entire backend 3×3 deployment zone. Preserve the source's room 15×15
gallery and outdoor 21×21 tree arenas. The two-cell spider crosses a real atomic
link; an origin straddling gallery/ground is not a stand square. Ground movement
and detours remain reliable; do not make Fly or an optional cache mandatory.

The annex's prerequisite reads actual supported, confirmed level 5 Units/Records
and their required choices after the full survey settlement. XP 6500, a displayed
level label or an imported boolean is insufficient. Keep annex offer, acceptance,
decline/defer, encounter resolution and post-intervention report distinct; it
does not reopen or top up a terminal core settlement.

Party-level conditions cannot drive imported description variants or conditional
rests: those retain the earlier contract's own-state-only policy. A declared own
span's phase may drive them; an imported or undeclared span cannot. The other
existing own-state restrictions still apply.

Report unsupported or unbound operation/runtime requirements clearly. Static
validation and a valid JSON schema are insufficient for the evaluated-input
freeze, source fidelity, runtime completeness, screenshots or earned acceptance.
No private evaluator oracle or future generation output was used to prepare
this guide. The supplied source and independently reviewed contract remain the
author's inputs.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
