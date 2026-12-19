#!/usr/bin/env python3
"""
Regenerate src/data/all-items.json from the texture folders + recipe index.

Item entries: { name, isBlock, hasRecipe, recipeId }
Priority for recipeId: crafting > furnace > stonecutter > smithing.

Usage: python3 scripts/regen-all-items.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'src', 'data')

STATION_PRIORITY = {'crafting': 0, 'furnace': 1, 'stonecutter': 2, 'smithing': 3}


def main():
    items_dir = os.path.join(ROOT, 'public', 'textures', 'items')
    blocks_dir = os.path.join(ROOT, 'public', 'textures', 'blocks')

    item_slugs = {fn[:-4] for fn in os.listdir(items_dir) if fn.endswith('.png')}
    block_slugs = {fn[:-4] for fn in os.listdir(blocks_dir) if fn.endswith('.png')}

    # When both hyphen + underscore versions exist, prefer the hyphenated one.
    def preferred(slugs):
        out = set()
        for s in slugs:
            alt = s.replace('_', '-') if '_' in s else s.replace('-', '_')
            if '_' in s and alt in slugs:
                continue  # underscore twin exists in hyphen form — skip underscore
            out.add(s)
        return out

    item_slugs = preferred(item_slugs)
    block_slugs = preferred(block_slugs)
    # an item present in both folders: keep items/ (items win for display)
    block_only = block_slugs - item_slugs

    with open(os.path.join(DATA, 'crafting-recipes.json')) as f:
        recipes = json.load(f)['recipes']

    # best recipe per output item (crafting > furnace > stonecutter > smithing)
    best_recipe = {}
    for r in recipes:
        out = r.get('output', {}).get('item')
        if not out:
            continue
        st = r.get('station') or 'crafting'
        cur = best_recipe.get(out)
        if cur is None or STATION_PRIORITY[st] < STATION_PRIORITY[cur[0]]:
            best_recipe[out] = (st, r['id'])

    items = []
    for slug in sorted(item_slugs):
        st_rid = best_recipe.get(slug)
        items.append({
            'name': slug,
            'isBlock': False,
            'hasRecipe': bool(st_rid),
            'recipeId': st_rid[1] if st_rid else None,
        })
    for slug in sorted(block_only):
        st_rid = best_recipe.get(slug)
        items.append({
            'name': slug,
            'isBlock': True,
            'hasRecipe': bool(st_rid),
            'recipeId': st_rid[1] if st_rid else None,
        })

    with open(os.path.join(DATA, 'all-items.json'), 'w') as f:
        json.dump(items, f, ensure_ascii=False, separators=(',', ':'))

    with_recipe = sum(1 for i in items if i['hasRecipe'])
    print(f'all-items.json: {len(items)} items ({with_recipe} with recipes, {len(items)-with_recipe} without)')
    print(f'  items folder: {len(item_slugs)} | blocks folder (items-only): {len(block_only)}')


if __name__ == '__main__':
    main()
