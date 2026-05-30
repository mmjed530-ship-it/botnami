"""
╔══════════════════════════════════════════════════╗
║        بوت أنمي VIP — جاهز للاستضافة           ║
║                                                  ║
║  ✅ /top    — أفضل 10 أنميات على MAL             ║
║  ✅ /season — أنميات الموسم الحالي               ║
║  ✅ /random — أنمي عشوائي                        ║
║  ✅ /new    — آخر الإصدارات                      ║
║  ✅ /genre  — بحث بالجنس                         ║
║  ✅ /help   — قائمة الأوامر                      ║
╚══════════════════════════════════════════════════╝
"""

import os
import logging
import random
import urllib.parse
import aiohttp
from datetime import datetime
from difflib import get_close_matches
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

# ════════════════════════════════════════════════════
#                      الإعدادات
# ════════════════════════════════════════════════════

# يقرأ التوكن من متغير البيئة (Railway) أو ضعه مباشرة للتجربة المحلية
TOKEN = os.environ.get("TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════
#         قاموس الأجناس (عربي ← إنجليزي لـ Jikan)
# ════════════════════════════════════════════════════

GENRE_MAP = {
    "أكشن":         ("1",  "Action"),
    "مغامرة":       ("2",  "Adventure"),
    "كوميديا":      ("4",  "Comedy"),
    "دراما":        ("8",  "Drama"),
    "خيال علمي":   ("24", "Sci-Fi"),
    "رياضة":        ("30", "Sports"),
    "خارق للعادة": ("37", "Supernatural"),
    "رعب":          ("14", "Horror"),
    "رومانسي":      ("22", "Romance"),
    "سحر":          ("16", "Magic"),
    "ميكا":         ("18", "Mecha"),
    "موسيقى":       ("19", "Music"),
    "غموض":         ("7",  "Mystery"),
    "نفسي":         ("40", "Psychological"),
    "إيسيكاي":      ("62", "Isekai"),
    "تاريخي":       ("13", "Historical"),
    "عسكري":        ("38", "Military"),
    "شريحة حياة":  ("36", "Slice of Life"),
    "فضاء":         ("29", "Space"),
    "فنون قتالية": ("17", "Martial Arts"),
    "سامورائي":     ("21", "Samurai"),
    "مدرسة":        ("23", "School"),
    "مصاصي دماء":  ("32", "Vampire"),
}

# ════════════════════════════════════════════════════
#        قاموس الأسماء البديلة (عربي ← إنجليزي)
# ════════════════════════════════════════════════════

ANIME_ALIASES = {
    "One Piece": ["ون بيس", "وان بيس", "ون بيث", "وان بيث", "القراصنة"],
    "Naruto": ["ناروتو", "نارتو", "نارووتو"],
    "Naruto: Shippuuden": ["ناروتو شيبودن", "شيبودن", "naruto shippuden"],
    "Shingeki no Kyojin": [
        "هجوم العمالقة", "هجوم التيتان", "attack on titan",
        "aot", "الهجوم على العمالقة", "هجوم العمالقه",
    ],
    "Bleach": ["بليتش", "بليش"],
    "Dragon Ball Z": ["دراغون بول زد", "dbz", "دراجون بول"],
    "Dragon Ball": ["دراغون بول", "دراجون بول"],
    "Kimetsu no Yaiba": [
        "ديمون سلاير", "demon slayer", "قاتل الشياطين",
        "ديمون سلير", "كيميتسو نو يابا",
    ],
    "Fullmetal Alchemist: Brotherhood": [
        "فولميتال الكيميائي", "fmab", "الكيميائي الفولاذي",
        "fullmetal alchemist brotherhood", "فول ميتال برذرهود",
    ],
    "Fullmetal Alchemist": ["فولميتال", "fma", "الكيميائي", "فول ميتال"],
    "One Punch Man": ["ون بانش مان", "وان بانش مان", "رجل اللكمة الواحدة", "one punch"],
    "Boku no Hero Academia": [
        "أكاديمية أبطالي", "اكاديمية ابطالي", "my hero academia",
        "mha", "هيرو اكاديميا", "بوكو نو هيرو",
    ],
    "Hunter x Hunter (2011)": [
        "هانتر هانتر", "hxh", "hunter hunter", "هنتر هنتر", "هانتر × هانتر",
    ],
    "Sword Art Online": ["ساو", "sao", "سورد آرت أونلاين", "عالم السيوف"],
    "Tokyo Ghoul": ["طوكيو غول", "توكيو غول", "طوكيو غل", "tokyo goul"],
    "Code Geass: Hangyaku no Lelouch": ["كود غياس", "كود جياس", "code geass"],
    "Re:Zero kara Hajimeru Isekai Seikatsu": [
        "ريزيرو", "re zero", "البداية من الصفر", "ري زيرو",
    ],
    "Chainsaw Man": ["رجل المنشار", "تشينساو مان", "شينسو مان"],
    "Spy x Family": ["سبايكس فاميلي", "سباي فاميلي", "spy family", "عائلة الجاسوس"],
    "Jujutsu Kaisen": ["جوجوتسو كايسن", "jujutsu", "كايسن", "جينجوتسو"],
    "Kaguya-sama wa Kokurasetai": ["كاغويا", "kaguya sama", "حرب الكبرياء", "كاغوياما"],
    "Overlord": ["اوفر لورد", "أوفرلورد", "over lord"],
    "Black Clover": ["بلاك كلوفر", "البرسيم الأسود", "الأخ الأسود"],
    "Fairy Tail": ["فيري تيل", "فيري تايل", "ذيل الجنية", "fairy tale"],
    "Steins;Gate": ["شتاينز غيت", "steins gate", "شتاينز"],
    "Death Note": ["دفتر الموت", "ديث نوت"],
    "Violet Evergarden": ["فيولت إيفرغاردن", "فيولت", "violet"],
    "Parasyte: The Maxim": ["الطفيلي", "كيسيجي", "kiseijuu", "parasyte"],
    "No Game No Life": ["نو جيم نو لايف", "لا لعبة لا حياة"],
    "Neon Genesis Evangelion": ["ايفانغيليون", "evangelion", "نيون جينيسيس"],
    "Cowboy Bebop": ["كاوبوي بيباب"],
    "Vinland Saga": ["فينلاند ساغا", "ملحمة فينلاند"],
    "Mob Psycho 100": ["موب سايكو", "mob psycho"],
    "Tower of God": ["برج الإله", "tower god"],
    "The Rising of the Shield Hero": ["بطل الدرع", "shield hero"],
    "Demon Slayer: Kimetsu no Yaiba - Entertainment District Arc": [
        "ديمون سلاير حي الترفيه",
    ],
    "Attack on Titan: The Final Season": [
        "هجوم العمالقة الموسم الأخير", "aot final season",
    ],
}

# ════════════════════════════════════════════════════
#                   دوال المساعدة
# ════════════════════════════════════════════════════

def normalize(text: str) -> str:
    return text.strip().lower()


def get_current_season() -> tuple:
    month = datetime.now().month
    year  = datetime.now().year
    if month in (1, 2, 3):   return "winter", year
    elif month in (4, 5, 6): return "spring", year
    elif month in (7, 8, 9): return "summer", year
    else:                     return "fall",   year


SEASON_AR = {
    "winter": "شتاء ❄️",
    "spring": "ربيع 🌸",
    "summer": "صيف ☀️",
    "fall":   "خريف 🍂",
}


def find_in_aliases(query: str):
    q = normalize(query)
    for main_name, aliases in ANIME_ALIASES.items():
        if q == normalize(main_name):
            return main_name
        for alias in aliases:
            if q == normalize(alias):
                return main_name
    for main_name, aliases in ANIME_ALIASES.items():
        for name in [main_name] + aliases:
            if q in normalize(name) or normalize(name) in q:
                return main_name
    all_flat, name_map = [], {}
    for main_name, aliases in ANIME_ALIASES.items():
        all_flat.append(normalize(main_name))
        name_map[normalize(main_name)] = main_name
        for alias in aliases:
            all_flat.append(normalize(alias))
            name_map[normalize(alias)] = main_name
    close = get_close_matches(q, all_flat, n=1, cutoff=0.65)
    return name_map[close[0]] if close else None


async def translate_to_english(text: str) -> str:
    url = (
        "https://translate.googleapis.com/translate_a/single"
        f"?client=gtx&sl=auto&tl=en&dt=t&q={urllib.parse.quote(text)}"
    )
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as r:
                if r.status == 200:
                    data = await r.json()
                    return data[0][0][0]
    except Exception as e:
        logger.warning(f"Translation failed: {e}")
    return text


# ════════════════════════════════════════════════════
#                   دوال Jikan API
# ════════════════════════════════════════════════════

async def _jikan_get(url: str):
    import asyncio
    for attempt in range(2):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=12)) as r:
                    if r.status == 200:
                        return await r.json()
                    elif r.status == 429 and attempt == 0:
                        await asyncio.sleep(2)
        except Exception as e:
            logger.error(f"Jikan error: {e}")
    return None


