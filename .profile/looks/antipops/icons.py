import math

import figure
from figure import BONE, Pen, at
from stage import FIRE, FPS, flames, strip

RED = "§crimson"


def looped(tag, keys, draw, x, y, scale=1.0, fps=8):
    cels, rule = strip(tag, keys, draw, len(keys) / fps, 4000)
    return f'<g transform="translate({x} {y}) scale({scale / 4:g})" stroke-linejoin="round" stroke-linecap="round">{cels}</g>', rule


def spread(*runs):
    return [key for key, count in runs for _ in range(count)]


def boiled(keys, every=3):
    return [(key, i // every % 3) for i, key in enumerate(keys)]


def red_eyes(pen, x, y, r, gap, lid=0.3):
    figure.eyes_svg(pen, {"eyes": [(x - gap, y, r, r), (x + gap, y, r, r)], "lid": lid})


TOPS = [
    [(18, 78, 1), (8, 62), (16, 46), (28, 42), (34, 24), (56, 12), (80, 18), (92, 38), (106, 48), (108, 66), (98, 78, 1)],
    [(18, 78, 1), (8, 62), (16, 46), (28, 42), (34, 24), (52, 12), (68, 13, 1), (66, 25), (77, 32, 1), (78, 44), (90, 47, 1), (94, 56), (107, 57, 1), (107, 68), (98, 78, 1)],
    [(18, 78, 1), (8, 62), (16, 46), (28, 40, 1), (31, 50), (43, 51, 1), (47, 60), (60, 57, 1), (66, 66), (79, 61, 1), (86, 68), (101, 62, 1), (103, 70), (98, 78, 1)],
    [(18, 78, 1), (9, 66), (14, 57, 1), (21, 66), (33, 64, 1), (39, 73), (52, 70, 1), (60, 78, 1)],
]
CHIPS = [(40, 48), (60, 34), (56, 60), (82, 62), (30, 64)]
CHIPS_LEFT = [(0, 1, 2, 3, 4), (0, 1, 2, 3, 4), (4,), ()]


def muffin(tag, x, y):
    def draw(key):
        (rise, bites, crumbs), seed = key
        pen = Pen(seed + 5, 0.4)
        pen.shape([(108, 128), (126, 134), (140, 122), (138, 100), (126, 92), (124, 76, 1)], None, 5, RED, False)
        pen.shape([(114, 58, 1), (134, 58, 1), (133, 76), (124, 82), (115, 76)], width=3)
        pen.line([(119, 58), (119, 47)], 4)
        pen.line([(129, 58), (129, 47)], 4)
        if rise > 0.05:
            pen.shape([(58 + (p[0] - 58) * min(1.06, 0.8 + rise * 0.2), 78 + (p[1] - 78) * rise, *p[2:]) for p in TOPS[bites]])
            if rise > 0.8:
                for cx, cy in (CHIPS[i] for i in CHIPS_LEFT[bites]):
                    pen.shape([(cx - 4, cy), (cx, cy - 4), (cx + 5, cy), (cx, cy + 4)], BONE, 0)
        pen.shape([(20, 78, 1), (97, 78, 1), (88, 134, 1), (30, 134, 1)])
        for a, b in ((36, 42), (52, 53), (66, 64), (82, 76)):
            pen.line([(a, 80), (b, 132)], 2.4)
        for cx, cy, size in ((88, 30, 3), (97, 20, 2.2), (80, 20, 2.6)) if crumbs else ():
            pen.dot(cx - bites * 14 + 14 + crumbs * 2, cy + bites * 10 - 18 + crumbs * crumbs * 7, size)
        return pen.done()

    whole = (1, 0, 0)
    eaten = [((1, n, c), hold) for n in (1, 2, 3) for c, hold in ((1, 1), (2, 1), (0, 6))]
    grow = [((k, 0, 0), 1) for k in (0.2, 0.5, 0.86, 1.14, 0.95)]
    keys = spread((whole, 20), *eaten, ((0, 0, 0), 5), *grow, (whole, 10))
    return looped(tag, boiled(keys), draw, x, y)


def fires(name, plan, seconds):
    def draw(key):
        level, i, size = key
        return "" if not size else f'<g transform="scale({size})">{flames(FIRE["ember"][level][i])}</g>'

    return strip(name, [(level, i % 12, size) for i, (level, size) in enumerate(plan)], draw, seconds, 4000)


def ember(tag, x, y):
    def window(seed):
        pen = Pen(seed + 5, 0.4)
        pen.shape([(6, 18, 1), (142, 18, 1), (142, 134, 1), (6, 134, 1)])
        pen.line([(6, 38), (142, 38)])
        for cx in (18, 29, 40):
            pen.dot(cx, 28, 3)
        pen.shape([(38, 128, 1), (46, 116), (60, 120), (74, 113), (92, 119), (104, 115), (112, 128, 1)], width=3)
        return pen.done()

    frame, a = looped(tag + "w", [i // 3 % 3 for i in range(9)], window, x, y)
    flare = spread(((0, 1), 12), ((0, 1.15), 1), ((1, 0.66), 1), ((1, 0.78), 1), ((1, 0.9), 1), ((1, 1.08), 1))
    plan = flare + spread(((1, 1), 25), ((1, 0.88), 1), ((1, 0.74), 1), ((1, 0.62), 1), ((0, 1.1), 1), ((0, 0.9), 1), ((0, 1), 1))
    fire, b = fires(tag + "f", plan, len(plan) / FPS)
    return frame + f'<g transform="translate({x + 75} {y + 113}) scale(.72)">{fire}</g>', a + b


def shaker(tag, x, y):
    def draw(key):
        (turn, drop), seed = key
        pen = Pen(seed + 5, 0.4)
        cx, cy = 88, 52

        def put(points):
            return at(points, cx, cy, 0.92, turn)

        pen.shape(put([(-26, -8, 1), (26, -8, 1), (33, 58), (20, 68), (-20, 68), (-33, 58)]))
        pen.shape(put([(-27, -8, 1), (-24, -32), (0, -44), (24, -32), (27, -8, 1)]), RED)
        for hx, hy in ((-10, -26), (3, -32), (12, -20), (-1, -16)):
            px, py = put([(hx, hy)])[0]
            pen.dot(px, py, 2.4)
        for bx, h in ((-15, 16), (-5, 30), (5, 22), (15, 38)):
            pen.line(put([(bx, 56), (bx, 56 - h)]), 5)
        if drop is not None:
            for i, (gx, gy) in enumerate(((22, 0), (38, 8), (10, 14), (30, 26), (16, 34), (44, 30))):
                fall = (drop * 13 + gy) % 78
                pen.dot(gx - fall * 0.1, 66 + fall, 2.8, RED if i % 2 else BONE)
        return pen.done()

    shake = [(-128, 0), (-118, 1), (-130, 2), (-116, 3), (-128, 4), (-118, 5)]
    keys = spread(((-14, None), 18), ((-6, None), 1), ((-3, None), 1), ((-26, None), 1), ((-58, None), 1), ((-94, None), 1), ((-134, None), 1)) + shake * 4 + spread(((-104, None), 1), ((-66, None), 1), ((-28, None), 1), ((-6, None), 1), ((-18, None), 1), ((-14, None), 7))
    return looped(tag, boiled(keys), draw, x, y)


def chili(tag, x, y):
    def draw(key):
        (mood, puff), seed = key
        pen = Pen(seed + 5, 0.4)
        lift = -puff * 3
        pen.shape([(p[0], p[1] + lift, *p[2:]) for p in [(28, 44), (46, 24), (74, 26), (92, 48), (100, 84), (120, 112), (143, 126, 1), (106, 131), (70, 116), (40, 86)]])
        pen.shape([(p[0], p[1] + lift, *p[2:]) for p in [(24, 50, 1), (33, 30), (52, 18), (76, 20), (86, 38, 1), (70, 35), (62, 44, 1), (50, 35), (40, 50, 1), (34, 41)]], RED)
        pen.line([(52, 20 + lift), (46, 6 + lift), (34, 1 + lift)], 7)
        pen.line([(98, 100 + lift), (112, 116 + lift)], 2.4)
        if mood == "blink":
            for ex in (57, 78):
                pen.line([(ex - 8, 66 + lift), (ex, 70 + lift), (ex + 8, 66 + lift)], 3)
        else:
            red_eyes(pen, 67.5, 66 + lift, 9, 10.5, 0.42 if mood == "mad" else 0.2)
        figure.mouth(pen, "grin" if mood == "mad" else "shut", 72, 92 + lift, 0.42 if mood == "mad" else 0.36)
        return pen.done()

    keys = spread((("calm", 0), 16), (("blink", 0), 1), (("calm", 0), 9), (("mad", 1), 1), (("mad", 3), 2), (("mad", 1), 1), (("mad", 2), 2), (("mad", 1), 12), (("blink", 0), 1))
    body, a = looped(tag, boiled(keys), draw, x, y)
    n = len(keys)
    start = keys.index(("mad", 1)) * 3
    stop = max(i for i, k in enumerate(keys) if k[0] == "mad") * 3
    size = [0] * start + [0.3, 0.6, 0.9, 1.15, 1.05] + [1] * (stop - start - 8) + [0.8, 0.55, 0.3]
    fire, b = fires(tag + "f", [(1, k) for k in size + [0] * (n * 3 - len(size))], n / 8)
    return body + f'<g transform="translate({x + 88} {y + 91}) rotate(66) scale(.5)">{fire}</g>', a + b


def bell(tag, x, y):
    def draw(key):
        (turn, mood, waves), seed = key
        pen = Pen(seed + 5, 0.4)

        def put(points):
            return at(points, 75, 20, 1, turn)

        pen.shape(put([(-9, -4), (0, -13), (9, -4), (0, 5)]))
        clap = put([(-turn * 0.45, 104)])[0]
        pen.dot(*clap, 10, RED)
        pen.shape(put([(-46, 92, 1), (-33, 74), (-31, 40), (-20, 12), (0, 3), (20, 12), (31, 40), (33, 74), (46, 92, 1)]))
        pen.line(put([(-37, 79), (0, 82), (37, 79)]), 2.6)
        (lx, ly), (rx, ry) = put([(-12, 46), (12, 46)])
        if mood == "blink":
            for ex, ey in ((lx, ly), (rx, ry)):
                pen.line([(ex - 8, ey - 2), (ex, ey + 2), (ex + 8, ey - 2)], 3)
        else:
            figure.eyes_svg(pen, {"eyes": [(lx, ly, 9, 9), (rx, ry, 9, 9)], "lid": 0.42 if mood == "mad" else 0.2})
        for i in range(waves):
            r = 72 + i * 13
            for side in (-1, 1):
                pen.line([(75 + side * r * math.cos(a), 66 + r * math.sin(a)) for a in (-0.75, -0.35, 0.05)], 4, RED)
        return pen.done()

    ring = [((t, "mad", w), 1) for t, w in ((-20, 1), (18, 0), (-20, 1), (18, 0), (-19, 1), (17, 0), (-16, 1), (14, 0), (-11, 1), (8, 0), (-5, 0), (3, 0))]
    keys = spread(((0, "calm", 0), 16), ((0, "blink", 0), 1), ((0, "calm", 0), 8), ((6, "mad", 0), 1), *ring, ((0, "mad", 0), 6), ((0, "blink", 0), 1), ((0, "calm", 0), 4))
    return looped(tag, boiled(keys), draw, x, y)


def pine(tag, x, y):
    def draw(key):
        (mood, squash), seed = key
        pen = Pen(seed + 5, 0.4)

        def put(points):
            return at(points, 75, 138, 1, squash)

        pen.shape(put([(-9, -26, 1), (9, -26, 1), (11, 0, 1), (-11, 0, 1)]))
        pen.shape(put([(0, -88, 1), (24, -50), (54, -22, 1), (36, -25), (20, -17, 1), (0, -24), (-20, -17, 1), (-36, -25), (-54, -22, 1), (-24, -50)]))
        pen.shape(put([(0, -112, 1), (19, -80), (42, -56, 1), (27, -58), (14, -49, 1), (0, -56), (-14, -49, 1), (-27, -58), (-42, -56, 1), (-19, -80)]))
        pen.shape(put([(0, -136, 1), (12, -108), (30, -86, 1), (17, -88), (0, -81, 1), (-17, -88), (-30, -86, 1), (-12, -108)]))
        (lx, ly), (rx, ry) = put([(-12, -68), (12, -68)])
        if mood == "blink":
            for ex, ey in ((lx, ly), (rx, ry)):
                pen.line([(ex - 7, ey - 2), (ex, ey + 2), (ex + 7, ey - 2)], 3)
        else:
            figure.eyes_svg(pen, {"eyes": [(lx, ly, 8, 8), (rx, ry, 8, 8)], "lid": 0.42 if mood == "mad" else 0.2})
        figure.mouth(pen, "grin" if mood == "mad" else "shut", *put([(0, -37)])[0], 0.4 if mood == "mad" else 0.3)
        return pen.done()

    keys = spread((("calm", 0), 16), (("blink", 0), 1), (("calm", 0), 8), (("mad", -3), 1), (("mad", 3), 1), (("mad", -2), 1), (("mad", 0), 15), (("blink", 0), 1), (("calm", 0), 4))
    body, a = looped(tag, boiled(keys), draw, x, y)
    n = len(keys)
    start = keys.index(("mad", -3)) * 3
    size = [0] * start + [0.3, 0.6, 0.9, 1.15, 1.05] + [1] * 43 + [0.8, 0.6, 0.4, 0.2]
    fire, b = fires(tag + "f", [(1, k) for k in size + [0] * (n * 3 - len(size))], n / 8)
    return f'<g transform="translate({x + 75} {y + 106}) scale(1.12)">{fire}</g>' + body, a + b


def talk(tag, x, y):
    def draw(key):
        (mood, dots), seed = key
        pen = Pen(seed + 5, 0.4)
        pen.shape([(8, 8, 1), (92, 6, 1), (94, 62, 1), (44, 64, 1), (24, 84, 1), (26, 63, 1), (7, 62, 1)])
        if mood == "eyes":
            red_eyes(pen, 51, 35, 11, 13)
        elif mood == "blink":
            for ex in (38, 64):
                pen.line([(ex - 10, 35), (ex, 40), (ex + 10, 35)], 3.4)
        for i in range(dots):
            pen.dot(30 + i * 21, 36, 5, RED)
        return pen.done()

    keys = spread((("eyes", 0), 20), (("blink", 0), 1), (("eyes", 0), 8), (("blink", 0), 1), (("none", 0), 1), (("none", 1), 3), (("none", 2), 3), (("none", 3), 6), (("none", 0), 1), (("blink", 0), 1))
    return looped(tag, boiled(keys), draw, x, y, 0.82)


def crate(tag, x, y):
    def draw(key):
        (lid, eyes), seed = key
        pen = Pen(seed + 5, 0.4)
        pen.shape([(10, 40, 1), (96, 40, 1), (96, 88, 1), (10, 88, 1)])
        if eyes == "open":
            red_eyes(pen, 53, 37 - lid * 0.3, 8, 11, 0.2)
            pen.shape([(11, 44, 1), (95, 44, 1), (95, 60, 1), (11, 60, 1)], width=0)
        pen.shape([(10, 48, 1), (96, 48, 1), (96, 88, 1), (10, 88, 1)])
        pen.line([(10, 68), (96, 68)], 2.4)
        pen.line([(24, 50), (24, 87)], 2.4)
        pen.line([(82, 50), (82, 87)], 2.4)
        pen.shape(at([(-48, -12, 1), (48, -12, 1), (48, 2, 1), (-48, 2, 1)], 53, 46 - lid, 1, -lid * 0.35))
        return pen.done()

    keys = spread(((0, "shut"), 16), ((9, "shut"), 1), ((22, "open"), 2), ((26, "open"), 12), ((22, "shut"), 1), ((26, "open"), 8), ((12, "shut"), 1), ((-1, "shut"), 1), ((0, "shut"), 6))
    return looped(tag, boiled(keys), draw, x, y, 0.82)


def drawer(tag, x, y):
    def draw(key):
        (out, eyes), seed = key
        pen = Pen(seed + 5, 0.4)
        pen.shape([(10, 10, 1), (190, 10, 1), (190, 176, 1), (10, 176, 1)])
        pen.shape([(22, 22, 1), (178, 22, 1), (178, 84, 1), (22, 84, 1)], width=2.6)
        pen.shape([(84, 48), (116, 48), (112, 58), (88, 58)], None, 3)
        pen.shape([(22, 96, 1), (178, 96, 1), (178, 164, 1), (22, 164, 1)], width=2.6)
        if eyes == "open":
            red_eyes(pen, 100, 112, 12, 16, 0.3)
        elif eyes == "wide":
            red_eyes(pen, 100, 109, 14, 17, None)
        top = 96 + out
        grow = out * 0.16
        pen.shape([(22 - grow, top, 1), (178 + grow, top, 1), (178 + grow, top + 68 + out * 0.1, 1), (22 - grow, top + 68 + out * 0.1, 1)])
        pen.shape([(84, top + 28), (116, top + 28), (112, top + 38), (88, top + 38)], None, 3)
        return pen.done()

    keys = spread(((0, "no"), 14), ((8, "no"), 1), ((22, "no"), 1), ((36, "no"), 1), ((32, "no"), 6), ((32, "open"), 11), ((32, "no"), 1), ((32, "open"), 4), ((32, "wide"), 5), ((32, "no"), 2), ((14, "no"), 1), ((-2, "no"), 1), ((0, "no"), 4))
    return looped(tag, boiled(keys), draw, x, y)


def pick(name, card):
    if name not in SKETCHES:
        raise SystemExit(f'{card}: drawing "{name}" doesn\'t exist. Choose from: {", ".join(SKETCHES)}')
    return SKETCHES[name]


SKETCHES = {"muffin": muffin, "ember": ember, "shaker": shaker, "chili": chili, "bell": bell, "pine": pine, "talk": talk, "crate": crate}
