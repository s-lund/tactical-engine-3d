# Blackmarsh source-foundation prompt record

User intent: understand the campaign in `story/Blackmarsh` before consulting
PLAN.md and the adventure-creation skill. Build in stages, learning from real
shortcomings and improving the tools/skill toward a prompt-plus-source workflow.
This is actual building, not a simulated conversion or a one-pass full campaign.

Accepted planning answers:

- Inventory the whole campaign; first deliver a playable district.
- Faithfully expand missing detail, preserving source facts and labeling additions.
- SRD 5.2 target with an initially bounded party; preserve stronger threats.
- Castle Blackmarsh and the Lanis lighthouse first.
- Fresh level-one Fighter, Sorcerer, Cleric and Rogue; use their existing tested
  progression paths. **The campaign must continue beyond level four**, extending
  the engine before dependent later areas.
- Illustrated source-map routes initially, with AI-generated maps based on the
  originals and matching the existing art style.
- User approved starting and switched the task from Plan to execution mode.

Implementation prompt/contract for the first checkpoint:

> Build offline mixed-source intake with stable file identity, exact source hashes,
> extracted page/line anchors and explicit text/layout failures. Preserve originals.
> Do not produce executable IR, infer rules/licenses/geography or claim a readable
> PDF page covers an image. Capture the whole Blackmarsh source in an authored,
> validated coverage ledger. Record source precedence, additions, missing material,
> unresolved conversions and actual runtime gaps. Add only reusable workflow fixes.

Runtime/tool notes: `tactical_skills` and official Playwright MCP were not present
in this session. Consequential planning questions were asked directly in the task;
the responses above remain authoritative. PDF maps were rendered with Poppler and
read as PNGs. RTF reconnaissance used Windows RichTextBox; durable extraction uses
locked `striprtf` and `pypdf` development dependencies through uv. The local uv
interpreter and PyPI access required sandbox escalation; no user secrets were read.

No image-generation prompt has been run for this checkpoint. New playable prose,
reviewed text catalogs and runtime/art changes begin with the following manuscript
stage. No external messages, push, automation or extra agents were commissioned.
