# Bandit short-sword loadout

## Identity
Ragtag human highwayman: dirty-blond hair, light stubble, torn leather jerkin, rope belt, **short sword**, **no shield**. Not the fighter (no round shield, no spaulders) and not a goblin.

## Kind / path
`assets/sprites/enemies/bandits/short_sword/` stem and `UnitKind` `bandit_short_sword`. Species `catalog.json` lists the variant. Skeleton `kind: skeleton` stays grandfathered.

## SRD 5.2
Bandit body (Monsters → Bandits): AC 12, HP 11, Speed 30, DEX 12, PB +2.
Shortsword (Equipment weapons): 1d6 piercing, Finesse, Light → melee **+3 / 1d6+1 piercing**.
Do not replace the sandbox goblin warband. Map-check spawn: `POST /game/init?bandit_demo=1` / `?check=bandit`.

## Stitch
Combat lunges fail `check_sheet` when the scaled sheet is clamped to 252px wide and feet cannot plant at x=128. Compact planted chops/guards pass. Downed: one compact heap duplicated to all 8 dirs (same approach as the bone pile).
