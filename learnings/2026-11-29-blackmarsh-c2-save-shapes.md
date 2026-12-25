# Blackmarsh and C2 save shape compatibility

The C2 branch introduced `last_weapon_hit_critical`, then area `meta`, while
writing version 8 snapshots. The authored branch advanced independently to
version 9 for measured area origin and object burning. Combining the Pydantic
fields caused strict complete-snapshot validation to refuse genuine prior saves.
Making admission permissive would have hidden damage in current records.

Schema 10 supplies explicit defaults only while migrating old versions. It
preserves recorded values and checks complete current and precombat snapshots,
including retained native units and represented area rows. A migrated quiet
named save can verify against the exact omitted defaults in its older digest.
A prior-engine combat save still needs its original replay engine. Regression
coverage keeps the BM15 fixtures byte-identical and exercises the C2 Wave A,
C2 Wave B and authored shapes with retained area data.
