"""Debug/demo placement only; GameSession retains all gameplay authority.

Methods are moved unchanged from game.py. Existing ?check and REST entry points
remain available through the mixin. SRD-derived setup references: see NOTICE.
"""
from __future__ import annotations
from demo_catalog import ABILITY_DEMOS
from combat import apply_kind_stats, attack_action_id, can_ranged_from
from models import CastAction, Controller, SettleCombatAction, Unit, UnitKind, Vec3
from srd.hide import apply_hide_success
from game_setup import TREE_PINE_TILE, _hero
from game_visual_fixtures import VisualFixturesMixin


class DemoSetupMixin(VisualFixturesMixin):
    def place_wight_demo(self) -> None:
        """BM22 art check beside the current mage; exact existing SRD 5.2 block.

        Wight, rules/SRD_CC_v5.2.pdf p.338; see NOTICE. This debug setup
        consumes the BM20 block without changing its mechanics or the roster.
        """
        from grid import NEIGHBOR_STEPS
        from srd.monsters_v5 import WIGHT, apply_v5_block
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        for dx, dy, _, _ in NEIGHBOR_STEPS:
            x, y = mage.position.x + dx, mage.position.y + dy
            if self.grid.is_walkable(x, y, occupied):
                unit = Unit(id='wight-1', name='Wight', kind='wight', controller='ai',
                            position=Vec3(x=x, y=y, z=0), facing='S')
                self.units[unit.id] = apply_v5_block(unit, WIGHT)
                mage.facing = 'S'
                return

    def place_troll_demo(self) -> None:
        """Blackmarsh Borders (0702) Troll art & Large 2x2 battle-map check.

        Troll, rules/SRD_CC_v5.2.pdf p.330; see NOTICE. Places a Large (2x2)
        Troll on open tiles beside the mage so ?check=troll verifies all 4 yaws,
        4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_borders import TROLL, apply_borders_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((2, 0), (-3, 0), (0, -3), (2, -2), (-3, -2), (3, -1), (-4, 0))
        ]
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='troll-1',
                    name='Troll',
                    kind='troll',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_borders_block(unit, TROLL)
                mage.facing = 'S'
                return

    def place_water_elemental_demo(self) -> None:
        """Blackmarsh Smoking Bay (0909) Water Elemental art & Large 2x2 battle-map check.

        Water Elemental, rules/SRD_CC_v5.2.pdf p. 334; see NOTICE. Places a Large (2x2)
        Water Elemental on open tiles beside the mage so ?check=water_elemental verifies
        all 4 yaws, 4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_smoking_bay import WATER_ELEMENTAL, apply_smoking_bay_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((2, 0), (-3, 0), (0, -3), (2, -2), (-3, -2), (3, -1), (-4, 0))
        ]
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='water_elemental-1',
                    name='Water Elemental',
                    kind='water_elemental',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                apply_smoking_bay_block(unit, WATER_ELEMENTAL)
                self.units[unit.id] = unit
                mage.facing = 'S'
                return

    def place_dragon_turtle_demo(self) -> None:
        """Blackmarsh Smoking Bay (1914) Dragon Turtle art & Gargantuan battle-map check.

        Dragon Turtle, rules/SRD_CC_v5.2.pdf p. 278; see NOTICE. Places an unmodified
        CR 17 Dragon Turtle on open tiles beside the mage so ?check=dragon_turtle
        verifies all 4 yaws, 4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_smoking_bay import DRAGON_TURTLE, apply_smoking_bay_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        span = max(2, int(DRAGON_TURTLE.footprint_squares))
        candidates = sorted(
            ((x, y) for x in range(max(1, self.grid.width - span + 1)) for y in range(max(1, self.grid.height - span + 1))),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(span) for oy in range(span)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='dragon_turtle-1',
                    name='Dragon Turtle',
                    kind='dragon_turtle',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                apply_smoking_bay_block(unit, DRAGON_TURTLE)
                self.units[unit.id] = unit
                mage.facing = 'S'
                return
        raise ValueError(f'No walkable {span}x{span} clearing for Dragon Turtle demo')

    def _place_smoking_bay_demo(self, unit_id: str, name: str, kind: UnitKind, block) -> None:
        from srd.creatures_smoking_bay import apply_smoking_bay_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        span = max(1, int(block.footprint_squares))
        candidates = sorted(
            ((x, y) for x in range(max(1, self.grid.width - span + 1)) for y in range(max(1, self.grid.height - span + 1))),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(span) for oy in range(span)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                apply_smoking_bay_block(unit, block)
                self.units[unit.id] = unit
                mage.facing = 'S'
                return
        raise ValueError(f'No walkable {span}x{span} clearing for {name} demo')

    def place_giant_sea_serpent_demo(self) -> None:
        """Blackmarsh Smoking Bay (1112) Giant Sea Serpent Huge 3x3 art check (SRD 5.2 p. 347; NOTICE)."""
        from srd.creatures_smoking_bay import GIANT_SEA_SERPENT
        self._place_smoking_bay_demo('giant_sea_serpent-1', 'Giant Sea Serpent', 'giant_sea_serpent', GIANT_SEA_SERPENT)

    def place_crystalline_skeleton_demo(self) -> None:
        """Blackmarsh Smoking Bay (2714) Crystalline Skeleton Huge 3x3 art check (SRD 5.2 p. 327; NOTICE)."""
        from srd.creatures_smoking_bay import CRYSTALLINE_SKELETON_COLOSSUS
        self._place_smoking_bay_demo('crystalline_skeleton-1', 'Crystalline Skeleton', 'crystalline_skeleton', CRYSTALLINE_SKELETON_COLOSSUS)

    def place_azure_king_demo(self) -> None:
        """Blackmarsh Smoking Bay (2416) Azure King Medium 1x1 art check (SRD 5.2 pp. 286, 305; NOTICE)."""
        from srd.creatures_smoking_bay import AZURE_KING
        self._place_smoking_bay_demo('azure_king-1', 'The Azure King', 'azure_king', AZURE_KING)

    def place_sapphire_enchantress_demo(self) -> None:
        """Blackmarsh Smoking Bay (2416) Sapphire Enchantress Medium 1x1 art check (SRD 5.2 pp. 302, 305; NOTICE)."""
        from srd.creatures_smoking_bay import SAPPHIRE_ENCHANTRESS
        self._place_smoking_bay_demo('sapphire_enchantress-1', 'Sapphire Enchantress', 'sapphire_enchantress', SAPPHIRE_ENCHANTRESS)

    def _place_summon_art_demo(self, builder) -> None:
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(max(1, self.grid.width - 1)) for y in range(max(1, self.grid.height - 1))),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = builder(mage, (x, y))
                unit.facing = 'S'
                self.units[unit.id] = unit
                mage.facing = 'S'
                self._focus_hero(unit.id)
                return
        raise ValueError('No walkable 2x2 clearing for summon demo')

    def place_otherworldly_steed_demo(self) -> None:
        """Find Steed Large 2x2 Otherworldly Steed art check (SRD 5.2 pp. 130-131; NOTICE)."""
        from srd.c5_classes import make_steed_unit
        self._place_summon_art_demo(lambda caster, origin: make_steed_unit(caster, origin, steed_type='celestial', slot_level=2))

    def place_draconic_spirit_demo(self) -> None:
        """Summon Dragon Large 2x2 Draconic Spirit art check (SRD 5.2 p. 166; NOTICE)."""
        from srd.c5_l4_l6_spells import make_draconic_spirit_unit
        self._place_summon_art_demo(lambda caster, origin: make_draconic_spirit_unit(caster, origin, shared_element='fire', slot_level=5))

    def place_hydra_demo(self) -> None:
        """Blackmarsh Raven (1701) Hydra art & Huge 3x3 battle-map check.

        Hydra, rules/SRD_CC_v5.2.pdf p.297; see NOTICE. Places a Huge (3x3)
        Hydra on open tiles beside the mage so ?check=hydra verifies all 4 yaws,
        4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_raven import HYDRA, apply_raven_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(max(1, self.grid.width - 2)) for y in range(max(1, self.grid.height - 2))),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(3) for oy in range(3)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='hydra-1',
                    name='Hydra',
                    kind='hydra',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_raven_block(unit, HYDRA)
                mage.facing = 'S'
                return
        raise ValueError('No walkable 3x3 clearing for Hydra demo')

    def place_autarch_elana_demo(self) -> None:
        """Blackmarsh Raven (1807) Autarch Elana battle-map & pose check.

        X1 CR 9 Arcane Commander built on SRD 5.2 Mage/Knight chassis (rules/SRD_CC_v5.2.pdf;
        see NOTICE). Places Autarch Elana beside the mage so ?check=autarch_elana verifies
        all 4 yaws, 4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_raven import AUTARCH_ELANA, apply_raven_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='autarch-elana-1',
                name='Autarch Elana',
                kind='autarch_elana',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_raven_block(unit, AUTARCH_ELANA)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Autarch Elana demo')

    def place_kinkaris_demo(self) -> None:
        """Blackmarsh Raven (2109) Commander Kinkaris battle-map & pose check.

        X1 CR 6 Tribute Place Warlord built on SRD 5.2 Warrior Veteran / Gladiator chassis
        (pp. 286, 334, rules/SRD_CC_v5.2.pdf; see NOTICE). Places Commander Kinkaris beside
        the mage so ?check=kinkaris verifies all 4 yaws, 4 poses (idle/attack/defend/hit),
        and the 3:4 HUD portrait.
        """
        from srd.creatures_raven import KINKARIS, apply_raven_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='kinkaris-1',
                name='Commander Kinkaris',
                kind='kinkaris',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_raven_block(unit, KINKARIS)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Commander Kinkaris demo')

    def place_king_suduk_demo(self) -> None:
        """Blackmarsh Raven (2207) King Suduk battle-map & pose check.

        X1 CR 7 Bloodcrusher Orc King built on SRD 5.2 Gladiator / Tough Boss chassis
        + Orc species traits (pp. 86, 286, 329, rules/SRD_CC_v5.2.pdf; see NOTICE). Places
        King Suduk beside the mage so ?check=king_suduk verifies all 4 yaws, 4 poses
        (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_raven import KING_SUDUK, apply_raven_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='king-suduk-1',
                name='King Suduk',
                kind='king_suduk',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_raven_block(unit, KING_SUDUK)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for King Suduk demo')

    def place_orc_warrior_demo(self) -> None:
        """Blackmarsh Raven (1911 / 2109 / 2207) Orc Warrior battle-map & pose check.

        SRD 5.2 Tough/Warrior + Orc species traits (pp. 86, 329, 333-334,
        rules/SRD_CC_v5.2.pdf; see NOTICE). Places an Orc Warrior beside the mage so
        ?check=orc_warrior verifies all 4 yaws, 4 poses (idle/attack/defend/hit),
        and the 3:4 HUD portrait.
        """
        from srd.creatures_raven import ORC_RAIDER, apply_raven_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='orc-warrior-1',
                name='Orc Warrior',
                kind='orc_warrior',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_raven_block(unit, ORC_RAIDER)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Orc Warrior demo')

    def place_reef_crab_matriarch_demo(self) -> None:
        """Blackmarsh Vasan (2706) Reef Crab Matriarch Large 2x2 battle-map & pose check.

        Animals -> Giant Crab chassis (p. 347, rules/SRD_CC_v5.2.pdf; see NOTICE). Places
        the Large (2x2) Reef Crab Matriarch beside the mage so ?check=reef_crab_matriarch
        verifies all 4 yaws, 4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_vasan import REEF_CRAB_MATRIARCH, apply_vasan_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(max(1, self.grid.width - 1)) for y in range(max(1, self.grid.height - 1))),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='reef-crab-matriarch-1',
                    name='Reef Crab Matriarch',
                    kind='reef_crab_matriarch',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_vasan_block(unit, REEF_CRAB_MATRIARCH)
                mage.facing = 'S'
                return
        raise ValueError('No walkable 2x2 clearing for Reef Crab Matriarch demo')

    def place_giant_crab_demo(self) -> None:
        """Blackmarsh Vasan (2706) Giant Crab art & battle-map check.

        Animals -> Giant Crab, rules/SRD_CC_v5.2.pdf p.347; see NOTICE. Places a
        Medium Giant Crab on the nearest open tile in front of the mage so
        ?check=giant_crab verifies all 4 yaws, 4 poses (idle/attack/defend/hit),
        and the 3:4 HUD portrait.
        """
        from srd.creatures_vasan import GIANT_CRAB, apply_vasan_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='giant-crab-1',
                name='Giant Crab',
                kind='giant_crab',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_vasan_block(unit, GIANT_CRAB)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Giant Crab demo')

    def place_vasan_berserker_demo(self) -> None:
        """Blackmarsh Vasan (1406 / 2015 / 2704) Vasan Berserker battle-map & pose check.

        Monsters -> Berserker, rules/SRD_CC_v5.2.pdf p.260; see NOTICE. Places a
        Medium Vasan Berserker beside the mage so ?check=vasan_berserker verifies
        all 4 yaws, 4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_vasan import BERSERKER, apply_vasan_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='vasan-berserker-1',
                name='Vasan Berserker',
                kind='vasan_berserker',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_vasan_block(unit, BERSERKER)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Vasan Berserker demo')

    def place_vasan_huscarl_demo(self) -> None:
        """Blackmarsh Vasan (1406 / 2015 / 2505 / 2509) Vasan Huscarl battle-map & pose check.

        Monsters -> Warriors -> Warrior Infantry (pp.333-334) & Warrior Veteran (p.334),
        rules/SRD_CC_v5.2.pdf; see NOTICE. Places a Medium Vasan Huscarl beside the mage so
        ?check=vasan_huscarl verifies all 4 yaws, 4 poses, and the 3:4 HUD portrait.
        """
        from srd.creatures_vasan import VASAN_HUSCARL, apply_vasan_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = sorted(
            ((x, y) for x in range(self.grid.width) for y in range(self.grid.height)
             if (x, y) != (mage.position.x, mage.position.y)),
            key=lambda p: (abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y), p[1], p[0]),
        )
        for x, y in candidates:
            if not self.grid.is_walkable(x, y, occupied):
                continue
            unit = Unit(
                id='vasan-huscarl-1',
                name='Vasan Huscarl',
                kind='vasan_huscarl',
                controller='ai',
                position=Vec3(x=x, y=y, z=0),
                facing='S',
            )
            self.units[unit.id] = apply_vasan_block(unit, VASAN_HUSCARL)
            mage.facing = 'S'
            return
        raise ValueError('No walkable tile for Vasan Huscarl demo')

    def place_darkheart_wraith_demo(self) -> None:
        """Blackmarsh Atacyl's Legacy (0918) Sir Autse Darkheart battle-map & pose check.

        X1 CR 8 Wraith Martial Commander built on exact SRD 5.2 Wraith (pp. 339-340,
        rules/SRD_CC_v5.2.pdf; see NOTICE). Places Darkheart beside the mage so
        ?check=darkheart_wraith verifies all 4 yaws, 4 poses (idle/attack/defend/hit),
        and his 3:4 HUD portrait.
        """
        from srd.creatures_legacy import DARKHEART_WRAITH, apply_legacy_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((-2, -2), (0, -2), (-2, 0), (2, -2), (2, 0), (-1, -1), (1, -1))
        ]
        for x, y in candidates:
            if self.grid.is_walkable(x, y, occupied):
                unit = Unit(
                    id='darkheart-1',
                    name='Sir Autse Darkheart',
                    kind='darkheart_wraith',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_legacy_block(unit, DARKHEART_WRAITH)
                mage.facing = 'S'
                return

    def place_ochre_jelly_demo(self) -> None:
        """Blackmarsh Borders Slice 2 (0309) Ochre Jelly art & Large 2x2 battle-map check.

        Ochre Jelly, rules/SRD_CC_v5.2.pdf p.309; see NOTICE. Places a Large (2x2)
        Ochre Jelly beside the mage so ?check=ochre_jelly verifies all 4 yaws,
        4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_borders import OCHRE_JELLY, apply_borders_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((2, 0), (-3, 0), (0, -3), (2, -2), (-3, -2), (3, -1), (-4, 0))
        ]
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='ochre-jelly-1',
                    name='Ochre Jelly',
                    kind='ochre_jelly',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_borders_block(unit, OCHRE_JELLY)
                mage.facing = 'S'
                return

    def place_black_pudding_demo(self) -> None:
        """Blackmarsh Borders Slice 2 (0309) Black Pudding art & Large 2x2 battle-map check.

        Black Pudding, rules/SRD_CC_v5.2.pdf pp.262-263; see NOTICE. Places a Large (2x2)
        Black Pudding beside the mage so ?check=black_pudding verifies all 4 yaws,
        4 poses (idle/attack/defend/hit), and the 3:4 HUD portrait.
        """
        from srd.creatures_borders import BLACK_PUDDING, apply_borders_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((2, 0), (-3, 0), (0, -3), (2, -2), (-3, -2), (3, -1), (-4, 0))
        ]
        for x, y in candidates:
            footprint = {(x + ox, y + oy) for ox in range(2) for oy in range(2)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in footprint):
                unit = Unit(
                    id='black-pudding-1',
                    name='Black Pudding',
                    kind='black_pudding',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_borders_block(unit, BLACK_PUDDING)
                mage.facing = 'S'
                return

    def place_wraith_demo(self) -> None:
        """Blackmarsh Atacyl's Legacy (0918) SRD 5.2 Wraith battle-map & pose check.

        Wraith, rules/SRD_CC_v5.2.pdf pp.339-340; see NOTICE. Places a Wraith beside
        the mage so ?check=wraith verifies all 4 yaws, 4 poses (idle/attack/defend/hit),
        and its 3:4 HUD portrait.
        """
        from srd.creatures_legacy import WRAITH, apply_legacy_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((-2, -2), (0, -2), (-2, 0), (2, -2), (2, 0), (-1, -1), (1, -1))
        ]
        for x, y in candidates:
            if self.grid.is_walkable(x, y, occupied):
                unit = Unit(
                    id='wraith-1',
                    name='Wraith',
                    kind='wraith',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_legacy_block(unit, WRAITH)
                mage.facing = 'S'
                return

    def place_coven_warlock_demo(self) -> None:
        """Blackmarsh Atacyl's Legacy (1214) Elder Maren Vael / Coven Warlock battle-map check.

        X1 CR 4 Coven Warlock adapted on SRD 5.2 Cultist Fanatic (p.275), Mage (p.302),
        and Warlock (pp.73-75, rules/SRD_CC_v5.2.pdf; see NOTICE). Places Elder Maren
        beside the mage so ?check=coven_warlock verifies all 4 yaws, 4 poses, and HUD portrait.
        """
        from srd.creatures_legacy import COVEN_WARLOCK, apply_legacy_block
        self.show_deployment_zone = False
        mage = self.units.get('mage-1')
        if mage is None:
            return
        occupied = self._occupied()
        candidates = [
            (mage.position.x + dx, mage.position.y + dy)
            for dx, dy in ((-2, -2), (0, -2), (-2, 0), (2, -2), (2, 0), (-1, -1), (1, -1))
        ]
        for x, y in candidates:
            if self.grid.is_walkable(x, y, occupied):
                unit = Unit(
                    id='coven-warlock-1',
                    name='Elder Maren Vael',
                    kind='coven_warlock',
                    controller='ai',
                    position=Vec3(x=x, y=y, z=0),
                    facing='S',
                )
                self.units[unit.id] = apply_legacy_block(unit, COVEN_WARLOCK)
                mage.facing = 'S'
                return

    def place_projectile_demo(self) -> None:
        """Park a spear in mage LOS so ?check=projectile can screenshot the orb."""
        spear = self.units.get("spear-1")
        mage = self.units.get("mage-1")
        if spear is None or mage is None:
            return
        dest = (5, 10)
        occupied = self._occupied(except_unit_id=spear.id)
        if dest not in occupied and self.grid.in_bounds(*dest):
            spear.position = Vec3(x=dest[0], y=dest[1], z=spear.position.z)
            return
        origin = (mage.position.x, mage.position.y)
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                tile = (x, y)
                if tile in occupied:
                    continue
                if can_ranged_from(
                    origin, tile, mage.id, spear.id, self.units.values(), mage.range_feet
                ):
                    spear.position = Vec3(x=x, y=y, z=spear.position.z)
                    return

    def place_downed_demo(self) -> None:
        """Zero a hero and a goblin so ?check=downed can screenshot corpses.

        Park them on open tiles west of the party so standing billboards and the
        amber deployment tint cannot bury a low crumpled heap.
        """
        self.show_deployment_zone = False
        fighter = self.units.get("fighter-1")
        spear = self.units.get("spear-1")
        # Prefer a pair just west of the south-edge party, clear of the oak 2×2.
        preferred = ((3, 10), (4, 10), (3, 11), (4, 11), (2, 10), (5, 10), (2, 11), (3, 9))
        taken: set[tuple[int, int]] = set()
        for unit, dests in (
            (spear, preferred[1::2] + preferred[0::2]),
            (fighter, preferred),
        ):
            if unit is None:
                continue
            occupied = self._occupied(except_unit_id=unit.id) | taken
            for dest in dests:
                if dest not in occupied and self.grid.in_bounds(*dest):
                    unit.position = Vec3(x=dest[0], y=dest[1], z=unit.position.z)
                    unit.facing = "S"
                    taken.add(dest)
                    break
            unit.hp = 0
            self._remove_dead(unit.id)

    def _park_demo_kind(
        self,
        *,
        unit_id: str,
        name: str,
        kind: UnitKind,
        controller: Controller = "ai",
    ) -> None:
        """Park one unit west of the south-edge party for asset map-checks."""
        mage = self.units.get("mage-1")
        if mage is None:
            return
        occupied = self._occupied()
        candidates = (
            (5, 12),
            (4, 12),
            (5, 13),
            (4, 13),
            (mage.position.x + 1, mage.position.y),
            (mage.position.x - 1, mage.position.y),
            (mage.position.x, mage.position.y - 1),
            (5, 11),
        )
        dest: tuple[int, int] | None = None
        for tile in candidates:
            if tile not in occupied and self.grid.in_bounds(*tile):
                dest = tile
                break
        if dest is None:
            return
        unit = apply_kind_stats(
            Unit(
                id=unit_id,
                name=name,
                kind=kind,
                controller=controller,
                position=Vec3(x=dest[0], y=dest[1], z=0),
                facing="S",
            )
        )
        self.units[unit.id] = unit

    def place_bandit_demo(self) -> None:
        """Spawn one short-sword bandit next to the mage. Does not replace goblins."""
        self._park_demo_kind(
            unit_id="bandit-1", name="Bandit", kind="bandit_short_sword"
        )

    def place_river_bandit_demo(self) -> None:
        """Mill river_bandit kind (humanoid_bandit sheets). Does not replace goblins."""
        self._park_demo_kind(
            unit_id="river-bandit-1", name="River bandit", kind="river_bandit"
        )

    def place_kessel_demo(self) -> None:
        self._park_demo_kind(unit_id="kessel-1", name="Kessel Vane", kind="kessel")

    def place_wren_demo(self) -> None:
        self._park_demo_kind(
            unit_id="wren-1", name="Wren Halloway", kind="wren", controller="ai"
        )

    def place_miller_corpse_demo(self) -> None:
        self._park_demo_kind(
            unit_id="miller-corpse-1", name="Miller", kind="miller_corpse"
        )

    def place_scavenger_dog_lean_demo(self) -> None:
        self._park_demo_kind(
            unit_id="dog-lean-1", name="Lean scavenger dog", kind="scavenger_dog_lean"
        )

    def place_scavenger_dog_brindle_demo(self) -> None:
        self._park_demo_kind(
            unit_id="dog-brindle-1",
            name="Brindle scavenger dog",
            kind="scavenger_dog_brindle",
        )

    def place_burial_skeleton_demo(self) -> None:
        self._park_demo_kind(
            unit_id="burial-skeleton-1",
            name="Burial skeleton",
            kind="burial_skeleton",
        )

    def place_hanging_lantern_demo(self) -> None:
        self._park_demo_kind(
            unit_id="lantern-1", name="Hanging lantern", kind="hanging_lantern"
        )

    def place_grain_sacks_demo(self) -> None:
        self._park_demo_kind(
            unit_id="sacks-1", name="Grain sacks", kind="grain_sacks"
        )

    def place_npc_tam_demo(self) -> None:
        self._park_demo_kind(unit_id="npc-tam-1", name="Tam Vetch", kind="npc_tam")

    def place_npc_sela_demo(self) -> None:
        self._park_demo_kind(unit_id="npc-sela-1", name="Sela Corry", kind="npc_sela")

    def place_npc_ned_demo(self) -> None:
        self._park_demo_kind(unit_id="npc-ned-1", name="Ned", kind="npc_ned")

    def place_npc_hessian_demo(self) -> None:
        self._park_demo_kind(
            unit_id="npc-hessian-1", name="The Southlander", kind="npc_hessian"
        )

    def place_zombie_demo(self) -> None:
        self._park_demo_kind(unit_id="zombie-1", name="Zombie", kind="zombie")

    def place_ghoul_demo(self) -> None:
        self._park_demo_kind(unit_id="ghoul-1", name="Ghoul", kind="ghoul")

    def place_specter_demo(self) -> None:
        self._park_demo_kind(unit_id="specter-1", name="Specter", kind="specter")

    def place_rat_swarm_demo(self) -> None:
        self._park_demo_kind(unit_id="rat-swarm-1", name="Rat swarm", kind="rat_swarm")

    def place_cultist_demo(self) -> None:
        self._park_demo_kind(unit_id="cultist-1", name="Cultist", kind="cultist")

    def place_cultist_fanatic_demo(self) -> None:
        self._park_demo_kind(
            unit_id="cultist-fanatic-1",
            name="Corrin Vale",
            kind="cultist_fanatic",
        )

    def _park_unit(
        self, unit: Unit | None, preferred: tuple[tuple[int, int], ...]
    ) -> tuple[int, int] | None:
        if unit is None:
            return None
        occupied = self._occupied(except_unit_id=unit.id)
        for dest in preferred:
            if dest not in occupied and self.grid.in_bounds(*dest):
                unit.position = Vec3(x=dest[0], y=dest[1], z=unit.position.z)
                return dest
        return None

    def _focus_hero(self, unit_id: str) -> None:
        unit = self.units.get(unit_id)
        if unit is None or unit.controller != "player":
            return
        self.selected_unit_id = unit_id
        self._disarm()
        self._recompute_reachable(unit)

    def place_fire_bolt_demo(self) -> None:
        self.place_projectile_demo()
        self.show_deployment_zone = False
        self._focus_hero("mage-1")

    def place_sacred_flame_demo(self) -> None:
        """Park a spear in cleric LOS so the column impact is visible."""
        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        spear = self.units.get("spear-1")
        if cleric is None:
            return
        self._park_unit(cleric, ((8, 12), (7, 12), (6, 12)))
        self._park_unit(
            spear,
            ((8, 8), (8, 7), (7, 8), (9, 8), (8, 9)),
        )
        self._focus_hero("cleric-1")

    def place_guiding_bolt_demo(self) -> None:
        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        spear = self.units.get("spear-1")
        if cleric is None:
            return
        self._park_unit(cleric, ((8, 12),))
        self._park_unit(spear, ((5, 8), (4, 8), (6, 7), (5, 9)))
        self._focus_hero("cleric-1")

    def place_cure_wounds_demo(self) -> None:
        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        fighter = self.units.get("fighter-1")
        if cleric is None or fighter is None:
            return
        self._park_unit(cleric, ((8, 12), (7, 12)))
        parked = self._park_unit(fighter, ((8, 11), (7, 12), (8, 13), (7, 11)))
        if parked is not None:
            fighter.hp = max(1, fighter.hp_max // 2)
        self._focus_hero("cleric-1")

    def place_bless_demo(self) -> None:
        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        fighter = self.units.get("fighter-1")
        mage = self.units.get("mage-1")
        if cleric is None:
            return
        self._park_unit(mage, ((8, 12), (8, 11)))
        self._park_unit(fighter, ((6, 12), (6, 11)))
        self._park_unit(cleric, ((7, 12), (7, 11)))
        self._focus_hero("cleric-1")

    def place_shield_of_faith_demo(self) -> None:
        self.place_bless_demo()
        cleric = self.units.get("cleric-1")
        if cleric is None:
            return
        self.apply(
            CastAction(
                unit_id="cleric-1",
                ability_id="shield_of_faith",
                target_id="cleric-1",
            )
        )
        if self._pending is not None:
            self.apply(SettleCombatAction())
        self._focus_hero("cleric-1")

    def place_sneak_preview_demo(self) -> None:
        """Park the rogue between a behind-eligible and a front goblin, Dagger armed."""
        self.show_deployment_zone = False
        rogue = self.units.get("rogue-1")
        behind = self.units.get("spear-1")
        front = self.units.get("spear-2")
        if rogue is None or behind is None or front is None:
            return
        self._park_unit(rogue, ((3, 8), (2, 8), (4, 8)))
        parked_behind = self._park_unit(behind, ((3, 7), (2, 7), (4, 7)))
        if parked_behind is not None:
            behind.facing = "N"
        parked_front = self._park_unit(front, ((3, 9), (2, 9), (4, 9)))
        if parked_front is not None:
            front.facing = "N"
        extras = (
            (1, 1),
            (2, 1),
            (3, 1),
            (4, 1),
            (5, 1),
            (1, 2),
            (2, 2),
        )
        for unit_id in ("spear-3", "club-1", "club-2", "shaman-1"):
            extra = self.units.get(unit_id)
            self._park_unit(extra, extras)
        self._focus_hero("rogue-1")
        if rogue.attack_name:
            self.armed_action_id = attack_action_id(rogue.attack_name)

    def place_hide_demo(self) -> None:
        """Rogue behind the pine; goblin north of it is hidden from the party."""
        self.show_deployment_zone = False
        pine = self.units.get("pine-tree-1")
        pine_x, pine_y = TREE_PINE_TILE
        if pine is not None:
            pine_x, pine_y = pine.position.x, pine.position.y
        goblin_tile = (pine_x, pine_y - 2)
        if goblin_tile[1] < 0:
            goblin_tile = (pine_x, pine_y + 2)
        self.units = {
            uid: unit
            for uid, unit in self.units.items()
            if unit.controller != "ai" or uid == "spear-1"
        }
        spear = self.units.get("spear-1")
        if spear is not None:
            spear.position = Vec3(x=goblin_tile[0], y=goblin_tile[1], z=0)
            spear.facing = "S"
            apply_hide_success(spear, 1)
        column = [
            (pine_x, pine_y + 1),
            (pine_x, pine_y + 2),
            (pine_x, pine_y + 3),
            (pine_x, pine_y + 4),
        ]
        heroes = [unit for unit in self.units.values() if unit.controller == "player"]
        occupied = {
            (unit.position.x, unit.position.y)
            for unit in self.units.values()
            if unit.controller == "scenery"
        }
        dests = [
            tile
            for tile in column
            if self.grid.in_bounds(*tile) and tile not in occupied
        ]
        for hero, dest in zip(heroes, dests):
            hero.position = Vec3(x=dest[0], y=dest[1], z=0)
            hero.facing = "N"
        self._notice_hidden_units()
        self._focus_hero("rogue-1")

    def place_guidance_demo(self) -> None:
        """Cleric adjacent to the rogue behind the pine so Guidance then Hide works."""
        self.place_hide_demo()
        rogue = self.units.get("rogue-1")
        cleric = self.units.get("cleric-1")
        if rogue is not None and cleric is not None:
            dests = (
                (rogue.position.x, rogue.position.y + 1),
                (rogue.position.x - 1, rogue.position.y),
                (rogue.position.x + 1, rogue.position.y),
            )
            self._park_unit(cleric, dests)
            cleric.facing = "N"
        self._focus_hero("cleric-1")

    def place_thaumaturgy_demo(self) -> None:
        self.show_deployment_zone = False
        self._focus_hero("cleric-1")

    def _spawn_kit_demo(self, kit: str) -> Unit | None:
        """Park a temp hero. Sprite reuses a party kind; class_kit is the L1 kit."""
        specs: dict[str, tuple[UnitKind, str, str]] = {
            "paladin": ("fighter", "paladin-1", "Paladin"),
            "sorcerer": ("mage", "sorcerer-1", "Sorcerer"),
            "bard": ("elf_rogue", "bard-1", "Bard"),
            "druid": ("cleric", "druid-1", "Druid"),
            "ranger": ("ranger", "ranger-1", "Ranger"),
        }
        spec = specs.get(kit)
        if spec is None:
            return None
        kind, unit_id, name = spec
        existing = self.units.get(unit_id)
        if existing is not None:
            return existing
        hero = _hero(unit_id, name, kind, (4, 12), "N", class_kit=kit)
        occupied = self._occupied()
        for dest in ((4, 12), (3, 12), (5, 11), (3, 11), (2, 12), (4, 11)):
            if dest not in occupied and self.grid.in_bounds(*dest):
                hero.position = Vec3(x=dest[0], y=dest[1], z=0)
                break
        self.units[hero.id] = hero
        return hero

    def place_elf_mage_demo(self) -> None:
        """Preview commissioned elf caster art beside the live mage with an existing kit."""
        self._place_hero_art_demo("elf-mage-1", "Elven Mage", "elf_mage", "wizard")

    def place_human_female_cleric_demo(self) -> None:
        # Compare both sprites away from the party cluster and oak canopy.
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo(
            "human-cleric-1", "Human Cleric", "human_female_cleric", "cleric",
        )

    def place_human_male_fighter_two_handed_sword_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo(
            "greatsword-fighter-1", "Greatsword Fighter",
            "human_male_fighter_two_handed_sword", "fighter",
        )

    def place_dwarf_paladin_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo(
            "dwarf-paladin-1", "Dwarf Paladin", "dwarf_paladin", "paladin",
        )

    def place_monk_art_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo("monk-1", "Monk", "monk", "monk", use_default_build=True)

    def place_bard_art_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo("bard-1", "Bard", "bard", "bard", use_default_build=True)

    def place_sorcerer_art_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo("sorcerer-1", "Sorcerer", "sorcerer", "sorcerer", use_default_build=True)

    def place_woodland_druid_demo(self) -> None:
        self._park_unit(self.units.get("mage-1"), ((5, 9), (3, 9), (5, 8)))
        self._place_hero_art_demo(
            "woodland-druid-1", "Woodland Druid", "woodland_druid", "druid",
        )

    def _place_hero_art_demo(
        self, unit_id: str, name: str, kind: UnitKind, class_kit: str, *, use_default_build: bool = False,
    ) -> None:
        mage = self.units.get("mage-1")
        if mage is None:
            return
        x, y = mage.position.x, mage.position.y
        occupied = self._occupied(except_unit_id=unit_id)
        candidates = ((x - 1, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y),
                      (x, y - 1), (x - 1, y + 1), (x + 1, y + 1), (x, y + 1))
        dest = next((p for p in candidates if self.grid.is_walkable(*p, occupied)), None)
        if dest is None:
            return
        if use_default_build:
            from models import CharacterDraft
            from srd.character import finalize_character, unit_from_character

            draft = CharacterDraft(name=name, species_id="human", class_id=class_kit, background_id="soldier")
            hero = unit_from_character(finalize_character(draft, character_id=unit_id), dest, "S")
        else:
            hero = _hero(unit_id, name, kind, dest, "S", class_kit=class_kit)
        self.units[hero.id] = hero
        mage.facing = "S"
        self.show_deployment_zone = False
        self._focus_hero(hero.id)

    def place_ranger_demo(self) -> None:
        """Preview ranger art beside the current mage, using the existing class kit."""
        hero = self._spawn_kit_demo("ranger")
        mage = self.units.get("mage-1")
        if hero is None or mage is None:
            return
        x, y = mage.position.x, mage.position.y
        self._park_unit(hero, ((x - 1, y - 1), (x + 1, y - 1), (x - 1, y), (x + 1, y)))
        hero.facing = "S"
        mage.facing = "S"
        self.show_deployment_zone = False
        self._focus_hero(hero.id)

    def place_second_wind_demo(self) -> None:
        self.show_deployment_zone = False
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.hp = max(1, fighter.hp_max // 2)
        self._focus_hero("fighter-1")

    def place_dodge_demo(self) -> None:
        self.show_deployment_zone = False
        # Move spear-1 adjacent to fighter-1 so spear-1 attacks the dodging fighter
        fighter = self.units.get("fighter-1")
        spear = self.units.get("spear-1")
        if fighter is not None and spear is not None:
            spear.position = Vec3(
                x=fighter.position.x,
                y=fighter.position.y - 1,
                z=spear.position.z,
            )
            spear.facing = "S"
            fighter.facing = "N"
            # Remove any scenery that might have spawned on that tile
            self.units = {
                uid: u
                for uid, u in self.units.items()
                if uid == "spear-1"
                or not (
                    u.position.x == spear.position.x
                    and u.position.y == spear.position.y
                )
            }
        self._focus_hero("fighter-1")

    def place_action_surge_demo(self) -> None:
        from adventure.progression import apply_class_level

        self.show_deployment_zone = False
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            apply_class_level(fighter, 2)
            fighter.action_available = False
        self._focus_hero("fighter-1")

    def place_cunning_action_demo(self) -> None:
        from adventure.progression import apply_class_level

        self.show_deployment_zone = False
        rogue = self.units.get("rogue-1")
        if rogue is not None:
            apply_class_level(rogue, 2)
        self._focus_hero("rogue-1")

    def place_potion_healing_demo(self) -> None:
        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            cleric.hp = max(1, cleric.hp_max // 2)
            if "potion_healing" not in cleric.granted_abilities:
                cleric.granted_abilities = [*cleric.granted_abilities, "potion_healing"]
            cleric.feature_uses["potion_healing"] = 1
        self._focus_hero("cleric-1")

    def place_wand_magic_missiles_demo(self) -> None:
        self.place_fire_bolt_demo()
        mage = self.units.get("mage-1")
        if mage is not None:
            if "wand_magic_missiles" not in mage.granted_abilities:
                mage.granted_abilities = [*mage.granted_abilities, "wand_magic_missiles"]
            mage.feature_uses["wand_charges"] = 7
            self._focus_hero(mage.id)

    def place_magic_missile_demo(self) -> None:
        self.place_fire_bolt_demo()

    def place_mage_armor_demo(self) -> None:
        self.show_deployment_zone = False
        self._focus_hero("mage-1")

    def place_innate_sorcery_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("sorcerer")
        if hero is not None:
            self._focus_hero(hero.id)

    def place_sorcerous_burst_demo(self) -> None:
        self.place_innate_sorcery_demo()
        spear = self.units.get("spear-1")
        self._park_unit(spear, ((5, 10), (4, 10), (6, 10)))

    def place_shocking_grasp_demo(self) -> None:
        self.place_innate_sorcery_demo()
        hero = self.units.get("sorcerer-1")
        spear = self.units.get("spear-1")
        if hero is not None:
            self._park_unit(hero, ((5, 12), (4, 12)))
        self._park_unit(spear, ((5, 11), (4, 11), (6, 11)))

    def place_lay_on_hands_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("paladin")
        if hero is not None:
            hero.hp = max(1, hero.hp_max // 2)
            self._focus_hero(hero.id)

    def place_heroism_demo(self) -> None:
        self.place_lay_on_hands_demo()

    def place_searing_smite_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("paladin")
        spear = self.units.get("spear-1")
        if hero is not None:
            self._park_unit(hero, ((5, 12), (4, 12)))
            self._focus_hero(hero.id)
        self._park_unit(spear, ((5, 11), (4, 11)))

    def place_hunters_mark_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("ranger")
        spear = self.units.get("spear-1")
        self._park_unit(spear, ((5, 10), (4, 9), (6, 10)))
        if hero is not None:
            self._focus_hero(hero.id)

    def place_vicious_mockery_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("bard")
        spear = self.units.get("spear-1")
        self._park_unit(spear, ((5, 10), (4, 10)))
        if hero is not None:
            self._focus_hero(hero.id)

    def place_healing_word_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("bard")
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.hp = max(1, fighter.hp_max // 2)
        if hero is not None:
            self._focus_hero(hero.id)

    def place_bardic_inspiration_demo(self) -> None:
        self.place_healing_word_demo()

    def place_produce_flame_demo(self) -> None:
        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("druid")
        if hero is not None:
            self._focus_hero(hero.id)

    def place_hurl_flame_demo(self) -> None:
        self.place_produce_flame_demo()
        hero = self.units.get("druid-1")
        if hero is not None:
            hero.conditions.append("produce_flame")
            hero.timed_conditions["produce_flame"] = 100
        spear = self.units.get("spear-1")
        self._park_unit(spear, ((5, 10), (4, 10)))

    def place_l2_cleric_demo(self) -> None:
        from adventure.progression import apply_class_level
        from combat import apply_kind_stats

        self.show_deployment_zone = False
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            apply_class_level(cleric, 2)
            self._focus_hero(cleric.id)
            dest = (cleric.position.x, max(0, cleric.position.y - 2))
            if "skeleton-1" not in self.units:
                skeleton = apply_kind_stats(
                    Unit(
                        id="skeleton-1",
                        name="Skeleton",
                        kind="skeleton",
                        controller="ai",
                        position=Vec3(x=dest[0], y=dest[1], z=0),
                        facing="S",
                    )
                )
                self.units[skeleton.id] = skeleton

    def place_l2_wizard_demo(self) -> None:
        from adventure.progression import apply_class_level

        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is not None:
            apply_class_level(mage, 2)
            self._focus_hero(mage.id)

    def place_l3_wizard_demo(self) -> None:
        from adventure.progression import apply_class_level

        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is not None:
            apply_class_level(mage, 3)
            self._focus_hero(mage.id)

    def place_wild_shape_demo(self) -> None:
        from adventure.progression import apply_class_level
        from srd.abilities import get_ability

        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("druid")
        if hero is not None:
            apply_class_level(hero, 2)
            self._focus_hero(hero.id)
            self._resolve_wild_shape(hero, get_ability("wild_shape"))
            self._pending = None
            self._playback_queue = []

    def place_oa_demo(self) -> None:
        self.place_dodge_demo()

    def place_wild_shape_roster_demo(self) -> None:
        from adventure.progression import apply_class_level
        from srd.wild_shape import eligible_forms

        hero = self._spawn_kit_demo("druid")
        if hero is None:
            return
        apply_class_level(hero, 4)
        hero.wild_shape_forms = [form.id for form in eligible_forms(hero.class_level)]
        if (mage := self.units.get("mage-1")) is not None:
            x, y = mage.position.x, mage.position.y
            self._park_unit(hero, ((x - 1, y - 1), (x + 1, y - 1), (x, y - 1)))
            mage.facing = "S"
        hero.facing = "S"
        self.show_deployment_zone = False
        self._focus_hero(hero.id)

    def place_turn_undead_demo(self) -> None:
        self.place_l2_cleric_demo()

    def place_divine_smite_demo(self) -> None:
        from adventure.progression import apply_class_level

        self.show_deployment_zone = False
        hero = self._spawn_kit_demo("paladin")
        if hero is not None:
            apply_class_level(hero, 2)
            self._focus_hero(hero.id)

    def place_wave_d2_demo(self) -> None:
        """Diagnostic arena for Druid C1 (Land's Aid, Wild Companion) & Wave D2 spells."""
        from adventure.progression import apply_class_level
        from srd.wave_d2 import make_familiar_owl_unit, make_unseen_servant_unit

        self.show_deployment_zone = False
        druid = self._spawn_kit_demo("druid")
        # Keep the inspection pocket clear of random sandbox trees/boulders so
        # heroes, Owl familiar, Unseen Servant, and a nearby goblin are unobstructed.
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 10
            and 8 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)
        if druid is not None:
            apply_class_level(druid, 3)
            for aid in ("lands_aid", "wild_companion", "goodberry"):
                if aid not in druid.granted_abilities:
                    druid.granted_abilities.append(aid)
            druid.feature_uses["goodberries"] = 10
        mage = self.units.get("mage-1")
        if mage is not None:
            apply_class_level(mage, 3)
            for aid in ("feather_fall", "find_familiar", "unseen_servant", "shocking_grasp"):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
            mage.familiar_state = {
                "active": True,
                "dismissed": False,
                "form": "owl",
                "creature_type": "fey",
                "source": "find_familiar",
                "expires_on_long_rest": False,
            }
            occupied = self._occupied()
            for dx, dy in ((1, -1), (0, -1), (2, -1), (1, -2), (-1, -2), (0, -2)):
                tx, ty = mage.position.x + dx, mage.position.y + dy
                if (tx, ty) not in occupied and self.grid.is_walkable(tx, ty, occupied):
                    owl = make_familiar_owl_unit(mage, (tx, ty), creature_type="fey")
                    self.units[owl.id] = owl
                    occupied.add((tx, ty))
                    break
            for dx, dy in ((-1, -1), (-2, -1), (-1, 0), (-2, 0), (0, -2)):
                tx, ty = mage.position.x + dx, mage.position.y + dy
                if (tx, ty) not in occupied and self.grid.is_walkable(tx, ty, occupied):
                    srv = make_unseen_servant_unit(mage, (tx, ty))
                    self.units[srv.id] = srv
                    occupied.add((tx, ty))
                    break
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.hp = max(1, fighter.hp_max - 8)
            # Bring one goblin close enough for a single Land's Aid 10-ft Sphere
            # to demonstrate both enemy damage and injured-ally healing.
            goblin = next((u for u in self.units.values() if u.controller == "ai"), None)
            if goblin is not None:
                occ = self._occupied()
                occ.discard((goblin.position.x, goblin.position.y))
                for gx, gy in ((6, 10), (7, 10), (5, 10)):
                    if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                        goblin.position = Vec3(x=gx, y=gy, z=0)
                        break
        if druid is not None:
            self._focus_hero(druid.id)

    def place_c5_demo(self) -> None:
        """Level 5 showcase arena (`?check=c5`) for C5 spells, features, and 3D VFX."""
        from adventure.progression import apply_class_level
        self.show_deployment_zone = False
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 11
            and 6 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            cleric.class_kit, cleric.subclass = "cleric", "life_domain"
            apply_class_level(cleric, 5)
            for aid in (
                "spirit_guardians", "beacon_of_hope", "dispel_magic", "daylight",
                "bestow_curse", "protection_from_energy", "mass_healing_word", "revivify",
            ):
                if aid not in cleric.granted_abilities:
                    cleric.granted_abilities.append(aid)
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.class_kit, mage.subclass = "wizard", "evoker"
            apply_class_level(mage, 5)
            for aid in (
                "fireball", "lightning_bolt", "haste", "counterspell",
                "hypnotic_pattern", "slow", "sleet_storm", "stinking_cloud",
                "vampiric_touch", "dispel_magic", "fly", "fear",
            ):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.class_kit, fighter.subclass = "paladin", "devotion"
            apply_class_level(fighter, 5)
            for aid in ("find_steed", "aid", "zone_of_truth", "divine_smite"):
                if aid not in fighter.granted_abilities:
                    fighter.granted_abilities.append(aid)
        rogue = self.units.get("rogue-1")
        if rogue is not None:
            rogue.class_kit, rogue.subclass = "druid", "circle_of_the_land"
            apply_class_level(rogue, 5)
            for aid in ("call_lightning", "sleet_storm", "wild_resurgence_shape", "wild_resurgence_slot", "lands_aid"):
                if aid not in rogue.granted_abilities:
                    rogue.granted_abilities.append(aid)
        # Position two goblins within easy tactical range for Spirit Guardians & Lightning Bolt.
        enemies = [u for u in self.units.values() if u.controller == "ai"][:3]
        targets_xy = [(7, 9), (7, 7), (9, 8)]
        occ = self._occupied()
        for enemy, (gx, gy) in zip(enemies, targets_xy):
            occ.discard((enemy.position.x, enemy.position.y))
            if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                enemy.position = Vec3(x=gx, y=gy, z=0)
                occ.add((gx, gy))
        if cleric is not None:
            self._focus_hero(cleric.id)

    def place_c5_high_demo(self) -> None:
        """Level 12 showcase arena (`?check=c5_high`) for L3 remaining, L4–L6 spells, and L6–L12 class features."""
        from adventure.progression import apply_class_level
        self.show_deployment_zone = False
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 11
            and 6 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.class_kit, mage.subclass = "wizard", "evoker"
            apply_class_level(mage, 12)
            mage.advancement_feats = {"4": "ability_score_improvement", "8": "alert", "12": "ability_score_improvement"}
            mage.level_four_feat = "ability_score_improvement"
            for aid in (
                "chain_lightning", "disintegrate", "wall_of_fire", "wall_of_force",
                "cloudkill", "globe_of_invulnerability", "black_tentacles", "ice_storm",
                "blink", "dimension_door", "sunbeam", "eyebite", "counterspell", "major_image",
                "magic_circle", "animate_dead", "freezing_sphere", "fireball",
            ):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            cleric.class_kit, cleric.subclass = "cleric", "life_domain"
            apply_class_level(cleric, 12)
            cleric.advancement_feats = {"4": "ability_score_improvement", "8": "skilled", "12": "ability_score_improvement"}
            cleric.level_four_feat = "ability_score_improvement"
            cleric.level_choices = {"blessed_strikes": "divine_strike"}
            for aid in (
                "aura_of_life", "death_ward", "greater_restoration", "mass_cure_wounds",
                "heal", "harm", "blade_barrier", "flame_strike", "guardian_of_faith",
                "insect_plague", "spirit_guardians", "remove_curse", "divine_intervention", "revivify",
            ):
                if aid not in cleric.granted_abilities:
                    cleric.granted_abilities.append(aid)
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.class_kit, fighter.subclass = "paladin", "devotion"
            apply_class_level(fighter, 12)
            fighter.advancement_feats = {"4": "ability_score_improvement", "8": "savage_attacker", "12": "ability_score_improvement"}
            fighter.level_four_feat = "ability_score_improvement"
            for aid in (
                "abjure_foes", "find_steed", "banishment", "dispel_evil_and_good",
                "beacon_of_hope", "dispel_magic", "divine_smite", "lay_on_hands",
            ):
                if aid not in fighter.granted_abilities:
                    fighter.granted_abilities.append(aid)
        rogue = self.units.get("rogue-1")
        if rogue is not None:
            rogue.class_kit, rogue.subclass = "druid", "circle_of_the_land"
            apply_class_level(rogue, 12)
            rogue.advancement_feats = {"4": "ability_score_improvement", "8": "alert", "12": "ability_score_improvement"}
            rogue.level_four_feat = "ability_score_improvement"
            rogue.level_choices = {"elemental_fury": "potent_spellcasting"}
            for aid in (
                "conjure_animals", "wind_wall", "plant_growth", "ice_storm",
                "cone_of_cold", "polymorph", "wall_of_stone", "wall_of_thorns", "sunbeam",
                "natural_recovery_cast", "wild_resurgence_shape", "wild_shape",
            ):
                if aid not in rogue.granted_abilities:
                    rogue.granted_abilities.append(aid)
        enemies = [u for u in self.units.values() if u.controller == "ai"][:4]
        targets_xy = [(7, 8), (9, 8), (6, 7), (8, 6)]
        occ = self._occupied()
        for enemy, (gx, gy) in zip(enemies, targets_xy):
            enemy.hp = enemy.hp_max = max(enemy.hp_max, 60)
            occ.discard((enemy.position.x, enemy.position.y))
            if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                enemy.position = Vec3(x=gx, y=gy, z=0)
                occ.add((gx, gy))
        if mage is not None:
            self._focus_hero(mage.id)

    def place_c5_expanded_demo(self) -> None:
        """Level 12 showcase arena (`?check=c5_expanded`) for Monk, Warlock, Species traits, and Spell Scrolls."""
        from adventure.progression import apply_class_level
        from srd.c5_monk import apply_monk_martial_arts_to_unit, monk_granted_abilities, recover_monk_long_rest
        from srd.c5_scrolls import set_unit_scrolls
        from srd.c5_species import recover_species_long_rest, sync_species_traits
        from srd.c5_warlock import recover_warlock_long_rest, set_warlock_invocations, sync_warlock_traits
        self.show_deployment_zone = False
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 11
            and 6 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)

        # 1. Kael — Red Dragonborn Level 12 Monk (Warrior of the Open Hand)
        monk = self.units.get("rogue-1")
        if monk is not None:
            monk.name = "Kael (Monk)"
            monk.class_kit, monk.subclass = "monk", "warrior_of_the_open_hand"
            monk.armor_category = "none"
            monk.dexterity = 20
            monk.wisdom = 18
            monk.constitution = 16
            monk.level_choices = {"species_id": "dragonborn", "species_lineage": "red"}
            monk.granted_abilities = []
            apply_class_level(monk, 12)
            monk.granted_abilities = list(dict.fromkeys([*monk.granted_abilities, *monk_granted_abilities(12, "warrior_of_the_open_hand")]))
            sync_species_traits(monk, initialize_uses=True)
            apply_monk_martial_arts_to_unit(monk)
            recover_monk_long_rest(monk)
            recover_species_long_rest(monk)
            monk.hp = max(1, monk.hp_max - 14)  # slightly injured so Wholeness of Body is ready!

        # 2. Vesper — Infernal Tiefling Level 12 Warlock (Fiend Patron)
        warlock = self.units.get("cleric-1")
        if warlock is not None:
            warlock.name = "Vesper (Warlock)"
            warlock.class_kit, warlock.subclass = "warlock", "fiend_patron"
            warlock.divine_order = ""
            warlock.charisma = 20
            warlock.constitution = 16
            warlock.dexterity = 16
            warlock.spellcasting_ability = "charisma"
            warlock.level_choices = {
                "species_id": "tiefling",
                "species_lineage": "infernal",
                "species_spell_ability": "charisma",
                "mystic_arcanum_6": "eyebite",
                "fiendish_resilience": "cold",
            }
            set_warlock_invocations(
                warlock,
                [
                    "pact_of_the_blade", "agonizing_blast", "repelling_blast", "devils_sight",
                    "thirsting_blade", "eldritch_smite", "lifedrinker", "devouring_blade",
                ],
            )
            warlock.granted_abilities = [
                "eldritch_blast", "hex", "hellish_rebuke", "phantasmal_force",
                "fireball", "wall_of_fire", "hold_monster", "geas", "eyebite",
            ]
            apply_class_level(warlock, 12)
            sync_warlock_traits(warlock)
            sync_species_traits(warlock, initialize_uses=True)
            recover_warlock_long_rest(warlock)
            recover_species_long_rest(warlock)

        # 3. Bryn — Stone Goliath Level 12 Fighter (Champion)
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.name = "Bryn (Goliath)"
            fighter.class_kit, fighter.subclass = "fighter", "champion"
            fighter.strength = 20
            fighter.constitution = 18
            fighter.level_choices = {"species_id": "goliath", "species_lineage": "stone"}
            apply_class_level(fighter, 12)
            sync_species_traits(fighter, initialize_uses=True)
            recover_species_long_rest(fighter)

        # 4. Lyra — High Elf Level 12 Wizard (Evoker) carrying Spell Scrolls!
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.name = "Lyra (Scrolls)"
            mage.class_kit, mage.subclass = "wizard", "evoker"
            mage.intelligence = 20
            mage.level_choices = {
                "species_id": "elf",
                "species_lineage": "high_elf",
                "species_spell_ability": "intelligence",
            }
            apply_class_level(mage, 12)
            for aid in ("phantasmal_force", "fireball", "cone_of_cold", "chain_lightning", "misty_step", "cast_scroll"):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
            set_unit_scrolls(mage, {"cone_of_cold": 2, "chain_lightning": 1, "fireball": 1})
            sync_species_traits(mage, initialize_uses=True)
            recover_species_long_rest(mage)

        # Position Kael at (7, 11) right beside an enemy at (7, 10) for immediate Flurry/Breath testing,
        # and three additional enemies at (7, 8), (9, 9), (5, 9) for Eldritch Blast / Cone of Cold / Scroll tests.
        if monk is not None:
            monk.position = Vec3(x=7, y=11, z=0)
        enemies = [u for u in self.units.values() if u.controller == "ai"][:4]
        targets_xy = [(7, 10), (7, 8), (9, 9), (5, 9)]
        occ = self._occupied()
        for enemy, (gx, gy) in zip(enemies, targets_xy):
            enemy.hp = enemy.hp_max = max(enemy.hp_max, 70)
            occ.discard((enemy.position.x, enemy.position.y))
            if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                enemy.position = Vec3(x=gx, y=gy, z=0)
                occ.add((gx, gy))
        if monk is not None:
            self._focus_hero(monk.id)

    def _place_ostrobard_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 2,
    ) -> None:
        from srd.creatures_ostrobard import apply_ostrobard_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 4:
            # Clear nearby scenery so a Gargantuan 4x4 Roc stands cleanly beside the mage.
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_ostrobard_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_centaur_trooper_demo(self) -> None:
        """Blackmarsh Ostrobard (1103) Centaur Trooper 2x2 battle-map & pose check (SRD 5.2 p. 269)."""
        from srd.creatures_ostrobard import CENTAUR_TROOPER
        self._place_ostrobard_creature_demo(
            unit_id="centaur-trooper-1",
            name="Centaur Trooper",
            kind="centaur_trooper",
            block=CENTAUR_TROOPER,
            footprint=2,
        )

    def place_hippogriff_demo(self) -> None:
        """Blackmarsh Ostrobard (1503) Hippogriff 2x2 battle-map & pose check (SRD 5.2 p. 295)."""
        from srd.creatures_ostrobard import HIPPOGRIFF
        self._place_ostrobard_creature_demo(
            unit_id="hippogriff-1",
            name="Hippogriff",
            kind="hippogriff",
            block=HIPPOGRIFF,
            footprint=2,
        )

    def place_griffon_demo(self) -> None:
        """Blackmarsh Ostrobard (1302) Griffon 2x2 battle-map & pose check (SRD 5.2 p. 292)."""
        from srd.creatures_ostrobard import GRIFFON
        self._place_ostrobard_creature_demo(
            unit_id="griffon-1",
            name="Griffon",
            kind="griffon",
            block=GRIFFON,
            footprint=2,
        )

    def place_roc_demo(self) -> None:
        """Blackmarsh Ostrobard (1706) Gargantuan 4x4 Roc battle-map & pose check (SRD 5.2 p. 317)."""
        from srd.creatures_ostrobard import ROC
        self._place_ostrobard_creature_demo(
            unit_id="roc-1",
            name="Roc",
            kind="roc",
            block=ROC,
            footprint=4,
        )

    def _place_dragon_mountain_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 2,
    ) -> None:
        from srd.creatures_dragon_mountain import apply_dragon_mountain_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_dragon_mountain_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_red_dragon_demo(self) -> None:
        """Blackmarsh Dragon Mountain (2105) Red Dragon 2x2 battle-map & pose check (SRD 5.2 p. 315)."""
        from srd.creatures_dragon_mountain import YOUNG_RED_DRAGON
        self._place_dragon_mountain_creature_demo(
            unit_id="red-dragon-1",
            name="Red Dragon",
            kind="red_dragon",
            block=YOUNG_RED_DRAGON,
            footprint=2,
        )

    def place_wyvern_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1902/1309) Wyvern 2x2 battle-map & pose check (SRD 5.2 p. 340)."""
        from srd.creatures_dragon_mountain import WYVERN
        self._place_dragon_mountain_creature_demo(
            unit_id="wyvern-1",
            name="Wyvern",
            kind="wyvern",
            block=WYVERN,
            footprint=2,
        )

    def place_chimera_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1309) Chimera 2x2 battle-map & pose check (SRD 5.2 p. 270)."""
        from srd.creatures_dragon_mountain import CHIMERA
        self._place_dragon_mountain_creature_demo(
            unit_id="chimera-1",
            name="Chimera",
            kind="chimera",
            block=CHIMERA,
            footprint=2,
        )

    def place_manticore_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1902/1309) Manticore 2x2 battle-map & pose check (SRD 5.2 p. 303)."""
        from srd.creatures_dragon_mountain import MANTICORE
        self._place_dragon_mountain_creature_demo(
            unit_id="manticore-1",
            name="Manticore",
            kind="manticore",
            block=MANTICORE,
            footprint=2,
        )

    def place_gargoyle_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1309) Gargoyle battle-map & pose check (SRD 5.2 p. 283)."""
        from srd.creatures_dragon_mountain import GARGOYLE
        self._place_dragon_mountain_creature_demo(
            unit_id="gargoyle-1",
            name="Gargoyle",
            kind="gargoyle",
            block=GARGOYLE,
            footprint=1,
        )

    def place_wizard_of_the_isle_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1309) Wizard of the Isle battle-map & pose check (SRD 5.2 p. 302)."""
        from srd.creatures_dragon_mountain import WIZARD_OF_THE_ISLE
        self._place_dragon_mountain_creature_demo(
            unit_id="wizard-of-the-isle-1",
            name="Wizard of the Isle",
            kind="wizard_of_the_isle",
            block=WIZARD_OF_THE_ISLE,
            footprint=1,
        )

    def place_cee_three_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1309) Cee-Three 2x2 Shield Guardian demo (SRD 5.2 p. 320)."""
        from srd.creatures_dragon_mountain import CEE_THREE
        self._place_dragon_mountain_creature_demo(
            unit_id="cee-three-1",
            name="Cee-Three",
            kind="cee_three",
            block=CEE_THREE,
            footprint=2,
        )

    def place_naomi_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1307) Sorceress Naomi battle-map & pose check."""
        from srd.creatures_dragon_mountain import NAOMI_SORCERESS
        self._place_dragon_mountain_creature_demo(
            unit_id="naomi-1",
            name="Sorceress Naomi",
            kind="naomi",
            block=NAOMI_SORCERESS,
            footprint=1,
        )

    def place_dryad_demo(self) -> None:
        """Blackmarsh Dragon Mountain (1307) Dryad battle-map & pose check (SRD 5.2 p. 279)."""
        from srd.creatures_dragon_mountain import DRYAD
        self._place_dragon_mountain_creature_demo(
            unit_id="dryad-1",
            name="Grove Dryad",
            kind="dryad",
            block=DRYAD,
            footprint=1,
        )

    def _place_western_wilds_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 1,
    ) -> None:
        from srd.creatures_western_wilds import apply_western_wilds_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_western_wilds_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_black_dragon_demo(self) -> None:
        """Blackmarsh Western Wilds (0214) Black Dragon 2x2 battle-map & pose check (SRD 5.2 p. 261)."""
        from srd.creatures_western_wilds import YOUNG_BLACK_DRAGON
        self._place_western_wilds_creature_demo(
            unit_id="black-dragon-1",
            name="Black Dragon",
            kind="black_dragon",
            block=YOUNG_BLACK_DRAGON,
            footprint=2,
        )

    def place_earth_elemental_demo(self) -> None:
        """Blackmarsh Western Wilds (0105) Earth Elemental 2x2 battle-map & pose check (SRD 5.2 p. 279)."""
        from srd.creatures_western_wilds import EARTH_ELEMENTAL
        self._place_western_wilds_creature_demo(
            unit_id="earth-elemental-1",
            name="Earth Elemental",
            kind="earth_elemental",
            block=EARTH_ELEMENTAL,
            footprint=2,
        )

    def place_hobgoblin_warlord_demo(self) -> None:
        """Blackmarsh Western Wilds (0211) King Graptar battle-map & pose check (SRD 5.2 pp. 295-296)."""
        from srd.creatures_western_wilds import KING_GRAPTAR
        self._place_western_wilds_creature_demo(
            unit_id="hobgoblin-warlord-1",
            name="King Graptar",
            kind="hobgoblin_warlord",
            block=KING_GRAPTAR,
            footprint=1,
        )

    def place_kobold_warrior_demo(self) -> None:
        """Blackmarsh Western Wilds (0413) High Chief Cruk / Kobold Warrior demo (SRD 5.2 p. 299)."""
        from srd.creatures_western_wilds import HIGH_CHIEF_CRUK
        self._place_western_wilds_creature_demo(
            unit_id="kobold-warrior-1",
            name="High Chief Cruk",
            kind="kobold_warrior",
            block=HIGH_CHIEF_CRUK,
            footprint=1,
        )

    def place_nixie_demo(self) -> None:
        """Blackmarsh Western Wilds (0415) Nixie Sister battle-map & pose check."""
        from srd.creatures_western_wilds import NIXIE_SISTER
        self._place_western_wilds_creature_demo(
            unit_id="nixie-1",
            name="Nixie Sister",
            kind="nixie",
            block=NIXIE_SISTER,
            footprint=1,
        )

    def place_lake_king_demo(self) -> None:
        """Blackmarsh Western Wilds (0515) Lake King battle-map & pose check."""
        from srd.creatures_western_wilds import LAKE_KING
        self._place_western_wilds_creature_demo(
            unit_id="lake-king-1",
            name="The Lake King",
            kind="lake_king",
            block=LAKE_KING,
            footprint=1,
        )

    def place_giant_boar_demo(self) -> None:
        """Blackmarsh Western Wilds (0318) Giant Boar 2x2 battle-map & pose check (SRD 5.2 p. 346)."""
        from srd.creatures_western_wilds import GIANT_BOAR
        self._place_western_wilds_creature_demo(
            unit_id="giant-boar-1",
            name="Giant Boar",
            kind="giant_boar",
            block=GIANT_BOAR,
            footprint=2,
        )

    def _place_southern_frontier_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 1,
    ) -> None:
        from srd.creatures_southern_frontier import apply_southern_frontier_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_southern_frontier_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_hill_giant_demo(self) -> None:
        """Blackmarsh Southern Frontier (1217) Huge 3x3 Hill Giant battle-map & pose check (SRD 5.2 p. 295)."""
        from srd.creatures_southern_frontier import HILL_GIANT
        self._place_southern_frontier_creature_demo(
            unit_id="hill-giant-1",
            name="Westwall Hill Giant",
            kind="hill_giant",
            block=HILL_GIANT,
            footprint=3,
        )

    def place_weretiger_demo(self) -> None:
        """Blackmarsh Southern Frontier (1709) Large 2x2 Hybrid Weretiger battle-map & pose check (SRD 5.2 p. 336)."""
        from srd.creatures_southern_frontier import WERETIGER
        self._place_southern_frontier_creature_demo(
            unit_id="weretiger-1",
            name="Tave Marsh Weretiger",
            kind="weretiger",
            block=WERETIGER,
            footprint=2,
        )

    def place_shelleater_chief_demo(self) -> None:
        """Blackmarsh Southern Frontier (1609) Shelleater Kobold Clan Chief battle-map & pose check."""
        from srd.creatures_southern_frontier import SHELLEATER_CHIEF
        self._place_southern_frontier_creature_demo(
            unit_id="shelleater-chief-1",
            name="Chief Skrak Oysterfang",
            kind="shelleater_chief",
            block=SHELLEATER_CHIEF,
            footprint=1,
        )

    def _place_greywoods_shire_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 1,
    ) -> None:
        from srd.creatures_greywoods_shire import apply_greywoods_shire_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_greywoods_shire_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_fire_elemental_demo(self) -> None:
        """Blackmarsh Greywoods (0605) Large 2x2 Fire Elemental battle-map & pose check (SRD 5.2 pp. 281–282)."""
        from srd.creatures_greywoods_shire import FIRE_ELEMENTAL
        self._place_greywoods_shire_creature_demo(
            unit_id="fire-elemental-1",
            name="Breach Fire Elemental",
            kind="fire_elemental",
            block=FIRE_ELEMENTAL,
            footprint=2,
        )

    def place_giant_constrictor_snake_demo(self) -> None:
        """Blackmarsh Rednut River (0302) Huge 3x3 Giant Constrictor Snake battle-map & pose check (SRD 5.2 p. 347)."""
        from srd.creatures_greywoods_shire import GIANT_CONSTRICTOR_SNAKE
        self._place_greywoods_shire_creature_demo(
            unit_id="giant-constrictor-snake-1",
            name="Rednut Giant Constrictor",
            kind="giant_constrictor_snake",
            block=GIANT_CONSTRICTOR_SNAKE,
            footprint=3,
        )

    def place_salamander_demo(self) -> None:
        """Blackmarsh Greywoods (0605) Large 2x2 Salamander battle-map & pose check (SRD 5.2 p. 318)."""
        from srd.creatures_greywoods_shire import SALAMANDER
        self._place_greywoods_shire_creature_demo(
            unit_id="salamander-1",
            name="Planar Salamander",
            kind="salamander",
            block=SALAMANDER,
            footprint=2,
        )

    def _place_northeast_wilds_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 1,
    ) -> None:
        from srd.creatures_northeast_wilds import apply_northeast_wilds_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_northeast_wilds_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_pixie_sprite_demo(self) -> None:
        """Blackmarsh Pixie Village (2203) Tiny Fey Sprite battle-map & pose check (SRD 5.2 p. 326)."""
        from srd.creatures_northeast_wilds import SPRITE
        self._place_northeast_wilds_creature_demo(
            unit_id="pixie-sprite-1",
            name="Canopy Pixie Archer",
            kind="pixie_sprite",
            block=SPRITE,
            footprint=1,
        )

    def place_treant_demo(self) -> None:
        """Blackmarsh Pixie Village (2203) Huge 3x3 Treant battle-map & pose check (SRD 5.2 p. 330)."""
        from srd.creatures_northeast_wilds import TREANT
        self._place_northeast_wilds_creature_demo(
            unit_id="treant-1",
            name="Old Bramblebough",
            kind="treant",
            block=TREANT,
            footprint=3,
        )

    def place_cursed_ghost_demo(self) -> None:
        """Blackmarsh Black-Stone Castle (2201) Medium Ghost battle-map & pose check (SRD 5.2 pp. 284–285)."""
        from srd.creatures_northeast_wilds import GHOST
        self._place_northeast_wilds_creature_demo(
            unit_id="cursed-ghost-1",
            name="Black-Stone Curse Ghost",
            kind="cursed_ghost",
            block=GHOST,
            footprint=1,
        )

    def place_giant_ant_demo(self) -> None:
        """Blackmarsh Giant Ant Warrens (2401) Large 2x2 Ankheg Giant Ant Soldier battle-map & pose check (SRD 5.2 p. 256)."""
        from srd.creatures_northeast_wilds import ANKHEG
        self._place_northeast_wilds_creature_demo(
            unit_id="giant-ant-1",
            name="Giant Ant Soldier",
            kind="giant_ant",
            block=ANKHEG,
            footprint=2,
        )

    def place_stone_golem_demo(self) -> None:
        """Blackmarsh Buried Cube (2401) Large 2x2 Stone Golem battle-map & pose check (SRD 5.2 p. 327)."""
        from srd.creatures_northeast_wilds import STONE_GOLEM
        self._place_northeast_wilds_creature_demo(
            unit_id="stone-golem-1",
            name="Star-Fallen Cube Sentinel",
            kind="stone_golem",
            block=STONE_GOLEM,
            footprint=2,
        )

    def _place_castle_intrigue_creature_demo(
        self,
        *,
        unit_id: str,
        name: str,
        kind: str,
        block: Any,
        footprint: int = 1,
    ) -> None:
        from srd.creatures_castle_intrigue import apply_castle_intrigue_block
        self.show_deployment_zone = False
        mage = self.units.get("mage-1")
        if mage is None:
            return
        if footprint >= 2:
            for sid in [
                k for k, u in list(self.units.items())
                if u.controller == "scenery"
                and abs(u.position.x - mage.position.x) <= 6
                and abs(u.position.y - mage.position.y) <= 6
            ]:
                self.units.pop(sid, None)
        occupied = self._occupied()
        max_x = max(1, self.grid.width - footprint + 1)
        max_y = max(1, self.grid.height - footprint + 1)
        candidates = sorted(
            ((x, y) for x in range(max_x) for y in range(max_y)),
            key=lambda p: abs(p[0] - mage.position.x) + abs(p[1] - mage.position.y),
        )
        for x, y in candidates:
            cells = {(x + ox, y + oy) for ox in range(footprint) for oy in range(footprint)}
            if all(self.grid.is_walkable(fx, fy, occupied) for fx, fy in cells):
                unit = Unit(
                    id=unit_id,
                    name=name,
                    kind=kind,  # type: ignore[arg-type]
                    controller="ai",
                    position=Vec3(x=x, y=y, z=0),
                    facing="S",
                )
                self.units[unit.id] = apply_castle_intrigue_block(unit, block)
                mage.facing = "S"
                return
        raise ValueError(f"No walkable {footprint}x{footprint} clearing for {name} demo")

    def place_honorable_assassin_demo(self) -> None:
        """Blackmarsh Company of Honorable Men Medium Assassin battle-map & pose check (SRD 5.2 p. 257)."""
        from srd.creatures_castle_intrigue import ASSASSIN
        self._place_castle_intrigue_creature_demo(
            unit_id="honorable-assassin-1",
            name="Honorable Men Blade-Captain",
            kind="honorable_assassin",
            block=ASSASSIN,
            footprint=1,
        )

    def place_flesh_golem_demo(self) -> None:
        """Blackmarsh Deeper Undercastle Medium Flesh Golem battle-map & pose check (SRD 5.2 p. 282)."""
        from srd.creatures_castle_intrigue import FLESH_GOLEM
        self._place_castle_intrigue_creature_demo(
            unit_id="flesh-golem-1",
            name="Atacyl's Flesh Golem",
            kind="flesh_golem",
            block=FLESH_GOLEM,
            footprint=1,
        )

    def place_vault_mimic_demo(self) -> None:
        """Blackmarsh Deeper Undercastle Medium Mimic battle-map & pose check (SRD 5.2 pp. 305–306)."""
        from srd.creatures_castle_intrigue import MIMIC
        self._place_castle_intrigue_creature_demo(
            unit_id="vault-mimic-1",
            name="Vault Reliquary Mimic",
            kind="vault_mimic",
            block=MIMIC,
            footprint=1,
        )

    def place_vampire_spawn_demo(self) -> None:
        """Blackmarsh Deeper Undercastle Medium Vampire Spawn battle-map & pose check (SRD 5.2 pp. 331–332)."""
        from srd.creatures_castle_intrigue import VAMPIRE_SPAWN
        self._place_castle_intrigue_creature_demo(
            unit_id="vampire-spawn-1",
            name="Scriptorium Vampire Spawn",
            kind="vampire_spawn",
            block=VAMPIRE_SPAWN,
            footprint=1,
        )

    def place_clay_golem_demo(self) -> None:
        """Blackmarsh Deeper Undercastle Large 2x2 Clay Golem battle-map & pose check (SRD 5.2 p. 271)."""
        from srd.creatures_castle_intrigue import CLAY_GOLEM
        self._place_castle_intrigue_creature_demo(
            unit_id="clay-golem-1",
            name="Crucible Clay Golem",
            kind="clay_golem",
            block=CLAY_GOLEM,
            footprint=2,
        )

    def place_shop_magic_demo(self) -> None:
        """SRD 5.2.1 Magic-Item Combat Showcase (`?check=shop_magic`): Flame Tongue, Frost Brand, Wand of Fireballs, Staff of Healing & all 4 Healing Potion tiers."""
        from models import CharacterDraft, WeaponSet
        from srd.character import finalize_character, unit_from_character
        from srd.magic_items import attune_item, new_item_stack

        self.show_deployment_zone = False
        for uid in list(self.units.keys()):
            if self.units[uid].controller != "scenery":
                self.units.pop(uid, None)

        # Hero 1: Fighter with Flame Tongue Longsword, +2 Plate, +1 Shield, Cloak of Protection, all 4 healing potions
        f_rec = finalize_character(CharacterDraft(name="Alden", species_id="human", background_id="soldier", class_id="fighter", score_method="class_array"))
        f_rec.class_level = 9
        f_rec.subclass = "champion"
        f_rec.hp_max = 84
        f_rec.hp = 68
        f_items = [
            new_item_stack("flame_tongue_longsword", identified=True),
            new_item_stack("plate_plus2", identified=True),
            new_item_stack("shield_plus1", identified=True),
            new_item_stack("cloak_of_protection", identified=True),
            new_item_stack("gauntlets_of_ogre_power", identified=True),
            new_item_stack("item.potion_healing", qty=2, identified=True),
            new_item_stack("potion_greater_healing", qty=2, identified=True),
            new_item_stack("potion_superior_healing", qty=1, identified=True),
            new_item_stack("potion_supreme_healing", qty=1, identified=True),
            new_item_stack("potion_of_speed", qty=1, identified=True),
        ]
        f_rec.carried.extend(f_items)
        attune_item(f_rec, "flame_tongue_longsword", instance_id=f_items[0].instance_id)
        attune_item(f_rec, "cloak_of_protection", instance_id=f_items[3].instance_id)
        attune_item(f_rec, "gauntlets_of_ogre_power", instance_id=f_items[4].instance_id)
        f_rec.equipped.armor = "plate_plus2"
        f_rec.equipped.cloak = "cloak_of_protection"
        f_rec.equipped.hands = "gauntlets_of_ogre_power"
        f_rec.equipped.weapon = "flame_tongue_longsword"
        f_rec.equipped.shield = True
        f_rec.equipped.weapon_sets = [WeaponSet(main_hand="flame_tongue_longsword", off_hand="shield_plus1"), WeaponSet()]
        f_unit = unit_from_character(f_rec, (5, 7), "E", unit_id="hero-fighter")
        f_unit.feature_uses["flame_tongue_lit"] = 1

        # Hero 2: Wizard with Wand of Fireballs, Staff of Power, Cloak of Displacement, Pearl of Power
        w_rec = finalize_character(CharacterDraft(name="Elara", species_id="elf", lineage="high_elf", background_id="sage", class_id="wizard", score_method="class_array"))
        w_rec.class_level = 9
        w_rec.subclass = "evoker"
        w_rec.hp_max = 58
        w_rec.hp = 48
        w_items = [
            new_item_stack("staff_of_power", identified=True),
            new_item_stack("wand_of_fireballs", identified=True),
            new_item_stack("cloak_of_displacement", identified=True),
            new_item_stack("potion_of_heroism", qty=1, identified=True),
            new_item_stack("potion_of_invisibility", qty=1, identified=True),
        ]
        w_rec.carried.extend(w_items)
        attune_item(w_rec, "staff_of_power", instance_id=w_items[0].instance_id)
        attune_item(w_rec, "wand_of_fireballs", instance_id=w_items[1].instance_id)
        attune_item(w_rec, "cloak_of_displacement", instance_id=w_items[2].instance_id)
        w_rec.equipped.cloak = "cloak_of_displacement"
        w_rec.equipped.weapon = "staff_of_power"
        w_rec.equipped.weapon_sets = [WeaponSet(main_hand="staff_of_power", off_hand="wand_of_fireballs"), WeaponSet()]
        w_unit = unit_from_character(w_rec, (4, 9), "E", unit_id="hero-wizard")

        # Hero 3: Cleric with Staff of Healing, Sentinel Shield, Mithral Plate, Elixir of Health
        c_rec = finalize_character(CharacterDraft(name="Bram", species_id="dwarf", background_id="acolyte", class_id="cleric", score_method="class_array"))
        c_rec.class_level = 9
        c_rec.subclass = "life_domain"
        c_rec.hp_max = 76
        c_rec.hp = 62
        c_items = [
            new_item_stack("staff_of_healing", identified=True),
            new_item_stack("sentinel_shield", identified=True),
            new_item_stack("mithral_plate", identified=True),
            new_item_stack("elixir_of_health", qty=2, identified=True),
        ]
        c_rec.carried.extend(c_items)
        attune_item(c_rec, "staff_of_healing", instance_id=c_items[0].instance_id)
        c_rec.equipped.armor = "mithral_plate"
        c_rec.equipped.weapon = "staff_of_healing"
        c_rec.equipped.shield = True
        c_rec.equipped.weapon_sets = [WeaponSet(main_hand="staff_of_healing", off_hand="sentinel_shield"), WeaponSet()]
        c_unit = unit_from_character(c_rec, (4, 5), "E", unit_id="hero-cleric")

        # Enemies: Troll (tests Flame Tongue fire damage + regen block) & Hobgoblin Warlord
        from models import Unit, Vec3
        troll = Unit(id="troll-1", name="Marsh Troll", kind="troll", controller="ai", position=Vec3(x=8, y=7, z=0), facing="W", hp=84, hp_max=84, armor_class=15, strength=18, dexterity=13, constitution=20, creature_type="giant", attack_name="Rend", attack_bonus=7, damage_dice=2, damage_die=6, damage_modifier=4, damage_type="slashing")
        warlord = Unit(id="warlord-1", name="Hobgoblin Warlord", kind="hobgoblin_warlord", controller="ai", position=Vec3(x=10, y=6, z=0), facing="W", hp=97, hp_max=97, armor_class=20, strength=17, dexterity=14, constitution=14, creature_type="humanoid", attack_name="Longsword", attack_bonus=9, damage_dice=1, damage_die=8, damage_modifier=3, damage_type="slashing")

        for u in (f_unit, w_unit, c_unit, troll, warlord):
            self.units[u.id] = u
        self.active_side = "player"
        self.selected_unit_id = f_unit.id
        self._recompute_reachable(f_unit)

    def place_c5_tier4_demo(self) -> None:
        """Level 20 Tier 4 showcase arena (`?check=c5_tier4`) for L13-L20 features, L7-L9 spells, Epic Boons & L7-L9 scrolls.

        SRD 5.2 Classes, Feats (Epic Boons), Spells (L7-L9), and Spell Scrolls (rules/SRD_CC_v5.2.pdf; NOTICE).
        """
        from adventure.progression import apply_class_level
        from adventure.resources import recover
        from srd.c5_scrolls import set_unit_scrolls
        from srd.c5_tier4 import sync_tier4_traits
        from srd.c5_warlock import (
            recover_warlock_long_rest,
            set_warlock_invocations,
            sync_warlock_traits,
        )

        self.show_deployment_zone = False
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 11
            and 6 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)

        # 1. Elara — Level 20 Evoker Wizard (Overchannel, Spell Mastery, Signature Spells, Boon of Spell Recall, L7-L9 Scrolls)
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.name = "Elara (L20 Evoker)"
            mage.class_kit, mage.subclass = "wizard", "evoker"
            mage.intelligence = 22
            mage.constitution = 16
            mage.dexterity = 16
            mage.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "12": "ability_score_improvement",
                "16": "tough",
                "19": "boon_of_spell_recall",
            }
            mage.level_four_feat = "ability_score_improvement"
            mage.level_choices = {
                "spell_mastery_1": "shield",
                "spell_mastery_2": "misty_step",
                "signature_spells": "fireball,counterspell",
            }
            mage.granted_abilities = []
            apply_class_level(mage, 20)
            for aid in (
                "meteor_swarm", "wish", "foresight", "sunburst", "power_word_stun",
                "forcecage", "finger_of_death", "etherealness", "fireball",
                "chain_lightning", "shield", "misty_step", "counterspell", "overchannel", "cast_scroll",
            ):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
            set_unit_scrolls(mage, {"fire_storm": 1, "mass_heal": 1, "power_word_kill": 1})
            sync_tier4_traits(mage)
            recover(mage, mage)

        # 2. Seraphina — Level 20 College of Lore Bard (Words of Creation, BI d12, Boon of Fate, L7-L9 slots)
        bard = self.units.get("cleric-1")
        if bard is not None:
            bard.name = "Seraphina (L20 Bard)"
            bard.kind = "bard"
            bard.class_kit, bard.subclass = "bard", "college_of_lore"
            bard.divine_order = ""
            bard.spellcasting_ability = "charisma"
            bard.charisma = 22
            bard.dexterity = 18
            bard.constitution = 16
            bard.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "12": "ability_score_improvement",
                "16": "skilled",
                "19": "boon_of_fate",
            }
            bard.level_four_feat = "ability_score_improvement"
            bard.granted_abilities = []
            apply_class_level(bard, 20)
            for aid in (
                "power_word_heal", "power_word_kill", "foresight", "dominate_monster",
                "befuddlement", "etherealness", "mass_heal", "healing_word", "bardic_inspiration",
            ):
                if aid not in bard.granted_abilities:
                    bard.granted_abilities.append(aid)
            sync_tier4_traits(bard)
            recover(bard, bard)

        # 3. Aurelius — Level 20 Oath of Devotion Paladin (Holy Nimbus, Restoring Touch, Smite of Protection, Boon of Truesight)
        paladin = self.units.get("fighter-1")
        if paladin is not None:
            paladin.name = "Aurelius (L20 Paladin)"
            paladin.class_kit, paladin.subclass = "paladin", "devotion"
            paladin.strength = 20
            paladin.charisma = 20
            paladin.constitution = 18
            paladin.spellcasting_ability = "charisma"
            paladin.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "savage_attacker",
                "12": "ability_score_improvement",
                "16": "tough",
                "19": "boon_of_truesight",
            }
            paladin.level_four_feat = "ability_score_improvement"
            paladin.granted_abilities = []
            apply_class_level(paladin, 20)
            for aid in (
                "holy_nimbus", "lay_on_hands", "divine_smite", "abjure_foes",
                "find_steed", "beacon_of_hope", "dispel_evil_and_good",
            ):
                if aid not in paladin.granted_abilities:
                    paladin.granted_abilities.append(aid)
            sync_tier4_traits(paladin)
            recover(paladin, paladin)
            paladin.hp = max(1, paladin.hp_max - 30)

        # 4. Vesper — Level 20 Fiend Patron Warlock (Mystic Arcanum L6-L9, Hurl Through Hell, Eldritch Master, Boon of Dimensional Travel)
        warlock = self.units.get("rogue-1")
        if warlock is not None:
            warlock.name = "Vesper (L20 Warlock)"
            warlock.class_kit, warlock.subclass = "warlock", "fiend_patron"
            warlock.charisma = 22
            warlock.constitution = 16
            warlock.dexterity = 16
            warlock.spellcasting_ability = "charisma"
            warlock.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "12": "ability_score_improvement",
                "16": "tough",
                "19": "boon_of_dimensional_travel",
            }
            warlock.level_four_feat = "ability_score_improvement"
            warlock.level_choices = {
                "mystic_arcanum_6": "eyebite",
                "mystic_arcanum_7": "finger_of_death",
                "mystic_arcanum_8": "power_word_stun",
                "mystic_arcanum_9": "weird",
                "fiendish_resilience": "fire",
            }
            set_warlock_invocations(
                warlock,
                [
                    "pact_of_the_blade", "agonizing_blast", "repelling_blast", "devils_sight",
                    "thirsting_blade", "eldritch_smite", "lifedrinker", "devouring_blade",
                    "witch_sight",
                ],
            )
            warlock.granted_abilities = [
                "eldritch_blast", "hex", "fireball", "wall_of_fire",
                "eyebite", "finger_of_death", "power_word_stun", "weird", "blink_steps",
            ]
            apply_class_level(warlock, 20)
            sync_warlock_traits(warlock)
            sync_tier4_traits(warlock)
            recover_warlock_long_rest(warlock)
            recover(warlock, warlock)

        # 4 enemies with varied HP thresholds so PWK (<=100), PWS (<=150), Meteor Swarm, Forcecage, etc. all shine
        enemies = [u for u in self.units.values() if u.controller == "ai"][:4]
        targets_xy = [(7, 8), (9, 8), (6, 7), (8, 6)]
        hp_targets = [180, 95, 140, 160]
        occ = self._occupied()
        for enemy, (gx, gy), target_hp in zip(enemies, targets_xy, hp_targets):
            enemy.hp = enemy.hp_max = target_hp
            occ.discard((enemy.position.x, enemy.position.y))
            if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                enemy.position = Vec3(x=gx, y=gy, z=0)
                occ.add((gx, gy))
        if mage is not None:
            self._focus_hero(mage.id)

    def place_c5_l7_l9_demo(self) -> None:
        """Level 20 showcase arena (`?check=c5_l7_l9`) exposing all 35+1 implemented L7–L9 spells & 3D VFX.

        SRD 5.2 Spell Descriptions (pp. 108–175), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
        """
        from adventure.progression import apply_class_level
        from adventure.resources import recover

        self.show_deployment_zone = False
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 11
            and 6 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)

        # 1. Elara — Level 20 Wizard (Arcane L7–L9: Prismatic Wall, Forcecage, Arcane Sword, Delayed Blast Fireball, Time Stop, Wish, etc.)
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.name = "Elara (L20 Archmage)"
            mage.class_kit, mage.subclass = "wizard", "evoker"
            mage.intelligence = 22
            mage.constitution = 16
            mage.dexterity = 16
            mage.spellcasting_ability = "intelligence"
            mage.granted_abilities = []
            apply_class_level(mage, 20)
            for aid in (
                "arcane_sword", "delayed_blast_fireball", "finger_of_death", "forcecage",
                "prismatic_spray", "reverse_gravity", "etherealness",
                "antimagic_field", "dominate_monster", "incendiary_cloud", "maze",
                "mind_blank", "power_word_stun", "sunburst",
                "meteor_swarm", "power_word_kill", "prismatic_wall", "time_stop", "weird", "wish",
                "fireball", "dispel_magic", "misty_step",
            ):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
            recover(mage, mage)
            mage.spell_slots_7 = mage.spell_slots_7_max = 4
            mage.spell_slots_8 = mage.spell_slots_8_max = 4
            mage.spell_slots_9 = mage.spell_slots_9_max = 4

        # 2. Seraphina — Level 20 Cleric (Divine L7–L9: Conjure Celestial, Divine Word, Holy Aura, Mass Heal, Power Word Heal, etc.)
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            cleric.name = "Seraphina (L20 High Cleric)"
            cleric.class_kit, cleric.subclass = "cleric", "life_domain"
            cleric.wisdom = 22
            cleric.constitution = 16
            cleric.spellcasting_ability = "wisdom"
            cleric.granted_abilities = []
            apply_class_level(cleric, 20)
            for aid in (
                "conjure_celestial", "divine_word", "fire_storm", "regenerate", "resurrection",
                "antimagic_field", "earthquake", "holy_aura", "sunburst",
                "mass_heal", "power_word_heal", "true_resurrection", "heal", "greater_restoration",
            ):
                if aid not in cleric.granted_abilities:
                    cleric.granted_abilities.append(aid)
            recover(cleric, cleric)
            cleric.spell_slots_7 = cleric.spell_slots_7_max = 4
            cleric.spell_slots_8 = cleric.spell_slots_8_max = 4
            cleric.spell_slots_9 = cleric.spell_slots_9_max = 4

        # 3. Sylva — Level 20 Druid (Primal L7–L9: Storm of Vengeance, Earthquake, Reverse Gravity, Sunburst, Befuddlement, Tsunami, etc.)
        druid = self.units.get("fighter-1")
        if druid is not None:
            druid.name = "Sylva (L20 Archdruid)"
            druid.class_kit, druid.subclass = "druid", "circle_of_the_land"
            druid.wisdom = 22
            druid.constitution = 16
            druid.spellcasting_ability = "wisdom"
            druid.granted_abilities = []
            apply_class_level(druid, 20)
            for aid in (
                "fire_storm", "reverse_gravity", "regenerate",
                "antipathy_sympathy", "befuddlement", "earthquake", "incendiary_cloud",
                "sunburst", "tsunami", "foresight", "storm_of_vengeance", "true_resurrection",
            ):
                if aid not in druid.granted_abilities:
                    druid.granted_abilities.append(aid)
            recover(druid, druid)
            druid.spell_slots_7 = druid.spell_slots_7_max = 4
            druid.spell_slots_8 = druid.spell_slots_8_max = 4
            druid.spell_slots_9 = druid.spell_slots_9_max = 4
            druid.hp = max(1, druid.hp_max - 45)  # Injured so Mass Heal / Power Word Heal are live

        # 4. Lyric — Level 20 Bard (Words of Creation + Glibness + Prismatic Wall + Forcecage)
        bard = self.units.get("rogue-1")
        if bard is not None:
            bard.name = "Lyric (L20 Lore Bard)"
            bard.class_kit, bard.subclass = "bard", "college_of_lore"
            bard.charisma = 22
            bard.dexterity = 18
            bard.constitution = 16
            bard.spellcasting_ability = "charisma"
            bard.granted_abilities = []
            apply_class_level(bard, 20)
            for aid in (
                "arcane_sword", "forcecage", "prismatic_spray",
                "befuddlement", "dominate_monster", "glibness", "mind_blank", "power_word_stun",
                "foresight", "power_word_heal", "power_word_kill", "prismatic_wall",
            ):
                if aid not in bard.granted_abilities:
                    bard.granted_abilities.append(aid)
            recover(bard, bard)
            bard.spell_slots_7 = bard.spell_slots_7_max = 4
            bard.spell_slots_8 = bard.spell_slots_8_max = 4
            bard.spell_slots_9 = bard.spell_slots_9_max = 4

        # Position 4 enemies with varied HP thresholds & creature types for full visual showcase
        enemies = [u for u in self.units.values() if u.controller == "ai"][:4]
        targets_xy = [(7, 7), (9, 7), (6, 6), (8, 5)]
        hp_targets = [220, 90, 28, 145]
        ctypes = ["humanoid", "undead", "fiend", "humanoid"]
        occ = self._occupied()
        for enemy, (gx, gy), target_hp, ctype in zip(enemies, targets_xy, hp_targets, ctypes):
            enemy.hp = enemy.hp_max = target_hp
            enemy.creature_type = ctype
            occ.discard((enemy.position.x, enemy.position.y))
            if (gx, gy) not in occ and self.grid.is_walkable(gx, gy, occ):
                enemy.position = Vec3(x=gx, y=gy, z=0)
                occ.add((gx, gy))
        if mage is not None:
            self._focus_hero(mage.id)

    def place_epic_boons_demo(self) -> None:
        """Level 19 Epic Boons showcase arena (`?check=epic_boons`) exercising all 7 SRD 5.2 Epic Boon feats.

        Feats → Epic Boon Feats (p. 88), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
        Dim-lit arena (`arena_dim = True`) with B/P/S-resistant and Invisible/Mirror-Imaged
        foes so every boon (Combat Prowess, Dimensional Travel / Blink Steps, Fate ±2d4,
        Irresistible Offense, Spell Recall, Night Spirit Merge with Shadows & Shadowy Form,
        and 60-ft Truesight) can be exercised interactively in browser & Godot.
        """
        from adventure.progression import apply_class_level
        from adventure.resources import recover
        from srd.epic_boons import sync_epic_boon_traits
        from srd.status import sync_status

        self.show_deployment_zone = False
        self.arena_dark = False
        self.arena_dim = True
        for uid in [
            k for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 12
            and 5 <= u.position.y <= 14
        ]:
            self.units.pop(uid, None)

        # 1. Rogue — Boon of the Night Spirit (Merge with Shadows + Shadowy Form badge in Dim Light)
        rogue = self.units.get("rogue-1")
        if rogue is not None:
            rogue.name = "Nyx (L19 Night Spirit)"
            rogue.class_kit, rogue.subclass = "rogue", "thief"
            rogue.dexterity = 21
            rogue.constitution = 16
            rogue.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "10": "ability_score_improvement",
                "12": "skilled",
                "16": "ability_score_improvement",
                "19": "boon_of_the_night_spirit",
            }
            rogue.level_four_feat = "ability_score_improvement"
            apply_class_level(rogue, 19)
            rogue.attack_bonus = rogue.melee_attack = rogue.proficiency_bonus + 5
            rogue.damage_modifier = rogue.melee_damage = 5
            sync_epic_boon_traits(rogue)
            recover(rogue, rogue)
            rogue.position = Vec3(x=6, y=10, z=0)

        # 2. Fighter — Boon of Combat Prowess + Boon of Irresistible Offense (STR 22)
        fighter = self.units.get("fighter-1")
        if fighter is not None:
            fighter.name = "Kael (L19 Prowess & Offense)"
            fighter.class_kit, fighter.subclass = "fighter", "champion"
            fighter.strength = 22
            fighter.constitution = 18
            fighter.advancement_feats = {
                "4": "ability_score_improvement",
                "6": "ability_score_improvement",
                "8": "savage_attacker",
                "12": "ability_score_improvement",
                "14": "alert",
                "16": "boon_of_irresistible_offense",
                "19": "boon_of_combat_prowess",
            }
            fighter.level_four_feat = "ability_score_improvement"
            fighter.level_choices = {**fighter.level_choices, "boon_irresistible_ability": "strength"}
            apply_class_level(fighter, 19)
            fighter.attack_bonus = fighter.melee_attack = fighter.proficiency_bonus + 6
            fighter.damage_modifier = fighter.melee_damage = 6
            sync_epic_boon_traits(fighter)
            recover(fighter, fighter)
            fighter.position = Vec3(x=7, y=9, z=0)

        # 3. Wizard — Boon of Spell Recall + Boon of Dimensional Travel (Blink Steps)
        mage = self.units.get("mage-1")
        if mage is not None:
            mage.name = "Elara (L19 Recall & Travel)"
            mage.class_kit, mage.subclass = "wizard", "evoker"
            mage.intelligence = 22
            mage.constitution = 16
            mage.dexterity = 16
            mage.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "12": "ability_score_improvement",
                "16": "boon_of_dimensional_travel",
                "19": "boon_of_spell_recall",
            }
            mage.level_four_feat = "ability_score_improvement"
            mage.granted_abilities = []
            apply_class_level(mage, 19)
            for aid in (
                "fire_bolt", "magic_missile", "shield", "misty_step",
                "acid_arrow", "fireball", "hypnotic_pattern", "blight", "blink_steps",
            ):
                if aid not in mage.granted_abilities:
                    mage.granted_abilities.append(aid)
            sync_epic_boon_traits(mage)
            recover(mage, mage)
            mage.position = Vec3(x=9, y=10, z=0)

        # 4. Cleric — Boon of Fate (±2d4) + Boon of Truesight (60 ft)
        cleric = self.units.get("cleric-1")
        if cleric is not None:
            cleric.name = "Sera (L19 Fate & Truesight)"
            cleric.class_kit, cleric.subclass = "cleric", "life_domain"
            cleric.wisdom = 22
            cleric.constitution = 16
            cleric.advancement_feats = {
                "4": "ability_score_improvement",
                "8": "alert",
                "12": "ability_score_improvement",
                "16": "boon_of_truesight",
                "19": "boon_of_fate",
            }
            cleric.level_four_feat = "ability_score_improvement"
            cleric.granted_abilities = []
            apply_class_level(cleric, 19)
            for aid in ("sacred_flame", "guiding_bolt", "bless", "cure_wounds", "healing_word", "spirit_guardians"):
                if aid not in cleric.granted_abilities:
                    cleric.granted_abilities.append(aid)
            sync_epic_boon_traits(cleric)
            recover(cleric, cleric)
            cleric.position = Vec3(x=8, y=10, z=0)

        # Position 4 enemies: (0) B/P/S-resistant heavy-AC guard, (1) Invisible + Mirror-Image stalker,
        # (2-3) tactical targets in spell range.
        enemies = [u for u in self.units.values() if u.controller == "ai"][:4]
        specs = [
            ((7, 8), "Ironclad Sentinel", 180, 22, ["bludgeoning", "piercing", "slashing"], False),
            ((9, 8), "Veiled Illusionist", 120, 15, [], True),
            ((6, 7), "Shadow Raider", 140, 16, [], False),
            ((10, 7), "Dusk Archer", 120, 16, [], False),
        ]
        for enemy, ((gx, gy), name, hp_val, ac_val, resists, veiled) in zip(enemies, specs):
            enemy.name = name
            enemy.hp = enemy.hp_max = hp_val
            enemy.armor_class = enemy.melee_defense = ac_val
            enemy.damage_resistances = list(resists)
            enemy.position = Vec3(x=gx, y=gy, z=0)
            if veiled:
                enemy.status_sources.append({
                    "spell": "invisibility", "source": enemy.id, "side": "ai",
                    "conditions": ["invisible"], "rounds": 10, "dc": 15,
                })
                enemy.status_sources.append({
                    "spell": "mirror_image", "source": enemy.id, "side": "ai",
                    "conditions": ["mirror_image"], "rounds": 10, "dc": 15, "duplicates": 3,
                })
                sync_status(enemy)
        self._refresh_area_projection()
        if rogue is not None:
            self._focus_hero(rogue.id)

    def place_ability_demo(self, ability_id: str) -> bool:
        """`?check=<ability_id>` → `<ability_id>_demo=1`."""
        known = {key: getattr(self, method) for key, method in ABILITY_DEMOS.items()}
        placer = known.get(ability_id)
        if placer is None:
            return False
        placer()
        return True
