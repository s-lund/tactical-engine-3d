# Adventure wand ownership

The adventure grant copied the party wand's charges into every Wizard and later
read every copy back in iteration order. A no-Wizard party could not use the
reward; multiple Wizards could overwrite spent charges. Repeated acquisition
also reset the stock to seven.

Magic Items → Wand of Magic Missiles, `rules/SRD_CC_v5.2.pdf` p. 248, requires
holding the wand but has no class or attunement gate. Rogue → Fast Hands supports
the existing Bonus Action activation. SRD-derived material: see repo-root NOTICE.

The accepted adaptation uses one persisted bearer selected during exploration.
Only that arena projection can update the world stock; all other grants are
stripped. Capture spending after every combat intent (including optional-decision
replay), before reprojecting access, and before clearing an arena. Durable hero
copies strip all item variants. Repeated rewards retain stock; destruction
removes both stock and bearer. Save/party transitions preserve the bearer ID.

Visual inspection found a related presentation bug: Fast Hands retained the
wand's hard-coded Action detail. Derive the detail from the variant's cost and
remove the duplicated Action sentence from its description.

Test fixtures must register saved parties in the disposable store, finish normal
formation/Alert decisions, and read current units after optional roll replay
(which replaces objects). Seeded aftermath/resource checks do not certify F5.
