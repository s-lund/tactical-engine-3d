# Keyboard-only arena journey · TKT-123

`scripts/qa_keyboard_journey.py` plays one seeded fight eight times, by keyboard
and by mouse at each camera yaw, and compares every player intent and the final
units, turn, costs and combat log. It then fights a saved Blackmarsh encounter
by keyboard. Two defects only appeared once the fight was played this way.

## A finished dialog dropped keyboard focus

- **Symptom:** after answering Cunning Strike the map ignored the arrow keys. The
  player had to Tab through the whole HUD again, for every prompt.
- **Cause:** the panels called `showModal()` and let React unmount the
  `<dialog>`. Removing an open dialog from the document does not run its close
  steps, so the browser leaves focus on `<body>` instead of restoring it. Unit
  tests missed it because key routing was only tested as a pure function.
- **Fix:** `lib/useModalDialog.ts` closes the dialog on cleanup and refocuses the
  element that opened it. Combat decisions, level-up, spell choices and the two
  campaign dialogs share it. Use it for any new modal.

## The focus cue covered the Initiative ribbon

The cue sat at `top-16`, over the ribbon's portraits and names, so using the
keyboard hid whose turn it was. It now sits below the ribbon. It had been
reviewed during formation, when no ribbon is shown.

## Harness notes

- Drive keyboard runs with real Tab presses. `locator.focus()` would have hidden
  the dialog defect.
- Click a non-anchor cell of a large creature in the mouse run. Both devices must
  still name the same `target_id`.
- Rules used by the fight: Combat, Rogue → Cunning Strike and Spell Descriptions →
  Fireball in rules/SRD_CC_v5.2.pdf. No rule changed. See NOTICE.

## QA rework: tabbing raced the saves list

QA saw the campaign run stop with `Tab never reached button 'Load game'`. That
button stays disabled until the saves request returns, and a disabled button is
not a Tab stop. The driver pressed Tab 400 times before the list arrived. Its
mouse path never had this problem, because a Playwright click waits for an enabled
button. `Player.button()` now waits the same way for every keyboard button press.

The failure depends on timing: one local rerun of the old code passed. Delaying
every saves and campaign request by six seconds made the old driver fail with QA's
message, while the fixed driver reached the saved expedition.

## Second QA rework: keys ignored just after a result appeared

- **Symptom:** QA saw `the multi-cell troll is announced once` fail in 2 of 4 runs.
  The weapon was armed and the map had focus, but the arrow key did nothing.
- **Cause:** a product defect, not a harness one. `runAction` used React's
  `useTransition`. State set after its `await` renders first, and `pending` clears
  in a later, low-priority render. Between the two, the map showed the new targets
  while `arenaKeyboardBlocked()` still dropped every key. Players could hit it too.
- **Measured:** pressing a key the instant each result was drawn lost 23 of 24 keys,
  for up to 111 ms on a GPU. After the fix it lost 0 of 24.
- **Fix:** `useCampaignOrchestration.ts` counts requests in flight and ends each one
  in the same render as its result. Keys during a request are still ignored.
- **Guard:** `Player.key_when_drawn()` presses a key in that exact instant, so the
  journey no longer needs luck to catch this.
- **Side effect caught in the captures:** option buttons used to be disabled for a
  moment when a combat decision opened, so the dialog itself got focus by luck. With
  `pending` clearing on time, the first option was focused and a held Enter could
  have picked it. `CombatDecision.tsx` now focuses the dialog on purpose.