async def search_anime_jikan(query: str, limit: int = 6) -> list:
    data = await _jikan_get(
        f"https://api.jikan.moe/v4/anime?q={urllib.parse.quote(query)}&limit={limit}&sfw=true"
    )
    return (data or {}).get("data", [])


async def get_anime_full_details(mal_id: int):
    data = await _jikan_get(f"https://api.jikan.moe/v4/anime/{mal_id}/full")
    return (data or {}).get("data")


async def get_top_anime(limit: int = 10) -> list:
    data = await _jikan_get(
        f"https://api.jikan.moe/v4/top/anime?limit={limit}&filter=bypopularity"
    )
    return (data or {}).get("data", [])


async def get_season_anime(season: str, year: int, limit: int = 10) -> list:
    data = await _jikan_get(f"https://api.jikan.moe/v4/seasons/{year}/{season}?limit=20")
    results = (data or {}).get("data", [])
    results.sort(key=lambda x: x.get("score") or 0, reverse=True)
    return results[:limit]


async def get_random_anime():
    data = await _jikan_get("https://api.jikan.moe/v4/random/anime")
    return (data or {}).get("data")


async def get_new_anime(limit: int = 10) -> list:
    data = await _jikan_get(
        f"https://api.jikan.moe/v4/top/anime?limit={limit}&filter=airing"
    )
    return (data or {}).get("data", [])


