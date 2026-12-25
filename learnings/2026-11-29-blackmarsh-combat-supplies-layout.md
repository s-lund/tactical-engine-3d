# Blackmarsh combat supplies layout

On a normal fork of the earned Reserve arrival save, the 1920 × 1080 combat
view placed the **Light & supplies** panel over **Menu**. The panel had a
fixed absolute offset while the Battle HUD uses a wider left column at the
largest breakpoint.

The supplies disclosure now follows the heading in the Battle HUD column.
Formation and initiative ordering keep it in the upper right while the
regular HUD is absent. The same backend service controls and disabled reasons
remain inside the disclosure.

To reproduce the check, load **BM32 Reserve arrival** in the development
preview, challenge the guardians, confirm the formation and resolve initiative
choices. At 1366 × 768, 1920 × 1080 and 3440 × 1440, open the supplies disclosure
and check that the center of the Menu button hits the button itself. Inspect
the combat PNG at each resolution. These checks passed in the earned Reserve
fork. The 1366 × 768 image still showed clipped corners on the 21 × 21 arena
at default zoom.

The follow-up fits the ground projection of large arenas vertically before
the player sets their zoom. It uses the same ground span at each 90° turn.
All four 1366 × 768 formation PNGs showed both alders, all four heroes and the
complete deployment grid, with approximately 16 px above and below the board.
