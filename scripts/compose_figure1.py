#!/usr/bin/env python3
"""Figure 1 of the README: two animations side by side in one GIF.

  A  tracking only (any SkillCorner match): arrows point to the player who
     moves first, ringed; tail = the player who follows.
  B  the same, plus body pose (match 1925299): wedge = where the head points,
     bar under the marker = the shoulder line.
Usage: python scripts/compose_figure1.py [--a outputs/media/play.gif] [--b outputs/media/play_pose.gif] [--out outputs/media/fig1.gif]
"""
import argparse, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import MEDIA


def frames(path):
    im = Image.open(path)
    return [f.convert("RGB") for f in ImageSequence.Iterator(im)], im.info.get("duration", 100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default=str(MEDIA / "play.gif")); ap.add_argument("--b", default=str(MEDIA / "play_pose.gif"))
    ap.add_argument("--out", default=str(MEDIA / "fig1.gif")); ap.add_argument("--scale", type=float, default=0.8)
    a = ap.parse_args()
    fa, dur = frames(a.a); fb, _ = frames(a.b)
    n = min(len(fa), len(fb))
    try:
        import matplotlib
        font = ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf"), 30)
    except Exception:
        font = ImageFont.load_default()
    out = []
    for i in range(n):
        x, y = fa[i], fb[i]
        h = max(x.height, y.height)
        canvas = Image.new("RGB", (x.width + y.width, h), "white")
        canvas.paste(x, (0, 0)); canvas.paste(y, (x.width, 0))
        d = ImageDraw.Draw(canvas)
        d.text((18, 12), "A", fill="#1f2328", font=font); d.text((x.width + 18, 12), "B", fill="#1f2328", font=font)
        if a.scale != 1.0:
            canvas = canvas.resize((int(canvas.width * a.scale), int(canvas.height * a.scale)), Image.LANCZOS)
        out.append(canvas.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
    out[0].save(a.out, save_all=True, append_images=out[1:], duration=dur, loop=0, optimize=True)
    print(f"wrote {a.out}: {n} frames, {out[0].width}x{out[0].height}, {Path(a.out).stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