async def get_anime_by_genre(genre_id: str, limit: int = 8) -> list:
    data = await _jikan_get(
        f"https://api.jikan.moe/v4/anime?genres={genre_id}&order_by=score&sort=desc&limit={limit}&sfw=true"
    )
    return (data or {}).get("data", [])


# ════════════════════════════════════════════════════
#              تنسيق البطاقات والرسائل
# ════════════════════════════════════════════════════

STATUS_MAP = {
    "Finished Airing":  "✅ مكتمل",
    "Currently Airing": "📡 يُبث حالياً",
    "Not yet aired":    "🕐 قريباً",
}

SOURCE_MAP = {
    "Manga": "مانغا", "Light novel": "رواية خفيفة",
    "Original": "أصلي", "Game": "لعبة",
    "Visual novel": "رواية مرئية", "Web manga": "مانغا ويب",
    "Novel": "رواية",
}

MONTH_AR = {
    1:"يناير", 2:"فبراير", 3:"مارس",   4:"أبريل",
    5:"مايو",  6:"يونيو",  7:"يوليو",   8:"أغسطس",
    9:"سبتمبر",10:"أكتوبر",11:"نوفمبر", 12:"ديسمبر",
}


def score_stars(s) -> str:
    if not s: return "—"
    filled = round(s / 2)
    return "★" * filled + "☆" * (5 - filled) + f"  {s}/10"


def format_anime_card(anime: dict) -> str:
    title_en   = anime.get("title_english") or anime.get("title") or "—"
    title_jp   = anime.get("title") or ""
    score      = anime.get("score")
    rank       = anime.get("rank")
    popularity = anime.get("popularity")
    favorites  = anime.get("favorites")
    anime_type = anime.get("type") or "—"
    episodes   = anime.get("episodes") or "مستمر ∞"
    duration   = anime.get("duration") or "—"
    status_raw = anime.get("status") or "—"
    source     = anime.get("source") or "—"
    rating_pg  = anime.get("rating") or "—"

    aired_from = ((anime.get("aired") or {}).get("prop") or {}).get("from") or {}
    year       = aired_from.get("year") or "—"
    month      = aired_from.get("month") or 0
    aired_str  = f"{MONTH_AR.get(month, '')} {year}".strip() if year != "—" else "—"

    genres      = [g["name"] for g in (anime.get("genres")  or [])[:5]]
    themes      = [t["name"] for t in (anime.get("themes")  or [])[:3]]
    studios     = [s["name"] for s in (anime.get("studios") or [])[:2]]
    genres_text = " • ".join(genres)  if genres  else "—"
    themes_text = " • ".join(themes)  if themes  else None
    studios_str = " • ".join(studios) if studios else "—"

    synopsis = (anime.get("synopsis") or "لا توجد قصة متاحة.") \
                   .replace("[Written by MAL Rewrite]", "").strip()
    if len(synopsis) > 350:
        synopsis = synopsis[:350].rsplit(" ", 1)[0] + "..."

    lines = [f"🎌 *{title_en}*"]
    if title_jp and title_jp != title_en:
        lines.append(f"🗾 _{title_jp}_")
    lines += [
        "",
        "┌─────── ⭐ التقييم ───────┐",
        f"│  {score_stars(score)}",
        f"│  🏆 الترتيب: `#{rank or '—'}`    🔥 الشعبية: `#{popularity or '—'}`",
    ]
    if favorites:
        lines.append(f"│  ❤️ المفضلة: `{favorites:,}` مستخدم")
    lines += [
        "└─────────────────────────┘",
        "",
        "📋 *التفاصيل:*",
        f"  🎬 النوع: `{anime_type}`   📺 الحلقات: `{episodes}`",
        f"  ⏱️ المدة: `{duration}`",
        f"  📅 البث: `{aired_str}`   {STATUS_MAP.get(status_raw, status_raw)}",
        f"  📚 المصدر: `{SOURCE_MAP.get(source, source)}`",
    ]
    if rating_pg and rating_pg != "—":
        lines.append(f"  🔞 التصنيف: `{rating_pg}`")
    lines += [
        "",
        f"🎭 *الأجناس:*  {genres_text}",
    ]
    if themes_text:
        lines.append(f"🎨 *الثيمات:* {themes_text}")
    lines += [
        f"🏢 *الاستوديو:* {studios_str}",
        "",
        "📖 *القصة:*",
        synopsis,
    ]
    return "\n".join(lines)


