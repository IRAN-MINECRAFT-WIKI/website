#!/usr/bin/env python3
"""
Import official Bedrock Edition recipes (EndstoneMC/bedrock-data) into the
site's crafting-recipes.json. Adds 4 stations: crafting table (3x3 grid),
furnace (input -> output), stonecutter (input -> output), smithing table
(template + item + material).

Also:
  - fixes existing recipes whose hand-made grid differs from official data
  - replaces fake "crafting" netherite recipes with real smithing recipes
  - regenerates all-items.json from the texture folders
  - auto-translates item names to Persian (dictionary + pattern rules)

Usage: python3 scripts/import-bedrock-recipes.py [--report]
"""
import json
import os
import re
import sys
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'src', 'data')
BEDROCK_DATA = '/home/z/work/bedrock-data'

# ── load alias maps from the texture fetcher ──
spec = importlib.util.spec_from_file_location(
    'ftex', os.path.join(ROOT, 'scripts', 'fetch-bedrock-textures.py'))
ftex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ftex)

# ══════════════════════════════════════════════════════════════════
# Persian translations
# ══════════════════════════════════════════════════════════════════
PERSIAN_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')

def fa_num(n):
    return str(n).translate(PERSIAN_DIGITS)

COLOR_FA = {
    'white': 'سفید', 'orange': 'نارنجی', 'magenta': 'سرخابی',
    'light-blue': 'آبی روشن', 'yellow': 'زرد', 'lime': 'لیمویی',
    'pink': 'صورتی', 'gray': 'خاکستری', 'light-gray': 'خاکستری روشن',
    'cyan': 'فیروزه‌ای', 'purple': 'بنفش', 'blue': 'آبی',
    'brown': 'قهوه‌ای', 'green': 'سبز', 'red': 'قرمز', 'black': 'سیاه',
    'silver': 'خاکستری روشن',
}

WOOD_FA = {
    'oak': 'بلوط', 'spruce': 'صنوبر', 'birch': 'توس', 'jungle': 'جنگلی',
    'acacia': 'اقاشیا', 'dark-oak': 'بلوط تیره', 'mangrove': 'حرا',
    'cherry': 'گیلاس', 'pale-oak': 'بلوط کم‌رنگ', 'poplar': 'سپیدار',
    'crimson': 'کریمسون', 'warped': 'وارپد', 'bamboo': 'بامبو',
}

OXIDATION_FA = {'exposed': 'هواخورده', 'weathered': 'فرسوده', 'oxidized': 'اکسیدشده'}

MATERIAL_FA = {
    'copper': 'مس', 'iron': 'آهن', 'golden': 'طلایی', 'gold': 'طلایی',
    'diamond': 'الماسی', 'netherite': 'نادریتی', 'stone': 'سنگی',
    'wooden': 'چوبی', 'leather': 'چرمی', 'chainmail': 'زنجیری',
}

# adjectival forms used for tools/armor («شمشیر مسی» not «شمشیر مس»)
MATERIAL_ADJ_FA = {
    'copper': 'مسی', 'iron': 'آهنی', 'golden': 'طلایی', 'gold': 'طلایی',
    'diamond': 'الماسی', 'netherite': 'نادریتی', 'stone': 'سنگی',
    'wooden': 'چوبی', 'leather': 'چرمی', 'chainmail': 'زنجیری',
}

TOOL_FA = {
    'sword': 'شمشیر', 'pickaxe': 'کلنگ', 'axe': 'تبر', 'shovel': 'بیل',
    'hoe': 'شن‌کش', 'helmet': 'کلاه‌خود', 'chestplate': 'زره‌ی سینه',
    'leggings': 'شلوار زره', 'boots': 'چکمه', 'spear': 'نیزه',
}

