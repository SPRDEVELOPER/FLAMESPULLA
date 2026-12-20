"""End-to-end conversation tests against a fake Telegram bot (no network)."""
import asyncio
import os
import tempfile
import unittest
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import tests.conftest_helpers  # noqa: F401
from telegram import InputMediaAnimation
from telegram.constants import ChatType

from flames_bot import cards, handlers
from flames_bot.config import Config
from flames_bot.db import AsyncDB, Database
from flames_bot.ratelimit import RateLimiter
from flames_bot.screens import Screens
from flames_bot.strings import t

CARD = (b"fake-card-bytes", "flames.mp4")


class FakeBot:
    username = "FlamesLoveBot"

    def __init__(self):
        self.sent, self.ui, self.n = [], [], 100

    def _msg(self, cap=None):
        self.n += 1
        return NS(message_id=self.n, animation=NS(file_id=f"fid{self.n}"), photo=None, video=None, document=None, caption=cap)

    async def send_animation(self, chat_id, animation=None, caption=None, reply_markup=None, **k):
        self.sent.append(dict(kind="animation", caption=caption, markup=reply_markup, animation=animation))
        self.ui.append(dict(caption=caption, markup=reply_markup))
        return self._msg(caption)

    async def send_message(self, chat_id, text, reply_markup=None, **k):
        self.sent.append(dict(kind="text", caption=text, markup=reply_markup))
        return self._msg(text)

    async def edit_message_media(self, chat_id, message_id, media, reply_markup=None, **k):
        assert isinstance(media, InputMediaAnimation)
        self.ui.append(dict(caption=media.caption, markup=reply_markup, media=media))
        return NS(message_id=message_id, animation=NS(file_id=f"fid{message_id}"), photo=None, video=None, document=None)

    async def edit_message_caption(self, chat_id, message_id, caption=None, reply_markup=None, **k):
        self.ui.append(dict(caption=caption, markup=reply_markup))
        return NS(message_id=message_id, animation=NS(file_id="x"))


def labels(markup):
    return [b.text for row in markup.inline_keyboard for b in row] if markup else []


