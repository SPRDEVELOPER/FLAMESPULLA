"""All Telegram handlers: the whole experience is one image-card message that is edited as the user plays."""
from __future__ import annotations

import asyncio
import functools
import html
import logging
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote as urlquote

from telegram import InlineKeyboardButton as _B
from telegram import InlineKeyboardMarkup as M
from telegram import Update
from telegram.constants import ChatType
from telegram.error import Forbidden, TelegramError
from telegram.ext import ContextTypes

from . import cards, flames
from . import hearts as H
from .config import Config
from .data import DAILY_PAIRS, RANDOM_NAMES
from .db import AsyncDB, today
from .ratelimit import RateLimiter
from .screens import Screens
from .strings import CATEGORIES, norm_lang, quote, t

log = logging.getLogger(__name__)
STATE_TTL = 15 * 60
MAX_RAW = 60
SPINNER = "🕐🕑🕒🕓🕔🕕🕖🕗"     # a clock hand moves one hour on every loading step


@dataclass
class Deps:
    cfg: Config
    adb: AsyncDB
    screens: Screens
    limiter: RateLimiter
    card_sem: asyncio.Semaphore


def deps(ctx: ContextTypes.DEFAULT_TYPE) -> Deps:
    return ctx.application.bot_data["deps"]


def esc(s: str) -> str:
    return html.escape(s, quote=False)


# ----------------------------------------------------------------------------- keyboards
COLOR_BUTTONS = os.getenv("COLOR_BUTTONS", "1").strip().lower() in {"1", "true", "yes", "on"}


def B(text: str, *, style: Optional[str] = None, **kw) -> _B:
    """Inline button. style = 'primary' (blue) / 'success' (green) / 'danger' (red), Bot API 9.4+.
    Older Telegram apps simply show a normal grey button. Set COLOR_BUTTONS=0 to switch colours off."""
    if style and COLOR_BUTTONS:
        kw["api_kwargs"] = {"style": style}
    return _B(text, **kw)


# Colour of every button. 'primary' = blue, 'success' = green, 'danger' = red, None = normal grey. Change freely.
BTN_STYLE = {
    "btn_play": "primary", "btn_help": "primary", "btn_again": "primary",
    "btn_cancel": "danger", "btn_delete": "danger",
}


def K(lang: str, key: str, **kw) -> _B:
    """Button with the translated, small-caps label of `key` and its colour from BTN_STYLE."""
    return B(t(lang, key), style=BTN_STYLE.get(key), **kw)


def home_kb(lang: str, bot_username: str = "") -> M:
    """Start menu: wide stacked buttons. Add-to-group (grey), Play (blue), Help (blue)."""
    rows = []
    if bot_username:
        rows.append([K(lang, "btn_group", url=f"https://t.me/{bot_username}?startgroup=true")])
    rows.append([K(lang, "btn_play", callback_data="go:play")])
    rows.append([K(lang, "btn_help", callback_data="go:how")])
    return M(rows)


def help_kb(lang: str) -> M:
    """Help screen = the menu with every other feature, one wide button per row."""
    return M([
        [K(lang, "btn_play", callback_data="go:play")],
        [K(lang, "btn_random", callback_data="go:random")],
        [K(lang, "btn_daily", callback_data="go:daily")],
        [K(lang, "btn_stats", callback_data="go:stats")],
        [K(lang, "btn_lang", callback_data="go:lang")],
        [K(lang, "btn_back", callback_data="go:home")],
    ])


def back_kb(lang: str, play: bool = False) -> M:
    rows = [[K(lang, "btn_play", callback_data="go:play")]] if play else []
    rows.append([K(lang, "btn_back", callback_data="go:home")])
    return M(rows)


def cancel_kb(lang: str) -> M:
    return M([[K(lang, "btn_cancel", callback_data="go:cancel")]])


def home_only_kb(lang: str) -> M:
    return M([[K(lang, "btn_home", callback_data="go:home")]])


# ----------------------------------------------------------------------------- session helpers
def reset_flow(ud: dict) -> None:
    for k in ("state", "state_ts", "n1", "source"):
        ud.pop(k, None)


async def get_lang(ctx: ContextTypes.DEFAULT_TYPE, update: Update) -> str:
    ud = ctx.user_data
    ud["name"] = (update.effective_user.first_name or "").strip() or ud.get("name") or "there"
    if "lang" not in ud:
        user = update.effective_user
        default = "ta" if (user.language_code or "").lower().startswith("ta") else "en"
        ud["lang"] = norm_lang(await deps(ctx).adb.ensure_user(user.id, default))
    return ud["lang"]