def anime_watch_url(anime: dict) -> str:
    title = anime.get("title_english") or anime.get("title") or ""
    return f"https://animeslayer.to/browse?keyword={urllib.parse.quote(title)}"


def anime_mal_url(anime: dict) -> str:
    return anime.get("url") or f"https://myanimelist.net/anime/{anime.get('mal_id','')}"


def get_anime_image(anime: dict):
    images = anime.get("images") or {}
    jpg = images.get("jpg") or images.get("webp") or {}
    return jpg.get("large_image_url") or jpg.get("image_url")


def build_main_keyboard(anime: dict, extra: list) -> InlineKeyboardMarkup:
    buttons = [[
        InlineKeyboardButton("▶️ شاهد الآن", url=anime_watch_url(anime)),
        InlineKeyboardButton("📊 صفحة MAL",  url=anime_mal_url(anime)),
    ]]
    if extra:
        buttons.append([InlineKeyboardButton("━━ نتائج أخرى ━━", callback_data="noop")])
        row = []
        for r in extra[:4]:
            t = r.get("title_english") or r.get("title") or ""
            row.append(InlineKeyboardButton(f"🔹 {t[:20]}", url=anime_watch_url(r)))
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
    return InlineKeyboardMarkup(buttons)


def format_list_item(i: int, anime: dict) -> str:
    title = anime.get("title_english") or anime.get("title") or "—"
    score = anime.get("score") or "—"
    eps   = anime.get("episodes") or "∞"
    stat  = "✅" if anime.get("status") == "Finished Airing" else "📡"
    return f"{i}. {stat} *{title}*\n    ⭐ {score}   📺 {eps} حلقة"


async def send_anime_card(update: Update, anime: dict, extra: list = None):
    caption  = format_anime_card(anime)
    keyboard = build_main_keyboard(anime, extra or [])
    image    = get_anime_image(anime)
    if image:
        try:
            await update.message.reply_photo(
                photo=image, caption=caption,
                reply_markup=keyboard, parse_mode="Markdown",
            )
            return
        except Exception as e:
            logger.warning(f"Photo failed: {e}")
    await update.message.reply_text(
        caption, reply_markup=keyboard, parse_mode="Markdown",
    )


