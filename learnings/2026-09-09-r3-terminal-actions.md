# Failed adventures advertised usable actions

R3's normal Hollowbeck route reached day six through paid rests with one prisoner
freed and living heroes. The quest failed correctly, but return-prisoner/rest
buttons remained enabled; attempting them reported "The party is wiped."

The mutation guard knew only a generic failed boolean while action, equipment and
advancement projections did not apply that guard. A shared failure reason now
distinguishes the existing timeout/wipe flags, disables projections and guards
direct world operations. No failure rule or ending was changed.

Both flags have parameterized rejection/unchanged-snapshot and restore tests.
Normal load of the earned timeout checkpoint showed the corrected disabled
controls; `tmp/visual-checks/r3-clock-fixed.png` was inspected. See
`docs/r3-acceptance.md` for the full acceptance matrix.