async def ui_show(ctx, chat_id: int, key: str, caption: str, markup: Optional[M], new: bool = False) -> None:
    ud = ctx.user_data
    mid = None if new else ud.get("ui_id")
    same = (not new) and ud.get("ui_key") == key
    ud["ui_id"] = await deps(ctx).screens.show(ctx.bot, chat_id, mid, key, caption, markup, same_media=same)
    ud["ui_key"] = key


def welcome_text(ctx, lang: str) -> str:
    return t(lang, "welcome", name=esc(ctx.user_data.get("name") or "there"))


async def show_home(ctx, chat_id: int, lang: str, prefix: str = "", new: bool = False) -> None:
    reset_flow(ctx.user_data)
    await ui_show(ctx, chat_id, "welcome", f"{prefix}{welcome_text(ctx, lang)}",
                  home_kb(lang, getattr(ctx.bot, "username", "") or ""), new=new)


# ----------------------------------------------------------------------------- guard (rate limit, one task per user)
def guarded(fn):
    @functools.wraps(fn)
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        user, chat = update.effective_user, update.effective_chat
        if user is None or chat is None:
            return
        d = deps(ctx)
        ok, muted = d.limiter.check(user.id)
        lang = ctx.user_data.get("lang", "en")
        if not ok:
            q = update.callback_query
            if q:
                await _safe(q.answer(t(lang, "muted", s=muted) if muted else t(lang, "slow_down")))
            elif muted == int(d.limiter.mute) and update.effective_message:
                await _safe(update.effective_message.reply_text(t(lang, "muted", s=muted), parse_mode="HTML"))
            return
        lock: asyncio.Lock = ctx.user_data.setdefault("_lock", asyncio.Lock())
        if lock.locked():  # a game animation is running for this user
            if update.callback_query:
                await _safe(update.callback_query.answer(t(lang, "slow_down")))
            return
        async with lock:
            try:
                await fn(update, ctx)
            except Forbidden:
                log.info("User %s blocked the bot", user.id)
            except Exception:
                log.exception("Handler %s failed", fn.__name__)
                msg = t(ctx.user_data.get("lang", "en"), "error")
                if os.getenv("DEBUG_ERRORS", "").strip().lower() in {"1", "true", "yes", "on"}:   # shows the real cause in chat
                    err = sys.exc_info()[1]
                    msg += f"\n\n<code>{esc(type(err).__name__)}: {esc(str(err))[:300]}</code>"
                await _safe(ctx.bot.send_message(chat.id, msg, parse_mode="HTML"))
    return wrapper


async def _safe(coro) -> None:
    try:
        await coro
    except TelegramError as exc:
        log.debug("ignored telegram error: %s", exc)


# ----------------------------------------------------------------------------- commands & buttons
@guarded
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    lang = await get_lang(ctx, update)
    if chat.type != ChatType.PRIVATE:
        kb = M([[B(t(lang, "open_private"), url=f"https://t.me/{ctx.bot.username}?start=hello")]])
        await update.effective_message.reply_text(t(lang, "private_only"), parse_mode="HTML", reply_markup=kb)
        return
    await show_home(ctx, chat.id, lang, new=True)


