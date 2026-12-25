# Use genuine later turns when testing joined paid healing

The joined full verifier correctly rejected an old Aid/healing test's second
paid cast: manually restoring an Action and the legacy leveled-spell flag does
not create a new turn or reset the actual paid-slot ledger. Spellcasting,
`rules/SRD_CC_v5.2.pdf`, remains authoritative. The integration needs actual
turn consumers and temporal assertions, not test-only resource replenishment.

The sole successor replaces that manual reset with actual EndTurnAction and
proves round/current-caster, Action/Bonus readiness and Aid's remaining duration
4799. All old healing/aggregate-expiry assertions remain. Production code,
frozen contracts, checker, time bounds and all other6,981 source inputs remain
unchanged. A retained pre-output reader mismatch distinguished raw Windows CRLF
from the reviewed LF proposal; guarded LF equality then adopted the exact raw
reviewed test bytes. No backend result is fabricated for that failed preflight.

Seven whole modules passed247 tests with zero failures/errors/skips. The complete
repeat passed4,059 backend tests/three existing skips and every static/frontend/
browser gate, with all6,982 inputs unchanged. [Evidence](../docs/adventures/blackmarsh/BM28_AID_REVIVIFY_INTEGRATION.md)
retains the earlier one-failure complete result and all actual receipts. Root
performed implementation and a separate same-agent review; no independent
reviewer is claimed. Seeded screenshots support only diagnostic UI use.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
