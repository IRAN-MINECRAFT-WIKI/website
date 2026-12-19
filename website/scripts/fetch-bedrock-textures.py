#!/usr/bin/env python3
"""
Fetch missing item/block textures from Mojang's bedrock-samples repo.
Maps bedrock-data recipe names -> bedrock-samples texture filenames ->
site texture slugs (hyphenated).

Usage: python3 scripts/fetch-bedrock-textures.py [--dry]
"""
import json
import os
import sys
import urllib.request
import concurrent.futures

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS_DIR = os.path.join(ROOT, 'public', 'textures', 'items')
BLOCKS_DIR = os.path.join(ROOT, 'public', 'textures', 'blocks')
BEDROCK_DATA = '/home/z/work/bedrock-data'

RAW = 'https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/textures'

DRY = '--dry' in sys.argv

# bedrock name -> (samples_path, target_folder)  [target slug = hyphenated name]
# folder: 'items' or 'blocks'
TEX_MAP = {
    # ── raw foods (items use different filenames in samples) ──
    'beef': ('items/beef_raw.png', 'items'),
    'chicken': ('items/chicken_raw.png', 'items'),
    'cod': ('items/fish_raw.png', 'items'),
    'salmon': ('items/fish_salmon_raw.png', 'items'),
    'porkchop': ('items/porkchop_raw.png', 'items'),
    'mutton': ('items/mutton_raw.png', 'items'),
    'rabbit': ('items/rabbit_raw.png', 'items'),
    'rabbit_cooked': ('items/rabbit_cooked.png', 'items'),
    # ── dyes/flowers ──
    'orange_tulip': ('blocks/flower_tulip_orange.png', 'blocks'),
    'pink_tulip': ('blocks/flower_tulip_pink.png', 'blocks'),
    'red_tulip': ('blocks/flower_tulip_red.png', 'blocks'),
    'white_tulip': ('blocks/flower_tulip_white.png', 'blocks'),
    'open_eyeblossom': ('blocks/eyeblossom_blooming.png', 'blocks'),
    'closed_eyeblossom': ('blocks/eyeblossom_dormant.png', 'blocks'),
    # ── logs / woods / leaves (samples uses reversed naming) ──
    'acacia_log': ('blocks/log_acacia.png', 'blocks'),
    'birch_log': ('blocks/log_birch.png', 'blocks'),
    'spruce_log': ('blocks/log_spruce.png', 'blocks'),
    'jungle_log': ('blocks/log_jungle.png', 'blocks'),
    'dark_oak_log': ('blocks/log_big_oak.png', 'blocks'),
    'cherry_log': ('blocks/cherry_log_side.png', 'blocks'),
    'mangrove_log': ('blocks/mangrove_log_side.png', 'blocks'),
    'pale_oak_log': ('blocks/pale_oak_log_side.png', 'blocks'),
    'poplar_log': ('blocks/poplar_log_side.png', 'blocks'),
    'crimson_stem': ('blocks/huge_fungus/crimson_log_side.png', 'blocks'),
    'warped_stem': ('blocks/huge_fungus/warped_stem_side.png', 'blocks'),
    'oak_wood': ('blocks/log.png', 'blocks'),
    'birch_wood': ('blocks/log_birch.png', 'blocks'),
    'spruce_wood': ('blocks/log_spruce.png', 'blocks'),
    'jungle_wood': ('blocks/log_jungle.png', 'blocks'),
    'dark_oak_wood': ('blocks/log_big_oak.png', 'blocks'),
    'acacia_wood': ('blocks/log_acacia.png', 'blocks'),
    'cherry_wood': ('blocks/cherry_log_side.png', 'blocks'),
    'mangrove_wood': ('blocks/mangrove_log_side.png', 'blocks'),
    'pale_oak_wood': ('blocks/pale_oak_log_side.png', 'blocks'),
    'poplar_wood': ('blocks/poplar_log_side.png', 'blocks'),
    'crimson_hyphae': ('blocks/huge_fungus/crimson_log_side.png', 'blocks'),
    'warped_hyphae': ('blocks/huge_fungus/warped_stem_side.png', 'blocks'),
    'acacia_leaves': ('blocks/leaves_acacia_opaque.png', 'blocks'),
    'birch_leaves': ('blocks/leaves_birch_opaque.png', 'blocks'),
    'spruce_leaves': ('blocks/leaves_spruce_opaque.png', 'blocks'),
    'jungle_leaves': ('blocks/leaves_jungle_opaque.png', 'blocks'),
    'dark_oak_leaves': ('blocks/leaves_big_oak_opaque.png', 'blocks'),
    'cherry_leaves': ('blocks/cherry_leaves_opaque.png', 'blocks'),
    'mangrove_leaves': ('blocks/mangrove_leaves_opaque.png', 'blocks'),
    'pale_oak_leaves': ('blocks/pale_oak_leaves_opaque.png', 'blocks'),
    'azalea_leaves': ('blocks/azalea_leaves_opaque.png', 'blocks'),
    'azalea_leaves_flowered': ('blocks/azalea_leaves_flowers_opaque.png', 'blocks'),
    'orange_poplar_leaves': ('blocks/orange_poplar_leaves.png', 'blocks'),
    'red_poplar_leaves': ('blocks/red_poplar_leaves.png', 'blocks'),
    'yellow_poplar_leaves': ('blocks/yellow_poplar_leaves.png', 'blocks'),
    # stripped
    'stripped_oak_log': ('blocks/stripped_oak_log.png', 'blocks'),
    'stripped_oak_wood': ('blocks/stripped_oak_log.png', 'blocks'),
    'stripped_birch_log': ('blocks/stripped_birch_log.png', 'blocks'),
    'stripped_birch_wood': ('blocks/stripped_birch_log.png', 'blocks'),
    'stripped_spruce_log': ('blocks/stripped_spruce_log.png', 'blocks'),
    'stripped_spruce_wood': ('blocks/stripped_spruce_log.png', 'blocks'),
    'stripped_jungle_log': ('blocks/stripped_jungle_log.png', 'blocks'),
    'stripped_jungle_wood': ('blocks/stripped_jungle_log.png', 'blocks'),
    'stripped_dark_oak_log': ('blocks/stripped_dark_oak_log.png', 'blocks'),
    'stripped_dark_oak_wood': ('blocks/stripped_dark_oak_log.png', 'blocks'),
    'stripped_acacia_log': ('blocks/stripped_acacia_log.png', 'blocks'),
    'stripped_acacia_wood': ('blocks/stripped_acacia_log.png', 'blocks'),
    'stripped_cherry_log': ('blocks/stripped_cherry_log_side.png', 'blocks'),
    'stripped_cherry_wood': ('blocks/stripped_cherry_log_side.png', 'blocks'),
    'stripped_mangrove_log': ('blocks/stripped_mangrove_log_side.png', 'blocks'),
    'stripped_mangrove_wood': ('blocks/stripped_mangrove_log_side.png', 'blocks'),
    'stripped_pale_oak_log': ('blocks/stripped_pale_oak_log_side.png', 'blocks'),
    'stripped_pale_oak_wood': ('blocks/stripped_pale_oak_log_side.png', 'blocks'),
    'stripped_poplar_log': ('blocks/stripped_poplar_log_side.png', 'blocks'),
    'stripped_poplar_wood': ('blocks/stripped_poplar_log_side.png', 'blocks'),
    'stripped_crimson_stem': ('blocks/huge_fungus/stripped_crimson_stem_side.png', 'blocks'),
    'stripped_crimson_hyphae': ('blocks/huge_fungus/stripped_crimson_stem_side.png', 'blocks'),
    'stripped_warped_stem': ('blocks/huge_fungus/stripped_warped_stem_side.png', 'blocks'),
    'stripped_warped_hyphae': ('blocks/huge_fungus/stripped_warped_stem_side.png', 'blocks'),
    # planks / bamboo / nether woods
    'cherry_planks': ('blocks/cherry_planks.png', 'blocks'),
    'mangrove_planks': ('blocks/mangrove_planks.png', 'blocks'),
    'pale_oak_planks': ('blocks/pale_oak_planks.png', 'blocks'),
    'poplar_planks': ('blocks/poplar_planks.png', 'blocks'),
    'crimson_planks': ('blocks/huge_fungus/crimson_planks.png', 'blocks'),
    'warped_planks': ('blocks/huge_fungus/warped_planks.png', 'blocks'),
    'bamboo_planks': ('blocks/bamboo_planks.png', 'blocks'),
    'bamboo_mosaic': ('blocks/bamboo_mosaic.png', 'blocks'),
    # ── colored things (samples uses color-suffix naming) ──
    # concrete
    'black_concrete': ('blocks/concrete_black.png', 'blocks'),
    'blue_concrete': ('blocks/concrete_blue.png', 'blocks'),
    'brown_concrete': ('blocks/concrete_brown.png', 'blocks'),
    'cyan_concrete': ('blocks/concrete_cyan.png', 'blocks'),
    'gray_concrete': ('blocks/concrete_gray.png', 'blocks'),
    'green_concrete': ('blocks/concrete_green.png', 'blocks'),
    'light_blue_concrete': ('blocks/concrete_light_blue.png', 'blocks'),
    'light_gray_concrete': ('blocks/concrete_silver.png', 'blocks'),
    'lime_concrete': ('blocks/concrete_lime.png', 'blocks'),
    'magenta_concrete': ('blocks/concrete_magenta.png', 'blocks'),
    'orange_concrete': ('blocks/concrete_orange.png', 'blocks'),
    'pink_concrete': ('blocks/concrete_pink.png', 'blocks'),
    'purple_concrete': ('blocks/concrete_purple.png', 'blocks'),
    'red_concrete': ('blocks/concrete_red.png', 'blocks'),
    'white_concrete': ('blocks/concrete_white.png', 'blocks'),
    'yellow_concrete': ('blocks/concrete_yellow.png', 'blocks'),
    # stained glass
    'brown_stained_glass': ('blocks/glass_brown.png', 'blocks'),
    'cyan_stained_glass': ('blocks/glass_cyan.png', 'blocks'),
    'gray_stained_glass': ('blocks/glass_gray.png', 'blocks'),
    'light_blue_stained_glass': ('blocks/glass_light_blue.png', 'blocks'),
    'light_gray_stained_glass': ('blocks/glass_silver.png', 'blocks'),
    'lime_stained_glass': ('blocks/glass_lime.png', 'blocks'),
    'magenta_stained_glass': ('blocks/glass_magenta.png', 'blocks'),
    'orange_stained_glass': ('blocks/glass_orange.png', 'blocks'),
    'pink_stained_glass': ('blocks/glass_pink.png', 'blocks'),
    'purple_stained_glass': ('blocks/glass_purple.png', 'blocks'),
    # terracotta
    'brown_terracotta': ('blocks/hardened_clay_stained_brown.png', 'blocks'),
    'cyan_terracotta': ('blocks/hardened_clay_stained_cyan.png', 'blocks'),
    'gray_terracotta': ('blocks/hardened_clay_stained_gray.png', 'blocks'),
    'light_blue_terracotta': ('blocks/hardened_clay_stained_light_blue.png', 'blocks'),
    'light_gray_terracotta': ('blocks/hardened_clay_stained_silver.png', 'blocks'),
    'lime_terracotta': ('blocks/hardened_clay_stained_lime.png', 'blocks'),
    'magenta_terracotta': ('blocks/hardened_clay_stained_magenta.png', 'blocks'),
    'orange_terracotta': ('blocks/hardened_clay_stained_orange.png', 'blocks'),
    'pink_terracotta': ('blocks/hardened_clay_stained_pink.png', 'blocks'),
    'purple_terracotta': ('blocks/hardened_clay_stained_purple.png', 'blocks'),
    # wool (missing colors)
    'brown_wool': ('blocks/wool_colored_brown.png', 'blocks'),
    'cyan_wool': ('blocks/wool_colored_cyan.png', 'blocks'),
    'gray_wool': ('blocks/wool_colored_gray.png', 'blocks'),
    'light_blue_wool': ('blocks/wool_colored_light_blue.png', 'blocks'),
    'light_gray_wool': ('blocks/wool_colored_silver.png', 'blocks'),
    'lime_wool': ('blocks/wool_colored_lime.png', 'blocks'),
    'magenta_wool': ('blocks/wool_colored_magenta.png', 'blocks'),
    'orange_wool': ('blocks/wool_colored_orange.png', 'blocks'),
    'pink_wool': ('blocks/wool_colored_pink.png', 'blocks'),
    'purple_wool': ('blocks/wool_colored_purple.png', 'blocks'),
    # harnesses + cushions (2025 drop) — subfolder items/harness/
    'black_harness': ('items/harness/harness_black.png', 'items'),
    'blue_harness': ('items/harness/harness_blue.png', 'items'),
    'brown_harness': ('items/harness/harness_brown.png', 'items'),
    'cyan_harness': ('items/harness/harness_cyan.png', 'items'),
    'gray_harness': ('items/harness/harness_gray.png', 'items'),
    'green_harness': ('items/harness/harness_green.png', 'items'),
    'light_blue_harness': ('items/harness/harness_light_blue.png', 'items'),
    'light_gray_harness': ('items/harness/harness_light_gray.png', 'items'),
    'lime_harness': ('items/harness/harness_lime.png', 'items'),
    'magenta_harness': ('items/harness/harness_magenta.png', 'items'),
    'orange_harness': ('items/harness/harness_orange.png', 'items'),
    'pink_harness': ('items/harness/harness_pink.png', 'items'),
    'purple_harness': ('items/harness/harness_purple.png', 'items'),
    'red_harness': ('items/harness/harness_red.png', 'items'),
    'white_harness': ('items/harness/harness_white.png', 'items'),
    'yellow_harness': ('items/harness/harness_yellow.png', 'items'),
    'black_cushion': ('items/black_cushion.png', 'items'),
    'blue_cushion': ('items/blue_cushion.png', 'items'),
    'brown_cushion': ('items/brown_cushion.png', 'items'),
    'cyan_cushion': ('items/cyan_cushion.png', 'items'),
    'gray_cushion': ('items/gray_cushion.png', 'items'),
    'green_cushion': ('items/green_cushion.png', 'items'),
    'light_blue_cushion': ('items/light_blue_cushion.png', 'items'),
    'light_gray_cushion': ('items/light_gray_cushion.png', 'items'),
    'lime_cushion': ('items/lime_cushion.png', 'items'),
    'magenta_cushion': ('items/magenta_cushion.png', 'items'),
    'orange_cushion': ('items/orange_cushion.png', 'items'),
    'pink_cushion': ('items/pink_cushion.png', 'items'),
    'purple_cushion': ('items/purple_cushion.png', 'items'),
    'red_cushion': ('items/red_cushion.png', 'items'),
    'white_cushion': ('items/white_cushion.png', 'items'),
    'yellow_cushion': ('items/yellow_cushion.png', 'items'),
    # spears (2025 drop — subfolder items/spear/)
    'copper_spear': ('items/spear/copper_spear.png', 'items'),
    'diamond_spear': ('items/spear/diamond_spear.png', 'items'),
    'golden_spear': ('items/spear/gold_spear.png', 'items'),
    'iron_spear': ('items/spear/iron_spear.png', 'items'),
    'netherite_spear': ('items/spear/netherite_spear.png', 'items'),
    'stone_spear': ('items/spear/stone_spear.png', 'items'),
    'wooden_spear': ('items/spear/wood_spear.png', 'items'),
    # nautilus armor (2025 drop — subfolder items/nautilus_armor/)
    'copper_nautilus_armor': ('items/nautilus_armor/copper_nautilus_armor.png', 'items'),
    'diamond_nautilus_armor': ('items/nautilus_armor/diamond_nautilus_armor.png', 'items'),
    'golden_nautilus_armor': ('items/nautilus_armor/gold_nautilus_armor.png', 'items'),
    'iron_nautilus_armor': ('items/nautilus_armor/iron_nautilus_armor.png', 'items'),
    'netherite_nautilus_armor': ('items/nautilus_armor/netherite_nautilus_armor.png', 'items'),
    # copper family
    'copper_block_tex': ('blocks/copper_block.png', 'blocks'),
    'copper_bars': ('blocks/copper_bars.png', 'blocks'),
    'exposed_copper_bars': ('blocks/exposed_copper_bars.png', 'blocks'),
    'oxidized_copper_bars': ('blocks/oxidized_copper_bars.png', 'blocks'),
    'weathered_copper_bars': ('blocks/weathered_copper_bars.png', 'blocks'),
    'copper_grate': ('blocks/copper_grate.png', 'blocks'),
    'exposed_copper_grate': ('blocks/exposed_copper_grate.png', 'blocks'),
    'oxidized_copper_grate': ('blocks/oxidized_copper_grate.png', 'blocks'),
    'weathered_copper_grate': ('blocks/weathered_copper_grate.png', 'blocks'),
    'copper_bulb': ('blocks/copper_bulb.png', 'blocks'),
    'exposed_copper_bulb': ('blocks/exposed_copper_bulb.png', 'blocks'),
    'oxidized_copper_bulb': ('blocks/oxidized_copper_bulb.png', 'blocks'),
    'weathered_copper_bulb': ('blocks/weathered_copper_bulb.png', 'blocks'),
    'copper_chain': ('items/copper_chain.png', 'blocks'),
    'exposed_copper_chain': ('items/exposed_copper_chain.png', 'blocks'),
    'oxidized_copper_chain': ('items/oxidized_copper_chain.png', 'blocks'),
    'weathered_copper_chain': ('items/weathered_copper_chain.png', 'blocks'),
    'copper_lantern': ('blocks/copper_lantern.png', 'blocks'),
    'exposed_copper_lantern': ('blocks/exposed_copper_lantern.png', 'blocks'),
    'oxidized_copper_lantern': ('blocks/oxidized_copper_lantern.png', 'blocks'),
    'weathered_copper_lantern': ('blocks/weathered_copper_lantern.png', 'blocks'),
    'copper_torch': ('blocks/copper_torch.png', 'blocks'),
    'copper_trapdoor': ('blocks/copper_trapdoor.png', 'blocks'),
    'exposed_copper_trapdoor': ('blocks/exposed_copper_trapdoor.png', 'blocks'),
    'oxidized_copper_trapdoor': ('blocks/oxidized_copper_trapdoor.png', 'blocks'),
    'weathered_copper_trapdoor': ('blocks/weathered_copper_trapdoor.png', 'blocks'),
    'chiseled_copper': ('blocks/chiseled_copper.png', 'blocks'),
    'exposed_chiseled_copper': ('blocks/exposed_chiseled_copper.png', 'blocks'),
    'oxidized_chiseled_copper': ('blocks/oxidized_chiseled_copper.png', 'blocks'),
    'weathered_chiseled_copper': ('blocks/weathered_chiseled_copper.png', 'blocks'),
    'cut_copper': ('blocks/cut_copper.png', 'blocks'),
    'exposed_cut_copper': ('blocks/exposed_cut_copper.png', 'blocks'),
    'oxidized_cut_copper': ('blocks/oxidized_cut_copper.png', 'blocks'),
    'weathered_cut_copper': ('blocks/weathered_cut_copper.png', 'blocks'),
    'cut_copper_slab': ('blocks/cut_copper.png', 'blocks'),
    'exposed_cut_copper_slab': ('blocks/exposed_cut_copper.png', 'blocks'),
    'oxidized_cut_copper_slab': ('blocks/oxidized_cut_copper.png', 'blocks'),
    'weathered_cut_copper_slab': ('blocks/weathered_cut_copper.png', 'blocks'),
    'cut_copper_stairs': ('blocks/cut_copper.png', 'blocks'),
    'exposed_cut_copper_stairs': ('blocks/exposed_cut_copper.png', 'blocks'),
    'oxidized_cut_copper_stairs': ('blocks/oxidized_cut_copper.png', 'blocks'),
    'weathered_cut_copper_stairs': ('blocks/weathered_cut_copper.png', 'blocks'),
    'exposed_copper': ('blocks/exposed_copper.png', 'blocks'),
    'oxidized_copper': ('blocks/oxidized_copper.png', 'blocks'),
    'weathered_copper': ('blocks/weathered_copper.png', 'blocks'),
    'copper_door': ('items/copper_door.png', 'items'),
    'exposed_copper_door': ('items/exposed_copper_door.png', 'items'),
    'oxidized_copper_door': ('items/oxidized_copper_door.png', 'items'),
    'weathered_copper_door': ('items/weathered_copper_door.png', 'items'),
    'exposed_lightning_rod': ('blocks/lightning_rod.png', 'blocks'),
    'oxidized_lightning_rod': ('blocks/lightning_rod.png', 'blocks'),
    'weathered_lightning_rod': ('blocks/lightning_rod.png', 'blocks'),
    'copper_chest': ('blocks/copper_chest_inventory_front.png', 'items'),
    'exposed_copper_chest': ('blocks/exposed_copper_chest_inventory_front.png', 'items'),
    'oxidized_copper_chest': ('blocks/oxidized_copper_chest_inventory_front.png', 'items'),
    'weathered_copper_chest': ('blocks/weathered_copper_chest_inventory_front.png', 'items'),
    # copper tools + armor (Copper Age drop)
    'copper_sword': ('items/copper_sword.png', 'items'),
    'copper_pickaxe': ('items/copper_pickaxe.png', 'items'),
    'copper_axe': ('items/copper_axe.png', 'items'),
    'copper_shovel': ('items/copper_shovel.png', 'items'),
    'copper_hoe': ('items/copper_hoe.png', 'items'),
    'copper_helmet': ('items/copper_helmet.png', 'items'),
    'copper_chestplate': ('items/copper_chestplate.png', 'items'),
    'copper_leggings': ('items/copper_leggings.png', 'items'),
    'copper_boots': ('items/copper_boots.png', 'items'),
    'copper_horse_armor': ('items/copper_horse_armor.png', 'items'),
    # misc blocks
    'cobbled_deepslate': ('blocks/deepslate/cobbled_deepslate.png', 'blocks'),
    'polished_deepslate': ('blocks/deepslate/polished_deepslate.png', 'blocks'),
    'deepslate_copper_ore': ('blocks/deepslate/deepslate_copper_ore.png', 'blocks'),
    'deepslate_lapis_ore': ('blocks/deepslate/deepslate_lapis_ore.png', 'blocks'),
    'tuff': ('blocks/tuff.png', 'blocks'),
    'polished_tuff': ('blocks/polished_tuff.png', 'blocks'),
    'tuff_bricks': ('blocks/tuff_bricks.png', 'blocks'),
    'polished_blackstone': ('blocks/polished_blackstone.png', 'blocks'),
    'prismarine_bricks': ('blocks/prismarine_bricks.png', 'blocks'),
    'resin_bricks': ('blocks/resin_bricks.png', 'blocks'),
    'crimson_slab': ('blocks/huge_fungus/crimson_planks.png', 'blocks'),
    'warped_slab': ('blocks/huge_fungus/warped_planks.png', 'blocks'),
    'mangrove_slab': ('blocks/mangrove_planks.png', 'blocks'),
    'bamboo_slab': ('blocks/bamboo_planks.png', 'blocks'),
    'cobbled_deepslate_slab': ('blocks/deepslate/cobbled_deepslate.png', 'blocks'),
    'cobbled_deepslate_stairs': ('blocks/deepslate/cobbled_deepslate.png', 'blocks'),
    'cobbled_deepslate_wall': ('blocks/deepslate/cobbled_deepslate.png', 'blocks'),
    'deepslate_brick_slab': ('blocks/deepslate/deepslate_bricks.png', 'blocks'),
    'polished_deepslate_slab': ('blocks/deepslate/polished_deepslate.png', 'blocks'),
    'polished_blackstone_slab': ('blocks/polished_blackstone.png', 'blocks'),
    'tuff_slab': ('blocks/tuff.png', 'blocks'),
    'tuff_brick_slab': ('blocks/tuff_bricks.png', 'blocks'),
    'tuff_stairs': ('blocks/tuff.png', 'blocks'),
    'tuff_wall': ('blocks/tuff.png', 'blocks'),
    'tuff_brick_stairs': ('blocks/tuff_bricks.png', 'blocks'),
    'tuff_brick_wall': ('blocks/tuff_bricks.png', 'blocks'),
    'resin_brick_slab': ('blocks/resin_bricks.png', 'blocks'),
    'resin_brick_stairs': ('blocks/resin_bricks.png', 'blocks'),
    'resin_brick_wall': ('blocks/resin_bricks.png', 'blocks'),
    'red_sandstone_slab': ('blocks/red_sandstone_normal.png', 'blocks'),
    'smooth_sandstone': ('blocks/sandstone_smooth.png', 'blocks'),
    'smooth_red_sandstone': ('blocks/red_sandstone_smooth.png', 'blocks'),
    'smooth_quartz': ('blocks/quartz_block_bottom.png', 'blocks'),
    'chiseled_red_sandstone': ('blocks/red_sandstone_carved.png', 'blocks'),
    'cut_red_sandstone': ('blocks/red_sandstone_smooth.png', 'blocks'),
    'cut_sandstone': ('blocks/sandstone_cut.png', 'blocks'),
    'prismarine': ('blocks/prismarine_rough.png', 'blocks'),
    'dark_prismarine': ('blocks/prismarine_dark.png', 'blocks'),
    'prismarine_brick_slab': ('blocks/prismarine_bricks.png', 'blocks'),
    'prismarine_slab': ('blocks/prismarine_rough.png', 'blocks'),
    'mud': ('blocks/mud.png', 'blocks'),
    'packed_mud': ('blocks/packed_mud.png', 'blocks'),
    'mud_bricks': ('blocks/mud_bricks.png', 'blocks'),
    'mud_brick_slab': ('blocks/mud_bricks.png', 'blocks'),
    'mud_brick_stairs': ('blocks/mud_bricks.png', 'blocks'),
    'mud_brick_wall': ('blocks/mud_bricks.png', 'blocks'),
    'pointed_dripstone': ('blocks/pointed_dripstone_up_tip.png', 'blocks'),
    'lodestone_compass': ('items/lodestonecompass_item.png', 'items'),
    'golden_dandelion': ('blocks/golden_dandelion.png', 'blocks'),
    'disc_fragment_5': ('items/disc_fragment_5.png', 'items'),
    'snow': ('blocks/snow.png', 'blocks'),
    'shelf_mushroom': ('blocks/shelf_mushroom_small.png', 'items'),
    'creeper_head': ('entity/skulls/creeper.png', 'items'),
    'wither_skeleton_skull': ('entity/skulls/wither_skeleton.png', 'items'),
    'cactus': ('blocks/cactus_flower.png', 'blocks'),
    'carved_pumpkin': ('blocks/pumpkin_face_off.png', 'blocks'),
    'wet_sponge': ('blocks/sponge_wet.png', 'blocks'),
    'mangrove_roots': ('blocks/mangrove_roots_side.png', 'blocks'),
    'pale_moss_block': ('blocks/pale_moss_block.png', 'blocks'),
    'bamboo_block': ('blocks/bamboo_block.png', 'blocks'),
    'stripped_bamboo_block': ('blocks/stripped_bamboo_block.png', 'blocks'),
    'exposed_copper_grate_stairs': ('blocks/exposed_copper_grate.png', 'blocks'),
    'copper_golem_statue': ('blocks/copper_block.png', 'blocks'),
    'exposed_copper_golem_statue': ('blocks/exposed_copper.png', 'blocks'),
    'oxidized_copper_golem_statue': ('blocks/oxidized_copper.png', 'blocks'),
    'weathered_copper_golem_statue': ('blocks/weathered_copper.png', 'blocks'),
    'pale_oak_boat': ('items/pale_oak_boat.png', 'items'),
    'poplar_boat': ('items/poplar_boat.png', 'items'),
    'pale_oak_chest_boat': ('items/pale_oak_chest_boat.png', 'items'),
    'poplar_chest_boat': ('items/poplar_chest_boat.png', 'items'),
    'cherry_chest_boat': ('items/cherry_chest_boat.png', 'items'),
    'mangrove_chest_boat': ('items/mangrove_chest_boat.png', 'items'),
    'bamboo_chest_raft': ('items/bamboo_chest_raft.png', 'items'),
    'acacia_chest_boat': ('items/acacia_chest_boat.png', 'items'),
    'birch_chest_boat': ('items/birch_chest_boat.png', 'items'),
    'dark_oak_chest_boat': ('items/dark_oak_chest_boat.png', 'items'),
    'jungle_chest_boat': ('items/jungle_chest_boat.png', 'items'),
    'spruce_chest_boat': ('items/spruce_chest_boat.png', 'items'),
    'oak_chest_boat': ('items/oak_chest_boat.png', 'items'),
    'field_masoned_banner_pattern': ('items/field_masoned_banner_pattern.png', 'items'),
    'guster_banner_pattern': ('items/guster_banner_pattern.png', 'items'),
    'flow_banner_pattern': ('items/flow_banner_pattern.png', 'items'),
    'globe_banner_pattern': ('items/globe_banner_pattern.png', 'items'),
    'piglin_banner_pattern': ('items/piglin_banner_pattern.png', 'items'),
    'creeper_banner_pattern': ('items/creeper_banner_pattern.png', 'items'),
    'skull_banner_pattern': ('items/skull_banner_pattern.png', 'items'),
    'flower_banner_pattern': ('items/flower_banner_pattern.png', 'items'),
    'mojang_banner_pattern': ('items/mojang_banner_pattern.png', 'items'),
    'bordure_indented_banner_pattern': ('items/bordure_indented_banner_pattern.png', 'items'),
    # armor trims
    'netherite_upgrade_smithing_template': ('items/netherite_upgrade_smithing_template.png', 'items'),
    'sentry_armor_trim_smithing_template': ('items/sentry_armor_trim_smithing_template.png', 'items'),
    'vex_armor_trim_smithing_template': ('items/vex_armor_trim_smithing_template.png', 'items'),
    'wild_armor_trim_smithing_template': ('items/wild_armor_trim_smithing_template.png', 'items'),
    'coast_armor_trim_smithing_template': ('items/coast_armor_trim_smithing_template.png', 'items'),
    'dune_armor_trim_smithing_template': ('items/dune_armor_trim_smithing_template.png', 'items'),
    'wayfinder_armor_trim_smithing_template': ('items/wayfinder_armor_trim_smithing_template.png', 'items'),
    'raiser_armor_trim_smithing_template': ('items/raiser_armor_trim_smithing_template.png', 'items'),
    'shaper_armor_trim_smithing_template': ('items/shaper_armor_trim_smithing_template.png', 'items'),
    'host_armor_trim_smithing_template': ('items/host_armor_trim_smithing_template.png', 'items'),
    'ward_armor_trim_smithing_template': ('items/ward_armor_trim_smithing_template.png', 'items'),
    'silence_armor_trim_smithing_template': ('items/silence_armor_trim_smithing_template.png', 'items'),
    'tide_armor_trim_smithing_template': ('items/tide_armor_trim_smithing_template.png', 'items'),
    'snout_armor_trim_smithing_template': ('items/snout_armor_trim_smithing_template.png', 'items'),
    'rib_armor_trim_smithing_template': ('items/rib_armor_trim_smithing_template.png', 'items'),
    'eye_armor_trim_smithing_template': ('items/eye_armor_trim_smithing_template.png', 'items'),
    'spire_armor_trim_smithing_template': ('items/spire_armor_trim_smithing_template.png', 'items'),
    'bolt_armor_trim_smithing_template': ('items/bolt_armor_trim_smithing_template.png', 'items'),
    'flow_armor_trim_smithing_template': ('items/flow_armor_trim_smithing_template.png', 'items'),
}