@guarded
async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    chat_id, mid = q.message.chat_id, q.message.message_id
    lang = await get_lang(ctx, update)
    ud, d = ctx.user_data, deps(ctx)
    if ud.get("ui_id") != mid:          # a button on an older message: adopt it as the live screen
        ud["ui_id"], ud["ui_key"] = mid, None
    action, _, arg = (q.data or "").partition(":")
    if not ((action == "go" and arg == "reset") or action in ("lang", "del")):   # those answer with a toast
        await _safe(q.answer())

    if action == "go":
        if arg == "home" or arg == "cancel":
            await show_home(ctx, chat_id, lang)
        elif arg == "play":
            await begin_play(ctx, chat_id, lang, "play")
        elif arg == "again":
            await begin_play(ctx, chat_id, lang, "first")
        elif arg in ("how", "help"):
            reset_flow(ud)
            await ui_show(ctx, chat_id, "help", t(lang, "how"), help_kb(lang))
        elif arg == "about":
            reset_flow(ud)
            total = await d.adb.total_games()
            await ui_show(ctx, chat_id, "about", t(lang, "about", total=total), back_kb(lang, play=True))
        elif arg == "reset":
            await _safe(q.answer(t(lang, "reset_done").replace("<b>", "").replace("</b>", "")))
            name = ud.get("name")
            ud.clear()
            ud["lang"], ud["name"] = lang, name
            await show_home(ctx, chat_id, lang, prefix=f"{t(lang, 'reset_done')}\n\n")
        elif arg == "random":
            a, b = random.sample(RANDOM_NAMES, 2)
            await run_game(ctx, chat_id, lang, a.upper(), b.upper(), source="random")
        elif arg == "daily":
            await show_daily(ctx, chat_id, lang, q.from_user.id)
        elif arg == "stats":
            await show_stats(ctx, chat_id, lang, q.from_user.id)
        elif arg == "recent":
            await show_recent(ctx, chat_id, lang, q.from_user.id)
        elif arg == "lang":
            reset_flow(ud)
            kb = M([[B("🇬🇧 English", callback_data="lang:en")],
                    [B("🇮🇳 தமிழ்", callback_data="lang:ta")],
                    [K(lang, "btn_back", callback_data="go:how")]])
            await ui_show(ctx, chat_id, "about", t(lang, "lang_title"), kb)
    elif action == "lang":
        lang = norm_lang(arg)
        ud["lang"] = lang
        await d.adb.set_lang(q.from_user.id, lang)
        await _safe(q.answer(t(lang, "lang_set")))
        await show_home(ctx, chat_id, lang)
    elif action == "guess":
        await daily_guess(ctx, chat_id, lang, q.from_user.id, arg)
    elif action == "del":
        await d.adb.delete_user_data(q.from_user.id)
        await _safe(q.answer(t(lang, "data_deleted"), show_alert=True))
        await show_stats(ctx, chat_id, lang, q.from_user.id)


async def begin_play(ctx, chat_id: int, lang: str, key: str) -> None:
    ud = ctx.user_data
    reset_flow(ud)
    ud["state"], ud["state_ts"] = "name1", time.time()
    await ui_show(ctx, chat_id, key, t(lang, "ask_first"), cancel_kb(lang))


# ----------------------------------------------------------------------------- name input
@guarded
async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await _incoming(update, ctx, update.effective_message.text or "")


