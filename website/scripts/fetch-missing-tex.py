#!/usr/bin/env python3
"""
Fetch ALL missing recipe textures from Mojang's bedrock-samples repo using a
full texture-path index (GitHub trees API, cached in /tmp/bedrock-tex-paths.json).

Resolution order per bedrock item name:
  1. alias to an existing local texture (ALIAS_EXISTING + ALIAS_EXTRA)
  2. already on disk (hyphen or underscore slug)
  3. name transforms (old bedrock naming -> samples naming):
       X_glazed_terracotta  -> glazed_terracotta_X
       X_concrete_powder    -> concrete_powder_X
       X_stained_glass_pane -> glass_pane_top_X
       X_stained_glass      -> glass_X
       X_wool               -> wool_colored_X
       X_sign               -> entity/sign_X (darkoak fixup)
  4. MANUAL overrides (multi-face blocks -> side/top texture)
  5. exact basename match anywhere in the samples tree
  6. family rules (vanilla has no dedicated textures):
       X_slab/stairs/wall   -> base texture (base, base+s, base+_planks, base+_bricks)
       X_carpet             -> X wool texture
       X_button / X_pressure_plate -> X planks texture
       X_fence              -> oak fence icon; X_fence_gate -> fence gate icon

Usage: python3 scripts/fetch-missing-tex.py [--dry]
"""
import json
import os
import re
import shutil
import sys
import urllib.request
import concurrent.futures
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS_DIR = os.path.join(ROOT, 'public', 'textures', 'items')
BLOCKS_DIR = os.path.join(ROOT, 'public', 'textures', 'blocks')
BEDROCK_DATA = '/home/z/work/bedrock-data'
TREE_CACHE = '/tmp/bedrock-tex-paths.json'
RAW = 'https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/textures'
# optional: set GITHUB_TOKEN env var to avoid API rate limits (never hardcode!)
GH_TOKEN = os.environ.get('GITHUB_TOKEN', '')

DRY = '--dry' in sys.argv

# extra aliases beyond fetch-bedrock-textures.ALIAS_EXISTING.
# these are ALSO appended to that script's dict by this run (see bottom).
ALIAS_EXTRA = {
    # old bedrock name -> existing site slug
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
    # family fallbacks (vanilla shares icons)
    'moss_carpet': 'moss-block',
    'stonecutter_block': 'stonecutter',
    'wooden_button': 'oak-button',
    'wooden_pressure_plate': 'oak-pressure-plate',
    'wooden_door': 'oak-door',
    'waxed_lightning_rod': 'lightning-rod',
    'waxed_exposed_lightning_rod': 'lightning-rod',
    'waxed_oxidized_lightning_rod': 'lightning-rod',
    'waxed_weathered_lightning_rod': 'lightning-rod',
}

# multi-face blocks: item icon = one representative face
MANUAL = {
    'sponge': 'blocks/sponge.png',
    'beehive': 'blocks/beehive_side.png',
    'chiseled_bookshelf': 'blocks/chiseled_bookshelf_side.png',
    'chiseled_quartz_block': 'blocks/quartz_block_chiseled.png',
    'crafter': 'blocks/crafter_north.png',
    'creaking_heart': 'blocks/creaking_heart_side_dormant.png',
    'dried_ghast': 'blocks/dried_ghast_state_1_front.png',
    'honeycomb_block': 'blocks/honeycomb.png',
    'calibrated_sculk_sensor': 'blocks/calibrated_sculk_sensor_top.png',
    'decorated_pot': 'blocks/decorated_pot_side.png',
    'sculk_vein': 'blocks/sculk_vein.png',
    'lit_pumpkin': 'blocks/pumpkin_face_on.png',
    'melon_block': 'blocks/melon_side.png',
    'polished_basalt': 'blocks/polished_basalt_side.png',
    'muddy_mangrove_roots': 'blocks/muddy_mangrove_roots_side.png',
    'snow_layer': 'blocks/snow.png',
    'scaffolding': 'ui/Scaffolding.png',
}

# load alias map from the older fetch script (single source of truth)
spec = importlib.util.spec_from_file_location(
    'ftex', os.path.join(ROOT, 'scripts', 'fetch-bedrock-textures.py'))
ftex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ftex)
ALIAS_EXISTING = dict(ftex.ALIAS_EXISTING)
ALIAS_EXISTING.update(ALIAS_EXTRA)