# ════════════════════════════════════════════════════
#                   معالجات الأوامر
# ════════════════════════════════════════════════════

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎬 *أهلاً بك في بوت أنمي VIP!*\n\n"
        "📌 *الأوامر المتاحة:*\n\n"
        "🔍 *أرسل اسم أنمي* — بطاقة كاملة مع صورة\n\n"
        "📊 /top — أفضل 10 أنميات على MAL\n"
        "🌸 /season — أنميات الموسم الحالي\n"
        "🎲 /random — أنمي عشوائي مفاجئة!\n"
        "🆕 /new — آخر الأنميات المذاعة\n"
        "🎭 /genre — بحث حسب الجنس\n"
        "❓ /help — شرح كامل\n\n"
        "✨ *يدعم العربي، الإنجليزي، والياباني*\n"
        "🔧 *يصحح الأخطاء الإملائية تلقائياً*\n\n"
        "💡 جرب: `ناروتو` أو `death note` أو `هجوم العمالقة`",
        parse_mode="Markdown",
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 *دليل استخدام بوت أنمي VIP*\n\n"
        "━━━━━━━━━━━━━━━━━━━\n"
        "🔍 *البحث عن أنمي:*\n"
        "فقط اكتب اسم الأنمي مباشرة\n"
        "مثال: `ون بيس` أو `Bleach`\n\n"
        "━━━━━━━━━━━━━━━━━━━\n"
        "📊 */top* — أفضل 10 أنميات الأكثر شعبية\n\n"
        "🌸 */season* — أفضل أنميات الموسم الحالي\n\n"
        "🎲 */random* — أنمي عشوائي مع كل تفاصيله\n\n"
        "🆕 */new* — آخر الأنميات التي تُبث حالياً\n\n"
        "🎭 */genre* — اختر جنس وشوف أفضل الأنميات\n\n"
        "━━━━━━━━━━━━━━━━━━━\n"
        "💡 *نصائح:*\n"
        "• لا تقلق من الأخطاء الإملائية\n"
        "• يدعم الأسماء العربية والإنجليزية\n"
        "• قاعدة بيانات 50,000+ أنمي",
        parse_mode="Markdown",
    )


async def cmd_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    wait = await update.message.reply_text("⏳ جاري جلب أفضل الأنميات...")
    results = await get_top_anime(10)
    await wait.delete()
    if not results:
        await update.message.reply_text("❌ تعذّر جلب البيانات، حاول لاحقاً.")
        return

    lines   = ["🏆 *أفضل 10 أنميات على MyAnimeList*\n"]
    buttons = []
    medals  = {1:"🥇", 2:"🥈", 3:"🥉"}

    for i, anime in enumerate(results, 1):
        lines.append(format_list_item(i, anime))
        title = anime.get("title_english") or anime.get("title") or ""
        icon  = medals.get(i, "▶️")
        if i <= 5:
            buttons.append([InlineKeyboardButton(
                f"{icon} {title[:30]}", url=anime_watch_url(anime)
            )])

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def cmd_season(update: Update, context: ContextTypes.DEFAULT_TYPE):
    season, year = get_current_season()
    season_ar    = SEASON_AR.get(season, season)
    wait = await update.message.reply_text(
        f"⏳ جاري جلب أنميات موسم {season_ar} {year}..."
    )
    results = await get_season_anime(season, year, 10)
    await wait.delete()
    if not results:
        await update.message.reply_text("❌ تعذّر جلب البيانات، حاول لاحقاً.")
        return

    lines   = [f"🌸 *أنميات موسم {season_ar} {year}*\n_(مرتبة حسب التقييم)_\n"]
    buttons = []

    for i, anime in enumerate(results, 1):
        lines.append(format_list_item(i, anime))
        title = anime.get("title_english") or anime.get("title") or ""
        if i <= 5:
            buttons.append([InlineKeyboardButton(f"▶️ {title[:30]}", url=anime_watch_url(anime))])

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def cmd_random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    wait = await update.message.reply_text("🎲 جاري اختيار أنمي عشوائي لك...")
    anime = None
    for _ in range(3):
        result = await get_random_anime()
        if result and result.get("score"):
            anime = result
            break
        elif result:
            anime = result
    await wait.delete()
    if not anime:
        await update.message.reply_text("❌ تعذّر جلب البيانات، حاول لاحقاً.")
        return
    await send_anime_card(update, anime)