@guarded
async def on_other(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await _incoming(update, ctx, "")  # stickers, photos, voice...: never a valid name


async def _incoming(update: Update, ctx, text: str) -> None:
    chat_id, msg = update.effective_chat.id, update.effective_message
    lang = await get_lang(ctx, update)
    ud = ctx.user_data
    state = ud.get("state")
    fresh = time.time() - ud.get("state_ts", 0) < STATE_TTL
    try:
        if state in ("name1", "name2") and fresh:
            await handle_name(ctx, chat_id, lang, state, text)
        else:
            prefix = f"{t(lang, 'expired')}\n\n" if state else f"{t(lang, 'nudge')}\n\n"
            await show_home(ctx, chat_id, lang, prefix=prefix, new=True)
    finally:
        await _safe(msg.delete())   # keep the chat clean: only the animated screen stays


async def handle_name(ctx, chat_id: int, lang: str, state: str, raw: str) -> None:
    ud = ctx.user_data
    raw = (raw or "").strip()
    prompt = t(lang, "ask_first") if state == "name1" else t(lang, "ask_second", n1=esc(ud.get("n1", "")))
    key = ud.get("ui_key") or ("play" if state == "name1" else "second")
    err = None
    cn = None
    if not raw:
        err = "err_empty"
    elif len(raw) > MAX_RAW:
        err = "err_too_long"
    else:
        cn = flames.clean_name(raw)
        if cn is None:
            err = "err_no_letters"
        elif len(cn.letters) > flames.MAX_LETTERS:
            err = "err_too_long"
    if err:
        await ui_show(ctx, chat_id, key, f"{t(lang, err, max=flames.MAX_LETTERS)}\n\n{prompt}", cancel_kb(lang))
        return
    note = f"\n\n{t(lang, 'note_special')}" if cn.removed_special else ""
    if state == "name1":
        ud["n1"], ud["state"], ud["state_ts"] = cn.display, "name2", time.time()
        await ui_show(ctx, chat_id, "second", f"{t(lang, 'ask_second', n1=esc(cn.display))}{note}", cancel_kb(lang))
    else:
        await run_game(ctx, chat_id, lang, ud["n1"], cn.display, source="manual")


# ----------------------------------------------------------------------------- the game
def result_caption(lang: str, n1: str, n2: str, res: flames.Result, head: str = "") -> str:
    cat = t(lang, f"cat_{res.letter}")
    same = f"\n{t(lang, 'same_names')}" if res.common * 2 == len(flames.clusters(n1)) + len(flames.clusters(n2)) else ""
    return (
        f"{head}<b>{t(lang, 'result_title')}</b>\n\n"
        f"👤 <b>{t(lang, 'lbl_first')}:</b> {esc(n1)}\n👤 <b>{t(lang, 'lbl_second')}:</b> {esc(n2)}\n\n"
        f"{CATEGORIES[res.letter]} <b>{t(lang, 'lbl_rel')}:</b> {cat}\n\n"
        f"{H.heart(res.percent)} <b>{t(lang, 'lbl_compat')}:</b> {res.percent}%\n<code>{H.bar(res.percent / 100, 12)}</code>\n"
        f"🔢 {t(lang, 'lbl_left')}: {res.remaining}{same}\n\n"
        f"<i>“{t(lang, f'tag_{res.letter}')}”</i>\n<i>{quote(lang)}</i>"
    )


def share_url(lang: str, bot_username: str, n1: str, n2: str, res: flames.Result) -> str:
    text = t(lang, "share_text", n1=n1, n2=n2, cat=t(lang, f"cat_{res.letter}"), emoji=CATEGORIES[res.letter], pct=res.percent)
    return f"https://t.me/share/url?url={urlquote(f'https://t.me/{bot_username}', safe='')}&text={urlquote(text, safe='')}"


def result_kb(lang: str, url: str) -> M:
    return M([[K(lang, "btn_again", callback_data="go:again"), K(lang, "btn_share", url=url)],
              [K(lang, "btn_home", callback_data="go:home")]])


def loading_caption(lang: str, n1: str, n2: str, i: int) -> str:
    """Professional loader: spinner + title, the two names, a progress bar and a 4-stage checklist."""
    last = len(cards.LOADER_PCTS) - 1
    pct = cards.LOADER_PCTS[i]
    stage = min(3, i // 2)
    head = f"✅ <b>{t(lang, 'load_done')}</b>" if i == last else f"{SPINNER[i % len(SPINNER)]} <b>{t(lang, 'load_title')}…</b>"
    steps = []
    for k in range(4):
        mark = "✅" if (i == last or k < stage) else ("⏳" if k == stage else "▫️")
        steps.append(f"{mark} {t(lang, f'stage_{k + 1}')}")
    return (f"{head}\n\n<b>{esc(n1)}</b>  ×  <b>{esc(n2)}</b>\n\n"
            f"{H.bar(pct / 100, 12)}  <b>{pct}%</b>\n\n" + "\n".join(steps))


async def run_game(ctx, chat_id: int, lang: str, n1: str, n2: str, source: str = "manual", head: str = "",
                   on_done=None) -> None:
    d, ud = deps(ctx), ctx.user_data
    uid = chat_id  # the game only runs in private chats, where chat id == user id
    wait = d.limiter.game_wait(uid)
    if wait:
        reset_flow(ud)
        await ui_show(ctx, chat_id, "welcome", f"{t(lang, 'cooldown', s=wait)}\n\n{welcome_text(ctx, lang)}",
                       home_kb(lang, getattr(ctx.bot, "username", "") or ""))
        return
    d.limiter.mark_game(uid)
    reset_flow(ud)
    res = flames.calculate(n1, n2)
    bot_name = ctx.bot.username or ""
    card_task = asyncio.create_task(_make_card(d, res, n1, n2, bot_name))

    for i in range(len(cards.LOADER_PCTS)):
        await ui_show(ctx, chat_id, f"loader_{i + 1}", loading_caption(lang, n1, n2, i), None)
        await asyncio.sleep(d.cfg.loading_step)

    card = await card_task
    await d.adb.add_game(uid, n1, n2, res.letter, res.percent, source)
    extra = await on_done(res) if on_done else ""
    caption = result_caption(lang, n1, n2, res, head=f"{head}{extra}")
    kb = result_kb(lang, share_url(lang, bot_name, n1, n2, res))
    from .cards import SCENE
    if card:
        ud["ui_id"] = await d.screens.show_bytes(ctx.bot, chat_id, ud.get("ui_id"), card[0], card[1], caption, kb)
        ud["ui_key"] = "card"
    else:   # card generation failed: still show the category artwork
        await ui_show(ctx, chat_id, SCENE[res.letter], caption, kb)


async def _make_card(d: Deps, res: flames.Result, n1: str, n2: str, bot_name: str):
    try:
        async with d.card_sem:
            return await asyncio.wait_for(asyncio.to_thread(cards.render_card, res.letter, n1, n2, res.percent, bot_name), 40)
    except Exception:
        log.exception("card generation failed")
        return None


# ----------------------------------------------------------------------------- daily challenge, stats, recent
def daily_pair():
    return DAILY_PAIRS[datetime.now(timezone.utc).date().toordinal() % len(DAILY_PAIRS)]


async def show_daily(ctx, chat_id: int, lang: str, uid: int) -> None:
    reset_flow(ctx.user_data)
    a, b = daily_pair()
    done = await deps(ctx).adb.daily_get(uid, today())
    if done:
        st = await deps(ctx).adb.stats(uid)
        text = (f"{t(lang, 'daily_done', guess=done[0], answer=done[1])}\n\n"
                f"<b>{esc(a)}</b> 💞 <b>{esc(b)}</b>\n{t(lang, 'daily_streak', n=st['streak'])}")
        await ui_show(ctx, chat_id, "daily", text, home_only_kb(lang))
        return
    letters = list("FLAMES")
    rows = [[B(f"{l} {CATEGORIES[l]}", callback_data=f"guess:{l}") for l in letters[i:i + 3]] for i in (0, 3)]
    rows.append([K(lang, "btn_home", callback_data="go:home")])
    await ui_show(ctx, chat_id, "daily", t(lang, "daily_intro", a=esc(a), b=esc(b)), M(rows))


async def daily_guess(ctx, chat_id: int, lang: str, uid: int, guess: str) -> None:
    d = deps(ctx)
    if guess not in "FLAMES" or len(guess) != 1:
        return
    a, b = daily_pair()
    answer = flames.calculate(a, b).letter
    if not await d.adb.daily_set(uid, today(), guess, answer, guess == answer):
        await show_daily(ctx, chat_id, lang, uid)   # already played today
        return

    async def verdict(res: flames.Result) -> str:
        st = await d.adb.stats(uid)
        line = t(lang, "daily_right") if guess == answer else t(lang, "daily_wrong", guess=f"{guess} {CATEGORIES[guess]}")
        return f"{line}\n{t(lang, 'daily_streak', n=st['streak'])}\n\n"

    await run_game(ctx, chat_id, lang, a.upper(), b.upper(), source="daily", on_done=verdict)


async def show_stats(ctx, chat_id: int, lang: str, uid: int) -> None:
    reset_flow(ctx.user_data)
    st = await deps(ctx).adb.stats(uid)
    kb = M([[K(lang, "btn_recent", callback_data="go:recent")],
            [K(lang, "btn_delete", callback_data="del:yes")],
            [K(lang, "btn_home", callback_data="go:home")]])
    if not st["games"]:
        await ui_show(ctx, chat_id, "stats", t(lang, "stats_empty"), kb)
        return
    top = max(st["dist"].values())
    dist = "\n".join(f"{CATEGORIES[l]} {t(lang, 'cat_' + l):<11.11} {H.bar(st['dist'].get(l, 0) / top, 8)} {st['dist'].get(l, 0)}"
                     for l in "FLAMES")
    best = f"{esc(st['best'][0])} + {esc(st['best'][1])} ({st['best'][2]}%)"
    text = t(lang, "stats", games=st["games"], best=best, wins=st["wins"], streak=st["streak"], dist=f"<code>{dist}</code>")
    await ui_show(ctx, chat_id, "stats", text, kb)


async def show_recent(ctx, chat_id: int, lang: str, uid: int) -> None:
    reset_flow(ctx.user_data)
    rows = await deps(ctx).adb.recent(uid, 5)
    if not rows:
        await ui_show(ctx, chat_id, "stats", t(lang, "recent_empty"), back_kb(lang, play=True))
        return
    lines = "\n".join(t(lang, "recent_line", emoji=CATEGORIES[l], n1=esc(a), n2=esc(b), cat=t(lang, f"cat_{l}"), pct=p)
                      for a, b, l, p in rows)
    await ui_show(ctx, chat_id, "stats", t(lang, "recent_title", lines=lines), back_kb(lang, play=True))


async def on_error(update: object, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    log.error("Unhandled exception", exc_info=ctx.error)
