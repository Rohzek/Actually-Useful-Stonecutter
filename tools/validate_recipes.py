#!/usr/bin/env python3
"""Validate Actually Useful Stonecutter recipe JSONs.

Usage:
    python3 tools/validate_recipes.py [RECIPE_DIR] [--era VERSION]

RECIPE_DIR defaults to the mod's recipe directory relative to this repo.
--era is the Minecraft version the recipes will ship for (default 1.21.1,
the base version). Items that only exist in later versions (currently the
pale oak family, added in 1.21.4) are rejected for earlier eras.

Checks (any failure exits 1 with one line per problem):
  * file parses as a JSON object
  * type is exactly "actuallyusefulstonecutter:stonecutter"
  * difficulty is one of easy/normal/hard and matches the filename suffix
    (_easy / no suffix / _hard) -- catches corrupted values like "noeasyrmal"
  * count is an int in 1..64
  * ingredient is exactly one of {"item": ...} / {"tag": ...}, namespaced
  * result is a namespaced item id string
  * ingredient/result items are known vanilla items for the era
    (embedded set: every item used by the current recipe set + jungle_boat;
    pale oak items are era-gated to >= 1.21.4)
  * every base recipe has all three difficulty siblings, and siblings agree
    on ingredient and result

Dependency-free: Python 3 standard library only.
"""

import argparse
import json
import re
import sys
from pathlib import Path

EXPECTED_TYPE = "actuallyusefulstonecutter:stonecutter"
DIFFICULTIES = ("easy", "normal", "hard")
NAMESPACED_RE = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_/.-]+$")
ALLOWED_KEYS = {"type", "difficulty", "count", "ingredient", "result", "group"}

