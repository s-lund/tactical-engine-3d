"""Grimdark HUD icons for L2 abilities/spells plus a persist spiritual-weapon sheet."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[4]
ROOT = REPO / "assets" / "sprites" / "abilities" / "icons"
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "abilities" / "icons"
PERSIST_DIR = REPO / "assets" / "sprites" / "abilities" / "persist" / "spiritual_weapon"
PERSIST_PUBLIC = (
    REPO
    / "map-visualizer"
    / "public"
    / "assets"
    / "sprites"
    / "abilities"
    / "persist"
    / "spiritual_weapon"
)
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)
SIZE = 256

FEATURE_IDS = (
    "tactical_mind",
    "cunning_action_disengage",
    "cunning_action_hide",
    "divine_spark_heal",
    "divine_spark_harm",
    "turn_undead",
    "scholar",
    "expertise",
    "jack_of_all_trades",
    "font_convert_slot",
    "font_create_slot",
    "metamagic_empowered",
    "metamagic_quickened",
    "divine_smite",
    "wild_shape",
    "wild_shape_end",
    "wild_companion",
    "deft_explorer",
    "flame_blade_attack",
    "starry_wisp",
)

SPELL_IDS = (
    "acid_arrow",
    "alter_self",
    "arcane_lock",
    "arcanists_magic_aura",
    "augury",
    "blindness_deafness",
    "blur",
    "continual_flame",
    "darkness",
    "darkvision",
    "detect_thoughts",
    "dragons_breath",
    "enhance_ability",
    "enlarge_reduce",
    "flaming_sphere",
    "gentle_repose",
    "gust_of_wind",
    "hold_person",
    "invisibility",
    "knock",
    "levitate",
    "locate_object",
    "magic_mouth",
    "magic_weapon",
    "mind_spike",
    "mirror_image",
    "misty_step",
    "ray_of_enfeeblement",
    "rope_trick",
    "scorching_ray",
    "see_invisibility",
    "shatter",
    "spider_climb",
    "suggestion",
    "web",
    "aid",
    "calm_emotions",
    "find_traps",
    "lesser_restoration",
    "prayer_of_healing",
    "protection_from_poison",
    "silence",
    "spiritual_weapon",
    "warding_bond",
    "zone_of_truth",
    "animal_messenger",
    "enthrall",
    "heat_metal",
    "locate_animals_or_plants",
    "flame_blade",
    "barkskin",
    "moonbeam",
    "pass_without_trace",
    "spike_growth",
    "find_steed",
    "shining_smite",
)


def _blank() -> Image.Image:
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def _tone(key: str) -> tuple[int, int, int]:
    digest = hashlib.sha1(key.encode("utf-8")).digest()
    r = 70 + digest[0] % 110
    g = 55 + digest[1] % 90
    b = 48 + digest[2] % 100
    return r, g, b


def _paint_generic(key: str) -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    r, g, b = _tone(key)
    d.polygon([(128, 28), (210, 92), (186, 214), (70, 214), (46, 92)], fill=(r // 2, g // 2, b // 2, 255))
    d.ellipse((78, 70, 178, 170), fill=(r, g, b, 255))
    d.rectangle((118, 48, 138, 210), fill=(min(255, r + 40), min(255, g + 20), b // 2, 255))
    return img


def paint_action_surge() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.polygon([(128, 36), (196, 88), (168, 210), (88, 210), (60, 88)], fill=(78, 68, 56, 255))
    d.polygon([(128, 52), (176, 92), (156, 188), (100, 188), (80, 92)], fill=(138, 88, 52, 255))
    d.polygon([(118, 70), (148, 92), (136, 150), (110, 150)], fill=(210, 168, 92, 255))
    return img


def paint_cunning_action() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.polygon([(40, 170), (90, 90), (150, 90), (200, 170)], fill=(62, 72, 68, 255))
    d.polygon([(70, 160), (128, 70), (186, 160)], fill=(108, 118, 96, 255))
    d.ellipse((108, 48, 148, 88), fill=(168, 154, 98, 255))
    return img


def paint_potion() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.rectangle((112, 40, 144, 70), fill=(108, 88, 58, 255))
    d.polygon([(88, 90), (168, 90), (156, 210), (100, 210)], fill=(148, 48, 42, 255))
    d.ellipse((108, 120, 148, 170), fill=(196, 62, 54, 255))
    d.rectangle((118, 48, 138, 62), fill=(68, 52, 38, 255))
    return img


def paint_wand() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.polygon([(70, 210), (92, 198), (186, 48), (164, 36)], fill=(132, 96, 54, 255))
    d.ellipse((156, 28, 196, 68), fill=(78, 72, 118, 255))
    d.ellipse((166, 38, 186, 58), fill=(168, 154, 210, 255))
    return img


def paint_misty_step() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((40, 90, 120, 190), fill=(58, 72, 118, 180))
    d.ellipse((136, 70, 216, 170), fill=(92, 78, 148, 255))
    d.polygon([(96, 40), (128, 88), (160, 40)], fill=(176, 168, 210, 255))
    return img


def paint_scorching_ray() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    for cx, cy in ((70, 80), (128, 50), (186, 90)):
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=(196, 78, 36, 255))
    d.polygon([(90, 120), (128, 210), (166, 120)], fill=(138, 48, 28, 255))
    return img


def paint_spiritual_weapon() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.polygon([(118, 40), (168, 70), (150, 120), (108, 100)], fill=(168, 176, 196, 255))
    d.rectangle((118, 110, 138, 214), fill=(108, 96, 78, 255))
    d.ellipse((108, 200, 148, 228), fill=(88, 78, 64, 255))
    return img


def paint_divine_spark_heal() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((78, 70, 178, 186), fill=(196, 176, 92, 255))
    d.polygon([(128, 36), (148, 96), (210, 96), (160, 132), (176, 196), (128, 156), (80, 196), (96, 132), (46, 96), (108, 96)], fill=(214, 198, 128, 255))
    return img


def paint_divine_spark_harm() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((78, 70, 178, 186), fill=(118, 42, 38, 255))
    d.polygon([(128, 36), (148, 96), (210, 96), (160, 132), (176, 196), (128, 156), (80, 196), (96, 132), (46, 96), (108, 96)], fill=(176, 64, 48, 255))
    return img


def paint_turn_undead() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((86, 48, 170, 140), fill=(214, 206, 186, 255))
    d.ellipse((104, 72, 122, 92), fill=(28, 24, 22, 255))
    d.ellipse((134, 72, 152, 92), fill=(28, 24, 22, 255))
    d.polygon([(108, 148), (148, 148), (168, 214), (88, 214)], fill=(168, 154, 92, 255))
    return img


def paint_wild_shape() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((70, 90, 186, 186), fill=(92, 88, 82, 255))
    d.polygon([(70, 100), (50, 48), (92, 78)], fill=(72, 68, 62, 255))
    d.polygon([(186, 100), (206, 48), (164, 78)], fill=(72, 68, 62, 255))
    d.ellipse((100, 118, 118, 136), fill=(196, 148, 64, 255))
    d.ellipse((148, 118, 166, 136), fill=(196, 148, 64, 255))
    return img


def paint_hold_person() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((88, 40, 168, 128), fill=(118, 108, 98, 255))
    d.rectangle((108, 120, 148, 210), fill=(88, 78, 118, 255))
    d.rectangle((70, 150, 186, 168), fill=(168, 154, 72, 255))
    return img


def paint_blur() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.ellipse((60, 70, 150, 190), fill=(78, 88, 108, 160))
    d.ellipse((106, 60, 196, 180), fill=(128, 138, 158, 200))
    return img


def paint_aid() -> Image.Image:
    img = _blank()
    d = ImageDraw.Draw(img)
    d.rectangle((108, 48, 148, 208), fill=(186, 168, 72, 255))
    d.rectangle((58, 98, 198, 138), fill=(186, 168, 72, 255))
    return img


CUSTOM: dict[str, callable] = {
    "action_surge": paint_action_surge,
    "cunning_action": paint_cunning_action,
    "cunning_action_disengage": paint_cunning_action,
    "cunning_action_hide": paint_cunning_action,
    "potion_healing": paint_potion,
    "wand_magic_missiles": paint_wand,
    "misty_step": paint_misty_step,
    "scorching_ray": paint_scorching_ray,
    "spiritual_weapon": paint_spiritual_weapon,
    "divine_spark_heal": paint_divine_spark_heal,
    "divine_spark_harm": paint_divine_spark_harm,
    "turn_undead": paint_turn_undead,
    "wild_shape": paint_wild_shape,
    "wild_shape_end": paint_wild_shape,
    "wild_companion": paint_wild_shape,
    "hold_person": paint_hold_person,
    "blur": paint_blur,
    "aid": paint_aid,
    "flame_blade": paint_scorching_ray,
    "flame_blade_attack": paint_scorching_ray,
    "acid_arrow": paint_scorching_ray,
    "divine_smite": paint_divine_spark_harm,
    "shining_smite": paint_divine_spark_heal,
}


def _save_icon(name: str, img: Image.Image) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    dest = ROOT / name
    img.save(dest)
    data = dest.read_bytes()
    public_dest = PUBLIC / name
    tmp = public_dest.with_suffix(".tmp.png")
    copied = False
    for attempt in range(8):
        try:
            tmp.write_bytes(data)
            tmp.replace(public_dest)
            copied = True
            break
        except OSError:
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            time.sleep(0.2 * (attempt + 1))
    if not copied:
        public_dest.write_bytes(data)


def _paint_spirit_sheet() -> None:
    PERSIST_DIR.mkdir(parents=True, exist_ok=True)
    PERSIST_PUBLIC.mkdir(parents=True, exist_ok=True)
    cell = paint_spiritual_weapon()
    sheet = Image.new("RGBA", (2048, 256), (0, 0, 0, 0))
    for i in range(8):
        sheet.paste(cell, (i * 256, 0))
    path = PERSIST_DIR / "spiritual_weapon_spritesheet_2048x256.png"
    sheet.save(path)
    (PERSIST_PUBLIC / path.name).write_bytes(path.read_bytes())


def _icon_entry(kind: str) -> dict:
    return {
        "type": "image",
        "status": "indexed",
        "frames": 1,
        "frame_size": [256, 256],
        "kind": kind,
        "category": "abilities/icons",
        "role": "hud_icon",
    }


def _merge_index(ids: list[str]) -> None:
    extra = {f"sprites/abilities/icons/{item}.png": _icon_entry(item) for item in ids}
    extra["sprites/abilities/persist/spiritual_weapon/spiritual_weapon_spritesheet_2048x256.png"] = {
        "type": "image",
        "status": "indexed",
        "frames": 8,
        "frame_size": [256, 256],
        "kind": "spiritual_weapon",
        "category": "abilities/persist",
        "role": "persist",
        "poses": {
            "idle": "sprites/abilities/persist/spiritual_weapon/spiritual_weapon_spritesheet_2048x256.png"
        },
    }
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(extra)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ids = list(dict.fromkeys([*FEATURE_IDS, *SPELL_IDS]))
    for spell_id in ids:
        painter = CUSTOM.get(spell_id)
        img = painter() if painter else _paint_generic(spell_id)
        _save_icon(f"{spell_id}.png", img)
        print(f"wrote {spell_id}")
    _paint_spirit_sheet()
    _merge_index(ids)
    print("merged assets_index.json")


if __name__ == "__main__":
    main()
