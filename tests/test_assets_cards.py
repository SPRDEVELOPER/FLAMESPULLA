import os
import subprocess
import unittest
from pathlib import Path

import tests.conftest_helpers  # noqa: F401
from PIL import Image

from flames_bot import cards, fx
from flames_bot.art import THEMES
from flames_bot.screens import resolve

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["welcome", "play", "first", "second", "calc", "loading", "friends", "lovers", "affection", "marriage",
            "enemies", "siblings", "about", "help", "daily", "stats"]


class Assets(unittest.TestCase):
    def test_every_screen_in_the_spec_has_its_own_animated_artwork(self):
        self.assertEqual(set(REQUIRED), set(THEMES))
        for key in REQUIRED:
            mf = resolve(key)
            self.assertIsNotNone(mf, key)
            self.assertTrue(mf.animated, key)
            self.assertLess(mf.path.stat().st_size, 1_500_000, key)     # fine for Telegram, fast to upload
        sizes = {resolve(k).path.stat().st_size for k in REQUIRED}
        self.assertGreater(len(sizes), 12)                              # different artwork per screen

    def test_videos_are_endless_h264_without_audio(self):
        if not fx.find_ffmpeg():
            self.skipTest("ffprobe not available")
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,codec_type,width,height,duration",
                              "-of", "default=nw=1", str(ROOT / "assets/scenes/lovers.mp4")], capture_output=True, text=True).stdout
        self.assertIn("codec_name=h264", out)
        self.assertNotIn("codec_type=audio", out)
        self.assertIn("duration=6.0", out)

    def test_card_layers_exist_for_each_category(self):
        for letter, key in cards.SCENE.items():
            for part in ("bg", "fg"):
                im = Image.open(ROOT / "assets/cards" / f"{key}_{part}.png")
                self.assertEqual(im.size, (cards.CARD_W, cards.CARD_H))
        self.assertEqual(Image.open(ROOT / "assets/cards/lovers_fg.png").mode, "RGBA")


class HeartAnimation(unittest.TestCase):
    def test_first_and_last_frame_continue_seamlessly(self):
        bg = Image.new("RGBA", (200, 200), (255, 200, 220, 255))
        fg = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        specs = fx.default_hearts(5, 8)
        frames = fx.build_frames(bg, fg, specs, 40)
        # frame "N" (t=1.0) must equal frame 0 -> a perfect loop
        wrap = bg.copy(); fx.draw_hearts(wrap, 1.0, specs)
        self.assertEqual(list(wrap.getdata()), list(frames[0].getdata()))
        self.assertNotEqual(list(frames[0].getdata()), list(frames[10].getdata()))   # it really moves

    def test_gif_fallback_loops_forever(self):
        bg = Image.new("RGBA", (120, 120), (255, 200, 220, 255))
        fg = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        data, name = fx.encode_animation(fx.build_frames(bg, fg, fx.default_hearts(1, 5), 12), fps=10, ffmpeg="")
        self.assertEqual(name, "flames.gif")
        import io
        gif = Image.open(io.BytesIO(data))
        self.assertEqual((gif.n_frames, gif.info.get("loop")), (12, 0))


class ResultCards(unittest.TestCase):
    def test_card_renders_for_every_category_and_unicode_names(self):
        for letter in "FLAMES":
            data, name = cards.render_card(letter, "Surya", "Priya", 77, "FlamesLoveBot")
            self.assertGreater(len(data), 10_000)
            self.assertTrue(name.endswith((".mp4", ".gif")))
        data, _ = cards.render_card("L", "பிரியா", "Surya", 90, "bot")        # Tamil: handled without garbled glyphs
        self.assertGreater(len(data), 10_000)

    def test_cache_returns_same_object(self):
        a = cards.render_card("M", "Ann", "Bob", 90, "b")
        self.assertIs(a, cards.render_card("M", "Ann", "Bob", 90, "b"))

    def test_safe_names(self):
        self.assertTrue(cards.card_safe("José"))
        self.assertFalse(cards.card_safe("பிரியா"))


if __name__ == "__main__":
    unittest.main()
