"""Generate every image asset: animated scene GIFs (assets/scenes) and result-card layers (assets/cards).

    python tools/make_assets.py            # regenerate everything
    python tools/make_assets.py lovers     # only some scenes

Deterministic: running it twice gives the same files. Needs numpy (see requirements-dev.txt).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flames_bot import art, fx  # noqa: E402

SCENES = ROOT / "assets" / "scenes"
CARDS = ROOT / "assets" / "cards"
CATEGORY_SCENES = ["friends", "lovers", "affection", "marriage", "enemies", "siblings"]
CARD_SIZE = (540, 676)
SCENE_SIZE = 480
FPS, SECONDS = 20, 6              # 6 s endless loop = 0.6 s per heart colour, eased (smooth, no flashing)
FRAMES = FPS * SECONDS
PULSE_Y = {"welcome": 0.265, "play": 0.265, "lovers": 0.265, "marriage": 0.27, "affection": 0.27}


def specs_for(key: str, count: int = 13):
    specs = fx.default_hearts(art.THEMES[key].seed, count=count, avoid=None)
    if key in PULSE_Y:
        specs.append(fx.HeartSpec(x=0.5, p0=0, size=58, loops=1, sway=0, color0=0.0, fixed_y=PULSE_Y[key]))
    return specs


def build_scene(key: str) -> Path:
    bg, fg = art.render_layers(key, SCENE_SIZE, SCENE_SIZE)
    front = None
    if key in ("loading", "calc"):
        front = fx.heartbeat(0.5, 0.275, size=62)          # love-theme loader: lub-dub heart, ripples, ring of hearts
    frames = fx.build_frames(bg, fg, specs_for(key), FRAMES, front)
    out = SCENES / f"{key}.mp4"
    ffmpeg = fx.find_ffmpeg()
    if not ffmpeg:
        raise SystemExit("ffmpeg is needed to build the scene videos (apt install ffmpeg)")
    fx.frames_to_mp4(frames, str(out), FPS, ffmpeg)
    return out


def build_card_layers(key: str) -> None:
    bg, fg = art.render_layers(key, *CARD_SIZE, card=True, title=False)
    bg.convert("RGB").save(CARDS / f"{key}_bg.png", optimize=True)
    fg.save(CARDS / f"{key}_fg.png", optimize=True)


def main(argv):
    SCENES.mkdir(parents=True, exist_ok=True)
    CARDS.mkdir(parents=True, exist_ok=True)
    wanted = argv or list(art.THEMES)
    for key in wanted:
        t = time.time()
        p = build_scene(key)
        if key in CATEGORY_SCENES:
            build_card_layers(key)
        print(f"{key:10s} {p.stat().st_size / 1024:7.0f} KB  {time.time() - t:4.1f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
