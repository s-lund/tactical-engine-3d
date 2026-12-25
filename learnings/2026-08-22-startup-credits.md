# Startup-only visualizer Credits

## Decision

The visualizer presents the required `NOTICE` sentence on a blocking Credits
screen before either the sandbox or adventure view. A local presentation
boolean dismisses the screen with Continue; the backend does not receive or
own this state.

## Why

The legal notice is available at the start of every new page/game load without
adding persistent chrome that competes with End Turn, explore actions, or the
combat log. The notice remains plain text, including its URLs, because
clickable links were not required for this minimal slice.

## Verification

The startup screen, sandbox after Continue, and drowned-mill explore view after
Continue were screenshot-checked. The notice is readable, and the dismissed
screen does not cover the sandbox action bar or explore actions.