async def cmd_new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    wait = await update.message.reply_text("🆕 جاري جلب آخر الإصدارات...")
    results = await get_new_anime(10)
    await wait.delete()
    if not results:
        await update.message.reply_text("❌ تعذّر جلب البيانات، حاول لاحقاً.")
        return

    lines   = ["🆕 *أحدث الأنميات المذاعة حالياً*\n"]
    buttons = []

    for i, anime in enumerate(results, 1):
        lines.append(format_list_item(i, anime))
        title = anime.get("title_english") or anime.get("title") or ""
        if i <= 5:
            buttons.append([InlineKeyboardButton(f"▶️ {title[:30]}", url=anime_watch_url(anime))])

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def cmd_genre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = []
    row     = []
    for genre_ar, (genre_id, _) in GENRE_MAP.items():
        row.append(InlineKeyboardButton(
            genre_ar, callback_data=f"genre:{genre_id}:{genre_ar}"
        ))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    await update.message.reply_text(
        "🎭 *اختر جنس الأنمي الذي تفضله:*\n\nسأجلب لك أفضل الأنميات في هذا الجنس ⬇️",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


# ════════════════════════════════════════════════════
#                   معالجات Callbacks
# ════════════════════════════════════════════════════

async def genre_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("⏳ جاري البحث...")

    parts    = query.data.split(":")
    genre_id = parts[1]
    genre_ar = parts[2] if len(parts) > 2 else "—"

    results = await get_anime_by_genre(genre_id, limit=8)
    if not results:
        await query.edit_message_text("❌ لم أجد نتائج لهذا الجنس.")
        return

    lines   = [f"🎭 *أفضل أنميات جنس: {genre_ar}*\n"]
    buttons = []

    for i, anime in enumerate(results, 1):
        lines.append(format_list_item(i, anime))
        title = anime.get("title_english") or anime.get("title") or ""
        if i <= 5:
            buttons.append([InlineKeyboardButton(f"▶️ {title[:30]}", url=anime_watch_url(anime))])

    buttons.append([InlineKeyboardButton("🔙 الأجناس", callback_data="back_genre")])

    await query.edit_message_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def back_genre_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    buttons = []
    row     = []
    for genre_ar, (genre_id, _) in GENRE_MAP.items():
        row.append(InlineKeyboardButton(
            genre_ar, callback_data=f"genre:{genre_id}:{genre_ar}"
        ))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    await query.edit_message_text(
        "🎭 *اختر جنس الأنمي الذي تفضله:*\n\nسأجلب لك أفضل الأنميات في هذا الجنس ⬇️",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def noop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()


# ════════════════════════════════════════════════════
#                  معالج البحث الرئيسي
# ════════════════════════════════════════════════════

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if not query:
        return

    wait = await update.message.reply_text("🔍 جاري البحث...")

    search_query = find_in_aliases(query)
    if not search_query:
        has_arabic   = any("\u0600" <= c <= "\u06ff" for c in query)
        search_query = await translate_to_english(query) if has_arabic else query

    logger.info(f"Search: '{search_query}' (original: '{query}')")

    results = await search_anime_jikan(search_query, limit=6)
    if not results and search_query != query:
        results = await search_anime_jikan(query, limit=6)

    if not results:
        await wait.delete()
        encoded = urllib.parse.quote(query)
        await update.message.reply_text(
            f"❌ لم أجد نتائج لـ *{query}*\n\nجرب البحث مباشرة على الموقع:",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🔍 بحث مباشر", url=f"https://animeslayer.to/browse?keyword={encoded}")
            ]]),
            parse_mode="Markdown",
        )
        return

    top    = results[0]
    mal_id = top.get("mal_id")
    anime  = (await get_anime_full_details(mal_id)) if mal_id else top
    anime  = anime or top

    await wait.delete()
    await send_anime_card(update, anime, results[1:])


# ════════════════════════════════════════════════════
#                      التشغيل
# ════════════════════════════════════════════════════

if __name__ == "__main__":
    print("━" * 50)
    print("   🎬  بوت أنمي VIP — جاهز للاستضافة")
    print("━" * 50)
    print(f"  TOKEN: {'✅ موجود' if TOKEN != 'YOUR_TELEGRAM_BOT_TOKEN' else '❌ غير محدد!'}")
    print("  ✅ /top /season /random /new /genre /help")
    print("  ✅ بحث ذكي + ترجمة تلقائية + صور")
    print("━" * 50)

    if TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("  ⚠️  ضع التوكن في متغير البيئة TOKEN أو عدّله بالكود")
        exit(1)

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start",  cmd_start))
    app.add_handler(CommandHandler("help",   cmd_help))
    app.add_handler(CommandHandler("top",    cmd_top))
    app.add_handler(CommandHandler("season", cmd_season))
    app.add_handler(CommandHandler("random", cmd_random))
    app.add_handler(CommandHandler("new",    cmd_new))
    app.add_handler(CommandHandler("genre",  cmd_genre))

    app.add_handler(CallbackQueryHandler(genre_callback,      pattern=r"^genre:"))
    app.add_handler(CallbackQueryHandler(back_genre_callback, pattern="^back_genre$"))
    app.add_handler(CallbackQueryHandler(noop_callback,       pattern="^noop$"))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("  🚀 البوت يعمل الآن... (Ctrl+C للإيقاف)")
    print("━" * 50)
    app.run_polling(drop_pending_updates=True)
