import json
from pathlib import Path

import contourpy
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

OUT = Path(__file__).with_name("fire.json")
STEP = 5
BANDS = (0.0, 0.17, 0.38, 0.9)


def tile(rng, rows, cols, blur):
    wide = np.pad(rng.normal(size=(rows, cols)), 0)
    soft = gaussian_filter(wide, blur, mode="wrap")
    return (soft - soft.mean()) / soft.std()


def sample(texture, x, y, sx, sy):
    rows, cols = texture.shape
    return map_coordinates(texture, [(y / sy) % 1 * rows, (x / sx) % 1 * cols], order=1, mode="grid-wrap")


def cels(seed, frames, levels, box, body, reach, grain):
    rng = np.random.default_rng(seed)
    big, mid, bend = (tile(rng, 64, 64, b) for b in ((7, 3.4), (5, 2.4), (8, 6)))
    x0, y0, x1, y1 = box
    xs, ys = np.arange(x0, x1 + STEP, STEP), np.arange(y0, y1 + STEP, STEP)
    x, y = np.meshgrid(xs.astype(float), ys.astype(float))
    base = body(x, y)
    out = []
    for level in levels:
        row = []
        for k in range(frames):
            t = k / frames
            sway = sample(bend, x, y + t * grain * 2.2, grain * 3, grain * 2.2) * grain * 0.09
            n = 0.62 * sample(big, x + sway, y + t * grain * 2.2, grain * 2.6, grain * 2.2)
            n += 0.36 * sample(mid, x + sway * 1.4 + 40, y + 2 * t * grain * 1.5, grain * 1.5, grain * 1.5)
            field = level * reach - base + n * reach * 0.36 * min(1, level + 0.15) if level else base * 0 - 1
            field = field / reach
            edge = np.minimum.reduce([x - x0, x1 - x]) / 40
            field = np.minimum(field, edge)
            paths = []
            for band in BANDS:
                found = contourpy.contour_generator(x, y, field, fill_type="OuterCode").filled(band, 1e9)
                paths.append([thin(loop) for poly, codes in zip(*found) for loop in np.split(poly, np.where(codes[1:] == 1)[0] + 1) if area(loop) > (260 if STEP > 3 else 90)])
            row.append(["".join(code(loop) for loop in path if len(loop) > 2) for path in paths])
        out.append(row)
    return out


def area(p):
    return abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))) / 2


def thin(p):
    from skimage.measure import approximate_polygon

    return approximate_polygon(p, 2.7 if STEP > 3 else 2.0)


def code(p):
    p = np.round(p[:-1]).astype(int)
    n = len(p)
    ahead, behind = np.roll(p, -1, 0) - p, p - np.roll(p, 1, 0)
    turn = np.abs(np.angle(np.exp(1j * (np.arctan2(ahead[:, 1], ahead[:, 0]) - np.arctan2(behind[:, 1], behind[:, 0])))))
    sharp = turn > 1.15
    mids = np.round((p + np.roll(p, -1, 0)) / 2).astype(int)
    here = mids[-1]
    out, kind = [f"M{here[0]} {here[1]}"], ""
    for i in range(n):
        want = "l" if sharp[i] else "q"
        nums = [*(p[i] - here), *(mids[i] - (p[i] if sharp[i] else here))]
        out.append((want if want != kind else "") + "".join(f" {v}" if v >= 0 else str(v) for v in nums))
        kind, here = want, mids[i]
    return "".join(out).replace("l ", "l").replace("q ", "q") + "z"


def around_him(x, y):
    ball = np.hypot(x, np.where(y < 0, y * 0.62, y)) - 128
    chest = np.maximum(np.abs(x) - 150, 90 - y)
    horns = np.maximum(np.abs(x + 20) - 120, -y - 235)
    return np.minimum(np.minimum(ball, chest), horns + 34)


def small_fire(x, y):
    return np.hypot(x * 1.35, np.where(y < 0, y * 0.55, y * 1.5)) - 8


def main():
    data = {
        "him": cels(7, 16, (0.12, 0.28, 0.42, 0.55, 0.68, 0.82, 0.98, 1.14, 1.3), (-330, -330, 330, 285), around_him, 112, 150),
    }
    global STEP
    STEP = 3
    data["ember"] = cels(11, 12, (0.55, 1.0), (-60, -100, 60, 24), small_fire, 34, 58)
    text = json.dumps(data, separators=(",", ":"))
    OUT.write_text(text + "\n", encoding="utf-8")
    print(len(text), {k: [round(np.mean([len("".join(c)) for c in lv])) for lv in v] for k, v in data.items()})


if __name__ == "__main__":
    main()