# Known vanilla items: everything referenced by the current recipe set
# (plus minecraft:jungle_boat). Add new items here when recipes start
# using them, so typos in item ids fail validation instead of silently
# failing to load in game.
KNOWN_ITEMS = {
    "minecraft:acacia_boat", "minecraft:acacia_button", "minecraft:acacia_door",
    "minecraft:acacia_fence", "minecraft:acacia_fence_gate", "minecraft:acacia_log",
    "minecraft:acacia_planks", "minecraft:acacia_pressure_plate", "minecraft:acacia_sign",
    "minecraft:acacia_slab", "minecraft:acacia_stairs", "minecraft:acacia_trapdoor",
    "minecraft:acacia_wood", "minecraft:ancient_debris", "minecraft:bamboo_block",
    "minecraft:bamboo_button", "minecraft:bamboo_door", "minecraft:bamboo_fence",
    "minecraft:bamboo_fence_gate", "minecraft:bamboo_mosaic", "minecraft:bamboo_mosaic_slab",
    "minecraft:bamboo_mosaic_stairs", "minecraft:bamboo_planks", "minecraft:bamboo_pressure_plate",
    "minecraft:bamboo_raft", "minecraft:bamboo_sign", "minecraft:bamboo_slab",
    "minecraft:bamboo_stairs", "minecraft:bamboo_trapdoor", "minecraft:barrel",
    "minecraft:birch_boat", "minecraft:birch_button", "minecraft:birch_door",
    "minecraft:birch_fence", "minecraft:birch_fence_gate", "minecraft:birch_log",
    "minecraft:birch_planks", "minecraft:birch_pressure_plate", "minecraft:birch_sign",
    "minecraft:birch_slab", "minecraft:birch_stairs", "minecraft:birch_trapdoor",
    "minecraft:birch_wood", "minecraft:black_terracotta", "minecraft:blackstone",
    "minecraft:blaze_powder", "minecraft:blaze_rod", "minecraft:blue_terracotta", "minecraft:bone",
    "minecraft:bone_block", "minecraft:bone_meal", "minecraft:bowl", "minecraft:brick",
    "minecraft:bricks", "minecraft:brown_terracotta", "minecraft:cherry_boat",
    "minecraft:cherry_button", "minecraft:cherry_door", "minecraft:cherry_fence",
    "minecraft:cherry_fence_gate", "minecraft:cherry_log", "minecraft:cherry_planks",
    "minecraft:cherry_pressure_plate", "minecraft:cherry_sign", "minecraft:cherry_slab",
    "minecraft:cherry_stairs", "minecraft:cherry_trapdoor", "minecraft:cherry_wood",
    "minecraft:chest", "minecraft:chiseled_copper", "minecraft:chiseled_tuff",
    "minecraft:chiseled_tuff_bricks", "minecraft:clay", "minecraft:clay_ball", "minecraft:coal",
    "minecraft:coal_ore", "minecraft:cobblestone", "minecraft:copper_block",
    "minecraft:copper_bulb", "minecraft:copper_door", "minecraft:copper_grate",
    "minecraft:copper_ore", "minecraft:copper_trapdoor", "minecraft:crimson_button",
    "minecraft:crimson_door", "minecraft:crimson_fence", "minecraft:crimson_fence_gate",
    "minecraft:crimson_hyphae", "minecraft:crimson_planks", "minecraft:crimson_pressure_plate",
    "minecraft:crimson_sign", "minecraft:crimson_slab", "minecraft:crimson_stairs",
    "minecraft:crimson_stem", "minecraft:crimson_trapdoor", "minecraft:cut_copper",
    "minecraft:cut_copper_slab", "minecraft:cut_copper_stairs", "minecraft:cyan_terracotta",
    "minecraft:dark_oak_boat", "minecraft:dark_oak_button", "minecraft:dark_oak_door",
    "minecraft:dark_oak_fence", "minecraft:dark_oak_fence_gate", "minecraft:dark_oak_log",
    "minecraft:dark_oak_planks", "minecraft:dark_oak_pressure_plate", "minecraft:dark_oak_sign",
    "minecraft:dark_oak_slab", "minecraft:dark_oak_stairs", "minecraft:dark_oak_trapdoor",
    "minecraft:dark_oak_wood", "minecraft:deepslate_coal_ore", "minecraft:deepslate_copper_ore",
    "minecraft:deepslate_diamond_ore", "minecraft:deepslate_gold_ore",
    "minecraft:deepslate_iron_ore", "minecraft:deepslate_lapis_ore",
    "minecraft:deepslate_redstone_ore", "minecraft:diamond", "minecraft:diamond_ore",
    "minecraft:exposed_chiseled_copper", "minecraft:exposed_copper",
    "minecraft:exposed_copper_bulb", "minecraft:exposed_copper_door",
    "minecraft:exposed_copper_grate", "minecraft:exposed_copper_trapdoor",
    "minecraft:exposed_cut_copper", "minecraft:exposed_cut_copper_slab",
    "minecraft:exposed_cut_copper_stairs", "minecraft:gold_block", "minecraft:gold_ingot",
    "minecraft:gold_nugget", "minecraft:gold_ore", "minecraft:gravel", "minecraft:gray_terracotta",
    "minecraft:green_terracotta", "minecraft:hay_block", "minecraft:heavy_weighted_pressure_plate",
    "minecraft:iron_bars", "minecraft:iron_block", "minecraft:iron_door", "minecraft:iron_ingot",
    "minecraft:iron_nugget", "minecraft:iron_ore", "minecraft:iron_trapdoor",
    "minecraft:jungle_boat", "minecraft:jungle_button", "minecraft:jungle_door",
    "minecraft:jungle_fence", "minecraft:jungle_fence_gate", "minecraft:jungle_log",
    "minecraft:jungle_planks", "minecraft:jungle_pressure_plate", "minecraft:jungle_sign",
    "minecraft:jungle_slab", "minecraft:jungle_stairs", "minecraft:jungle_trapdoor",
    "minecraft:jungle_wood", "minecraft:lapis_lazuli", "minecraft:lapis_ore",
    "minecraft:light_blue_terracotta", "minecraft:light_gray_terracotta",
    "minecraft:light_weighted_pressure_plate", "minecraft:lime_terracotta",
    "minecraft:magenta_terracotta", "minecraft:mangrove_boat", "minecraft:mangrove_button",
    "minecraft:mangrove_door", "minecraft:mangrove_fence", "minecraft:mangrove_fence_gate",
    "minecraft:mangrove_log", "minecraft:mangrove_planks", "minecraft:mangrove_pressure_plate",
    "minecraft:mangrove_sign", "minecraft:mangrove_slab", "minecraft:mangrove_stairs",
    "minecraft:mangrove_trapdoor", "minecraft:mangrove_wood", "minecraft:mud_bricks",
    "minecraft:nether_brick", "minecraft:nether_brick_fence", "minecraft:nether_bricks",
    "minecraft:nether_gold_ore", "minecraft:nether_quartz_ore", "minecraft:nether_wart",
    "minecraft:nether_wart_block", "minecraft:netherite_scrap", "minecraft:oak_boat",
    "minecraft:oak_button", "minecraft:oak_door", "minecraft:oak_fence", "minecraft:oak_fence_gate",
    "minecraft:oak_log", "minecraft:oak_planks", "minecraft:oak_pressure_plate",
    "minecraft:oak_sign", "minecraft:oak_slab", "minecraft:oak_stairs", "minecraft:oak_trapdoor",
    "minecraft:oak_wood", "minecraft:orange_terracotta", "minecraft:oxidized_chiseled_copper",
    "minecraft:oxidized_copper", "minecraft:oxidized_copper_bulb", "minecraft:oxidized_copper_door",
    "minecraft:oxidized_copper_grate", "minecraft:oxidized_copper_trapdoor",
    "minecraft:oxidized_cut_copper", "minecraft:oxidized_cut_copper_slab",
    "minecraft:oxidized_cut_copper_stairs", "minecraft:packed_mud", "minecraft:pink_terracotta",
    "minecraft:polished_blackstone", "minecraft:polished_blackstone_button",
    "minecraft:polished_blackstone_pressure_plate", "minecraft:polished_tuff",
    "minecraft:polished_tuff_slab", "minecraft:polished_tuff_stairs", "minecraft:purple_terracotta",
    "minecraft:quartz", "minecraft:raw_copper", "minecraft:raw_copper_block", "minecraft:raw_gold",
    "minecraft:raw_gold_block", "minecraft:raw_iron", "minecraft:raw_iron_block",
    "minecraft:red_nether_bricks", "minecraft:red_terracotta", "minecraft:redstone",
    "minecraft:redstone_ore", "minecraft:spruce_boat", "minecraft:spruce_button",
    "minecraft:spruce_door", "minecraft:spruce_fence", "minecraft:spruce_fence_gate",
    "minecraft:spruce_log", "minecraft:spruce_planks", "minecraft:spruce_pressure_plate",
    "minecraft:spruce_sign", "minecraft:spruce_slab", "minecraft:spruce_stairs",
    "minecraft:spruce_trapdoor", "minecraft:spruce_wood", "minecraft:stick", "minecraft:stone",
    "minecraft:stone_button", "minecraft:string", "minecraft:stripped_acacia_log",
    "minecraft:stripped_acacia_wood", "minecraft:stripped_bamboo_block",
    "minecraft:stripped_birch_log", "minecraft:stripped_birch_wood",
    "minecraft:stripped_cherry_log", "minecraft:stripped_cherry_wood",
    "minecraft:stripped_crimson_hyphae", "minecraft:stripped_crimson_stem",
    "minecraft:stripped_dark_oak_log", "minecraft:stripped_dark_oak_wood",
    "minecraft:stripped_jungle_log", "minecraft:stripped_jungle_wood",
    "minecraft:stripped_mangrove_log", "minecraft:stripped_mangrove_wood",
    "minecraft:stripped_oak_log", "minecraft:stripped_oak_wood", "minecraft:stripped_spruce_log",
    "minecraft:stripped_spruce_wood", "minecraft:stripped_warped_hyphae",
    "minecraft:stripped_warped_stem", "minecraft:terracotta", "minecraft:tuff",
    "minecraft:tuff_brick_slab", "minecraft:tuff_brick_stairs", "minecraft:tuff_bricks",
    "minecraft:tuff_slab", "minecraft:tuff_stairs", "minecraft:warped_button",
    "minecraft:warped_door", "minecraft:warped_fence", "minecraft:warped_fence_gate",
    "minecraft:warped_hyphae", "minecraft:warped_planks", "minecraft:warped_pressure_plate",
    "minecraft:warped_sign", "minecraft:warped_slab", "minecraft:warped_stairs",
    "minecraft:warped_stem", "minecraft:warped_trapdoor", "minecraft:waxed_chiseled_copper",
    "minecraft:waxed_copper_block", "minecraft:waxed_copper_bulb", "minecraft:waxed_copper_door",
    "minecraft:waxed_copper_grate", "minecraft:waxed_copper_trapdoor", "minecraft:waxed_cut_copper",
    "minecraft:waxed_cut_copper_slab", "minecraft:waxed_cut_copper_stairs",
    "minecraft:waxed_exposed_chiseled_copper", "minecraft:waxed_exposed_copper",
    "minecraft:waxed_exposed_copper_bulb", "minecraft:waxed_exposed_copper_door",
    "minecraft:waxed_exposed_copper_grate", "minecraft:waxed_exposed_copper_trapdoor",
    "minecraft:waxed_exposed_cut_copper", "minecraft:waxed_exposed_cut_copper_slab",
    "minecraft:waxed_exposed_cut_copper_stairs", "minecraft:waxed_oxidized_chiseled_copper",
    "minecraft:waxed_oxidized_copper", "minecraft:waxed_oxidized_copper_bulb",
    "minecraft:waxed_oxidized_copper_door", "minecraft:waxed_oxidized_copper_grate",
    "minecraft:waxed_oxidized_copper_trapdoor", "minecraft:waxed_oxidized_cut_copper",
    "minecraft:waxed_oxidized_cut_copper_slab", "minecraft:waxed_oxidized_cut_copper_stairs",
    "minecraft:waxed_weathered_chiseled_copper", "minecraft:waxed_weathered_copper",
    "minecraft:waxed_weathered_copper_bulb", "minecraft:waxed_weathered_copper_door",
    "minecraft:waxed_weathered_copper_grate", "minecraft:waxed_weathered_copper_trapdoor",
    "minecraft:waxed_weathered_cut_copper", "minecraft:waxed_weathered_cut_copper_slab",
    "minecraft:waxed_weathered_cut_copper_stairs", "minecraft:weathered_chiseled_copper",
    "minecraft:weathered_copper", "minecraft:weathered_copper_bulb",
    "minecraft:weathered_copper_door", "minecraft:weathered_copper_grate",
    "minecraft:weathered_copper_trapdoor", "minecraft:weathered_cut_copper",
    "minecraft:weathered_cut_copper_slab", "minecraft:weathered_cut_copper_stairs",
    "minecraft:wheat", "minecraft:white_terracotta", "minecraft:yellow_terracotta",
}