class Flow(unittest.TestCase):

    def assertIn(self, needle, haystack, msg=None):
        """Texts are shown in small caps, so a plain-English needle also matches its small-caps form."""
        from flames_bot.strings import smallcaps_markup as smallcaps
        if isinstance(needle, str) and isinstance(haystack, str) and needle not in haystack:
            needle = smallcaps(needle)
        super().assertIn(needle, haystack, msg)
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(os.path.join(self.tmp.name, "t.db"))
        self.adb = AsyncDB(self.db)
        self.bot = FakeBot()
        cfg = Config("tok", ":memory:", loading_step=0)
        deps = handlers.Deps(cfg, self.adb, Screens(self.adb), RateLimiter(min_gap=0, game_gap=0), asyncio.Semaphore(2))
        self.bot_data = {"deps": deps}
        self.user_data = {}
        self._orig = cards.render_card
        cards.render_card = lambda *a, **k: CARD

    def tearDown(self):
        cards.render_card = self._orig
        self.db.close(); self.tmp.cleanup()

    # -- helpers
    def ctx(self):
        return NS(bot=self.bot, user_data=self.user_data, application=NS(bot_data=self.bot_data))

    def user(self, uid=7, lang="en"):
        return NS(id=uid, language_code=lang, first_name="U")

    def chat(self, uid=7, type_=ChatType.PRIVATE):
        return NS(id=uid, type=type_)

    def run_(self, coro):
        return asyncio.run(coro)

    def press(self, data, mid=101, uid=7):
        q = NS(data=data, message=NS(chat_id=uid, message_id=mid), from_user=self.user(uid), answer=AsyncMock())
        upd = NS(effective_user=self.user(uid), effective_chat=self.chat(uid), callback_query=q, effective_message=None)
        self.run_(handlers.on_button(upd, self.ctx()))
        return q

    def say(self, text, uid=7):
        msg = NS(text=text, delete=AsyncMock(), reply_text=AsyncMock())
        upd = NS(effective_user=self.user(uid), effective_chat=self.chat(uid), callback_query=None, effective_message=msg)
        self.run_(handlers.on_text(upd, self.ctx()))
        return msg

    def start(self, type_=ChatType.PRIVATE):
        msg = NS(reply_text=AsyncMock(), delete=AsyncMock())
        upd = NS(effective_user=self.user(), effective_chat=self.chat(type_=type_), callback_query=None, effective_message=msg)
        self.run_(handlers.start(upd, self.ctx()))
        return msg

    def last(self):
        return self.bot.ui[-1]

    # -- tests
    def test_start_screen(self):
        self.start()
        s = self.bot.sent[0]
        self.assertEqual(s["kind"], "animation")                       # an animated anime scene, not plain text
        self.assertIn("Hey", s["caption"])
        self.assertIn("ꜰʟᴀᴍᴇꜱ ʟᴏᴠᴇ ᴄᴀʟᴄᴜʟᴀᴛᴏʀ", s["caption"])
        self.assertIn("ᴄʟɪᴄᴋ ᴏɴ ᴛʜᴇ ʜᴇʟᴘ ʙᴜᴛᴛᴏɴ", s["caption"])
        got = labels(s["markup"])
        self.assertEqual(got[-2:], [t("en", "btn_play"), t("en", "btn_help")])   # Play (blue) + Help, plain-case labels
        self.assertEqual(t("en", "btn_play"), "ᴘʟᴀʏ ꜰʟᴀᴍᴇꜱ")
        self.assertLessEqual(len(got), 3)                                # (+ "Add me to your group" when the bot has a username)

    def test_full_game_english(self):
        self.start()
        self.press("go:play")
        self.assertIn("Enter the First Person Name", self.last()["caption"])
        self.assertIn("ᴄᴀɴᴄᴇʟ", labels(self.last()["markup"]))
        m = self.say("Surya")
        m.delete.assert_awaited()                                        # user's message is tidied away
        self.assertIn("Enter the Second Person Name", self.last()["caption"])
        self.assertIn("SURYA", self.last()["caption"])
        self.say("Priya")
        final = self.bot.ui[-1]
        cap = final["caption"]
        for want in ("FLAMES RESULT", "SURYA", "PRIYA", "ENEMIES", "Compatibility"):
            self.assertIn(want, cap)
        self.assertEqual(final["media"].media.input_file_content, CARD[0])     # the generated result card is what is shown
        self.assertEqual(labels(final["markup"]), ["ᴛʀʏ ᴀɢᴀɪɴ", "ꜱʜᴀʀᴇ ʀᴇꜱᴜʟᴛ", "ʜᴏᴍᴇ"])
        share = final["markup"].inline_keyboard[0][1].url
        self.assertTrue(share.startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2FFlamesLoveBot&text="))
        self.assertEqual(self.db.recent(7)[0][:3], ("SURYA", "PRIYA", "E"))
        # the loading animation ran with the required messages, cycling heart colours
        loading = " ".join(e["caption"] for e in self.bot.ui)
        for text in ("Analyzing Names...", "Calculating Love Percentage...", "Discovering Your Connection...", "Your Result Is Ready!"):
            self.assertIn(text, loading)
        used = {c for c in loading if c in "❤🧡💛💚💙💜🩷🤍🤎🩵"}
        self.assertGreaterEqual(len(used), 6)

    def test_invalid_input_is_rejected_and_state_kept(self):
        self.start(); self.press("go:play")
        for bad, needle in [("!!!", "letters"), ("😀", "letters"), ("", "empty"), ("x" * 70, "too long"), ("A" * 30, "too long")]:
            self.say(bad)
            self.assertIn(needle, self.last()["caption"].lower(), bad)
            self.assertEqual(self.user_data["state"], "name1")
        self.say("s@urya 99")                                           # special characters are stripped, not fatal
        self.assertEqual(self.user_data["n1"], "SURYA")
        self.assertIn("Special characters were removed", self.last()["caption"])

    def test_cancel_reset_home(self):
        self.start(); self.press("go:play"); self.say("Anu")
        self.press("go:cancel")
        self.assertNotIn("state", self.user_data)
        self.assertIn("ꜰʟᴀᴍᴇꜱ ʟᴏᴠᴇ ᴄᴀʟᴄᴜʟᴀᴛᴏʀ", self.last()["caption"])
        self.press("go:play"); q = self.press("go:reset")   # reset is no longer on the menu but the handler still works
        q.answer.assert_awaited()
        self.assertIn("All reset", self.last()["caption"])

    def test_text_outside_a_game_just_shows_the_menu(self):
        self.start()
        self.say("hello")
        self.assertIn("Tap", self.bot.sent[-1]["caption"])
        self.assertIn("ᴘʟᴀʏ ꜰʟᴀᴍᴇꜱ", labels(self.bot.sent[-1]["markup"]))

    def test_tamil_language_switch(self):
        self.start()
        self.press("go:lang")
        self.assertIn("🇮🇳 தமிழ்", labels(self.last()["markup"]))
        self.press("lang:ta")
        self.assertIn("காதல் கால்குலேட்டர்", self.last()["caption"])
        self.assertEqual(self.db.ensure_user(7), "ta")                    # remembered
        self.press("go:play")
        self.assertIn("முதல் நபரின் பெயரை", self.last()["caption"])
        self.say("பிரியா"); self.say("சூர்யா")
        self.assertIn("உறவு", self.bot.ui[-1]["caption"])

    def test_random_couple_and_stats_recent_delete(self):
        self.start()
        self.press("go:random")
        self.assertEqual(self.db.stats(7)["games"], 1)
        self.press("go:stats")
        self.assertIn("Games played: <b>1</b>", self.last()["caption"])
        self.press("go:recent")
        self.assertIn("Recent", self.last()["caption"])
        q = self.press("del:yes")
        q.answer.assert_awaited()
        self.assertEqual(self.db.stats(7)["games"], 0)

    def test_daily_challenge_is_once_per_day(self):
        self.start()
        self.press("go:daily")
        self.assertIn("Daily FLAMES Challenge", self.last()["caption"])
        self.assertEqual(len([l for l in labels(self.last()["markup"]) if l[0] in "ꜰʟᴀᴍᴇꜱ" and len(l) > 2]), 6)
        self.press("guess:F")
        cap = self.bot.ui[-1]["caption"]
        self.assertTrue(any(w in cap for w in ("ᴄᴏʀʀᴇᴄᴛ", "ɴᴏᴛ ᴛʜɪꜱ ᴛɪᴍᴇ")))
        self.assertEqual(self.db.stats(7)["streak"], 1)
        self.press("go:daily")
        self.assertIn("already played", self.last()["caption"])
        self.press("guess:L")                                             # a second attempt is refused
        self.assertEqual(len(self.db.recent(7, 10)), 1)

    def test_how_about_and_back_navigation(self):
        self.start()
        self.press("go:how")
        self.assertIn("How to Play FLAMES", self.last()["caption"])
        self.assertIn("ʙᴀᴄᴋ", labels(self.last()["markup"]))
        self.assertIn("ʀᴀɴᴅᴏᴍ ᴄᴏᴜᴘʟᴇ", labels(self.last()["markup"]))
        self.press("go:about")
        self.assertIn("Games played so far", self.last()["caption"])
        self.press("go:home")
        self.assertIn("ꜰʟᴀᴍᴇꜱ ʟᴏᴠᴇ ᴄᴀʟᴄᴜʟᴀᴛᴏʀ", self.last()["caption"])

    def test_groups_are_redirected_to_private(self):
        msg = self.start(type_=ChatType.SUPERGROUP)
        msg.reply_text.assert_awaited()
        self.assertEqual(self.bot.sent, [])

    def test_spam_is_throttled(self):
        deps = self.bot_data["deps"]
        deps.limiter = RateLimiter(burst=4, window=10, mute=30, min_gap=0, game_gap=0)
        self.start()
        answers = [self.press("go:how") for _ in range(8)]
        self.assertTrue(any("ᴛᴏᴏ ᴍᴀɴʏ ʀᴇǫᴜᴇꜱᴛꜱ" in str(c.args) for q in answers for c in q.answer.await_args_list))

    def test_game_cooldown(self):
        deps = self.bot_data["deps"]
        deps.limiter = RateLimiter(min_gap=0, game_gap=60)
        self.start()
        self.press("go:random")
        self.press("go:random")
        self.assertIn("Please wait", self.last()["caption"])
        self.assertEqual(self.db.stats(7)["games"], 1)

    def test_sessions_are_independent_per_user(self):
        self.start()
        self.press("go:play")
        other = {}
        saved, self.user_data = self.user_data, other
        self.press("go:home", uid=8)
        self.assertNotIn("state", other)
        self.assertEqual(saved["state"], "name1")


if __name__ == "__main__":
    unittest.main()
