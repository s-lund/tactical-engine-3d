# Shared consumables and personal stashes

Request: read PLAN.md and implement the first unresolved topic, shared consumables.

Accepted ownership decisions:

- One overall party stock plus a personal stash per saved character.
- Four individual consumables total, not four stackable slots. Potions and scrolls fit.
- Use shared stock before the acting character's personal stash.
- Transfer items between party stock and personal stashes only outside combat.
- Save personal stash changes immediately; they follow the character into a new group.
- Loading an older adventure checkpoint retains the current personal stash.

Implement the ownership fix through the existing cast/action path, expose transfers
in the Pack panel, and maintain regression coverage for competing heroes, persistence,
capacity, and rejected actions. Check the UI with isolated services and disposable data.
Do not add new scroll-casting mechanics as part of the inventory change.