# Names that should map to an EXISTING site texture instead of a download.
# bedrock-name -> existing site slug
ALIAS_EXISTING = {
    # tags / any-variant names
    'planks': 'oak-planks', 'log': 'oak-log', 'log2': 'acacia-log',
    'wood': 'oak-log', 'wooden_slabs': 'oak-slab', 'slime_ball': 'slimeball',
    'slime': 'slime-block', 'coals': 'coal', 'logs': 'oak-log',
    'logs_that_burn': 'oak-log', 'trim_materials': 'iron-ingot',
    'trim_templates': 'netherite-upgrade-smithing-template',
    'soul_fire_base_blocks': 'soul-sand', 'mushrooms_for_stew': 'red-mushroom',
    'stone_crafting_materials': 'cobblestone', 'stone_tool_materials': 'cobblestone',
    'metal_nuggets': 'iron-nugget', 'trimmable_armors': 'iron-chestplate',
    'base_stone': 'stone', 'stone_slab': 'stone-slab',
    'normal_stone_slab': 'stone-slab', 'crimson_slab': 'crimson-slab' ,
    'warped_slab': 'warped-slab', 'nether_brick_slab': 'nether-brick-slab',
    'bamboo_slab': 'bamboo-slab',
    # waxed copper = same look as regular copper
    'waxed_copper': 'copper-block', 'waxed_exposed_copper': 'exposed-copper',
    'waxed_oxidized_copper': 'oxidized-copper', 'waxed_weathered_copper': 'weathered-copper',
    'waxed_cut_copper': 'cut-copper', 'waxed_exposed_cut_copper': 'exposed-cut-copper',
    'waxed_oxidized_cut_copper': 'oxidized-cut-copper', 'waxed_weathered_cut_copper': 'weathered-cut-copper',
    'waxed_cut_copper_slab': 'cut-copper-slab', 'waxed_exposed_cut_copper_slab': 'exposed-cut-copper-slab',
    'waxed_oxidized_cut_copper_slab': 'oxidized-cut-copper-slab', 'waxed_weathered_cut_copper_slab': 'weathered-cut-copper-slab',
    'waxed_copper_bulb': 'copper-bulb', 'waxed_exposed_copper_bulb': 'exposed-copper-bulb',
    'waxed_oxidized_copper_bulb': 'oxidized-copper-bulb', 'waxed_weathered_copper_bulb': 'weathered-copper-bulb',
    'waxed_chiseled_copper': 'chiseled-copper', 'waxed_exposed_chiseled_copper': 'exposed-chiseled-copper',
    'waxed_oxidized_chiseled_copper': 'oxidized-chiseled-copper', 'waxed_weathered_chiseled_copper': 'weathered-chiseled-copper',
    'waxed_copper_grate': 'copper-grate', 'waxed_exposed_copper_grate': 'exposed-copper-grate',
    'waxed_oxidized_copper_grate': 'oxidized-copper-grate', 'waxed_weathered_copper_grate': 'weathered-copper-grate',
    'waxed_copper_trapdoor': 'copper-trapdoor', 'waxed_exposed_copper_trapdoor': 'exposed-copper-trapdoor',
    'waxed_oxidized_copper_trapdoor': 'oxidized-copper-trapdoor', 'waxed_weathered_copper_trapdoor': 'weathered-copper-trapdoor',
    'waxed_copper_door': 'copper-door', 'waxed_exposed_copper_door': 'exposed-copper-door',
    'waxed_oxidized_copper_door': 'oxidized-copper-door', 'waxed_weathered_copper_door': 'weathered-copper-door',
    'waxed_copper_chest': 'copper-chest', 'waxed_exposed_copper_chest': 'exposed-copper-chest',
    'waxed_oxidized_copper_chest': 'oxidized-copper-chest', 'waxed_weathered_copper_chest': 'weathered-copper-chest',
    'waxed_copper_bars': 'copper-bars', 'waxed_exposed_copper_bars': 'exposed-copper-bars',
    'waxed_oxidized_copper_bars': 'oxidized-copper-bars', 'waxed_weathered_copper_bars': 'weathered-copper-bars',
    'waxed_copper_chain': 'copper-chain', 'waxed_exposed_copper_chain': 'exposed-copper-chain',
    'waxed_oxidized_copper_chain': 'oxidized-copper-chain', 'waxed_weathered_copper_chain': 'weathered-copper-chain',
    'waxed_copper_lantern': 'copper-lantern', 'waxed_exposed_copper_lantern': 'exposed-copper-lantern',
    'waxed_oxidized_copper_lantern': 'oxidized-copper-lantern', 'waxed_weathered_copper_lantern': 'weathered-copper-lantern',
    'waxed_copper_golem_statue': 'copper-golem-statue', 'waxed_exposed_copper_golem_statue': 'exposed-copper-golem-statue',
    'waxed_oxidized_copper_golem_statue': 'oxidized-copper-golem-statue', 'waxed_weathered_copper_golem_statue': 'weathered-copper-golem-statue',
    # wool slabs/stairs -> use wool texture
    **{f'{c}_wool_slab': f"{c.replace('_', '-')}-wool" for c in [
        'black', 'blue', 'brown', 'cyan', 'gray', 'green', 'light_blue', 'light_gray',
        'lime', 'magenta', 'orange', 'pink', 'purple', 'red', 'white', 'yellow']},
    **{f'{c}_wool_stairs': f"{c.replace('_', '-')}-wool" for c in [
        'black', 'blue', 'brown', 'cyan', 'gray', 'green', 'light_blue', 'light_gray',
        'lime', 'magenta', 'orange', 'pink', 'purple', 'red', 'white', 'yellow']},
    # misc
    'frame': 'item-frame',
    # old bedrock names (added by fetch-missing-tex.py)
    'golden_rail': 'powered-rail',
    'detector_rail': 'detector-rail',
    'glow_frame': 'glow-item-frame',
    'chest_minecart': 'minecart-with-chest',
    'hopper_minecart': 'minecart-with-hopper',
    'tnt_minecart': 'minecart-with-tnt',
    'furnace_minecart': 'minecart-with-furnace',
    'command_block_minecart': 'minecart-with-command-block',
    'deepslate_brick': 'deepslate-bricks',
    'deepslate_tile': 'deepslate-tiles',
    'end_brick': 'end-stone-bricks',
    'netherbrick': 'nether-brick-item',
    'quartz_ore': 'nether-quartz-ore',
    'wet_sponge': 'sponge',
    'moss_carpet': 'moss-block',
    'stonecutter_block': 'stonecutter',
    'wooden_button': 'oak-button',
    'wooden_pressure_plate': 'oak-pressure-plate',
    'wooden_door': 'oak-door',
    'waxed_lightning_rod': 'lightning-rod',
    'waxed_exposed_lightning_rod': 'lightning-rod',
    'waxed_oxidized_lightning_rod': 'lightning-rod',
    'waxed_weathered_lightning_rod': 'lightning-rod', 'netherbrick': 'nether-brick', 'nether_brick': 'nether-brick',
    'brick_block': 'bricks', 'quartz_ore': 'nether-quartz-ore',
    'lapis_ore': 'lapis-lazuli-ore',
    'hardened_clay': 'terracotta', 'end_bricks': 'end-stone-bricks',
    'oak_wood': 'oak-log',
    'sculk_sensor': 'sculk-sensor', 'soul_soil': 'soul-soil',
    'lapis_ore': 'lapis-lazuli-ore', 'smooth_stone_double_slab': 'smooth-stone-slab',
}

