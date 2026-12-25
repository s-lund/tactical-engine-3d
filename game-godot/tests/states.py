#!/usr/bin/env python3
"""Writes states of the game into a folder, for pictures and tests of the battle map without playing up to that place:
    uv run --project engine-backend --locked python game-godot/tests/states.py <folder>
  room_*    every fight of the two adventures as the server sets it up (water, heights, shafts, cover, painted floors, dark rooms)
  fixture_* the fixed pictures F1 to F9 the browser version is checked with
  figures_* people with every condition that shows, somebody flying, large and small, in water, invisible (written by hand into a state)
  blow_*    one blow of every kind, for look.tscn with --moments
  spells_*  every lasting spell the browser version draws, several on one map
  sight_*   a torch in a place without light
  panel_*   the controls: long lists of spells, slots, areas, questions, tied heroes, flying, sets of weapons, a full party, long texts; "_do" says what is pressed before the picture
A second argument names the parts to write (figures,panels).  Uses the server's own code with a data folder of its own; nothing is saved in the project."""
import json, os, pathlib, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "states").resolve()
OUT.mkdir(parents=True, exist_ok=True)
os.environ["ENGINE_DATA_DIR"] = tempfile.mkdtemp(prefix="godot-states-")
os.chdir(HERE.parent.parent / "engine-backend")
sys.path.insert(0, os.getcwd())
LISTS = "void_tiles water_tiles elevation_tiles cover_tiles difficult_tiles support_heights_feet foot_heights_feet areas bright_light_tiles dim_light_tiles visible_tiles".split()


def put(name, state):
    s = state if isinstance(state, dict) else state.model_dump(mode="json")
    (OUT / f"{name}.json").write_text(json.dumps(s), "utf8")
    w = s.get("world") or {}
    print(f"{name}  {s['width']}x{s['height']}  {s['arena_biome']}", {k: len(s[k]) for k in LISTS if s.get(k)}, w.get("location_art") or "", "dark" if w.get("dark_without_light") else "")
    return s


def rooms():
    from adventure.catalog import load_adventure
    from adventure.world import WorldSession
    for adventure in ("drowned_mill", "hollowbeck"):
        for e in load_adventure(adventure).encounters:
            w = WorldSession(ir=load_adventure(adventure))
            w.location_id = e.location
            try:
                w._start_combat(e)
                put(f"room_{adventure}_{e.id.split('.')[-1]}", w.to_state())
            except Exception as x:
                print("cannot be set up:", adventure, e.id, type(x).__name__, str(x)[:120])


def fixtures():
    from demo_catalog import SPECIAL_DEMOS
    from game import GameSession
    for n in (1, 2, 4, 5, 6, 7, 8, 9):
        g = GameSession()
        getattr(g, SPECIAL_DEMOS[f"visual_f{n}"])()
        put(f"fixture_f{n}", g.to_state())


def tiles(x, y, w, h):
    return [{"x": a, "y": b} for b in range(y, y + h) for a in range(x, x + w)]


def empty_map(n=5):
    """The clearing of F5 without its shaft, trees and stones, while a hero is on turn."""
    from demo_catalog import SPECIAL_DEMOS
    from game import GameSession
    g = GameSession()
    getattr(g, SPECIAL_DEMOS[f"visual_f{n}"])()
    s = g.to_state().model_dump(mode="json")
    s["void_tiles"] = []
    s["units"] = [u for u in s["units"] if u["controller"] != "scenery"]
    s["visible_tiles"] = tiles(0, 0, s["width"], s["height"])
    return s


