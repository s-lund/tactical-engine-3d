# Quiet path planning preparation — 4 October 2026

Writer/reviewer `/root/botanical_v4_readiness`; Root reviewed the pure contract
before implementation. Final Root code/evidence review is pending. Exact inputs,
scope and later checks belong in the
[preparation](../docs/adventures/blackmarsh/BM29_MEASURED_QUIET_APPROACH_PREPARATION.md).

Quiet multi-round planning needs a search bound independent of spent combat
movement. Refill/reset/Dash or an arbitrary large allowance would hide a new
resource policy. The released graph has positive actual edge costs: at most
N supported origins and maximum actual legal edge cost M bound a simple shortest
route by `(N-1)*M`. Actual terrain/crawl/climb/body rules stay in the released
volume planner; this helper merely extracts its immutable path/cost proposal.

Source-v5's at-least-one-round walking formula explicitly permits a legal
same-origin proposal with cost0/round1, as Root confirmed. The helper does not
elapse that round. Effective Speed comes from the actual current Unit consumer;
it must not read remaining combat movement as a new speed or resource owner.
Revalidation must rebuild current actual spatial facts rather than trusting
a stale endpoint/frame hash. Root owns timed execution and interruptions.

Actual Game movement also uses the existing Frightened path prefix filter.
Retaining that source guard prevents a selected closer-source path from being
accepted by a geometry-only planner; it does not invent a global movement ban.
SRD references read: Movement/Other Creatures p14, Climbing/Crawling pp178–179
and Speed p188, `rules/SRD_CC_v5.2.pdf`. Geometry/body dimensions and the quiet
round policy are authored choices, not height inferred from creature Size.

Root's initial74-input runtime had a genuine lower-level ground compatibility
regression from a preparation-only L3–5 quartet body helper. Its separately
reviewed79-input runtime successor repairs the actual adapters, preserving
frozen flight frames and refusing lower-level flight. Both raw receipts and
stages must remain distinct. The first actual check found an owned fixture error:
direct L5 advancement preceded real subclass initialization. Advancing the real
L3 sheet first fixes that setup. A second check found strict JSON tuple reload
failure because the inherited before-validator materialized arrays as lists.
Convert arrays only in JSON mode; retain Python tuple strictness. Original
13/47 and59/1 attempts remain evidence. Corrected actual own tests passed60,
and broadened actual ground/body/lower-level consumers passed100 in20.06s.
Default full Verify passed3885/3 existing skips and all55 static/frontend stages
on the complete frozen79-plus-own5 stage. Post-run raw checks preserved every
dependency and owned input; helper/tests stayed unchanged. Full evidence is
recorded in the preparation. Only evidence docs changed afterward, under local
diff/link checks; no prior checkout's result is reused as this certification.

The base itself lacks new measured volume/body/flight consumers, and all37
runtime overlays differ from it. A five-file preparation cannot certify the
unjoined standalone base. Keep matching runtime/catalog/schema/static inputs in
the verification stage and label the actual proof boundary; Root must install
those shared consumers and establish actual Source/Work/clock/position ownership.

No Source/position/State/API or frontend consumer is installed here. No private
oracle, botanical golden/raw trial, generator, service, browser, Actions or PR is
used. The five-file scope preserves BM24 decisions and severe BM23 Life Drain.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