# explicit dictionary for everything the pattern rules can't handle
FA_DICT = {
    # foods
    'cooked-beef': 'استیک', 'cooked-chicken': 'مرغ پخته',
    'cooked-porkchop': 'گوشت خوک پخته', 'cooked-mutton': 'گوشت گوسفند پخته',
    'cooked-rabbit': 'گوشت خرگوش پخته', 'cooked-cod': 'ماهی پخته',
    'cooked-salmon': 'سالمون پخته', 'baked-potato': 'سیب‌زمینی کبابی',
    'dried-kelp': 'جلبک خشک', 'beef': 'گوشت گاو خام', 'chicken': 'مرغ خام',
    'porkchop': 'گوشت خوک خام', 'mutton': 'گوشت گوسفند خام',
    'rabbit': 'گوشت خرگوش خام', 'cod': 'ماهی خام', 'salmon': 'سالمون خام',
    'shelf-mushroom': 'قارچ پلتفرمی',
    # smelting products
    'charcoal': 'زغال‌چوب', 'netherite-scrap': 'قراضه‌ی نادریتی',
    'copper-ingot': 'شمش مس', 'copper-nugget': 'ناگت مس',
    'gold-nugget': 'ناگت طلا', 'iron-nugget': 'ناگت آهن',
    'brick': 'آجر', 'glass': 'شیشه', 'stone': 'سنگ',
    'smooth-stone': 'سنگ صیقلی', 'cracked-stone-bricks': 'آجر سنگ ترک‌خورده',
    'popped-chorus-fruit': 'میوه‌ی کوروس بو‌داده',
    'leaf-litter': 'برگ‌ریزه', 'green-dye': 'رنگ سبز', 'lime-dye': 'رنگ لیمویی',
    'white-dye': 'رنگ سفید', 'orange-dye': 'رنگ نارنجی', 'magenta-dye': 'رنگ سرخابی',
    'light-blue-dye': 'رنگ آبی روشن', 'yellow-dye': 'رنگ زرد', 'pink-dye': 'رنگ صورتی',
    'gray-dye': 'رنگ خاکستری', 'light-gray-dye': 'رنگ خاکستری روشن',
    'cyan-dye': 'رنگ فیروزه‌ای', 'purple-dye': 'رنگ بنفش', 'blue-dye': 'رنگ آبی',
    'brown-dye': 'رنگ قهوه‌ای', 'red-dye': 'رنگ قرمز', 'black-dye': 'رنگ سیاه',
    'white-glazed-terracotta': 'تراکوتای لعاب‌دار سفید',
    # raw metals
    'raw-copper': 'مس خام', 'raw-iron': 'آهن خام', 'raw-gold': 'طلا خام',
    'raw-copper-block': 'بلوک مس خام', 'raw-iron-block': 'بلوک آهن خام',
    'raw-gold-block': 'بلوک طلا خام',
    # tools / combat
    'mace': 'گرز', 'brush': 'برس', 'bundle': 'باندل',
    'carrot-on-a-stick': 'هویج و چوب', 'warped-fungus-on-a-stick': 'قارچ وارپد و چوب',
    'name-tag': 'برچسب نام', 'saddle': 'زین', 'wolf-armor': 'زره‌ی گرگ',
    'recovery-compass': 'قطب‌نمای بازیابی', 'lodestone-compass': 'قطب‌نمای سنگ قطب',
    'writable-book': 'کتاب نوشتاری', 'book-and-quill': 'کتاب و قلم‌پر',
    'music-disc-5': 'صفحه‌ی موسیقی ۵', 'disc-fragment-5': 'تکه‌ی صفحه‌ی ۵',
    'fire-charge': 'گلوله‌ی آتش', 'wind-charge': 'گلوله‌ی باد',
    'end-rod': 'میله‌ی اِند', 'target': 'بلوک هدف',
    'lightning-rod': 'میله‌ی رعد و برق',
    # utility blocks
    'blast-furnace': 'کوره‌ی ذوب', 'smoker': 'دودی‌ساز', 'composter': 'کمپوست‌ساز',
    'fletching-table': 'میز پیکان‌سازی', 'cartography-table': 'میز نقشه‌برداری',
    'stonecutter': 'سنگ‌بر', 'smithing-table': 'میز آهنگری',
    'loom': 'دار قالی', 'grindstone': 'سنگ سایه', 'lectern': 'ریسه‌خوان',
    'barrel': 'بشکه', 'minecart': 'واگن', 'chest-minecart': 'واگن صندوق‌دار',
    'furnace-minecart': 'واگن کوره‌دار', 'hopper-minecart': 'واگن قیف‌دار',
    'tnt-minecart': 'واگن تی‌ان‌تی‌دار', 'rail': 'ریل', 'iron-door': 'درب آهنی',
    'iron-trapdoor': 'درب تله آهنی', 'iron-chain': 'زنجیر', 'chain': 'زنجیر',
    'candle': 'شمع', 'end-crystal': 'کریستال اِند', 'conduit': 'مجرای دریایی',
    # nature
    'clay': 'گل رس', 'clay-ball': 'گل توپی', 'coarse-dirt': 'خاک درشت',
    'packed-ice': 'یخ فشرده', 'packed-mud': 'گِل فشرده', 'mud': 'گِل',
    'mud-bricks': 'آجرهای گِلی', 'snow': 'برف', 'snowball': 'گلوله‌ی برفی',
    'cactus': 'کاکتوس', 'cactus-flower': 'گل کاکتوس',
    'carved-pumpkin': 'کدوی حکاکی‌شده', 'wet-sponge': 'اسفنج خیس',
    'sponge': 'اسفنج', 'wheat': 'گندم', 'sugar-cane': 'نی‌شکر',
    'bone-meal': 'آرد استخوان', 'leather': 'چرم', 'feather': 'پَر',
    'saddle': 'زین', 'lead': 'قه‌قه (بند)', 'string': 'نخ',
    'wool': 'پشم', 'prismarine': 'پریسمارین', 'dark-prismarine': 'پریسمارین تیره',
    'prismarine-bricks': 'آجرهای پریسمارین', 'sea-lantern': 'فانوس دریایی',
    'purpur-block': 'بلوک پورپور', 'amethyst-block': 'بلوک آمتیست',
    'moss-block': 'بلوک خزه', 'pale-moss-block': 'بلوک خزه‌ی کم‌رنگ',
    'azalea': 'آزالیا', 'mangrove-propagule': 'نهال حرا',
    'bamboo-block': 'بلوک بامبو', 'stripped-bamboo-block': 'بلوک بامبو لخت‌شده',
    'bamboo-mosaic': 'موزاییک بامبو', 'bone-block': 'بلوک استخوان',
    'slime-block': 'بلوک اسلایم', 'slimeball': 'توپ اسلایم',
    'hay-block': 'بلوک یونجه', 'honey-block': 'بلوک عسل',
    'soul-soil': 'خاک روح', 'sculk-sensor': 'سنسور اسکالک',
    'lodestone': 'سنگ قطب', 'respawn-anchor': 'لنگرگاه تولد',
    'crying-obsidian': 'ابسیدین گریان', 'obsidian': 'ابسیدین',
    'ancient-debris': 'خرابه‌های باستانی', 'nether-quartz-ore': 'سنگ معدن کوارتز',
    'netherrack': 'سنگ ندر', 'basalt': 'بازالت', 'blackstone': 'سنگ سیاه',
    'polished-blackstone': 'سنگ سیاه صیقلی', 'polished-blackstone-bricks': 'آجرهای سنگ سیاه',
    'cobbled-deepslate': 'کوبل‌دیپ‌اسلیت', 'deepslate': 'دیپ‌اسلیت',
    'polished-deepslate': 'دیپ‌اسلیت صیقلی', 'deepslate-bricks': 'آجرهای دیپ‌اسلیت',
    'deepslate-tiles': 'کاشی‌های دیپ‌اسلیت', 'tuff': 'توف', 'polished-tuff': 'توف صیقلی',
    'tuff-bricks': 'آجرهای توف', 'chiseled-tuff': 'توف کنده‌کاری‌شده',
    'chiseled-tuff-bricks': 'آجر توف کنده‌کاری‌شده',
    'resin-bricks': 'آجرهای رزین', 'resin-clump': 'توده‌ی رزین',
    'resin-brick': 'آجر رزین', 'chiseled-resin-bricks': 'آجر رزین کنده‌کاری‌شده',
    'resin-block': 'بلوک رزین',
    'cinnabar': 'سینابار', 'chiseled-cinnabar': 'سینابار کنده‌کاری‌شده',
    'polished-cinnabar': 'سینابار صیقلی', 'cinnabar-bricks': 'آجرهای سینابار',
    'sulfur': 'گوگرد', 'potent-sulfur': 'گوگرد قوی', 'polished-sulfur': 'گوگرد صیقلی',
    'sulfur-bricks': 'آجرهای گوگرد',
    # copper family
    'copper-block': 'بلوک مس', 'cut-copper': 'مس برش‌خورده',
    'chiseled-copper': 'مس کنده‌کاری‌شده', 'copper-grate': 'آگرِیل مس',
    'copper-bulb': 'لامپ مس', 'copper-bars': 'میله‌های مس',
    'copper-door': 'درب مس', 'copper-trapdoor': 'درب تله مس',
    'copper-chain': 'زنجیر مس', 'copper-lantern': 'فانوس مس',
    'copper-torch': 'مشعل مس', 'copper-chest': 'صندوق مس',
    'copper-golem-statue': 'مجسمه‌ی گولم مس',
    'copper-horse-armor': 'زره‌ی اسب مسی',
    # 2025 drop: spears / nautilus / harness / cushion
    'spear': 'نیزه', 'nautilus-armor': 'زره‌ی ناتیلوس',
    'harness': 'مهار', 'cushion': 'کوسن',
    'copper-shelf': 'طاقچه‌ی مس',
    # smithing templates
    'netherite-upgrade-smithing-template': 'قالب ارتقای نادریتی',
    'sentry-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (سنتری)',
    'vex-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (وکس)',
    'wild-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (وحشی)',
    'coast-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (ساحلی)',
    'dune-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (تپه‌ای)',
    'wayfinder-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (راه‌یاب)',
    'raiser-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (بالا‌بر)',
    'shaper-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (شکل‌دهنده)',
    'host-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (میزبان)',
    'ward-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (نگهبان)',
    'silence-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (سکوت)',
    'tide-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (مد و جزر)',
    'snout-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (پوزه)',
    'rib-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (دنده)',
    'eye-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (چشم)',
    'spire-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (مناره)',
    'bolt-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (رعد)',
    'flow-armor-trim-smithing-template': 'قالب حاشیره‌ی زره (جریان)',
    # banner patterns
    'field-masoned-banner-pattern': 'الگوی بنر (آجری)',
    'bordure-indented-banner-pattern': 'الگوی بنر (حاشیه دندانه‌دار)',
    # misc items
    'golden-dandelion': 'قاصدک طلایی', 'open-eyeblossom': 'گل چشم‌گشا (باز)',
    'closed-eyeblossom': 'گل چشم‌گشا (بسته)', 'creaking-heart': 'قلب کرکینگ',
    'torchflower': 'گل مشعلی', 'pitcher-plant': 'گیاه ابگرهک',
    'glistering-melon-slice': 'برش هندوانه‌ی براق',
    'fermented-spider-eye': 'چشم عنکبوت تخمیری',
    'golden-apple': 'سیب طلایی', 'golden-carrot': 'هویج طلایی',
    'netherite-ingot': 'شمش نادریتی', 'diamond': 'الماس', 'emerald': 'زمرد',
    'lapis-lazuli': 'لاجورد', 'coal': 'زغال‌سنگ', 'redstone': 'رداستون',
    'quartz': 'کوارتز', 'amethyst-shard': 'تکه‌ی آمتیست',
    'echo-shard': 'تکه‌ی اکو', 'goat-horn': 'شاخ بز',
    'glass-bottle': 'بطری شیشه‌ای', 'experience-bottle': 'بطری تجربه',
    'blaze-powder': 'پودر بلیز', 'magma-cream': 'خامه‌ی ماگما',
    'nether-wart': 'ثآلیل ندر', 'sugar': 'شکر', 'paper': 'کاغذ',
    'book': 'کتاب', 'brick-item': 'آجر',
    # stone family
    'granite': 'گرانیت', 'diorite': 'دیوریت', 'andesite': 'آندزیت',
    'polished-granite': 'گرانیت صیقلی', 'polished-diorite': 'دیوریت صیقلی',
    'polished-andesite': 'آندزیت صیقلی', 'cobblestone': 'کوبل‌ستون',
    'mossy-cobblestone': 'کوبل‌ستون خزه‌دار', 'stone-bricks': 'آجرهای سنگی',
    'mossy-stone-bricks': 'آجر سنگی خزه‌دار', 'chiseled-stone-bricks': 'آجر سنگی کنده‌کاری‌شده',
    'sandstone': 'سنگ ماسه', 'red-sandstone': 'سنگ ماسه‌ی قرمز',
    'cut-sandstone': 'سنگ ماسه‌ی برش‌خورده', 'cut-red-sandstone': 'سنگ ماسه‌ی قرمز برش‌خورده',
    'chiseled-sandstone': 'سنگ ماسه‌ی کنده‌کاری‌شده',
    'chiseled-red-sandstone': 'سنگ ماسه‌ی قرمز کنده‌کاری‌شده',
    'smooth-sandstone': 'سنگ ماسه‌ی صیقلی', 'smooth-red-sandstone': 'سنگ ماسه‌ی قرمز صیقلی',
    'smooth-quartz': 'کوارتز صیقلی', 'quartz-block': 'بلوک کوارتز',
    'quartz-pillar': 'ستون کوارتز', 'bricks': 'بلوک آجر',
    'nether-brick': 'آجر ندر', 'nether-bricks': 'آجرهای ندر',
    'red-nether-bricks': 'آجرهای ندر قرمز', 'end-stone-bricks': 'آجرهای سنگ اِند',
    'terracotta': 'تراکوتا', 'smooth-stone-slab': 'تخته‌ی نازک سنگ صیقلی',
    'stone-slab': 'تخته‌ی نازک سنگ', 'stone-stairs': 'پله‌ی سنگی',
    'cobblestone-slab': 'تخته‌ی نازک کوبل‌ستون', 'cobblestone-stairs': 'پله‌ی کوبل‌ستون',
    'cobblestone-wall': 'دیوار کوبل‌ستون', 'mossy-cobblestone-wall': 'دیوار کوبل‌ستون خزه‌دار',
    'prismarine-slab': 'تخته‌ی نازک پریسمارین', 'dark-prismarine-slab': 'تخته‌ی نازک پریسمارین تیره',
    'pointed-dripstone': 'استالاکتیت نوک‌تیز', 'dripstone-block': 'بلوک دریپ‌ستون',
    # glass / panes
    'glass-pane': 'شیشه‌ی حصاری',
    # woods
    'stick': 'چوب دستی', 'oak-sapling': 'نهال بلوط',
    'chest-boat': 'قایق صندوق‌دار', 'boat': 'قایق',
    'shelf': 'طاقچه',
    # flowers
    'dandelion': 'قاصدک', 'poppy': 'شقایق', 'blue-orchid': 'ارکیده‌ی آبی',
    'allium': 'آلیوم', 'azure-bluet': 'گل‌پری آبی', 'cornflower': 'گل کاسنی',
    'lily-of-the-valley': 'زنبق دره', 'wither-rose': 'رز پژمردگی',
    'orange-tulip': 'لاله‌ی نارنجی', 'pink-tulip': 'لاله‌ی صورتی',
    'red-tulip': 'لاله‌ی قرمز', 'white-tulip': 'لاله‌ی سفید',
    'creeper-head': 'سر کرپر', 'wither-skeleton-skull': 'جمجمه‌ی اسکلت ویدر',
    # dyes flowers sources
    'ink-sac': 'کیسه‌ی مرکب', 'glow-ink-sac': 'کیسه‌ی مرکب درخشان',
    'lapis-lazuli-ore': 'سنگ معدن لاجورد', 'lapis-ore': 'سنگ معدن لاجورد',
    'coal-ore': 'سنگ معدن زغال', 'iron-ore': 'سنگ معدن آهن',
    'copper-ore': 'سنگ معدن مس', 'gold-ore': 'سنگ معدن طلا',
    'diamond-ore': 'سنگ معدن الماس', 'emerald-ore': 'سنگ معدن زمرد',
    'redstone-ore': 'سنگ معدن رداستون', 'deepslate-coal-ore': 'سنگ معدن زغال دپ‌اسلیت',
    'deepslate-iron-ore': 'سنگ معدن آهن دپ‌اسلیت', 'deepslate-copper-ore': 'سنگ معدن مس دپ‌اسلیت',
    'deepslate-gold-ore': 'سنگ معدن طلا دپ‌اسلیت', 'deepslate-diamond-ore': 'سنگ معدن الماس دپ‌اسلیت',
    'deepslate-emerald-ore': 'سنگ معدن زمرد دپ‌اسلیت', 'deepslate-lapis-ore': 'سنگ معدن لاجورد دپ‌اسلیت',
    'deepslate-redstone-ore': 'سنگ معدن رداستون دپ‌اسلیت',
    'nether-gold-ore': 'سنگ معدن طلا ندر', 'ancient-debris-ore': 'خرابه‌های باستانی',
    # ── ingots / smelting outputs ──
    'gold-ingot': 'شمش طلا', 'iron-ingot': 'شمش آهن', 'copper-ingot': 'شمش مس',
    'netherite-scrap': 'قطعه نادریتی', 'charcoal': 'زغال چوب',
    'glass': 'شیشه', 'smooth-stone': 'سنگ صیقلی', 'normal-stone': 'سنگ',
    # ── brick families (singular bases for slab/stairs/wall) ──
    'stone-brick': 'آجر سنگی', 'red-nether-brick': 'آجر ندر قرمز',
    'end-stone-brick': 'آجر سنگ اِند', 'end-brick': 'آجر سنگ اِند',
    'mossy-stone-brick': 'آجر سنگی خزه‌دار', 'polished-blackstone-brick': 'آجر بلاک‌استون صیقلی',
    'deepslate-brick': 'آجر دپ‌اسلیت', 'deepslate-tile': 'کاشی دپ‌اسلیت',
    'tuff-brick': 'آجر تاف', 'mud-brick': 'آجر گِل', 'prismarine-brick': 'آجر پریسمارین',
    'cinnabar-brick': 'آجر سینابار', 'sulfur-brick': 'آجر گوگرد',
    # ── cracked / chiseled ──
    'cracked-deepslate-bricks': 'آجرهای دپ‌اسلیت ترک‌خورده',
    'cracked-deepslate-tiles': 'کاشی‌های دپ‌اسلیت ترک‌خورده',
    'cracked-nether-bricks': 'آجرهای ندر ترک‌خورده',
    'cracked-polished-blackstone-bricks': 'آجرهای بلاک‌استون صیقلی ترک‌خورده',
    'chiseled-deepslate': 'دپ‌اسلیت کنده‌کاری‌شده',
    'chiseled-polished-blackstone': 'بلاک‌استون صیقلی کنده‌کاری‌شده',
    'chiseled-nether-bricks': 'آجرهای ندر کنده‌کاری‌شده',
    'chiseled-sulfur': 'گوگرد کنده‌کاری‌شده',
    'chiseled-quartz-block': 'بلوک کوارتز کنده‌کاری‌شده',
    'exposed-chiseled-copper': 'مس کنده‌کاری‌شده هواخورده',
    'weathered-chiseled-copper': 'مس کنده‌کاری‌شده فرسوده',
    'oxidized-chiseled-copper': 'مس کنده‌کاری‌شده اکسیدشده',
    # ── waxed copper ──
    'waxed-cut-copper': 'مس برش‌خورده موم‌اندود',
    'waxed-exposed-cut-copper': 'مس برش‌خورده هواخورده موم‌اندود',
    'waxed-weathered-cut-copper': 'مس برش‌خورده فرسوده موم‌اندود',
    'waxed-oxidized-cut-copper': 'مس برش‌خورده اکسیدشده موم‌اندود',
    # ── misc blocks ──
    'crimson-hyphae': 'هایفای کریمسون', 'warped-hyphae': 'هایفای وارپد',
    'stripped-crimson-hyphae': 'هایفای کریمسون لخت‌شده',
    'stripped-warped-hyphae': 'هایفای وارپد لخت‌شده',
    'beehive': 'کندوی زنبور', 'blue-ice': 'یخ آبی',
    'chiseled-bookshelf': 'کتابخانه‌ی کنده‌کاری‌شده', 'crafter': 'کرافتر (سازنده خودکار)',
    'decorated-pot': 'گلدان تزئین‌شده', 'dried-ghast': 'غاست خشک‌شده',
    'glow-item-frame': 'قاب آیتم درخشان', 'lit-pumpkin': 'کدوی روشن (جک‌او‌لنترن)',
    'magma': 'بلوک ماگما', 'muddy-mangrove-roots': 'ریشه‌های گِلی حرا',
    'noteblock': 'بلوک نت', 'pale-moss-carpet': 'فرش خزه‌ی کم‌رنگ',
    'polished-basalt': 'بازالت صیقلی', 'smooth-basalt': 'بازالت صیقلی',
    'scaffolding': 'داربست', 'snow-layer': 'لایه برف', 'straw-bed': 'تخت کاهی',
    'tinted-glass': 'شیشه‌ی دودی', 'honeycomb-block': 'بلوک لانه زنبور',
    'melon-block': 'هندوانه', 'nether-brick-fence': 'حصار آجر ندر',
    'purpur': 'پرپر', 'purpur-pillar': 'ستون پرپر',
    'polished-blackstone-button': 'دکمه‌ی بلاک‌استون صیقلی',
    'polished-blackstone-pressure-plate': 'صفحه‌ی فشار بلاک‌استون صیقلی',
    'moss-carpet': 'فرش خزه',
    # ── minecarts / basics ──
    'minecart-with-chest': 'واگن صندوق‌دار', 'minecart-with-hopper': 'واگن قیف‌دار',
    'minecart-with-tnt': 'واگن تی‌ان‌تی', 'bed': 'تخت', 'furnace': 'کوره',
    'crafting-table': 'میز کار', 'empty-map': 'نقشه‌ی خالی',
    'trapdoor': 'درب تله', 'fence-gate': 'دروازه‌ی حصار',
    # ── banner patterns ──
    'creeper-banner-pattern': 'الگوی پرچم کرپر',
    'flower-banner-pattern': 'الگوی پرچم گل',
    'skull-banner-pattern': 'الگوی پرچم جمجمه',
    'mojang-banner-pattern': 'الگوی پرچم موجانگ',
}

