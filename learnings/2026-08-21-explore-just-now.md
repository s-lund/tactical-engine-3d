# Explore Just now vs Log

Date: 2026-08-21

## Player report

After Wren, the three facts (raiders, Kessel, sluice chain) sat in the same muted Log as the opening quest hook. Nothing marked what had just been said.

## Root cause

`world.log` was one undifferentiated list. The HUD painted every line in zinc-500. Newest and oldest looked the same.

## Fix

- Backend tracks `log_new_start`. Init notes (quest hook) are already history.
- The last action that `_note`s commits a batch: `world.log_new` = that slice, `world.log` = everything before it.
- An action that writes no log keeps the previous Just now.
- WorldHUD: **Just now** (prominent, under Description) vs **Log** (muted older lines only). No second copy of the same lines.
