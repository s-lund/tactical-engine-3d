# Retained casting must not begin a fresh spell

The generic spell-attack dispatcher began Metamagic for every ability activation.
Using an existing Flame Blade therefore consumed a newly readied Quickened choice
and could treat its stored damage/rank as a new cast. Classify retained Blade and
Spiritual Weapon activations before effective-definition/payment/begin. Return
their original source definition, skip fresh casting restrictions and preserve
new readiness/points/slots. Meaningful actual GameSession tests verify a rank-three
Cold blade, spent Bonus, Magic action, four original damage dice and untouched
fresh Quickened choice. Keep rolled-hit Empowered/Seeking continuations separate.

Source: Flame Blade, Spiritual Weapon and Metamagic Options,
`rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`.