def get_tree_paths():
    """All png paths under resource_pack/textures (cached)."""
    if os.path.exists(TREE_CACHE):
        with open(TREE_CACHE) as f:
            return json.load(f)

    def gh(url):
        headers = {
            'User-Agent': 'minebed-tex-fetch',
            'Accept': 'application/vnd.github+json'}
        if GH_TOKEN:
            headers['Authorization'] = f'token {GH_TOKEN}'
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)

    top = gh('https://api.github.com/repos/Mojang/bedrock-samples/git/trees/main')
    rp_sha = next(t['sha'] for t in top['tree'] if t['path'] == 'resource_pack')
    rp = gh(f'https://api.github.com/repos/Mojang/bedrock-samples/git/trees/{rp_sha}')
    tex_sha = next(t['sha'] for t in rp['tree'] if t['path'] == 'textures')
    tex = gh(f'https://api.github.com/repos/Mojang/bedrock-samples/git/trees/{tex_sha}?recursive=1')
    if tex.get('truncated'):
        print('WARNING: tree listing truncated — some paths may be missing')
    paths = [t['path'] for t in tex['tree'] if t['path'].endswith('.png')]
    with open(TREE_CACHE, 'w') as f:
        json.dump(paths, f)
    return paths


def listdir_png(d):
    if not os.path.isdir(d):
        return set()
    return {f[:-4] for f in os.listdir(d) if f.endswith('.png')}


def download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'minebed-tex-fetch'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    if not data.startswith(b'\x89PNG'):
        raise ValueError('not a PNG')
    with open(dest, 'wb') as f:
        f.write(data)
    return len(data)


def needed_names():
    """All item names used by importable bedrock recipes (inputs + outputs)."""
    with open(os.path.join(BEDROCK_DATA, 'recipes.json')) as f:
        bedrock = json.load(f)['recipes']
    SKIP_TYPES = {'MapCloningRecipe', 'MapExtendingRecipe', 'MapLockingRecipe',
                  'MapUpgradingRecipe', 'BookCloningRecipe', 'DecoratedPotRecipe',
                  'RepairItemRecipe', 'BannerAddPatternRecipe', 'BannerDuplicateRecipe',
                  'FireworksRecipe', 'ShieldRecipe', 'UserDataShapelessRecipe'}
    SKIP_TAGS = {'campfire', 'soul_campfire', 'cartography_table', 'deprecated'}
    needed = set()
    for r in bedrock:
        if r['type'] in SKIP_TYPES or r.get('tag') in SKIP_TAGS:
            continue
        for res in r.get('results', []):
            if res.get('name'):
                needed.add(res['name'].replace('minecraft:', ''))
        for ing in r.get('ingredients', []):
            if ing.get('name'):
                needed.add(ing['name'].replace('minecraft:', ''))
    return needed


def transform_candidates(n):
    """Old bedrock naming -> samples texture path candidates."""
    m = re.match(r'^([a-z_]+?)_glazed_terracotta$', n)
    if m:
        return [f'blocks/glazed_terracotta_{m.group(1)}.png',
                f'blocks/glazed_terracotta_silver.png']
    m = re.match(r'^([a-z_]+?)_concrete_powder$', n)
    if m:
        return [f'blocks/concrete_powder_{m.group(1)}.png',
                f'blocks/concrete_powder_silver.png']
    m = re.match(r'^([a-z_]+?)_stained_glass_pane$', n)
    if m:
        return [f'blocks/glass_pane_top_{m.group(1)}.png',
                f'blocks/glass_pane_top_silver.png']
    m = re.match(r'^([a-z_]+?)_stained_glass$', n)
    if m:
        return [f'blocks/glass_{m.group(1)}.png', f'blocks/glass_silver.png']
    m = re.match(r'^([a-z_]+?)_wool$', n)
    if m:
        return [f'blocks/wool_colored_{m.group(1)}.png',
                f'blocks/wool_colored_silver.png']
    m = re.match(r'^([a-z_]+?)_sign$', n)
    if m:
        w = m.group(1).replace('dark_oak', 'darkoak')
        return [f'entity/sign_{w}.png', f'items/sign_{w}.png']
    return []


