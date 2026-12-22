import math
import random
import re
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import figure
from build import find_browser

SIZE = 1024
VIEW = (-261, -285, 522)
GRAIN = figure.GRAIN
HEAD = [(159 * math.cos(2 * math.pi * i / 20), 154 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
NEAR, WIDE = ' filter="url(#near)"', ' filter="url(#wide)"'
SHEEN = NEAR + ' opacity=".7"'
FLAMES = [
    (4, "fire1", 30, 262, 40, 0.75),
    (11, "fire2", 27, 214, 35, 0.72),
    (23, "fire3", 25, 170, 31, 0.68),
    (31, "fire4", 23, 126, 26, 0.62),
    (45, "fire5", 21, 86, 19, 0.6),
]
FOLDS = [
    [(-86, -84), (-56, -92), (-26, -86)], [(-70, -70), (-54, -75), (-38, -70)],
    [(22, -22), (34, -10), (37, 8)], [(-136, -20), (-142, -4), (-140, 12)],
]


def tongue(angle, reach, wide, curl, dice):
    x, y = 118 * math.cos(angle), 118 * math.sin(angle)
    aim, left, right = angle, [], []
    steps, lean = 12, dice.uniform(-0.5, 0.5)
    for i in range(steps):
        t = i / steps
        gap = (-math.pi / 2 - aim + math.pi) % (2 * math.pi) - math.pi
        aim += gap * 0.13 * curl + lean * 0.42 * math.cos(t * 5.2)
        half = wide * (1 - t) ** 0.85 * (1 + 0.28 * math.sin(t * math.pi))
        left.append((x + math.sin(aim) * half, y - math.cos(aim) * half))
        right.append((x - math.sin(aim) * half, y + math.cos(aim) * half))
        x, y = x + math.cos(aim) * reach / steps, y + math.sin(aim) * reach / steps
    return [(*left[0], 1), *left[1:], (x, y, 1), *right[:0:-1], (*right[0], 1)]


def flames():
    out = []
    for seed, colour, count, reach, wide, curl in FLAMES:
        dice = random.Random(seed)
        shapes = [[(142 * math.cos(2 * math.pi * i / 24), 142 * math.sin(2 * math.pi * i / 24)) for i in range(24)]]
        for i in range(count):
            angle = 2 * math.pi * (i + dice.uniform(-0.25, 0.25)) / count
            up = 0.72 + 0.28 * max(0, -math.sin(angle))
            shapes.append(tongue(angle, reach * up * dice.uniform(0.68, 1.12), wide * dice.uniform(0.75, 1.1), curl, dice))
        out.append(f'<g fill="url(#{colour})">' + "".join(f'<path d="{figure.ink(s)}"/>' for s in shapes) + "</g>")
    return "".join(out)


def embers():
    dice, out = random.Random(8), []
    for _ in range(46):
        angle, far, size = dice.uniform(0, 2 * math.pi), dice.uniform(185, 262), dice.uniform(1.2, 3.8)
        x, y, turn = far * math.cos(angle), far * math.sin(angle) - 24, dice.uniform(0, 90)
        out.append(f'<path d="M0-{size * 2.1:.1f}L{size:.1f} 0 0 {size * 1.6:.1f}-{size:.1f} 0z" fill="§{dice.choice(("fire4", "fire5", "fire5"))}" transform="translate({x:.1f} {y:.1f}) rotate({turn:.0f})"/>')
    return "".join(out)


def grain(svg, extra=""):
    return f'<g stroke-linejoin="round" stroke-linecap="round" transform="scale({1 / GRAIN})"{extra}>{svg}</g>'


def portrait():
    f = {**figure.pose_face("roar"), "rings": 0, "bags": 0}
    skull = figure.ink(HEAD)
    folds = figure.Pen(5)
    for line in FOLDS:
        folds.brush(line, 2.8)
    eyes = figure.glare(f, 44)
    halo = eyes.replace(figure.BONE, "§fire3")
    cracks = figure.cracks(0.62, 130, 0.72)
    volume = f'<clipPath id="skull"><path d="{skull}"/></clipPath><g clip-path="url(#skull)"><path d="{skull}" fill="url(#ball)"/><path d="{skull}" fill="none" stroke="§fire3" stroke-width="{26 * GRAIN}" filter="url(#soft)" opacity=".75"/><path d="{skull}" fill="none" stroke="§fire4" stroke-width="{9 * GRAIN}" filter="url(#near)" opacity=".8"/></g><path d="{skull}" fill="none" stroke="§bone" stroke-width="{4.6 * GRAIN}"/>'
    x, y, k = VIEW
    fades = "".join(
        f'<radialGradient id="{name}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{250 * GRAIN}"><stop offset=".45" stop-color="{near}"/><stop offset="1" stop-color="{far}"/></radialGradient>'
        for name, near, far in (("fire1", "§fire2", "#33040E"), ("fire2", "#B5142A", "#7A0D1E"), ("fire3", "§fire3", "#B01226"), ("fire4", "§fire4", "§fire3"), ("fire5", "§fire5", "§fire4"))
    )
    return (
        f'<svg width="{SIZE}" height="{SIZE}" viewBox="{x} {y} {k} {k}"><defs>{fades}'
        f'<radialGradient id="back" gradientUnits="userSpaceOnUse" cx="0" cy="-10" r="330"><stop offset="0" stop-color="#A81428"/><stop offset=".62" stop-color="#4A0713"/><stop offset="1" stop-color="§void"/></radialGradient>'
        f'<radialGradient id="ball" gradientUnits="userSpaceOnUse" cx="{-40 * GRAIN}" cy="{-20 * GRAIN}" r="{190 * GRAIN}"><stop offset="0" stop-color="#1A060D"/><stop offset=".55" stop-color="#070204"/><stop offset="1" stop-color="#000"/></radialGradient>'
        f'<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{12 * GRAIN}"/></filter>'
        f'<filter id="near" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{4 * GRAIN}"/></filter>'
        f'<filter id="wide" x="-150%" y="-150%" width="400%" height="400%"><feGaussianBlur stdDeviation="{15 * GRAIN}"/></filter></defs>'
        f'<rect x="{x}" y="{y}" width="{k}" height="{k}" fill="url(#back)"/>'
        f'{grain(flames())}{embers()}'
        f'{grain(figure.body("armour", 4))}{grain(volume)}{grain(cracks, NEAR)}{grain(cracks)}{grain(folds.done())}'
        f'{grain(figure.horns(24, 1))}{grain(halo, WIDE)}{grain(halo, WIDE)}{grain(figure.face(f, 44))}{grain(halo, SHEEN)}{grain(eyes)}{grain(figure.lips(f, "wide", 64))}</svg>'
    )


def main():
    browser = find_browser()
    if not browser:
        raise SystemExit("Needs Edge or Chrome installed.")
    colours = tomllib.loads((HERE / "look.toml").read_text(encoding="utf-8"))["colors"]
    art = re.sub(r"§(\w+)", lambda m: colours[m[1]], portrait())
    out = HERE / "avatar.png"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page, shot = Path(folder, "avatar.html"), Path(folder, "avatar.png")
        page.write_text(f'<!doctype html><style>body{{margin:0;overflow:hidden;background:{colours["void"]}}}svg{{display:block}}</style>{art}', encoding="utf-8")
        subprocess.run(
            [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
             f"--window-size={SIZE},{SIZE}", f"--screenshot={shot}", page.as_uri()],
            check=True, capture_output=True, timeout=60,
        )
        for _ in range(100):
            if shot.exists() and shot.stat().st_size:
                break
            time.sleep(0.1)
        else:
            raise SystemExit("The browser didn't save a picture. Run it again.")
        out.write_bytes(shot.read_bytes())
    print("saved", out)


main()
