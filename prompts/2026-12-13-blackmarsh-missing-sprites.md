# Blackmarsh Missing Combatant Sprites Batch (13 December 2026)

Audit & deployment pass for all 5 missing / quota-paused Blackmarsh Raven & Vasan combatant sprite packages (all remaining indexed assets, scenes, portraits, and ability icons validated clean at `784 -> 806` manifest keys; **5/5 complete** as of 14 December 2026).

## Summary

- **All 5/5 completed, synced (`scripts/sync_assets.py --write`), wired (`UnitKind`, `SPECIAL_DEMOS`, `RAVEN_PHASE1_KINDS` / `VASAN_STANDIN_KINDS`), and visually verified (live Playwright Check B + Check C):**
  1. **`autarch_elana`** (`assets/sprites/enemies/autarch_elana/`, Medium `1×1`, `target_height=210`): finished `defend` (8/8 PASS) and `hit` (8/8 PASS with `hit_void_seeds.json`) alongside previously staged `idle` & `attack` + existing `384×512` portrait. Wired `RAVEN_PHASE1_KINDS["autarch_elana"] = "autarch_elana"` and `?check=autarch_elana`.
  2. **`reef_crab_matriarch`** (`assets/sprites/enemies/giant_crab/reef_crab_matriarch/`, Large `2×2`, `target_height=190`): finished `attack_7_SE` (8/8 PASS), `defend` (8/8 PASS), `hit` (8/8 PASS with `hit_void_seeds.json`), and `384×512` portrait alongside previously staged `idle`. Wired `VASAN_STANDIN_KINDS["reef_crab_matriarch"] = "reef_crab_matriarch"` and `?check=reef_crab_matriarch`.
  3. **`orc_warrior`** (`assets/sprites/enemies/orc/orc_warrior/`, Medium `1×1`, `target_height=210`): created full `idle`/`attack`/`defend`/`hit` (32/32 frames PASS) + `384×512` portrait. Wired `orc_raider`, `orc_berserker`, `orc_guard_veteran`, and `orc_bruiser` in `RAVEN_PHASE1_KINDS` to `"orc_warrior"` and `?check=orc_warrior`.
  4. **`kinkaris`** (`assets/sprites/enemies/kinkaris/`, Medium `1×1`, `target_height=210`): completed `attack` (8/8 PASS with `attack_void_seeds.json`), `defend` (8/8 PASS), and `hit` (8/8 PASS with `hit_void_seeds.json`) alongside `idle` (8/8 PASS) + bound existing `kinkaris_portrait.png` under `PORTRAITS["kinkaris"]`. Wired `RAVEN_PHASE1_KINDS["kinkaris"] = "kinkaris"` and `?check=kinkaris`.
  5. **`king_suduk`** (`assets/sprites/enemies/king_suduk/`, Medium `1×1`, `target_height=210`): completed `idle` (8/8 PASS), `attack` (8/8 PASS), `defend` (8/8 PASS with `defend_void_seeds.json`), and `hit` (8/8 PASS) + bound existing `king_suduk_portrait.png` under `PORTRAITS["king_suduk"]`. Wired `RAVEN_PHASE1_KINDS["king_suduk"] = "king_suduk"` and `?check=king_suduk`.

## Locked Identity Prompts (for Resume)

- **`orc_warrior`:** Broad-shouldered heavily muscled medieval fantasy orc with weathered olive-grey-green skin, heavy brow, pointed ears, two prominent lower tusks, short shaggy dark hair, bareheaded, ragged charcoal-brown wool under-tunic beneath mismatched dull iron splint shoulder/chest plates and worn dark hide straps, wide brown leather belt with pouch, clearly lit weathered slate-grey wool trousers with rawhide leg wraps, heavy brown leather boots, gripping a notched dull-iron two-handed greataxe diagonally across body in both hands.
- **`kinkaris`:** Scarred orc warlord matching `kinkaris_portrait.png` — short cropped dark hair, pointed ears, weathered olive-grey-green scarred face with two protruding lower tusks, bareheaded, too-fine stolen dark charcoal cloak pinned with an iron crescent collector clasp over a riveted iron chain mail hauberk with brown leather chest/shoulder straps, wide buckled brown leather belt with a heavy ring of jangling iron chest-keys at left hip, lit dark slate-brown trousers, heavy strapped brown leather boots, heavy notched iron cleaver-broadsword in right hand.
- **`king_suduk`:** Massive imposing scarred Bloodcrusher orc king matching `king_suduk_portrait.png` — dark swept-back hair with braids, thick braided dark beard bound with dull iron rings, hammered tarnished bronze brow-circlet (no helmet), pointed ears, olive-grey-green scarred face with two large lower tusks, heavy dark riveted iron chain mail hauberk reinforced across chest/shoulders with lashed pale trophy wolf-rib bones and leather straps, wide leather war-belt, lit slate-grey wool trousers with leather leg wraps, iron-bound brown leather boots, gripping a massive two-handed dull-iron greataxe diagonally across body.