def site_slug(name):
    """bedrock name -> site slug (exact existing filename or hyphenated)."""
    n = name.replace('minecraft:', '')
    if n in ALIAS_EXISTING:
        return ALIAS_EXISTING[n], True
    h = n.replace('_', '-')
    return h, False


def listdir_png(d):
    if not os.path.isdir(d):
        return set()
    return {f[:-4] for f in os.listdir(d) if f.endswith('.png')}


def download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'minebed-tex-fetch'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    with open(dest, 'wb') as f:
        f.write(data)
    return len(data)


def main():
    items_png = listdir_png(ITEMS_DIR) | listdir_png(BLOCKS_DIR)

    # figure out which names we need: all names used in recipes + outputs
    with open(os.path.join(BEDROCK_DATA, 'recipes.json')) as f:
        bedrock = json.load(f)['recipes']
    needed = set()
    for r in bedrock:
        if r['type'] == 'UserDataShapelessRecipe':
            continue
        if r.get('tag') in ('campfire', 'soul_campfire', 'cartography_table'):
            continue
        if r['type'] in ('MapCloningRecipe', 'MapExtendingRecipe', 'MapLockingRecipe',
                         'MapUpgradingRecipe', 'BookCloningRecipe', 'DecoratedPotRecipe',
                         'RepairItemRecipe', 'BannerAddPatternRecipe', 'BannerDuplicateRecipe',
                         'FireworksRecipe', 'ShieldRecipe'):
            continue
        for res in r.get('results', []):
            if res.get('name'):
                needed.add(res['name'])
        for ing in r.get('ingredients', []):
            if ing.get('name'):
                needed.add(ing['name'])

    jobs = []
    skipped_have = 0
    for name in sorted(needed):
        n = name.replace('minecraft:', '')
        slug, is_alias = site_slug(n)
        if is_alias:
            continue
        if slug in items_png:  # already exists locally
            skipped_have += 1
            continue
        if n not in TEX_MAP:
            continue
        samples_path, folder = TEX_MAP[n]
        target = os.path.join(ITEMS_DIR if folder == 'items' else BLOCKS_DIR, slug + '.png')
        jobs.append((n, samples_path, target, slug))

    print(f'needed names: {len(needed)}')
    print(f'already have local texture: {skipped_have}')
    print(f'to download: {len(jobs)}')
    if DRY:
        for j in jobs:
            print('  DRY', j[0], '->', j[3])
        return

    ok, fail = 0, 0
    failed = []

    def work(job):
        n, samples_path, target, slug = job
        try:
            size = download(f'{RAW}/{samples_path}', target)
            return (n, True, size)
        except Exception as e:
            return (n, False, str(e))

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for n, success, info in ex.map(work, jobs):
            if success:
                ok += 1
            else:
                fail += 1
                failed.append((n, info))

    print(f'downloaded OK: {ok}, failed: {fail}')
    for n, err in failed:
        print('  FAIL', n, '->', err)


if __name__ == '__main__':
    main()
