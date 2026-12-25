# Account for the real solid cabinet in native reaction fixtures

Two reaction diagnostics originally placed a full 2x2 Giant Spider at (5,10),
overlapping the source's solid cabinet. Source geometry validation correctly
refused that synthetic start. Move its origin to (6,10): its body remains beside
the southern hero and still produces the original actual Opportunity Attacks.
All original assertion and `pytest.raises` expressions remain unchanged.

The paid Fear diagnostic also uses the shared source-session helper. Its real
L5 Draconic Sorcerer receives Fear as an always-prepared spell; adding Fear again
to ordinary preparation is invalid. That helper correction belongs to the
coordinator and is verified as a separate dependency, not duplicated here.

Reactions p10, Opportunity Attacks p15, Death Saving Throws pp17–18 and Fear p130,
`rules/SRD_CC_v5.2.pdf`; see `NOTICE`. These are authored diagnostic starts,
not earned-player, UI or complete persistence acceptance. The paid Fear case
passed in 138.69 seconds with its original assertions, but that runtime remains
too slow for ordinary player intent delivery and does not close performance.

The complete original reaction module passed all 31 cases in 481.58 seconds.
Its full-budget Fear case took 201.86 seconds during this combined local run;
the standalone time above is separate evidence. Both actual SQLite CAS/write
rollback modes and actual combat wrap passed. No assertions were normalized
or removed. Logs, JUnit and exact source dependency hashes remain in private
coordinator directories `native-reaction-paid-fear-19nov-v3` and
`native-reaction-fixtures-19nov-v3`. Hosted Actions were waived by the user.