# Pale oak was added in 1.21.4 (The Garden Awakens); recipes using these
# must not ship in jars for earlier versions.
PALE_OAK_MIN_ERA = (1, 21, 4)
PALE_OAK_ITEMS = {
    "minecraft:pale_oak_log", "minecraft:pale_oak_wood",
    "minecraft:stripped_pale_oak_log", "minecraft:stripped_pale_oak_wood",
    "minecraft:pale_oak_planks", "minecraft:pale_oak_stairs",
    "minecraft:pale_oak_slab", "minecraft:pale_oak_fence",
    "minecraft:pale_oak_fence_gate", "minecraft:pale_oak_door",
    "minecraft:pale_oak_trapdoor", "minecraft:pale_oak_pressure_plate",
    "minecraft:pale_oak_button", "minecraft:pale_oak_sign",
    "minecraft:pale_oak_hanging_sign", "minecraft:pale_oak_boat",
    "minecraft:pale_oak_chest_boat", "minecraft:pale_oak_sapling",
    "minecraft:pale_oak_leaves",
}

KNOWN_TAGS = {"minecraft:planks", "minecraft:wool"}


def parse_era(text):
    parts = text.strip().split(".")
    if not (2 <= len(parts) <= 3) or not all(p.isdigit() for p in parts):
        raise argparse.ArgumentTypeError(
            f"invalid --era {text!r} (expected e.g. 1.21.1 or 1.21.4)")
    nums = [int(p) for p in parts]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def split_filename(name):
    """Return (base, difficulty implied by filename).

    Trailing underscores are stripped from the base so the legacy
    stair_acacia__easy.json / stair_acacia__hard.json pair groups with
    stair_acacia.json instead of looking like orphan variants.
    """
    stem = name[:-len(".json")]
    for diff in ("easy", "hard"):
        if stem.endswith("_" + diff):
            return stem[:-(len(diff) + 1)].rstrip("_"), diff
    return stem.rstrip("_"), "normal"


