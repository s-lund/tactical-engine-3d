# Candidate v3 authoring guide, revision 4

Use the supplied complete v3 schema. Guides revision 2 and 3 still explain
unchanged fields, text-slot kinds and ownership. This guide overrides the
revision-3 purchase-flag introduction and grant-on-open patterns.

- Declare schema 3, profile `authored-district-v3`. Use the source's package
  version and entry convention, including a declared imported campaign entry.
- A first-talk transition scene still needs paragraphs or actions. A transition
  alone is not valid displayed content. Choose a source-reviewed paragraph or
  an appropriate existing choice; do not invent text.
- A one-time first-conversation line belongs in the eligible scene's `greeting`:
  `{seen_flag: flag.example.introduced, text: {text_id: reviewed.dialogue}}`.
  Declare the flag initially false. Do not read or set this dedicated flag in
  scene/action logic, and do not duplicate the line as an ordinary paragraph.
  The scene can contain the service action so it remains a valid display scene.
- Declare portable documents with `available_when` expressing acquisition.
  Their own location anchors the document; it does not restrict portable reads.
  The backend document list/read intent supplies global rereading. Local authored
  read choices use `navigation: {kind: document, document: document.example}`
  and a fixed empty result. Acquiring a document need not also print its entire
  text as a result message. Follow source message selection exactly.
- Use typed `dismiss` or `return_root` navigation for source-required menu choices;
  presentation is not inferred from labels. Navigation actions have no effects,
  messages, duration, confirmation or once-only flag.
- A successful-disarm line uses `when: {op: trap_status, trap: trap.example,
  state: disarmed}`. `trap_armed: false` includes failure-triggered inert traps
  and is therefore not a success selector.
- Search repeatability and chart prerequisites come from the source. Do not
  invent armed-only, undiscovered-only or active-quest gates. Ordinary repeats
  may consume time and RNG; once-only observations/rewards must remain once-only.
- For optional contents, use `contents_policy: take_action`. The generic loot
  intent collects later; do not attach `take_container` to the opening action.
  Never make opening depend on who can hold the potion. Show the reviewed
  contents result only if the box actually opened; loot projection persists.
- Item-source `visible_when` governs the backend available-source list. Repeat
  necessary pickup conditions on the action. Source visibility cannot be hidden
  merely by choosing a dark location description.
- Declare the source's explicit `buys_scope` and defeat-concession `scope`.
  These are executable policy, not text context or integration-only bindings.
- Location descriptions stay in display variants. Do not also emit a destination
  description as an action result unless the source explicitly requests it.

No extra entities, arbitrary prices, copied external text or unsupported fields.
Every requirement that remains unrepresentable belongs in the generation report;
a reported gap is not silently accepted.