## SHA-256 Digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `assets/sprites/enemies/autarch_elana/autarch_elana_spritesheet_2048x256.png` | 214,966 | `ccf8d2d8c6729f5119655d01923f1e917e1dcd12181d2aac0e65796726b8f9b8` |
| `assets/sprites/enemies/autarch_elana/autarch_elana_attack_spritesheet_2048x256.png` | 231,485 | `e4a5586d12164662c867f3f3227a6d7b6500a2607fa51b1f19171b42853e6aff` |
| `assets/sprites/enemies/autarch_elana/autarch_elana_defend_spritesheet_2048x256.png` | 210,443 | `452624c99dd1eca520f1a9b222c28fb085300c0cc2bc8d94de8f29f3afd7a6c9` |
| `assets/sprites/enemies/autarch_elana/autarch_elana_hit_spritesheet_2048x256.png` | 242,266 | `05e0dedb6db17f0345d70c38dc6a0a3451af32e29aa5b910087d3531a2a0d5dd` |
| `assets/sprites/enemies/giant_crab/reef_crab_matriarch/reef_crab_matriarch_spritesheet_2048x256.png` | 446,348 | `dad9443bb1868a46468e011ee9bc3fdf8ea969976a29d682d68fe7feefb65e3f` |
| `assets/sprites/enemies/giant_crab/reef_crab_matriarch/reef_crab_matriarch_attack_spritesheet_2048x256.png` | 458,546 | `e51840675fd98f0738e2ab9b2d0d84568cb63c1ebceed589acc6c9155eeaaeba` |
| `assets/sprites/enemies/giant_crab/reef_crab_matriarch/reef_crab_matriarch_defend_spritesheet_2048x256.png` | 429,729 | `71aa3da5965e176dca5d172ce0746d8368fd4fd72d3f4f0a848a7237c5f7723f` |
| `assets/sprites/enemies/giant_crab/reef_crab_matriarch/reef_crab_matriarch_hit_spritesheet_2048x256.png` | 456,770 | `8a5d17eb0bad85c1fcac35b7c1b549455a56119e561f4a0848722ce31c8c5f7c` |
| `assets/sprites/portraits/reef_crab_matriarch/reef_crab_matriarch_portrait.png` | 411,264 | `120dc27594ac67befb02e15c1770953e4c514748b8bc969c4f6733fe0178714c` |
| `assets/sprites/enemies/orc/orc_warrior/orc_warrior_spritesheet_2048x256.png` | 244,614 | `b1df158b0bff4978a33e5dfb8750e478284409c786f123ce514ce24e00faf4cd` |
| `assets/sprites/enemies/orc/orc_warrior/orc_warrior_attack_spritesheet_2048x256.png` | 264,904 | `b6109880586a1b3e184fb09a57fe52981bd29cc2944b8ea8ac85278fd061d734` |
| `assets/sprites/enemies/orc/orc_warrior/orc_warrior_defend_spritesheet_2048x256.png` | 259,893 | `b94f476e3d04a0b489cc3f67ad7d2f0bf7fb5e03711906c31c969efba6bd63a5` |
| `assets/sprites/enemies/orc/orc_warrior/orc_warrior_hit_spritesheet_2048x256.png` | 257,947 | `8c899f78088ac9f756983a974f5c76e528c7f7451cdedb06335f351e38011023` |
| `assets/sprites/portraits/orc_warrior/orc_warrior_portrait.png` | 344,951 | `785b6adf712f96d1b59e31d18341b807d34968a764f68a69fca91d7d7469e747` |
| `assets/sprites/enemies/kinkaris/kinkaris_spritesheet_2048x256.png` | 243,569 | `626e38d6ea13351b538052f59489e745a8e455e50efd7d679c2b7cb83f75fe3e` |
| `assets/sprites/enemies/kinkaris/kinkaris_attack_spritesheet_2048x256.png` | 261,620 | `98fe0d64b7a2da3510c78e72a7b4af7f66d3c943e1036ddcf58254ab83e97b31` |
| `assets/sprites/enemies/kinkaris/kinkaris_defend_spritesheet_2048x256.png` | 237,097 | `0a67fdbfb574be48d87dc192309b28caf09d3652d583240179d88566b70a66d6` |
| `assets/sprites/enemies/kinkaris/kinkaris_hit_spritesheet_2048x256.png` | 254,455 | `ca270cd888805eece7103f7748b787d39071ab68ded64589ca10979802e3ddbc` |
| `assets/sprites/enemies/king_suduk/king_suduk_spritesheet_2048x256.png` | 255,819 | `188b7d9ed1fbdbfebf59fe3cc23653fbce6ec11cff8d9813a0488961624493b3` |
| `assets/sprites/enemies/king_suduk/king_suduk_attack_spritesheet_2048x256.png` | 263,600 | `2d73ac764fc5019c608ea59b916c967fa16b84a6a2fcfb978111c05faa85ae7b` |
| `assets/sprites/enemies/king_suduk/king_suduk_defend_spritesheet_2048x256.png` | 268,357 | `aa9bd10c045df676ec612df062bab34f1164702b4d99c78ad4d458ded58d966f` |
| `assets/sprites/enemies/king_suduk/king_suduk_hit_spritesheet_2048x256.png` | 261,058 | `ef80c7161f175835e909fda4ec52eb4bf497b5723002185268c3e1e4bb2ee545` |

Rules attribution: [NOTICE](../NOTICE).
This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