def fa(slug):
    """Translate a site slug to Persian."""
    if not slug:
        return ''
    if slug in FA_DICT:
        return FA_DICT[slug]
    s = slug
    # colored things: {color}-wool / -concrete / -terracotta / -stained-glass / -carpet / -shulker-box / -bed / -cushion / -harness
    m = re.match(r'^([a-z-]+?)-(wool|concrete|concrete-powder|terracotta|stained-glass|stained-glass-pane|carpet|shulker-box|bed|cushion|harness|glazed-terracotta|candle|bundle|carpet)$', s)
    if m and m.group(1) in COLOR_FA:
        color, thing = m.group(1), m.group(2)
        THING_FA = {'wool': 'پشم', 'concrete': 'بتن', 'concrete-powder': 'بتن خام',
                    'terracotta': 'تراکوتا', 'stained-glass': 'شیشه‌ی رنگی',
                    'stained-glass-pane': 'شیشه‌ی حصاری رنگی', 'carpet': 'فرش',
                    'shulker-box': 'جعبه‌ی شالکر', 'bed': 'تخت', 'cushion': 'کوسن',
                    'harness': 'مهار', 'glazed-terracotta': 'تراکوتای لعاب‌دار',
                    'candle': 'شمع', 'bundle': 'باندل'}
        return f'{THING_FA[thing]} {COLOR_FA[color]}'
    # wood family: {wood}-{part}
    m = re.match(r'^(stripped-)?([a-z-]+?)-(log|wood|planks|leaves|boat|chest-boat|raft|chest-raft|stairs|slab|fence|fence-gate|door|trapdoor|sign|hanging-sign|button|pressure-plate|shelf|sapling)$', s)
    if m and m.group(2) in WOOD_FA:
        stripped, wood, part = m.group(1) or '', m.group(2), m.group(3)
        base = WOOD_FA[wood]
        prefix = 'لخت‌شده ' if stripped else ''
        PART_FA = {'log': 'چوب', 'wood': 'تنه', 'planks': 'تخته‌ی', 'leaves': 'برگ',
                   'boat': 'قایق', 'chest-boat': 'قایق صندوق‌دار', 'raft': 'قایق بامبو',
                   'chest-raft': 'قایق صندوق‌دار بامبو', 'stairs': 'پله‌ی',
                   'slab': 'تخته‌ی نازک', 'fence': 'حصار', 'fence-gate': 'دروازه‌ی حصار',
                   'door': 'درب', 'trapdoor': 'درب تله', 'sign': 'تابلو',
                   'hanging-sign': 'تابلو آویز', 'button': 'دکمه',
                   'pressure-plate': 'صفحه‌ی فشار', 'shelf': 'طاقچه', 'sapling': 'نهال'}
        p = PART_FA[part]
        # Persian ezafe order: "پله‌ی بلوط" (part first for stairs/slabs), "چوب بلوط" (thing first)
        if part in ('stairs', 'slab', 'planks', 'pressure-plate', 'fence-gate'):
            return f'{prefix}{p} {base}'
        return f'{prefix}{p} {base}' if part in ('log',) else f'{prefix}{p} {base}'
    # copper oxidation: (exposed|weathered|oxidized)-copper-thing or cut-copper
    m = re.match(r'^(exposed|weathered|oxidized)-(cut-)?copper(?:-(grate|bulb|bars|door|trapdoor|chain|lantern|torch|chest|golem-statue|stairs|slab))?(?:-slab|-stairs)?$', s)
    if m:
        ox = OXIDATION_FA[m.group(1)]
        thing = m.group(3) or ('cut-copper' if m.group(2) else 'copper')
        THING = {'cut-copper': 'مس برش‌خورده', 'copper': 'مس', 'grate': 'آگرِیل مس',
                 'bulb': 'لامپ مس', 'bars': 'میله‌های مس', 'door': 'درب مس',
                 'trapdoor': 'درب تله مس', 'chain': 'زنجیر مس', 'lantern': 'فانوس مس',
                 'torch': 'مشعل مس', 'chest': 'صندوق مس', 'golem-statue': 'مجسمه‌ی گولم مس',
                 'stairs': 'پله‌ی مس', 'slab': 'تخته‌ی نازک مس'}
        return f'{THING.get(thing, thing)} {ox}'
    if s == 'cut-copper':
        return 'مس برش‌خورده'
    if s == 'copper-block':
        return 'بلوک مس'
    # tools/armor: {material}-{tool}
    m = re.match(r'^(copper|iron|golden|gold|diamond|netherite|stone|wooden|leather|chainmail)-(sword|pickaxe|axe|shovel|hoe|helmet|chestplate|leggings|boots|spear|horse-armor|nautilus-armor)$', s)
    if m:
        mat, tool = m.group(1), m.group(2)
        if tool == 'horse-armor':
            return f'زره‌ی اسب {MATERIAL_ADJ_FA[mat]}'
        if tool == 'nautilus-armor':
            return f'زره‌ی ناتیلوس {MATERIAL_ADJ_FA[mat]}'
        return f'{TOOL_FA[tool]} {MATERIAL_ADJ_FA[mat]}'
    # spears
    if s.endswith('-spear'):
        mat = s[:-6]
        if mat in MATERIAL_ADJ_FA:
            return f'نیزه {MATERIAL_ADJ_FA[mat]}'
    if s.endswith('-nautilus-armor'):
        mat = s[:-16]
        if mat in MATERIAL_ADJ_FA:
            return f'زره‌ی ناتیلوس {MATERIAL_ADJ_FA[mat]}'
    # generic suffixes
    SUFFIX_FA = [
        ('-pressure-plate', 'صفحه‌ی فشار '), ('-button', 'دکمه‌ی '),
        ('-stairs', 'پله‌ی '), ('-slab', 'تخته‌ی نازک '), ('-wall', 'دیوار '),
        ('-bricks', 'آجرهای '), ('-brick', 'آجر '), ('-block', 'بلوک '),
        ('-door', 'درب '), ('-trapdoor', 'درب تله '),
    ]
    for suf, fa_word in SUFFIX_FA:
        if s.endswith(suf):
            base = s[:-len(suf)]
            if base in FA_DICT:
                return fa_word + FA_DICT[base]
            return fa_word + fa(base)  # recurse (handles colored/wood bases)
    # blocks: {thing}-block
    if s.endswith('-ore'):
        base = s[:-4]
        return f'سنگ معدن {fa(base)}'
    return s.replace('-', ' ')


