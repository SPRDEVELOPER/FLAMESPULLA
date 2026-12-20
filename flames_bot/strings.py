"""All user-facing text in English and Tamil. Placeholders use str.format; callers HTML-escape names."""
from __future__ import annotations

import random
from typing import Dict

LANGS = ("en", "ta")
DEFAULT_LANG = "en"

CATEGORIES = {  # letter -> emoji
    "F": "👫", "L": "❤️", "A": "💗", "M": "💍", "E": "😈", "S": "🫂",
}

EN: Dict[str, str] = {
    # ---- home
    "welcome": (
        "<code>╭─────────────────────────╮\n│  F · L · A · M · E · S  │\n╰─────────────────────────╯</code>\n\n"
        "💘 <b>LOVE CALCULATOR</b> 💘\n"
        "<i>two names · one destiny</i>\n\n"
        "👫 Friends  ❤️ Lovers  💗 Affection\n"
        "💍 Marriage  😈 Enemies  🫂 Siblings\n\n"
        "✨ Type any two names and let the stars decide.\n"
        "👇 Choose your move"
    ),
    "btn_play": "💖 PLAY FLAMES", "btn_how": "📖 HOW TO PLAY", "btn_about": "💌 ABOUT BOT", "btn_reset": "🔄 RESET",
    "btn_random": "🎲 RANDOM COUPLE", "btn_daily": "🌅 DAILY CHALLENGE", "btn_stats": "📊 MY STATS",
    "btn_recent": "🕘 RECENT", "btn_lang": "🌐 LANGUAGE", "btn_back": "⬅️ BACK", "btn_home": "🏠 HOME",
    "btn_cancel": "❌ CANCEL", "btn_again": "🔄 TRY AGAIN", "btn_share": "📤 SHARE RESULT",
    "btn_delete": "🗑 DELETE MY DATA",
    # ---- input
    "ask_first": "💗 <b>Enter the First Person Name</b>\n\n<i>Just type a name and send it.</i>",
    "ask_second": "💕 <b>Enter the Second Person Name</b>\n\n✅ First name: <b>{n1}</b>",
    "err_empty": "😅 That looks empty. Please type a name using letters.",
    "err_no_letters": "🙈 I couldn't find any letters in that. Please type a real name (letters only).",
    "err_too_long": "✂️ That name is too long. Please keep it under {max} letters.",
    "note_special": "ℹ️ Special characters were removed.",
    # ---- loading
    "load_1": "💗 Analyzing Names...", "load_2": "💕 Calculating Love Percentage...",
    "load_3": "❤️ Discovering Your Connection...", "load_4": "✨ Your Result Is Ready!",
    # ---- result
    "result_title": "💕 FLAMES RESULT 💕", "lbl_first": "First Name", "lbl_second": "Second Name",
    "lbl_rel": "Relationship", "lbl_compat": "Compatibility", "lbl_left": "Letters left",
    "same_names": "💞 Same names! Every letter matched, so all letters were counted.",
    # ---- categories
    "cat_F": "FRIENDS", "cat_L": "LOVERS", "cat_A": "AFFECTION", "cat_M": "MARRIAGE", "cat_E": "ENEMIES", "cat_S": "SIBLINGS",
    "tag_F": "A true friend is a treasure of the heart.",
    "tag_L": "Two hearts, one beautiful connection!",
    "tag_A": "Sweet little feelings are blooming between you.",
    "tag_M": "Written in the stars: happily ever after.",
    "tag_E": "Rivals today, a great story tomorrow!",
    "tag_S": "Bound by family, joined by love.",
    "share_text": "💕 FLAMES: {n1} + {n2} = {cat} {emoji} ({pct}%)! Try yours 👉",
    # ---- pages
    "how": (
        "📖 <b>How to Play FLAMES</b>\n\n"
        "1️⃣ Tap <b>PLAY FLAMES</b>, then send the first name and the second name.\n"
        "2️⃣ Letters that appear in <b>both</b> names are crossed out, one for one.\n"
        "3️⃣ Count the letters that are left (say <b>5</b>).\n"
        "4️⃣ Count that number round <b>F-L-A-M-E-S</b>, strike the letter you land on and carry on "
        "from the next one, until a single letter is left.\n\n"
        "<b>F</b> Friends 👫  <b>L</b> Lovers ❤️  <b>A</b> Affection 💗\n"
        "<b>M</b> Marriage 💍  <b>E</b> Enemies 😈  <b>S</b> Siblings 🫂\n\n"
        "💡 Capital or small letters don't matter. It's just for fun!"
    ),
    "about": (
        "💌 <b>About FLAMES Love Calculator</b>\n\n"
        "A cute little game based on the classic FLAMES trick we all played at school. "
        "Enter two names and discover their playful connection ✨\n\n"
        "🎮 Games played so far: <b>{total}</b>\n"
        "🎞 Animated anime-style art\n"
        "🌐 English &amp; தமிழ்\n"
        "⚠️ Just for fun, not a real prediction!"
    ),
    # ---- daily
    "daily_intro": (
        "🌅 <b>Daily FLAMES Challenge</b>\n\nToday's pair:\n<b>{a}</b> 💞 <b>{b}</b>\n\n"
        "What will FLAMES say? Make your guess 👇"
    ),
    "daily_done": "🌅 You already played today's challenge ({guess} → {answer}). Come back tomorrow!",
    "daily_right": "🎉 <b>Correct!</b> You guessed it.", "daily_wrong": "😅 <b>Not this time.</b> Your guess was {guess}.",
    "daily_streak": "🔥 Daily streak: <b>{n}</b>",
    # ---- stats / recent
    "stats": (
        "📊 <b>Your FLAMES Stats</b>\n\n🎮 Games played: <b>{games}</b>\n"
        "🏆 Best match: <b>{best}</b>\n🌅 Daily wins: <b>{wins}</b>  🔥 Streak: <b>{streak}</b>\n\n{dist}"
    ),
    "stats_empty": "📊 <b>Your FLAMES Stats</b>\n\nNo games yet. Tap <b>PLAY FLAMES</b> to begin! 💖",
    "recent_title": "🕘 <b>Your Recent Results</b>\n\n{lines}",
    "recent_empty": "🕘 <b>Recent Results</b>\n\nNothing here yet. Play a game first! 💖",
    "recent_line": "{emoji} {n1} + {n2} → <b>{cat}</b> ({pct}%)",
    "data_deleted": "🗑 Your saved games and stats were deleted.",
    # ---- language
    "lang_title": "🌐 <b>Choose your language</b>\n\nஉங்கள் மொழியைத் தேர்ந்தெடுக்கவும்",
    "lang_set": "✅ Language set to English.",
    # ---- misc
    "reset_done": "🔄 <b>All reset!</b> A fresh start for you ✨",
    "slow_down": "⏳ Easy there! Please wait a moment.",
    "cooldown": "⏳ Please wait {s}s before the next game.",
    "muted": "🚫 Too many requests. Please try again in {s}s.",
    "nudge": "💬 Tap <b>PLAY FLAMES</b> to begin!",
    "private_only": "💌 Please chat with me in private to play FLAMES!",
    "open_private": "💌 OPEN BOT",
    "error": "😢 Something went wrong. Please try again.",
    "expired": "⌛ That session expired. Let's start again!",
}

