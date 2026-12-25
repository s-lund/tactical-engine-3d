# Game frame: menu, characters, saves

## Decision

The visualizer no longer POSTs `/game/init` after Credits unless `?check=` or
`?adventure=drowned_mill`. Credits still quote `NOTICE` first. The main menu
loads/creates/starts through backend JSON stores (`engine-backend/data/`).
`?check=` sandbox heroes stay the hardcoded quartet.

## Why

Chong-U: the engine owns roster and checkpoints. React is a form. Explore
saves omit the combat grid so Load cannot resume a mid-fight snapshot.
Autosave after a successful explore `world` action keeps Load from staying
empty after play. The first mill `travel:` from the floor can be Grain Store
and start combat; tests travel to the loft instead so the checkpoint stays
in explore.

## Kind reuse

`suggest_kind` maps class → existing combatant (`fighter` / `mage` / `cleric`
/ `elf_rogue`). Sprite commission is a later slice. Confirm shows that kind
and its HUD portrait.

## Verification

`uv run pytest` (205 passed, including `tests/test_game_frame.py`). Playwright MCP was
not in this session; used `screenshot_hud.py` plus a menu→creator→party→mill
pass. Credits → menu, creator confirm (kind `fighter` + bust), party with a
stored hero, `?adventure=drowned_mill` still boots the mill. Menu-started mill
shows one party bust and Save; debug mill init has no save slot.