def name_en_from_slug(slug):
    """Title Case English name from slug."""
    return ' '.join(w.capitalize() for w in slug.split('-'))


# ══════════════════════════════════════════════════════════════════
# Category detection
# ══════════════════════════════════════════════════════════════════
def detect_category(slug, station):
    s = slug
    if station == 'stonecutter':
        return 'building'
    if station == 'smithing':
        combat = any(t in s for t in ('sword', 'helmet', 'chestplate', 'leggings', 'boots', 'spear'))
        return 'combat' if combat else 'tools'
    if station == 'furnace':
        if any(t in s for t in ('cooked', 'baked', 'dried-kelp')):
            return 'food'
        return 'misc'
    # crafting
    if any(t in s for t in ('helmet', 'chestplate', 'leggings', 'boots', 'sword',
                            'mace', 'spear', 'shield', 'tipped-arrow', 'nautilus-armor',
                            'horse-armor', 'wolf-armor')):
        return 'combat'
    if any(t in s for t in ('pickaxe', 'axe', 'shovel', 'hoe', 'shears', 'flint-and-steel',
                            'bucket', 'fishing-rod', 'compass', 'clock', 'spyglass',
                            'brush', 'lead', 'name-tag', 'saddle', 'minecart')):
        return 'tools'
    if any(t in s for t in ('potion', 'splash', 'lingering', 'fermented', 'blaze',
                            'magma', 'glistering')):
        return 'brewing'
    if any(t in s for t in ('bread', 'cookie', 'pie', 'cake', 'stew', 'soup', 'honey',
                            'sugar', 'melon', 'sweet', 'baked', 'dried')):
        return 'food'
    if any(t in s for t in ('redstone', 'repeater', 'comparator', 'piston', 'observer',
                            'hopper', 'rail', 'lever', 'target', 'daylight', 'note-block',
                            'tripwire', 'dispenser', 'dropper', 'lamp', 'torch', 'lantern',
                            'button', 'pressure-plate', 'tnt')):
        return 'redstone'
    if any(t in s for t in ('stairs', 'slab', 'wall', 'bricks', 'planks', 'log', 'wood',
                            'fence', 'door', 'trapdoor', 'glass', 'wool', 'carpet',
                            'terracotta', 'concrete', 'sandstone', 'quartz', 'purpur',
                            'prismarine', 'copper', 'tuff', 'resin', 'mud', '-block',
                            'sign', 'shelf')):
        return 'building'
    return 'misc'