def figures():
    s = empty_map()
    a, b = s["units"][0], s["units"][-1]
    effect = lambda id, label, **k: {"id": id, "label": label, "detail": "", "remaining_rounds": 5, "icon": id, "color": None, **k}
    cast = [
        ("plain", a, {}), ("bless", a, {"effects": [effect("bless", "Bless"), effect("shield_of_faith", "Shield of Faith")]}), ("marked", b, {"effects": [effect("guiding_bolt", "Guiding Bolt")], "hp": 5}),
        ("four", a, {"effects": [effect(x, x) for x in ("bless", "haste", "mage_armor", "aid", "longstrider")]}), ("faerie", b, {"effects": [effect("faerie_fire", "Faerie Fire", color="blue")], "conditions": ["invisible"]}),
        ("invisible", a, {"conditions": ["invisible"]}), ("prone", a, {"conditions": ["prone"]}), ("dead", b, {"hp": 0, "dead": True}), ("enlarged", a, {"conditions": ["enlarged"], "footprint_w": 2, "footprint_h": 2}), ("reduced", a, {"conditions": ["reduced"]}),
        ("levitate", a, {"conditions": ["levitate"], "hover_z": 4}), ("flies", a, {"_feet": 20}), ("torch", a, {"carried_light": {"item": "torch", "bright": 4, "total": 8}}), ("owl", a, {"kind": "familiar_owl", "hover_z": 6}), ("servant", a, {"kind": "unseen_servant"}),
        ("weapon", a, {"spiritual_weapon_x": 11, "spiritual_weapon_y": 9}), ("wolf", a, {"kind": "wild_shape_wolf"}), ("troll", b, {"kind": "troll", "footprint_w": 2, "footprint_h": 2, "hp": 30, "hp_max": 84}),
    ]
    units, feet = [], {}
    for i, (name, base, change) in enumerate(cast):
        u = {**json.loads(json.dumps(base)), **{k: v for k, v in change.items() if k != "_feet"}, "id": name, "name": name}
        u["position"] = {"x": 1 + i % 5 * 3, "y": 1 + i // 5 * 4, "z": 0}
        if "_feet" in change: feet[name] = change["_feet"]
        units.append(u)
    s.update(units=units, foot_heights_feet=feet, reachable_tiles=[], initiative_order=[], selected_unit_id="plain", active_unit_id="plain", attackable_unit_ids=[])
    put("figures_all", s)
    w = json.loads(json.dumps(s))
    w["water_tiles"] = tiles(0, 0, 15, 15)
    w["foot_heights_feet"] = {}
    w["world"] = {"water_depth": "waist", "location_art": "undercroft_waist", "adventure_id": "adv.drowned_mill"}
    for u in w["units"]:
        if u["id"] == "bless": u["submerged"] = True
        if u["id"] == "four": u["conditions"] = ["drowning"]; u["submerged"] = True
        if u["id"] == "wolf": u["kind"] = "wild_shape_rat"
    put("figures_water", w)


SPELLS = [
    ["fog_cloud 5 5", "darkness 4 4", "spirit_guardians 5 5", "web 4 4", "silence 4 4", "sleet_storm 5 5", "spike_growth 3 3", "moonbeam 2 2", "grease 2 2"],
    ["wall_of_fire 6 1 ew", "wall_of_stone 6 1 ew", "wall_of_ice 6 1 ew", "wall_of_force 6 1 ew", "wall_of_thorns 6 1 ew", "wind_wall 6 1 ew", "blade_barrier 6 1 ew", "wall_of_ice 1 4 ns", "gust_of_wind 6 2", "flaming_sphere 1 1", "guardian_of_faith 2 2", "arcane_eye 1 1"],
    ["stinking_cloud 4 4", "cloudkill 4 4", "insect_plague 4 4", "black_tentacles 4 4", "aura_of_life 5 5", "globe_of_invulnerability 3 3", "ice_storm 4 4", "daylight 4 4", "magic_circle 3 3"],
    ["entangle 4 4", "plant_growth 4 4", "dancing_lights 2 2", "minor_illusion 1 1", "minor_illusion 1 1 sound", "silent_image 3 3", "major_image 3 3", "conjure_animals 3 3", "hypnotic_pattern 4 4"],
]


def spells():
    for n, group in enumerate(SPELLS):
        s = empty_map()
        s["units"] = [{**s["units"][0], "id": "hero", "position": {"x": 14, "y": 14, "z": 0}}]
        s.update(reachable_tiles=[], initiative_order=[], selected_unit_id=None, active_unit_id="hero", attackable_unit_ids=[], areas=[])
        x = y = deep = 0
        for i, text in enumerate(group):
            id, w, h, *more = text.split()
            w, h = int(w), int(h)
            if x + w > 15: x, y, deep = 0, y + deep + (1 if n == 1 else 0), 0
            t = tiles(x, y, w, h)
            meta = {}
            if more and more[0] in ("ew", "ns"): meta = {"shape": more[0]}
            if id == "minor_illusion": meta = {"mode": more[0] if more else "image"}
            if id == "wall_of_ice" and w > 1: meta["breaches"] = [[x + 2, y]]
            s["areas"].append({"id": f"a{i}", "ability_id": id, "source_id": "hero", "origin": {"x": x + w // 2, "y": y + h // 2}, "tiles": t, "slot_level": 3, "triggered": {}, "burning_tiles": {f"{x},{y}": {}, f"{x + 1},{y}": {}} if id == "web" else {}, "meta": meta})
            x += w + (1 if n == 1 else 0)
            deep = max(deep, h)
        put(f"spells_{n + 1}", s)


def blows():
    """One blow of every kind, written by hand as the server sends it."""
    base = empty_map()
    hero, foe = base["units"][0], next(u for u in base["units"] if u["controller"] == "ai")
    at = lambda u, id, x, y, **k: {**json.loads(json.dumps(u)), "id": id, "name": id, "position": {"x": x, "y": y, "z": 0}, **k}
    shot = lambda asset, style, a, b, miss: {"style": style, "asset": asset, "origin": a, "target": b, "miss_end": miss, "facing": "E"}
    hit = lambda id, **k: {"unit_id": id, "heal": 0, "damage_type": "", "outcome": "hit", "critical": False, "save_success": None, "downed": False, **k}
    a, b, ab = {"x": 6, "y": 7}, {"x": 7, "y": 7}, {"x": 10, "y": 7}
    round_ = [t for t in tiles(7, 4, 7, 7) if (t["x"] - 10) ** 2 + (t["y"] - 7) ** 2 <= 11]
    all_ = {
        "melee": (b, {"damage": 7, "damage_type": "slashing", "delivery": "melee"}, {}),
        "crit": (b, {"damage": 19, "damage_type": "slashing", "delivery": "melee", "critical": True}, {"downed": True, "critical": True}),
        "arrow_miss": (ab, {"damage": 0, "outcome": "miss", "damage_type": "piercing", "delivery": "projectile", "projectile": shot("arrow", "missile", a, ab, {"x": 12, "y": 7})}, {"outcome": "miss"}),
        "fireball": (ab, {"damage": 24, "damage_type": "fire", "ability_id": "fireball", "delivery": "projectile", "projectile": shot("fireball", "orb", a, ab, ab), "impact": {"style": "sound", "asset": "fireball", "origin": a, "target": ab, "tiles": round_}}, {}),
        "sacred_flame": (ab, {"damage": 6, "damage_type": "radiant", "ability_id": "sacred_flame", "delivery": "column", "impact": {"style": "column", "asset": "sacred_flame", "origin": a, "target": ab, "tiles": []}}, {}),
        "cone_of_cold": (b, {"damage": 21, "damage_type": "cold", "ability_id": "cone_of_cold", "delivery": "sound", "impact": {"style": "sound", "asset": "cone_of_cold", "origin": a, "target": b, "tiles": [t for t in tiles(7, 1, 8, 13) if abs(t["y"] - 7) <= (t["x"] - 6) / 2]}}, {}),
        "heal": (b, {"damage": 0, "heal": 8, "ability_id": "cure_wounds", "delivery": "heal", "impact": {"style": "heal", "asset": "cure_wounds", "origin": a, "target": b, "tiles": []}}, {"damage": 0, "heal": 8}),
    }
    for i, (name, (to, change, more)) in enumerate(all_.items()):
        s = json.loads(json.dumps(base))
        ids = ["foe", "second", "third"] if name in ("fireball", "cone_of_cold") else ["foe"]
        s["units"] = [at(hero, "hero", **a, facing="E")] + [at(foe if name != "heal" else hero, id, to["x"] + (0, 1, 1)[n], to["y"] + (0, 1, -1)[n], facing="W") for n, id in enumerate(ids)]
        if more.get("downed"): s["units"][1].update(hp=0, dead=True)
        s.update(reachable_tiles=[], initiative_order=[], selected_unit_id=None, active_unit_id="hero", attackable_unit_ids=[], areas=[], combat_log=[], playback_epoch="look", playback={
            "kind": "combat", "id": 100 + i, "attacker_id": "hero", "defender_id": "foe", "attacker_facing": "E", "defender_facing": "W", "outcome": "hit", "target_ids": ids, "target_results": [hit(id, **{"damage": change["damage"], **more}) for id in ids], **change})
        put(f"blow_{name}", s)
    s = json.loads(json.dumps(base))
    s["units"] = [at(hero, "hero", 5, 9), at(foe, "foe", 9, 6), at(hero, "friend", 3, 5)]
    s.update(reachable_tiles=[], initiative_order=[], selected_unit_id="hero", active_unit_id="foe", attackable_unit_ids=[], pending_decision={"id": 1, "unit_id": "hero", "trigger_unit_id": "foe", "label": "Opportunity Attack", "detail": "foe leaves your reach.", "options": [{"id": "attack", "label": "Attack"}, {"id": "skip", "label": "Skip"}], "allocations": [], "pool": 0})
    put("blow_reaction", s)


def sight():
    s = json.loads((OUT / "room_hollowbeck_specter.json").read_text("utf8"))
    u = next(u for u in s["units"] if u["controller"] == "player")
    u["carried_light"] = {"item": "torch", "bright": 4, "total": 8}
    far = lambda t: max(abs(t["x"] - u["position"]["x"]), abs(t["y"] - u["position"]["y"]))
    all_ = tiles(0, 0, 8, 8)
    s.update(deployment_pending=False, visible_tiles=[t for t in all_ if far(t) <= 6], bright_light_tiles=[t for t in all_ if far(t) <= 3], dim_light_tiles=[t for t in all_ if 3 < far(t) <= 5])
    put("sight_torch", s)


def panels():
    sys.path.insert(0, str(HERE.parent.parent / "scripts"))
    from pydantic import TypeAdapter
    from models import ActionRequest
    from qa_fixtures import make_case, make_reliability_world
    action = TypeAdapter(ActionRequest)

    def do(game, *wishes):
        """What a player would send, one after the other; whoever acts is confirmed at once."""
        s = game.to_state()
        for w in [None, *wishes]:
            if w:
                w = {"unit_id": s.selected_unit_id, **w} if w["type"] in ("arm", "cast", "attack", "move", "select") else w
                s = game.apply(action.validate_python({"action": w}).action)
            for _ in range(20):
                pb = s.playback or s.move_playback
                if not pb: break
                s = game.apply(action.validate_python({"action": {"type": f"settle_{getattr(pb, 'kind', 'move') if s.playback else 'move'}"}, "playback_id": pb.id}).action)
        return s

    def show(name, state, *steps, **change):
        s = state if isinstance(state, dict) else state.model_dump(mode="json")
        put(f"panel_{name}", {**s, **change, "_do": list(steps)})
        return s

    show("placing", do(make_case("keyboard-parity"), {"type": "select", "unit_id": "fighter-1"}), "key:Right", "key:Right")
    game = make_case("combat-controls")
    s = do(game)
    if not s.selected_unit_id: s = do(game, {"type": "select", "unit_id": s.active_unit_id or next(u.id for u in s.units if u.controller == "player")})
    plain = show("spells", s, "press:Tab_Spells")
    show("spells_3", s, "press:Tab_Spells", "press:Level_3", "about:0", "about:4")
    show("actions", s, "press:Tab_Actions")
    show("abilities", s, "press:Tab_Abilities", "key:Tab")
    foe = next(u for u in s.units if u.controller == "ai")
    from demo_catalog import SPECIAL_DEMOS
    from game import GameSession
    burning = GameSession()
    getattr(burning, SPECIAL_DEMOS["visual_f3"])()
    f = do(burning)
    if f.selected_unit_id != "mage-1": do(burning, {"type": "select", "unit_id": "mage-1"})
    f = do(burning, {"type": "arm", "action_id": "fireball"})
    near = min(f.area_aim_tiles, key=lambda t: min(abs(t.x - u.position.x) + abs(t.y - u.position.y) for u in f.units if u.controller == "ai"))
    show("fireball", do(burning, {"type": "cast", "ability_id": "fireball", "target": {"x": near.x, "y": near.y}}), "key:Right")
    for name in ("bless", "faerie_fire", "blindness_deafness", "guidance", "magic_missile", "fire_bolt"):
        try: show(name, do(game, {"type": "arm", "action_id": name}), f"hover:{foe.id}")
        except Exception as x: print("not possible:", name, str(x)[:90])
        else: do(game, {"type": "arm", "action_id": None})
    show("ties", do(make_case("initiative-ties"), {"type": "confirm_deployment"}))
    show("question", do(make_case("combat-engine-healing")))
    show("question_alert", do(make_case("c1-features")))
    q = show("question_reaction", do(make_case("c5-uncanny")))
    far = [{"id": f"to-{x}-{y}", "label": f"Move to ({x}, {y})", "target": {"x": x, "y": y}} for x in range(4, 11) for y in range(3, 9)]
    show("question_map", q, pending_decision={**q["pending_decision"], "id": 99, "label": "Hill's Tumble", "detail": "Choose where the target lands.", "options": far + [{"id": "skip", "label": "Skip"}], "allocations": []})
    show("question_long", q, pending_decision={**q["pending_decision"], "id": 98, "label": "Mass Healing Word: Spell selections", "detail": "A long question that needs more than one line, because it explains what happens to everybody in reach and what it costs. " * 2, "pool": 6,
        "options": [{"id": f"o{i}", "label": f"Use the {w} answer of this list, which has a rather long name"} for i, w in enumerate("first second third fourth fifth sixth seventh eighth ninth".split())] + [{"id": "skip", "label": "Skip"}],
        "allocations": [{"unit_id": f"a{i}", "name": n, "maximum": 3, "recommended": 1} for i, n in enumerate(("Sister Maren", "Aldous the Unusually Long-Named", "Bram", "Wren", "Pip"))]})
    game = make_case("c5-fly")
    s = do(game)
    me = s.selected_unit_id or s.active_unit_id
    if s.selected_unit_id != me: s = do(game, {"type": "select", "unit_id": me})
    try:
        s = do(game, {"type": "arm", "action_id": "fly"}, {"type": "cast", "ability_id": "fly", "target_id": me})
        if s.cast_requires_confirmation: s = do(game, {"type": "cast", "ability_id": "fly", "confirm": True})
    except ValueError as x: print("not possible: fly", x)
    heights = sorted({m.height_feet for m in s.flight_moves})
    show("fly", s, f"press:Height_{int(heights[len(heights) // 2])}" if heights else "", "key:Right")
    game = make_reliability_world("reliability-supplies")
    s = do(game, {"type": "confirm_deployment"})
    if s.initiative_ties: s = do(game, {"type": "initiative_order", "unit_ids": s.initiative_ties[0]})
    for _ in range(4):
        if s.active_side == "player": break
        s = do(game, {"type": "end_turn"})
    show("gear", do(game, {"type": "select", "unit_id": s.active_unit_id}), "press:Hands")
    # everything at once: thirteen in a fight, a party of six, many spells on one hero, lost maximum hit points, long names
    effect = lambda i, n: {"id": n.lower().replace(" ", "_"), "label": n, "detail": "a detail that takes some room" if i % 3 == 0 else "", "remaining_rounds": i + 1, "icon": n.lower().replace(" ", "_"), "color": None}
    many = [effect(i, n) for i, n in enumerate(("Bless", "Haste", "Shield of Faith", "Mage Armor", "Longstrider", "Aid", "Death Ward", "Protection from Evil and Good", "Stoneskin"))]
    s = json.loads(json.dumps(plain))
    hero = next(u for u in s["units"] if u["id"] == s["selected_unit_id"])
    hero.update(effects=many, hp_max_reduction=7, name="Seraphina of the Long Name")
    ai = next(u for u in s["units"] if u["controller"] == "ai")
    ai.update(effects=many[:7], hp_max_reduction=4, conditions=["prone", "poisoned", "frightened"])
    names = ("Seraphina of the Long Name", "Brother Aldric", "Wren", "Pip", "Old Tobias", "Marigold")
    kinds = ("cleric", "fighter", "elf_rogue", "mage", "fighter", "cleric")
    s["party"] = [{**(s["party"][0] if s["party"] else {}), "id": hero["id"] if i == 0 else f"p{i}", "name": n, "kind": kinds[i], "hp": (30, 12, 3, 0, 18, 25)[i], "hp_max": 30, "downed": i == 3, "action_available": i != 1, "bonus_available": i != 2, "hp_max_reduction": 7 if i in (0, 4) else 0} for i, n in enumerate(names)]
    s["units"] += [{**json.loads(json.dumps(hero)), "id": f"p{i}", "name": names[i], "kind": kinds[i], "effects": many[i:i + 4], "hp_max_reduction": 0, "hp": s["party"][i]["hp"], "hp_max": 30, "position": {"x": i, "y": 0, "z": 0}} for i in range(1, 6)]
    s["initiative_order"] = [{"unit_id": hero["id"] if i == 6 else f"p{i}" if 0 < i < 6 else ai["id"] if i == 0 else f"x{i}", "name": (names + ("Goblin Sharpshooter", "Blackmarsh Ghoul", "Troll", "Specter", "Giant Rat", "Bandit", "Bandit Captain"))[i], "controller": "player" if 0 < i < 7 else "ai", "count": 20 - i, "rolls": [18 - i, 4], "surprised": i == 9, "downed": i == 3, "inactive": False} for i in range(13)]
    s.update(active_unit_id=hero["id"], round_number=4, _full=True)
    s["combat_log"] = [{"id": i, "kind": ("attack", "damage", "spell", "heal", "check")[i % 5], "text": f"{names[i % 6]} attacks {ai['name']}: d20 (14) + 7 = 21 vs AC 15, a hit for 11 slashing damage ({i})."} for i in range(60)]
    show("full", s, "press:Tab_Spells", f"look:{ai['id']}", f"hover:{ai['id']}")
    show("full_sound", s, "press:Sound", "key:Tab")
    show("help", s, "press:Help")


if __name__ == "__main__":
    for part in (rooms, fixtures, figures, spells, blows, sight, panels):
        if len(sys.argv) < 3 or part.__name__ in sys.argv[2].split(","): part()
