# Ranger Deft Explorer checkpoint test

Hosted Verify for the BM33 target reconciliation failed the Ranger's
language assertion in `test_advancement.py`. C4 now writes the selected
languages to the campaign's character record during confirmation. The test
had kept a reference to that same record as its pre-confirmation baseline,
so it counted the two gained languages twice.

The test now retains a deep copy of the starting record. It checks the
exact languages on the upgraded record and restores the JSON checkpoint
using the starting record to check the persisted languages and Expertise.
See **Ranger → Deft Explorer** in `rules/SRD_CC_v5.2.pdf` and the repository
`NOTICE`.