# ══════════════════════════════════════════════════════════════════
# Main import
# ══════════════════════════════════════════════════════════════════
def main():
    report = '--report' in sys.argv

    with open(os.path.join(BEDROCK_DATA, 'recipes.json')) as f:
        bedrock = json.load(f)['recipes']
    with open(os.path.join(DATA, 'crafting-recipes.json')) as f:
        site = json.load(f)
    site_recipes = site['recipes']

    # ── drop station recipes from previous runs — regenerated below ──
    station_before = sum(1 for r in site_recipes if r.get('station'))
    site_recipes = [r for r in site_recipes if not r.get('station')]
    site_by_id = {r['id']: r for r in site_recipes}

    # texture slug set (exact filenames on disk)
    tex_slugs = set()
    for folder in ('blocks', 'items'):
        d = os.path.join(ROOT, 'public', 'textures', folder)
        for fn in os.listdir(d):
            if fn.endswith('.png'):
                tex_slugs.add(fn[:-4])

    def resolve(name):
        """bedrock item name -> site slug or None"""
        n = name.replace('minecraft:', '')
        alias = ftex.ALIAS_EXISTING.get(n)
        if alias:
            return alias if alias in tex_slugs else None
        h, u = n.replace('_', '-'), n
        if h in tex_slugs:
            return h
        if u in tex_slugs:
            return u
        return None

    # ── classify + collect candidates ──
    SKIP_TYPES = {'MapCloningRecipe', 'MapExtendingRecipe', 'MapLockingRecipe',
                  'MapUpgradingRecipe', 'BookCloningRecipe', 'DecoratedPotRecipe',
                  'RepairItemRecipe', 'BannerAddPatternRecipe', 'BannerDuplicateRecipe',
                  'FireworksRecipe', 'ShieldRecipe', 'UserDataShapelessRecipe'}

    candidates = []  # (station, output_slug, recipe, score)
    furnace_all_inputs = {}  # output_slug -> {input_slug: score} (furnace+blast+smoker)
    unmatched_ing = {}

    def station_of(r):
        tag = r.get('tag', '')
        if tag in ('furnace', 'smoker', 'blast_furnace'):
            return 'furnace'
        if tag == 'stonecutter':
            return 'stonecutter'
        if tag == 'smithing_table':
            return 'smithing'
        if tag in ('', 'deprecated', 'crafting_table'):
            return 'crafting'
        return None

    def score(r, out_bedrock, station):
        rid = r['recipe_id'].lower()
        s = 0
        base = out_bedrock.replace('minecraft:', '').lower()
        if rid == 'minecraft:' + base:
            s += 100
        elif base in rid:
            s += 60
        if re.match(r'^(dye_|wool_dye_|painting_|stoneslab)', rid):
            s -= 20  # variant-dye noise; canonical usually scores higher anyway
        if r['type'] == 'ShapedRecipe' and station == 'crafting':
            s += 8
        ings = [i['name'].replace('minecraft:', '') for i in r.get('ingredients', []) if i.get('name')]
        # prefer tag-ingredient recipes (canonical "any planks") over per-wood variants
        TAG_NAMES = ('planks', 'wooden_slabs', 'logs', 'stone_crafting_materials',
                     'stone_tool_materials', 'trimmable_armors')
        if any(n in TAG_NAMES for n in ings):
            s += 15
        # prefer canonical inputs
        for pref, pts in (('white_wool', 8), ('oak_log', 6), ('oak_planks', 6),
                          ('cobblestone', 4), ('wool', 8)):
            if pref in ings:
                s += pts
                break
        return s

    for r in bedrock:
        if r['type'] in SKIP_TYPES:
            continue
        station = station_of(r)
        if not station:
            continue
        results = r.get('results', [])
        if not results:
            continue
        out = resolve(results[0]['name'])
        if not out:
            continue
        # skip recipes whose result got remapped to a DIFFERENT kind of item by an
        # alias (e.g. lime_wool_slab -> lime-wool): the display would show a
        # nonsensical "3 lime wool -> 6 lime wool" recipe
        raw_name = results[0]['name'].replace('minecraft:', '')
        for kind in ('slab', 'stairs'):
            if raw_name.endswith('_' + kind) and kind not in out:
                out = None
                break
        if not out:
            continue
        ings = [i for i in r.get('ingredients', []) if i.get('name')]
        resolved = [resolve(i['name']) for i in ings]
        if not all(resolved):
            for i, rs in zip(ings, resolved):
                if not rs:
                    unmatched_ing[i['name'].replace('minecraft:', '')] = unmatched_ing.get(i['name'].replace('minecraft:', ''), 0) + 1
            continue
        candidates.append((station, out, r, score(r, results[0]['name'], station)))
        # collect EVERY valid input for furnace-family recipes (multi-input support)
        if station == 'furnace':
            ing0 = resolve(r['ingredients'][0]['name'])
            if ing0:
                fis = furnace_all_inputs.setdefault(out, {})
                fis[ing0] = max(fis.get(ing0, 0), score(r, results[0]['name'], station))

    # ── dedupe: best recipe per (station, output) ──
    best = {}
    for station, out, r, sc in candidates:
        key = (station, out)
        if key not in best or sc > best[key][3]:
            best[key] = (station, out, r, sc)

    # ── build new recipe objects ──
    new_recipes = []
    stats = {'crafting': 0, 'furnace': 0, 'stonecutter': 0, 'smithing': 0}
    fixed_grids = []

    # existing crafting recipes indexed by output item (for grid fixing)
    site_by_output = {}
    for r in site_recipes:
        if not r.get('station'):
            site_by_output.setdefault(r.get('output', {}).get('item'), r)

    for (station, out), (st, out_slug, r, sc) in sorted(best.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        if station == 'crafting':
            existing = site_by_output.get(out_slug)
            if existing is not None and not existing.get('station'):
                # existing crafting recipe — fix grid from official data if different
                grid = build_grid(r, resolve)
                if grid and grid != existing.get('grid'):
                    existing['grid'] = grid
                    existing['shapeless'] = (r['type'] == 'ShapelessRecipe')
                    fixed_grids.append(out_slug)
                # also fix output count
                res0 = r.get('results', [{}])[0]
                if res0.get('count') and existing['output'].get('count') != res0['count']:
                    existing['output']['count'] = res0['count']
                continue

        res = r.get('results', [{}])[0]
        count = res.get('count', 1)
        name_fa = fa(out_slug)
        name_en = name_en_from_slug(out_slug)

        # unique id: suffix station when the natural id is taken
        rid = out_slug
        taken = set(site_by_id) | {x['id'] for x in new_recipes}
        if rid in taken:
            rid = f'{out_slug}-{station}'

        entry = {
            'id': rid,
            'nameFa': name_fa,
            'nameEn': name_en,
            'aliases': [name_fa, name_en, out_slug],
            'output': {'item': out_slug, 'count': count},
            'icon': 'px-' + out_slug,
            'wikiSlug': 'crafting-recipes',
            'category': detect_category(out_slug, station),
        }

        if station == 'crafting':
            entry['grid'] = build_grid(r, resolve)
            entry['shapeless'] = (r['type'] == 'ShapelessRecipe')
            ings_fa = ingredients_summary_fa(r, resolve)
            entry['description'] = f'{name_fa} — ساخت در میز کار با {ings_fa}.'
        elif station == 'furnace':
            inp = resolve(r['ingredients'][0]['name'])
            # all valid inputs for this output (ore / deepslate ore / raw item ...)
            fis = furnace_all_inputs.get(out_slug, {})
            others = [s2 for s2 in sorted(fis, key=lambda k: -fis[k]) if s2 != inp]
            inputs = [inp] + others
            entry['station'] = 'furnace'
            entry['input'] = inp
            entry['inputs'] = inputs
            entry['inputFa'] = fa(inp)
            inp_fa = '، '.join(fa(i2) for i2 in inputs[:3])
            if len(inputs) > 3:
                inp_fa += ' و…'
            entry['aliases'] = list(dict.fromkeys(entry['aliases'] + [fa(i2) for i2 in inputs] + inputs))
            if entry['category'] == 'food':
                entry['description'] = f'{name_fa} — با پختن {inp_fa} در کوره (یا دودی‌ساز، دوبرابر سریع‌تر).'
            else:
                entry['description'] = f'{name_fa} — با ذوب کردن {inp_fa} در کوره (یا کوره‌ی ذوب، دوبرابر سریع‌تر).'
        elif station == 'stonecutter':
            inp = resolve(r['ingredients'][0]['name'])
            entry['station'] = 'stonecutter'
            entry['input'] = inp
            entry['inputFa'] = fa(inp)
            entry['aliases'] = list(dict.fromkeys(entry['aliases'] + [fa(inp), inp]))
            entry['description'] = f'{name_fa} — با برش {fa(inp)} در سنگ‌بر؛ مصرف مواد کمتر از میز کار.'
        elif station == 'smithing':
            ings = [resolve(i['name']) for i in r.get('ingredients', []) if i.get('name')]
            # smithing: [template, item, material]
            grid = [ings[:3]] if len(ings) >= 3 else [ings + [None] * (3 - len(ings))]
            entry['station'] = 'smithing'
            entry['grid'] = grid
            entry['shapeless'] = False
            item_fa = fa(ings[1]) if len(ings) > 1 else ''
            mat_fa = fa(ings[2]) if len(ings) > 2 else ''
            entry['description'] = f'{name_fa} — در میز آهنگری: قالب ارتقا + {item_fa} + {mat_fa}.'

        new_recipes.append(entry)
        stats[station] += 1

    # ── replace fake netherite crafting recipes with official smithing ──
    smithing_by_out = {r['output']['item']: r for r in new_recipes if r.get('station') == 'smithing'}
    replaced = []
    for old in list(site_recipes):
        out_item = old.get('output', {}).get('item')
        if out_item in smithing_by_out and not old.get('station'):
            new = smithing_by_out[out_item]
            # keep hand-written Persian name/aliases/desc; take official station+grid
            old['station'] = 'smithing'
            old['grid'] = new['grid']
            old['shapeless'] = False
            replaced.append(old['id'])
            # remove from new_recipes (merged into old)
            new_recipes = [x for x in new_recipes if x is not new]

    # ── fix legacy data bugs in the original hand-made recipes ──
    # 1. CJK-corrupted hoe names (آ胆囊 → شن‌کش)
    TOOL_FIX = {
        'wooden-hoe': ('شن‌کش چوبی', 'tools'), 'stone-hoe': ('شن‌کش سنگی', 'tools'),
        'iron-hoe': ('شن‌کش آهنی', 'tools'), 'golden-hoe': ('شن‌کش طلایی', 'tools'),
        'diamond-hoe': ('شن‌کش الماسی', 'tools'), 'netherite-hoe': ('شن‌کش نادریتی', 'tools'),
        'wooden-pickaxe': ('کلنگ چوبی', 'tools'), 'stone-pickaxe': ('کلنگ سنگی', 'tools'),
        'iron-pickaxe': ('کلنگ آهنی', 'tools'), 'golden-pickaxe': ('کلنگ طلایی', 'tools'),
        'diamond-pickaxe': ('کلنگ الماسی', 'tools'), 'netherite-pickaxe': ('کلنگ نادریتی', 'tools'),
        'wooden-axe': ('تبر چوبی', 'tools'), 'stone-axe': ('تبر سنگی', 'tools'),
        'iron-axe': ('تبر آهنی', 'tools'), 'golden-axe': ('تبر طلایی', 'tools'),
        'diamond-axe': ('تبر الماسی', 'tools'), 'netherite-axe': ('تبر نادریتی', 'tools'),
        'wooden-shovel': ('بیل چوبی', 'tools'), 'stone-shovel': ('بیل سنگی', 'tools'),
        'iron-shovel': ('بیل آهنی', 'tools'), 'golden-shovel': ('بیل طلایی', 'tools'),
        'diamond-shovel': ('بیل الماسی', 'tools'), 'netherite-shovel': ('بیل نادریتی', 'tools'),
        'wooden-sword': ('شمشیر چوبی', 'combat'), 'stone-sword': ('شمشیر سنگی', 'combat'),
    }
    fixed_names = []
    for r in site_recipes:
        if r['id'] in TOOL_FIX:
            new_name, new_cat = TOOL_FIX[r['id']]
            if r['nameFa'] != new_name:
                r['nameFa'] = new_name
                if r['nameFa'] not in r['aliases']:
                    r['aliases'].append(new_name)
                fixed_names.append(r['id'])
            r['category'] = new_cat

    # ── refresh stale auto-generated English names from older import runs ──
    def is_untranslated(s):
        return bool(s) and sum(1 for c in s if ord(c) > 0x600) < len(s) / 2

    def grid_summary_fa(grid):
        counts, order = {}, []
        for row in (grid or []):
            for s2 in row:
                if not s2:
                    continue
                if s2 not in counts:
                    order.append(s2)
                    counts[s2] = 0
                counts[s2] += 1
        parts = []
        for s2 in order:
            n = counts[s2]
            parts.append(f'{fa_num(n)} {fa(s2)}' if n > 1 else fa(s2))
        return ' + '.join(parts)

    refreshed_names = []
    for r in site_recipes:
        nf = r.get('nameFa', '')
        out_slug = r.get('output', {}).get('item')
        if is_untranslated(nf) and out_slug:
            new_name = fa(out_slug)
            if new_name and not is_untranslated(new_name) and new_name != nf:
                r['nameFa'] = new_name
                r['aliases'] = [new_name if a == nf else a for a in r.get('aliases', [])]
                if new_name not in r['aliases']:
                    r['aliases'].insert(0, new_name)
                # rebuild auto-generated description with the fixed name
                if r.get('description', '').startswith(nf) and r.get('grid'):
                    summ = grid_summary_fa(r['grid'])
                    if summ:
                        r['description'] = f'{new_name} — ساخت در میز کار با {summ}.'
                refreshed_names.append(r['id'])

    # ── merge: existing first, then new (station-sorted for browse UX) ──
    def station_sort_key(e):
        st = e.get('station') or 'crafting'
        if st == 'furnace':
            return (1, 0 if e.get('category') == 'food' else 1, e.get('nameFa', ''))
        if st == 'stonecutter':
            return (2, e.get('input', ''), e.get('nameFa', ''))
        if st == 'smithing':
            return (3, e.get('nameFa', ''))
        return (0, e.get('nameFa', ''))
    new_recipes.sort(key=station_sort_key)

    merged = site_recipes + new_recipes

    site['recipes'] = merged

    with open(os.path.join(DATA, 'crafting-recipes.json'), 'w') as f:
        json.dump(site, f, ensure_ascii=False, separators=(',', ':'))

    print(f'total recipes: {len(site_recipes)} -> {len(merged)}')
    print(f'  new crafting: {stats["crafting"]}')
    print(f'  new furnace:  {stats["furnace"]}')
    print(f'  new stonecutter: {stats["stonecutter"]}')
    print(f'  new smithing: {stats["smithing"]}')
    print(f'  grids fixed on existing recipes: {len(fixed_grids)}')
    print(f'  legacy tool names/categories fixed: {len(fixed_names)}')
    print(f'  stale English names refreshed: {len(refreshed_names)}')
    print(f'  netherite recipes converted to smithing: {len(replaced)}: {replaced}')
    if unmatched_ing:
        top = sorted(unmatched_ing.items(), key=lambda kv: -kv[1])[:15]
        print('  ingredients still unresolved (recipes skipped):')
        for n, c in top:
            print(f'    {n}: {c}')
    if report:
        print()
        for st in ('crafting', 'furnace', 'stonecutter', 'smithing'):
            outs = sorted({r['id'] for r in merged if (r.get('station') or 'crafting') == st})
            print(f'--- {st} ({len(outs)}):', ', '.join(outs[:400]))


def build_grid(r, resolve):
    """Build a 3x3 site grid from a bedrock recipe (list of rows)."""
    ings = r.get('ingredients', [])  # keep empty cells — they hold grid positions
    if r['type'] == 'ShapedRecipe' and ings:
        w = min(r.get('width', 3), 3)
        h = min(r.get('height', 3), 3)
        if len(ings) == w * h:
            grid = [[None] * 3 for _ in range(3)]
            col_off = (3 - w) // 2
            for row in range(h):
                for col in range(w):
                    ing = ings[row * w + col]
                    if not ing.get('name'):
                        continue
                    slug = resolve(ing['name'])
                    if slug:
                        grid[row][col_off + col] = slug
            return grid
    # shapeless (or shaped fallback): lay items centered in the middle row
    grid = [[None] * 3 for _ in range(3)]
    slugs = [resolve(i['name']) for i in ings if i.get('name')]
    slugs = [s for s in slugs if s]
    n = min(len(slugs), 9)
    if n == 0:
        return grid
    if n <= 3:
        start = (3 - n) // 2
        for idx in range(n):
            grid[1][start + idx] = slugs[idx]
    else:
        for idx in range(n):
            grid[(1 + idx // 3) % 3][idx % 3] = slugs[idx]
    return grid


def ingredients_summary_fa(r, resolve):
    """'۲ تخته‌ی بلوط + ۱ چوب' style summary from grid ingredients."""
    counts = {}
    order = []
    for i in r.get('ingredients', []):
        if not i.get('name'):
            continue
        s = resolve(i['name'])
        if not s:
            continue
        if s not in counts:
            order.append(s)
            counts[s] = 0
        counts[s] += 1
    parts = []
    for s in order:
        n = counts[s]
        parts.append(f'{fa_num(n)} {fa(s)}' if n > 1 else fa(s))
    return ' + '.join(parts)


if __name__ == '__main__':
    main()
