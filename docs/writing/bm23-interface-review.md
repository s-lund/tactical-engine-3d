# BM23 interface review

Writer and reviewer: Codex (GPT-6), dedicated writing pass followed by a separate
same-agent continuity/editing pass, 2 October 2026. No independent review claimed.

Brief: in the archive/workroom lock controls, selecting a hero without tools
currently displays `lock_tool_required`. Explain the existing refusal and the
next available control. Keep it one short sentence. Do not reveal contents,
change the check, offer a bypass, promise success, or imply shared tool ownership.
Source authority: the unchanged device resolver's physical tool requirement and
the player HUD's **Acting hero** selector; SRD 5.2 Equipment → Thieves' Tools,
`rules/SRD_CC_v5.2.pdf` (repository [NOTICE](../../NOTICE)).

Approved wording: **Choose an acting hero carrying Thieves' Tools.**

Continuity review: the resolver still refuses before spending time or resources;
the line only explains that refusal. It applies on both levels and revisits.
The word "carrying" preserves personal ownership; "acting hero" identifies the
actual selector. Read as an editing exercise and checked against the scene
controls. The Python API error consumer is not yet a catalog slot; no legacy
allowance, frozen catalog or package fingerprint changes. After the actual backend
restart, the normal study strongbox refusal was inspected with Ada selected:
the approved line appears above the Acting hero selector at 1366×768, without
spending a round or changing the campaign revision. Evidence:
`tmp/visual-checks/bm23-tool-refusal-1366.png`. The successful workroom check did
not emit a refusal, so this separate unopened strongbox supplied the UI check.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