def check_item_id(value, what, era, errors, fname):
    if not isinstance(value, str) or not NAMESPACED_RE.match(value):
        errors.append(f"{fname}: {what} {value!r} is not a namespaced id")
        return
    if value in PALE_OAK_ITEMS:
        if era < PALE_OAK_MIN_ERA:
            errors.append(
                f"{fname}: {what} {value} requires Minecraft >= 1.21.4 "
                f"(era is {'.'.join(map(str, era))})")
        return
    if value not in KNOWN_ITEMS:
        errors.append(f"{fname}: {what} {value} is not a known vanilla item")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "recipe_dir", nargs="?", type=Path,
        default=Path(__file__).resolve().parent.parent
        / "src/main/resources/data/actuallyusefulstonecutter/recipe",
        help="directory containing recipe JSONs")
    parser.add_argument("--era", type=parse_era, default=(1, 21, 1),
                        help="Minecraft version these recipes ship for "
                             "(default: 1.21.1)")
    args = parser.parse_args(argv)

    recipe_dir = args.recipe_dir
    if not recipe_dir.is_dir():
        print(f"error: recipe directory not found: {recipe_dir}", file=sys.stderr)
        return 1
    files = sorted(recipe_dir.glob("*.json"))
    if not files:
        print(f"error: no recipe JSONs in {recipe_dir}", file=sys.stderr)
        return 1

    errors = []
    groups = {}  # base -> {difficulty: (filename, ingredient_key, result)}

    for path in files:
        fname = path.name
        base, implied = split_filename(fname)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"{fname}: unparseable JSON ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{fname}: top level is not a JSON object")
            continue

        unknown = set(data) - ALLOWED_KEYS
        if unknown:
            errors.append(f"{fname}: unknown field(s): {', '.join(sorted(unknown))}")
        for key in ("type", "difficulty", "count", "ingredient", "result"):
            if key not in data:
                errors.append(f"{fname}: missing field {key!r}")

        if data.get("type") != EXPECTED_TYPE:
            errors.append(
                f"{fname}: type {data.get('type')!r} != {EXPECTED_TYPE!r}")

        difficulty = data.get("difficulty")
        if difficulty not in DIFFICULTIES:
            errors.append(
                f"{fname}: difficulty {difficulty!r} is not one of "
                f"{'/'.join(DIFFICULTIES)}")
        elif difficulty != implied:
            errors.append(
                f"{fname}: difficulty {difficulty!r} does not match "
                f"filename suffix (expected {implied!r})")

        count = data.get("count")
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 64:
            errors.append(f"{fname}: count {count!r} is not an int in 1..64")

        ingredient = data.get("ingredient")
        ingredient_key = None
        if not isinstance(ingredient, dict) or len(ingredient) != 1 \
                or not ({"item", "tag"} & set(ingredient)):
            errors.append(
                f"{fname}: ingredient {ingredient!r} must be exactly one "
                f"of {"item": ...} / {"tag": ...}")
        elif "item" in ingredient:
            ingredient_key = ("item", ingredient["item"])
            check_item_id(ingredient["item"], "ingredient item", args.era, errors, fname)
        else:
            ingredient_key = ("tag", ingredient["tag"])
            tag = ingredient["tag"]
            if not isinstance(tag, str) or not NAMESPACED_RE.match(tag):
                errors.append(f"{fname}: ingredient tag {tag!r} is not a namespaced id")
            elif tag not in KNOWN_TAGS:
                errors.append(f"{fname}: ingredient tag {tag} is not a known tag")

        result = data.get("result")
        check_item_id(result, "result", args.era, errors, fname)

        slot = groups.setdefault(base, {})
        if implied in slot:
            errors.append(
                f"{fname}: duplicate {implied} variant for base {base!r} "
                f"(also {slot[implied][0]})")
        else:
            slot[implied] = (fname, ingredient_key, result)

    for base in sorted(groups):
        slot = groups[base]
        for diff in DIFFICULTIES:
            if diff not in slot:
                errors.append(f"{base}: missing {diff} sibling variant")
        variants = [slot[d] for d in DIFFICULTIES if d in slot]
        if len({(ing, res) for _, ing, res in variants}) > 1:
            detail = ", ".join(f"{f}: {ing} -> {res}" for f, ing, res in variants)
            errors.append(f"{base}: sibling variants disagree ({detail})")

    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        print(f"FAILED: {len(errors)} problem(s) in {len(files)} recipe file(s) "
              f"in {recipe_dir}", file=sys.stderr)
        return 1
    print(f"OK: {len(files)} recipe file(s), {len(groups)} base recipe(s) x "
          f"easy/normal/hard, era {'.'.join(map(str, args.era))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