TA: Dict[str, str] = {
    "welcome": (
        "<code>╭─────────────────────────╮\n│  F · L · A · M · E · S  │\n╰─────────────────────────╯</code>\n\n"
        "💘 <b>காதல் கால்குலேட்டர்</b> 💘\n"
        "<i>இரு பெயர்கள் · ஒரே விதி</i>\n\n"
        "👫 நண்பர்கள்  ❤️ காதலர்கள்  💗 பாசம்\n"
        "💍 திருமணம்  😈 எதிரிகள்  🫂 உடன்பிறப்புகள்\n\n"
        "✨ ஏதேனும் இரு பெயர்களை டைப் செய்யுங்கள், நட்சத்திரங்கள் முடிவு சொல்லும்.\n"
        "👇 தேர்ந்தெடுங்கள்"
    ),
    "btn_play": "💖 FLAMES விளையாடு", "btn_how": "📖 எப்படி விளையாடுவது", "btn_about": "💌 பாட் பற்றி",
    "btn_reset": "🔄 ரீசெட்", "btn_random": "🎲 ரேண்டம் ஜோடி", "btn_daily": "🌅 தினசரி சவால்",
    "btn_stats": "📊 என் புள்ளிவிவரம்", "btn_recent": "🕘 சமீபத்தியவை", "btn_lang": "🌐 மொழி",
    "btn_back": "⬅️ பின்செல்", "btn_home": "🏠 முகப்பு", "btn_cancel": "❌ ரத்து", "btn_again": "🔄 மீண்டும் முயற்சி",
    "btn_share": "📤 முடிவைப் பகிர்", "btn_delete": "🗑 என் தரவை நீக்கு",
    "ask_first": "💗 <b>முதல் நபரின் பெயரை உள்ளிடவும்</b>\n\n<i>பெயரை டைப் செய்து அனுப்புங்கள்.</i>",
    "ask_second": "💕 <b>இரண்டாவது நபரின் பெயரை உள்ளிடவும்</b>\n\n✅ முதல் பெயர்: <b>{n1}</b>",
    "err_empty": "😅 எதுவும் இல்லையே! எழுத்துகளால் ஒரு பெயரை டைப் செய்யுங்கள்.",
    "err_no_letters": "🙈 இதில் எழுத்துகள் எதுவும் இல்லை. சரியான பெயரை (எழுத்துகள் மட்டும்) டைப் செய்யுங்கள்.",
    "err_too_long": "✂️ பெயர் மிக நீளமாக உள்ளது. {max} எழுத்துகளுக்குள் வைக்கவும்.",
    "note_special": "ℹ️ சிறப்பு குறியீடுகள் நீக்கப்பட்டன.",
    "load_1": "💗 பெயர்களை ஆராய்கிறது...", "load_2": "💕 காதல் பொருத்தத்தைக் கணக்கிடுகிறது...",
    "load_3": "❤️ உங்கள் உறவைக் கண்டறிகிறது...", "load_4": "✨ உங்கள் முடிவு தயார்!",
    "result_title": "💕 FLAMES முடிவு 💕", "lbl_first": "முதல் பெயர்", "lbl_second": "இரண்டாம் பெயர்",
    "lbl_rel": "உறவு", "lbl_compat": "பொருத்தம்", "lbl_left": "மீதமுள்ள எழுத்துகள்",
    "same_names": "💞 ஒரே பெயர்கள்! எல்லா எழுத்தும் பொருந்தியதால், மொத்த எழுத்துகளும் எண்ணப்பட்டன.",
    "cat_F": "நண்பர்கள்", "cat_L": "காதலர்கள்", "cat_A": "பாசம்", "cat_M": "திருமணம்", "cat_E": "எதிரிகள்", "cat_S": "உடன்பிறப்புகள்",
    "tag_F": "உண்மையான நண்பன் இதயத்தின் பொக்கிஷம்.",
    "tag_L": "இரு இதயங்கள், ஒரே அழகான பந்தம்!",
    "tag_A": "உங்களுக்குள் இனிய உணர்வுகள் மலர்கின்றன.",
    "tag_M": "நட்சத்திரங்களில் எழுதப்பட்டது: இனிய இல்லற வாழ்வு.",
    "tag_E": "இன்று போட்டியாளர்கள், நாளை அழகான கதை!",
    "tag_S": "குடும்பத்தால் இணைந்தவர்கள், அன்பால் பிணைந்தவர்கள்.",
    "share_text": "💕 FLAMES: {n1} + {n2} = {cat} {emoji} ({pct}%)! உங்களுடையதை முயற்சிக்கவும் 👉",
    "how": (
        "📖 <b>FLAMES விளையாடுவது எப்படி</b>\n\n"
        "1️⃣ <b>FLAMES விளையாடு</b> என்பதை அழுத்தி, முதல் பெயரையும் பின் இரண்டாம் பெயரையும் அனுப்புங்கள்.\n"
        "2️⃣ இரு பெயர்களிலும் உள்ள ஒரே எழுத்துகள் ஒன்றுக்கு ஒன்று நீக்கப்படும்.\n"
        "3️⃣ மீதமுள்ள எழுத்துகளை எண்ணுங்கள் (எ.கா. <b>5</b>).\n"
        "4️⃣ <b>F-L-A-M-E-S</b> வரிசையில் அந்த எண்ணை எண்ணி, வரும் எழுத்தை நீக்கி, அடுத்த எழுத்திலிருந்து "
        "தொடருங்கள்; ஒரே எழுத்து மிஞ்சும் வரை.\n\n"
        "<b>F</b> நண்பர்கள் 👫  <b>L</b> காதலர்கள் ❤️  <b>A</b> பாசம் 💗\n"
        "<b>M</b> திருமணம் 💍  <b>E</b> எதிரிகள் 😈  <b>S</b> உடன்பிறப்புகள் 🫂\n\n"
        "💡 இது வெறும் வேடிக்கைக்காக மட்டுமே!"
    ),
    "about": (
        "💌 <b>FLAMES லவ் கால்குலேட்டர் பற்றி</b>\n\n"
        "பள்ளியில் நாம் அனைவரும் விளையாடிய FLAMES விளையாட்டை அடிப்படையாகக் கொண்ட சிறிய அழகான விளையாட்டு. "
        "இரண்டு பெயர்களை உள்ளிட்டு அவர்களின் விளையாட்டுத்தனமான பந்தத்தைக் கண்டறியுங்கள் ✨\n\n"
        "🎮 இதுவரை விளையாடியவை: <b>{total}</b>\n"
        "🎞 அனிமேஷன் அனிமே பாணி படங்கள்\n"
        "🌐 English &amp; தமிழ்\n"
        "⚠️ இது வேடிக்கைக்காக மட்டுமே, உண்மையான கணிப்பு அல்ல!"
    ),
    "daily_intro": (
        "🌅 <b>தினசரி FLAMES சவால்</b>\n\nஇன்றைய ஜோடி:\n<b>{a}</b> 💞 <b>{b}</b>\n\n"
        "FLAMES என்ன சொல்லும்? உங்கள் யூகத்தைத் தேர்ந்தெடுங்கள் 👇"
    ),
    "daily_done": "🌅 இன்றைய சவாலை ஏற்கனவே விளையாடிவிட்டீர்கள் ({guess} → {answer}). நாளை வாருங்கள்!",
    "daily_right": "🎉 <b>சரி!</b> சரியாக யூகித்தீர்கள்.", "daily_wrong": "😅 <b>இம்முறை இல்லை.</b> உங்கள் யூகம் {guess}.",
    "daily_streak": "🔥 தொடர் நாட்கள்: <b>{n}</b>",
    "stats": (
        "📊 <b>உங்கள் FLAMES புள்ளிவிவரம்</b>\n\n🎮 விளையாடிய ஆட்டங்கள்: <b>{games}</b>\n"
        "🏆 சிறந்த பொருத்தம்: <b>{best}</b>\n🌅 தினசரி வெற்றிகள்: <b>{wins}</b>  🔥 தொடர்: <b>{streak}</b>\n\n{dist}"
    ),
    "stats_empty": "📊 <b>உங்கள் FLAMES புள்ளிவிவரம்</b>\n\nஇன்னும் ஆட்டங்கள் இல்லை. <b>FLAMES விளையாடு</b> அழுத்துங்கள்! 💖",
    "recent_title": "🕘 <b>உங்கள் சமீபத்திய முடிவுகள்</b>\n\n{lines}",
    "recent_empty": "🕘 <b>சமீபத்திய முடிவுகள்</b>\n\nஇன்னும் எதுவும் இல்லை. முதலில் ஒரு ஆட்டம் விளையாடுங்கள்! 💖",
    "recent_line": "{emoji} {n1} + {n2} → <b>{cat}</b> ({pct}%)",
    "data_deleted": "🗑 உங்கள் சேமித்த ஆட்டங்களும் புள்ளிவிவரமும் நீக்கப்பட்டன.",
    "lang_title": "🌐 <b>உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்</b>\n\nChoose your language",
    "lang_set": "✅ மொழி தமிழாக மாற்றப்பட்டது.",
    "reset_done": "🔄 <b>ரீசெட் ஆகிவிட்டது!</b> புதிய தொடக்கம் ✨",
    "slow_down": "⏳ கொஞ்சம் பொறுங்கள்! சற்று காத்திருக்கவும்.",
    "cooldown": "⏳ அடுத்த ஆட்டத்திற்கு {s} வினாடி காத்திருக்கவும்.",
    "muted": "🚫 அதிக கோரிக்கைகள். {s} வினாடி கழித்து முயற்சிக்கவும்.",
    "nudge": "💬 தொடங்க <b>FLAMES விளையாடு</b> என்பதை அழுத்துங்கள்!",
    "private_only": "💌 FLAMES விளையாட என்னுடன் தனிப்பட்ட அரட்டையில் பேசுங்கள்!",
    "open_private": "💌 பாட்டைத் திற",
    "error": "😢 ஏதோ தவறு நடந்துவிட்டது. மீண்டும் முயற்சிக்கவும்.",
    "expired": "⌛ அந்த அமர்வு காலாவதியானது. மீண்டும் தொடங்குவோம்!",
}

