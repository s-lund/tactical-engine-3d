# BM21 revision-2 import evidence

Authorized by the user on 1 October 2026 after the [first BM21 import](../undercastle-l2/RESULTS.md)
failed its gate on a validator rule that no packet file stated. That evidence is
unchanged. This revision runs one new fresh-context raw import under the frozen
[revision-2 procedure](../../IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md).

What changed, and only this:

- [Authoring guide revision 6](../../../../adventure-candidates/authoring-guide-v6.md)
  states every semantic rule the v2 to v5 validators and composition enforce,
  written from the validator code (the first revision's learning).
- The procedure itself (sixteen-file packet; no description of the first
  output reaches the generator).
- `prepare_packet.py` and `seal_review.py` name the new packet and procedure.

Unchanged: the three content inputs, the oracle, candidate contract v5, the
`@3` extension surface and the check drivers (`harness.py`, `routes.py`,
`fights.py`, `negative_probes.py`, `evaluate_raw.py`, `run_checks.py`,
`map_evaluation.py`), which are byte-identical copies of the first revision's.
Preflight on the BM20 development fixture again passed 45 route and 6 fight
checks and 20 isolated probes before the seal. See [RESULTS.md](RESULTS.md).

Rules: `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../../../NOTICE).