def main():
    paths = get_tree_paths()
    by_base = {}
    for p in paths:
        by_base.setdefault(p.split('/')[-1][:-4], p)

    have = listdir_png(ITEMS_DIR) | listdir_png(BLOCKS_DIR)

    jobs = []       # (name, samples_path, target_file)
    copies = []     # (variant_slug, local_source_slug)  — resolved after downloads
    unresolvable = set()

    def target_for(path, slug):
        return os.path.join(BLOCKS_DIR if path.startswith('blocks/') else ITEMS_DIR, slug + '.png')

    def ensure_local(cand_name):
        """Make sure texture for bedrock name cand_name exists locally.
        Returns the local slug or None."""
        if cand_name in ALIAS_EXISTING:
            alias = ALIAS_EXISTING[cand_name]
            if alias in have:
                return alias
        h = cand_name.replace('_', '-')
        if h in have:
            return h
        u = cand_name
        if u in have:
            return u
        p = by_base.get(cand_name)
        if p:
            jobs.append((cand_name, p, target_for(p, h)))
            have.add(h)
            return h
        return None

    for n in sorted(needed_names()):
        if n in ALIAS_EXISTING:
            continue
        slug_h = n.replace('_', '-')
        if slug_h in have or n in have:
            continue  # already on disk

        # 3. name transforms
        tc = transform_candidates(n)
        for p in tc:
            if p in by_base.values() or p.split('/')[-1][:-4] in by_base:
                jobs.append((n, p, target_for(p, slug_h)))
                have.add(slug_h)
                break
        else:
            # 4. manual overrides
            if n in MANUAL:
                p = MANUAL[n]
                jobs.append((n, p, target_for(p, slug_h)))
                have.add(slug_h)
                continue
            # 5. exact basename in the samples tree
            if n in by_base:
                p = by_base[n]
                jobs.append((n, p, target_for(p, slug_h)))
                have.add(slug_h)
                continue
            # 6a. slab / stairs / wall -> base texture
            m = re.match(r'^(.+?)_(slab|stairs|wall)$', n)
            if m:
                base = m.group(1).replace('normal_stone', 'stone')
                for cand in (base, base + 's', base + '_planks', base + '_bricks'):
                    got = ensure_local(cand)
                    if got:
                        copies.append((slug_h, got))
                        have.add(slug_h)
                        break
                else:
                    unresolvable.add(n)
                continue
            # 6b. carpet -> wool
            m = re.match(r'^([a-z_]+?)_carpet$', n)
            if m:
                got = ensure_local(m.group(1) + '_wool') or ensure_local(m.group(1))
                if got:
                    copies.append((slug_h, got))
                    have.add(slug_h)
                else:
                    unresolvable.add(n)
                continue
            # 6c. button / pressure plate -> planks
            m = re.match(r'^([a-z_]+?)_(button|pressure_plate)$', n)
            if m:
                got = ensure_local(m.group(1) + '_planks') or ensure_local(m.group(1))
                if got:
                    copies.append((slug_h, got))
                    have.add(slug_h)
                else:
                    unresolvable.add(n)
                continue
            # 6d. fence / fence gate -> shared icons
            m = re.match(r'^([a-z_]+?)_fence_gate$', n)
            if m:
                if 'fence-gate' in have:
                    copies.append((slug_h, 'fence-gate'))
                    have.add(slug_h)
                    continue
            m = re.match(r'^([a-z_]+?)_fence$', n)
            if m:
                if 'oak-fence' in have:
                    copies.append((slug_h, 'oak-fence'))
                    have.add(slug_h)
                    continue
            unresolvable.add(n)

    print(f'to download: {len(jobs)} | to copy: {len(copies)} | unresolvable: {len(unresolvable)}')
    if unresolvable:
        print('  UNRESOLVABLE:', ', '.join(sorted(unresolvable)))
    if DRY:
        for n, p, t in jobs:
            print('  DRY', n, '->', p)
        for s, src in copies:
            print('  COPY', s, '<-', src)
        return

    ok, fail = 0, 0
    failed = []

    def work(job):
        n, p, target = job
        try:
            size = download(f'{RAW}/{p}', target)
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

    copied, copy_fail = 0, []
    for slug, src_slug in copies:
        dst = os.path.join(BLOCKS_DIR, slug + '.png')
        if os.path.exists(dst):
            copied += 1
            continue
        src = None
        for folder in (ITEMS_DIR, BLOCKS_DIR):
            cand = os.path.join(folder, src_slug + '.png')
            if os.path.exists(cand):
                src = cand
                break
        if src:
            shutil.copyfile(src, dst)
            copied += 1
        else:
            copy_fail.append((slug, src_slug))

    print(f'downloaded OK: {ok}, failed: {fail}, copied variants: {copied}')
    for n, err in failed:
        print('  FAIL-DL', n, '->', err)
    for s, src in copy_fail:
        print('  FAIL-COPY', s, '<-', src)

    # ── append ALIAS_EXTRA into fetch-bedrock-textures.py (single source) ──
    ftex_path = os.path.join(ROOT, 'scripts', 'fetch-bedrock-textures.py')
    with open(ftex_path, encoding='utf-8') as f:
        src = f.read()
    marker = "    # misc\n    'frame': 'item-frame',"
    if marker in src and "ALIAS_EXTRA" not in src:
        extra_lines = ['    # old bedrock names (added by fetch-missing-tex.py)'] + \
                      [f"    '{k}': '{v}'," for k, v in ALIAS_EXTRA.items()]
        block = '\n'.join(extra_lines)
        src = src.replace(marker, marker + '\n' + block, 1)
        with open(ftex_path, 'w', encoding='utf-8') as f:
            f.write(src)
        print('appended ALIAS_EXTRA to fetch-bedrock-textures.py')


if __name__ == '__main__':
    main()