TABLE = {"en": EN, "ta": TA}

QUOTES = {
    "en": [
        "Love is composed of a single soul inhabiting two bodies.",
        "Every love story is beautiful, but ours is my favourite.",
        "You are my today and all of my tomorrows.",
        "Where there is love, there is life.",
        "In your smile I see something more beautiful than the stars.",
        "Home is wherever I'm with you.",
        "A heart that loves is always young.",
        "Love grows where kindness lives.",
    ],
    "ta": [
        "அன்பு என்பது இரண்டு உடலில் வாழும் ஒரே உயிர்.",
        "ஒவ்வொரு காதல் கதையும் அழகு, ஆனால் நம் கதை எனக்குப் பிடித்தது.",
        "நீ என் இன்றும் என் எல்லா நாளைகளும்.",
        "அன்பு இருக்கும் இடத்தில் உயிர் இருக்கும்.",
        "உன் புன்னகையில் நட்சத்திரங்களை விட அழகானதைக் காண்கிறேன்.",
        "நீ இருக்கும் இடமே என் வீடு.",
        "அன்பு செய்யும் இதயம் எப்போதும் இளமையானது.",
        "அன்பு உள்ள இடத்தில் கருணை வளரும்.",
    ],
}


_SC_SRC = "abcdefghijklmnopqrstuvwxyz"
_SC_DST = "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"
_SC = {ord(a): b for a, b in zip(_SC_SRC, _SC_DST)}
_SC.update({ord(a.upper()): b for a, b in zip(_SC_SRC, _SC_DST)})


def smallcaps(text: str) -> str:
    """Latin letters -> small-cap glyphs (ᴘʟᴀʏ ꜰʟᴀᴍᴇꜱ). Emoji, digits and Tamil are left untouched.
    Telegram can't style button text, so Unicode small caps is how buttons get that look."""
    return text.translate(_SC)


def is_button_key(key: str) -> bool:
    return key.startswith("btn_") or key == "open_private"


def norm_lang(lang: str | None) -> str:
    return lang if lang in TABLE else DEFAULT_LANG


def t(lang: str, key: str, **kw) -> str:
    text = TABLE[norm_lang(lang)].get(key) or EN[key]
    text = text.format(**kw) if kw else text
    return smallcaps(text) if is_button_key(key) else text


def quote(lang: str, rng: random.Random | None = None) -> str:
    return (rng or random).choice(QUOTES[norm_lang(lang)])
