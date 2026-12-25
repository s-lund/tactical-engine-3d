# Player-facing text (mandatory)

For new or changed dialogue, narration, readable documents, endings or interface
copy, follow `.agents/skills/text-authoring/SKILL.md`. Internal documentation,
prompts and code comments do not trigger a prose-asset migration.

Use the shared writing guide, scene context and a recorded writing/review pass.
New or changed text in supported adventure slots belongs in reviewed catalogs;
never expand the frozen legacy allowance to bypass this. Existing untouched
text may migrate gradually. Backend selects facts/branches; the client paints
resolved text. Editorial metadata must never change gameplay.

Speech and translation remain preparation only until explicitly commissioned.
Do not add model calls at runtime. Root verification checks text references,
review freshness and supported inline-prose drift, but semantic/editorial review
and actual HUD inspection still require the authoring workflow.
