"""Bring what the page shows from the study repository (gas-turbines) and make it web-sized.

    python tools/sync.py --study /path/to/gas-turbines            # numbers, pictures, logos, film
    python tools/sync.py --study /path/to/gas-turbines --no-film  # skip the film (the slow part)

Needs Pillow and ffmpeg. It writes:
    content/numbers.json            every figure the text quotes (from the applications study)
    public/assets/img/*.webp        the renders, at two widths each
    public/assets/img/logo-*.png    the name, white and navy
    public/assets/img/og.jpg        the picture shown when the link is shared
    public/favicon.*, apple-touch-icon.png
    public/assets/video/film.mp4    the film, compressed for the web, and its poster

Run tools/build.py afterwards to write the page with the new numbers.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMG, VID = ROOT / "public/assets/img", ROOT / "public/assets/video"
NAVY = (13, 39, 62)
WORDS = ["no", "one", "two", "three", "four", "five", "six"]

# name -> (file in the study repository, widths to write)
PICTURES = dict(
    hero=("OUTPUT-IMAGES-AND-FILES/renders/hero.png", (2560, 1280)),
    inside=("OUTPUT-IMAGES-AND-FILES/renders/inside.png", (1920, 960)),
    lift=("OUTPUT-IMAGES-AND-FILES/renders/lift.png", (1920, 960)),
    barge=("OUTPUT-IMAGES-AND-FILES/renders/barge.png", (1600, 800)),
    datacentre=("OUTPUT-IMAGES-AND-FILES/renders/datacentre.png", (1600, 800)),
    frigate=("studies/video/render/plugin/frigate/f0140.png", (1600, 800)),
    icebreaker=("studies/video/render/plugin/icebreaker/f0140.png", (1600, 800)),
    fleet=("studies/video/render/plugin/four/f0212.png", (1920, 960)),
)
CUTAWAY = dict(shot="module", frame=210)        # the frame `inside` is, for the call-outs
FILM = "DEMO-VIDEOS/Final-Demos/plugin.mp4"


def num(x, nd=1):
    s = f"{x:,.{nd}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def numbers(S: Path) -> dict:
    A = json.loads((S / "outputs/applications/applications.json").read_text(encoding="utf-8"))
    m = A["modules"][0]
    ext = A["container_ext"]
    N = dict(P=num(m["P"]), eff=num(100 * m["eff"]), rpm=num(m["rpm"], 0), box_t=num(m["box_t"]), kit_t=num(m["kit_t"]),
             T_exh=num(m["T_exh_C"], 0), ext_L=num(ext["L"]), ext_W=num(ext["W"]), ext_H=num(ext["H"]))
    nx = next((x for x in A["modules"] if x.get("target_eff")), None)
    if nx:
        N.update(next_P=num(nx["P"], 0), next_eff=num(100 * nx["target_eff"], 0))
    shown = []
    for c in A["cases"]:
        o, cid = c["options"][m["id"]], c["id"]
        N.update({f"{cid}_demand": num(c["demand_MW"]), f"{cid}_n": str(o["n"]), f"{cid}_spare": WORDS[o["n_spare"]],
                  f"{cid}_installed": num(o["installed_MW"]), f"{cid}_L": num(c["host"]["L"], 0)})
        if c.get("it_MW"):
            N[f"{cid}_it"] = num(c["it_MW"])
        if o.get("plant"):
            N[f"{cid}_gas_saved"] = num(100 * o["plant"]["heat"]["gas_saved"], 0)
        if cid in ("barge", "datacentre", "frigate", "icebreaker"):
            shown.append(o)
    N.update(fleet_n=str(sum(o["n"] for o in shown)), fleet_MW=num(sum(o["installed_MW"] for o in shown)))
    # where the call-outs of the cutaway point: per cent of the picture's width and height
    track = S / "studies/video/render/plugin" / CUTAWAY["shot"] / "track.json"
    pins = {}
    if track.is_file():
        anchors = json.loads(track.read_text())["anchors"]
        for key in ("core", "generator", "converter"):
            x, y = anchors[key][CUTAWAY["frame"] - 1][:2]
            pins[key] = [round(100 * x, 2), round(100 * y, 2)]
    return dict(numbers=N, pins=pins)


def pictures(S: Path):
    IMG.mkdir(parents=True, exist_ok=True)
    for name, (src, widths) in PICTURES.items():
        im = Image.open(S / src).convert("RGB")
        for w in widths:
            out = IMG / f"{name}-{w}.webp"
            im.resize((w, round(w * im.height / im.width)), Image.LANCZOS).save(out, "WEBP", quality=82, method=6)
            print(f"  {out.relative_to(ROOT)}  {out.stat().st_size / 1024:.0f} kB")


def logos(S: Path):
    A = S / "studies/video/blender/assets"
    white, navy = Image.open(A / "nerion_white.png").convert("RGBA"), Image.open(A / "nerion_navy.png").convert("RGBA")
    for name, im in (("logo-white", white), ("logo-navy", navy)):
        im.resize((900, round(900 * im.height / im.width)), Image.LANCZOS).save(IMG / f"{name}.png", optimize=True)
    # the mark alone (everything left of the first gap in the drawing), white on navy, for the icons
    alpha = white.getchannel("A")
    cols = [alpha.crop((x, 0, x + 1, alpha.height)).getbbox() is not None for x in range(alpha.width)]
    x0 = cols.index(True)
    x1 = next(x for x in range(x0, alpha.width) if not cols[x])
    mark = white.crop((x0, 0, x1, white.height))
    mark = mark.crop(mark.getbbox())
    for size, out in ((512, ROOT / "public/icon-512.png"), (180, ROOT / "public/apple-touch-icon.png"), (64, ROOT / "public/favicon.png")):
        tile = Image.new("RGBA", (size, size), (*NAVY, 255))
        w = round(size * 0.62)
        m = mark.resize((w, round(w * mark.height / mark.width)), Image.LANCZOS)
        tile.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
        tile.convert("RGB").save(out, optimize=True)
    Image.open(ROOT / "public/favicon.png").save(ROOT / "public/favicon.ico", sizes=[(32, 32), (48, 48)])
    # the sharing picture: the module, darkened towards the bottom, with the name
    hero = Image.open(S / PICTURES["hero"][0]).convert("RGB")
    W, H = 1200, 630
    k = W / hero.width
    card = hero.resize((W, round(hero.height * k)), Image.LANCZOS).crop((0, 22, W, 22 + H)).convert("RGBA")
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = shade.load()
    for y in range(H):
        a = int(210 * max(0.0, (y - 0.55 * H) / (0.45 * H)) ** 1.3)
        for x in range(W):
            px[x, y] = (8, 16, 24, a)
    card = Image.alpha_composite(card, shade)
    name = white.resize((420, round(420 * white.height / white.width)), Image.LANCZOS)
    card.alpha_composite(name, (70, H - 70 - name.height))
    card.convert("RGB").save(IMG / "og.jpg", quality=88)
    print("  logos, icons and the sharing picture")


def film(S: Path):
    src = S / FILM
    if not src.is_file() or not shutil.which("ffmpeg"):
        print(f"  film skipped ({'no ffmpeg' if src.is_file() else str(src) + ' not found'})")
        return
    VID.mkdir(parents=True, exist_ok=True)
    out = VID / "film.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c:v", "libx264", "-preset", "slow", "-crf", "26",
                    "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                    str(out)], check=True)
    Image.open(S / PICTURES["fleet"][0]).convert("RGB").resize((1920, 1080), Image.LANCZOS).save(
        IMG / "film-poster.webp", "WEBP", quality=80, method=6)
    print(f"  {out.relative_to(ROOT)}  {out.stat().st_size / 1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", required=True, help="path of the gas-turbines repository")
    ap.add_argument("--no-film", action="store_true")
    a = ap.parse_args()
    S = Path(a.study).expanduser().resolve()
    if not (S / "outputs/applications/applications.json").is_file():
        sys.exit(f"sync: {S} does not hold outputs/applications/applications.json (run scripts/run_applications.py there).")
    data = numbers(S)
    (ROOT / "content").mkdir(exist_ok=True)
    (ROOT / "content/numbers.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("content/numbers.json:", ", ".join(f"{k}={v}" for k, v in sorted(data["numbers"].items())))
    pictures(S)
    logos(S)
    if not a.no_film:
        film(S)


if __name__ == "__main__":
    main()
