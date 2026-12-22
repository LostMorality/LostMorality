import math
import random

BONE, VOID, PLATE = "§bone", "§black", "§plate"


def flat(points, closed=True, step=8):
    n = len(points)
    out = []
    for i in range(n if closed else n - 1):
        p, q = points[i], points[(i + 1) % n]
        a, b = points[(i - 1) % n], points[(i + 2) % n]
        s = (0, 0) if len(p) > 2 or (not closed and i == 0) else ((q[0] - a[0]) / 6, (q[1] - a[1]) / 6)
        t = (0, 0) if len(q) > 2 or (not closed and i == n - 2) else ((b[0] - p[0]) / 6, (b[1] - p[1]) / 6)
        c, d = (p[0] + s[0], p[1] + s[1]), (q[0] - t[0], q[1] - t[1])
        for k in range(step):
            u = k / step
            v = 1 - u
            out.append(tuple(v**3 * p[j] + 3 * v * v * u * c[j] + 3 * v * u * u * d[j] + u**3 * q[j] for j in (0, 1)))
    if not closed:
        out.append(points[-1][:2])
    return out


def resample(points, count, closed=True):
    line = points + [points[0]] if closed else points
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + math.dist(a, b))
    out, k = [], 0
    for i in range(count):
        want = run[-1] * i / (count if closed else count - 1)
        while k < len(run) - 2 and run[k + 1] < want:
            k += 1
        f = (want - run[k]) / ((run[k + 1] - run[k]) or 1)
        out.append(tuple(line[k][j] + (line[k + 1][j] - line[k][j]) * f for j in (0, 1)))
    return out


def thin(points, slack=0.5):
    if len(points) < 3:
        return points
    a, b = points[0], points[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = math.hypot(dx, dy)
    far, where = 0, 0
    for i in range(1, len(points) - 1):
        p = points[i]
        off = abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / size if size > 0.01 else math.dist(p, a)
        if off > far:
            far, where = off, i
    if far <= slack:
        return [a, b]
    return thin(points[: where + 1], slack)[:-1] + thin(points[where:], slack)


def corners(points, limit=0.75):
    out, n = [], len(points)
    for i, p in enumerate(points):
        a, b = points[i - 1], points[(i + 1) % n]
        turn = math.atan2(b[1] - p[1], b[0] - p[0]) - math.atan2(p[1] - a[1], p[0] - a[0])
        out.append((*p[:2], 1) if abs(math.atan2(math.sin(turn), math.cos(turn))) > limit else p[:2])
    return out


def mix(a, b, t, closed=True):
    count = 88
    a, b = resample(flat(a, closed), count, closed), resample(flat(b, closed), count, closed)
    points = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]
    if not closed:
        return points
    return corners(thin([*points, points[0]], 0.7)[:-1])


def mirror(points, axis):
    return [(2 * axis - p[0], *p[1:]) for p in points]


def at(points, x, y, scale=1, turn=0, flip=1):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    out = []
    for p in points:
        px, py = p[0] * scale * flip, p[1] * scale
        out.append((x + px * c - py * s, y + px * s + py * c, *p[2:]))
    return out


GRAIN = 4


def ink(points, closed=True):
    n = len(points)
    pts = [(round(p[0] * GRAIN), round(p[1] * GRAIN), *p[2:]) for p in points]
    out = [f"M{pts[0][0]} {pts[0][1]}"]

    def pull(i):
        if len(pts[i % n]) > 2 or (not closed and i in (0, n - 1)):
            return 0, 0
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        return (b[0] - a[0]) / 6, (b[1] - a[1]) / 6

    last = ""
    for i in range(n if closed else n - 1):
        p, q = pts[i], pts[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        if len(p) > 2 and len(q) > 2:
            kind, nums = "l", (dx, dy)
        else:
            s, t = pull(i), pull((i + 1) % n if closed else i + 1)
            kind, nums = "c", (round(s[0]), round(s[1]), round(dx - t[0]), round(dy - t[1]), dx, dy)
        text = "".join(f" {v}" if v >= 0 else str(v) for v in nums)
        out.append(text if kind == last else kind + text.lstrip())
        last = kind
    return "".join(out) + ("z" if closed else "")


def inside(edge, x, y):
    hit = False
    for a, b in zip(edge, edge[1:] + edge[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]):
            hit = not hit
    return hit


class Pen:
    def __init__(self, seed, wobble=0.5):
        self.dice = random.Random(seed)
        self.wobble = wobble
        self.out = []

    def shake(self, points):
        w = self.wobble * (0.3 if len(points) > 40 else 1)
        return [(p[0] + self.dice.gauss(0, w), p[1] + self.dice.gauss(0, w), *p[2:]) for p in points]

    def shape(self, points, fill=VOID, width=3.4, line=BONE, closed=True):
        look = f'fill="{fill}"' if closed and fill else 'fill="none"'
        edge = f' stroke="{line}" stroke-width="{width * GRAIN:g}"' if width else ""
        self.out.append(f'<path d="{ink(self.shake(points), closed)}" {look}{edge}/>')

    def line(self, points, width=3, line=BONE):
        self.shape(points, None, width, line, False)

    def lit(self, points, width=12, fill="§rim", light=(0.92, 0.39), inset=1.6, count=44):
        edge = resample(flat(points, step=6), count)
        spin = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(edge, edge[1:] + edge[:1])) > 0 else -1
        rows = []
        for i, p in enumerate(edge):
            a, b = edge[i - 1], edge[(i + 1) % count]
            size = math.dist(a, b) or 1
            nx, ny = spin * (b[1] - a[1]) / size, spin * (a[0] - b[0]) / size
            glow = max(0, nx * light[0] + ny * light[1])
            while glow > 0.12 and not inside(edge, p[0] - nx * (inset * 2 + width * glow * 1.15), p[1] - ny * (inset * 2 + width * glow * 1.15)):
                glow *= 0.7
            rows.append((glow > 0.12, (p[0] - nx * inset, p[1] - ny * inset), (p[0] - nx * (inset + width * glow), p[1] - ny * (inset + width * glow))))
        dark = next((i for i, row in enumerate(rows) if not row[0]), None)
        if dark is None:
            return
        run, paths = [], []
        for row in rows[dark:] + rows[:dark + 1]:
            if row[0]:
                run.append(row)
            elif run:
                if len(run) > 2:
                    outer, inner = thin([r[1] for r in run], 0.6), thin([r[2] for r in run], 0.6)
                    paths.append(ink([(*outer[0], 1), *outer[1:-1], (*outer[-1], 1), *inner[-2:0:-1]]))
                run = []
        if paths:
            self.out.append(f'<path d="{"".join(paths)}" fill="{fill}"/>')

    def solid(self, points, width=3.4, glow=12, fill=VOID, line=BONE, tone="§rim", deep="§dusk", light=(0.92, 0.39), count=44):
        points = self.shake(points)
        self.out.append(f'<path d="{ink(points)}" fill="{fill}" stroke="{line}" stroke-width="{width * GRAIN:g}"/>')
        if deep:
            self.lit(points, glow * 2.1, deep, light, width / 2, count)
        if glow:
            self.lit(points, glow, tone, light, width / 2, count)

    def brush(self, points, width=3.6, fill=BONE, count=5, lead=0.5):
        line = resample(flat(self.shake(points), False, 5), count, False)
        sides = [], []
        for i in range(1, count - 1):
            a, b = line[i - 1], line[i + 1]
            size = math.dist(a, b) or 1
            u = i / (count - 1)
            fat = width / 2 * math.sin(math.pi * u ** (math.log(0.5) / math.log(lead))) ** 0.55
            nx, ny = -(b[1] - a[1]) / size * fat, (b[0] - a[0]) / size * fat
            sides[0].append((line[i][0] + nx, line[i][1] + ny))
            sides[1].append((line[i][0] - nx, line[i][1] - ny))
        self.out.append(f'<path d="{ink([(*line[0], 1), *sides[0], (*line[-1], 1), *sides[1][::-1]])}" fill="{fill}"/>')

    def raw(self, svg):
        self.out.append(svg)

    def dot(self, x, y, r, fill=BONE):
        self.out.append(f'<circle cx="{round(x * GRAIN)}" cy="{round(y * GRAIN)}" r="{r * GRAIN:g}" fill="{fill}"/>')

    def done(self):
        return "".join(self.out)


BROW_REST = [(-58, -47, 1), (-43, -64), (-26, -74), (-8, -69), (2, -52), (5, -30, 1), (-6, -41), (-11, -35, 1), (-20, -52), (-31, -59), (-43, -50), (-55, -38, 1)]
BROW_UP = [(-58, -66, 1), (-45, -86), (-28, -97), (-9, -92), (3, -74), (9, -50, 1), (-3, -62), (-8, -55, 1), (-18, -73), (-31, -81), (-43, -71), (-55, -56, 1)]
TASH = [(-36, -14, 1), (-22, -9), (-8, 20, 1), (3, 16, 1), (9, 56, 1), (19, 60, 1), (11, 106, 1), (2, 68, 1), (-9, 62, 1), (-13, 34, 1), (-23, 34, 1), (-33, 9), (-52, 4), (-64, 8, 1)]
BEARD = [(-96, 10), (-97, 66), (-87, 104, 1), (-83, 112), (-82, 128, 1), (-72, 150, 1), (-69, 164), (-58, 178, 1), (-44, 196, 1), (-39, 174, 1), (-35, 170), (-29, 142, 1), (-26, 110), (-23, 62), (-22, 10)]
NOSE = [(-60, -14, 1), (-71, -2), (-84, 14), (-103, 38, 1), (-92, 10), (-80, -8), (-70, -14, 1)]

FACES = {
    "glare": {
        "brows": [mirror(BROW_REST, -66), BROW_REST], "eyes": [(-83, -26, 17, 17), (-50, -26, 17, 17)], "lid": 0.30,
        "nose": NOSE, "tash": [mirror(TASH, -66), TASH], "beard": BEARD, "mouth": (-59, 27, 0.62), "bags": 1,
    },
    "doubt": {
        "brows": [mirror(BROW_UP, -66), BROW_UP], "eyes": [(-83, -28, 17, 19), (-50, -28, 17, 19)], "lid": None,
        "nose": NOSE, "tash": [mirror(TASH, -66), TASH], "beard": BEARD, "mouth": (-59, 27, 0.6), "bags": 1,
    },
    "smirk": {
        "brows": [mirror(BROW_REST, -66), BROW_UP], "eyes": [(-83, -25, 18, 15), (-49, -26, 18, 17)], "lid": 0.12, "low": 6,
        "nose": NOSE,
        "tash": [
            [(-96, -14, 1), (-110, -14), (-126, 2, 1), (-135, -4, 1), (-146, 24, 1), (-156, 20, 1), (-168, 58, 1), (-148, 38, 1), (-140, 42, 1), (-128, 20, 1), (-118, 26, 1), (-104, 8), (-84, 4), (-72, 8, 1)],
            [(-36, -14, 1), (-22, -14), (-6, 2, 1), (3, -4, 1), (14, 24, 1), (24, 20, 1), (36, 58, 1), (16, 38, 1), (8, 42, 1), (-4, 20, 1), (-14, 26, 1), (-28, 8), (-48, 4), (-60, 8, 1)],
        ],
        "beard": [(-102, 14), (-104, 66), (-93, 106, 1), (-89, 114), (-88, 130, 1), (-78, 152, 1), (-73, 166), (-62, 180, 1), (-49, 197, 1), (-42, 176, 1), (-37, 170), (-30, 142, 1), (-24, 110), (-17, 62), (-16, 14)],
        "mouth": (-60, 34, 0.86), "bags": 0,
    },
    "shout": {
        "brows": [
            [(-34, -58, 1), (-50, -70), (-66, -96), (-86, -112), (-113, -114, 1), (-106, -103, 1), (-90, -97), (-82, -84, 1), (-74, -80), (-62, -60), (-46, -50), (-32, -47, 1)],
            [(-22, -58, 1), (8, -76), (29, -104), (54, -116), (78, -121), (91, -115, 1), (82, -105, 1), (66, -100), (58, -90, 1), (46, -88), (24, -60), (-3, -50), (-19, -47, 1)],
        ],
        "eyes": [(-47, -34, 21, 18), (-9, -34, 21, 18)], "lid": 0.42,
        "nose": [(-24, -22, 1), (-58, -13), (-101, 5, 1), (-94, -5), (-58, -21), (-32, -29, 1)],
        "tash": [
            [(-72, -14, 1), (-98, -4), (-110, 26), (-122, 40), (-143, 36, 1), (-136, 54), (-108, 58), (-94, 40), (-84, 14), (-60, -2), (-44, -4, 1)],
            [(14, -20, 1), (36, -14), (49, 14), (60, 38), (79, 36, 1), (72, 56), (48, 54), (34, 32), (22, 8), (0, -4), (-14, -4, 1)],
        ],
        "beard": [(-91, 12), (-98, 72), (-93, 92, 1), (-92, 111), (-85, 121, 1), (-76, 148), (-67, 157, 1), (-47, 190, 1), (-18, 217, 1), (-3, 190, 1), (8, 172), (13, 157, 1), (24, 130), (24, 101, 1), (30, 60), (28, 12)],
        "mouth": (-30, 42, 1.32), "bags": 1, "strain": True,
    },
}

COLLAR_R = [(120, 88, 1), (168, 80), (222, 46, 1), (194, 90), (164, 112, 1), (204, 118, 1), (176, 132), (146, 140, 1), (180, 154, 1), (124, 168), (76, 164, 1)]
COLLAR_L = [(-118, 92, 1), (-164, 82), (-212, 38, 1), (-190, 88), (-160, 112, 1), (-190, 118, 1), (-166, 133), (-142, 141, 1), (-172, 150, 1), (-126, 166), (-86, 166, 1)]
ROBE = [(-70, 160, 1), (-92, 188), (-108, 226), (-116, 300, 1), (122, 300, 1), (112, 226), (92, 188), (58, 160, 1)]
ROBE_LINES = [
    [(-16, 158), (24, 160), (60, 178), (84, 214), (96, 300)], [(-78, 170), (-72, 210), (-74, 300)], [(-52, 168), (-58, 214), (-56, 300)],
    [(32, 300), (28, 220), (34, 186), (44, 176), (54, 200), (60, 300)], [(-16, 158), (-30, 164)],
]

FIST = [(-19, 27, 1), (-27, 12), (-28, -8), (-22, -20), (-14, -18, 1), (-7, -28), (0, -22, 1), (7, -28), (13, -20, 1), (20, -22), (27, -11), (28, 5), (24, 15), (18, 27, 1)]
FIST_LINES = [[(-14, -19), (-16, -8), (-13, 3)], [(0, -22), (-1, -9), (1, 3)], [(13, -20), (14, -8), (15, 4)], [(27, 3), (20, 8), (13, 5)]]
THUMB = [(-28, 5), (-15, 1), (2, 3), (13, 7), (12, 15), (0, 18), (-13, 16), (-23, 20)]
PALM = [(-14, 60, 1), (-20, 26), (-26, 2), (-21, -8), (-13, 0), (-10, 8, 1), (-14, -22), (-8, -32), (-1, -24), (1, 4, 1), (3, -30), (10, -37), (16, -28), (13, 5, 1), (20, -20), (27, -25), (31, -15), (25, 14), (20, 36), (22, 60, 1)]

PALM_LINES = [[(-10, 8), (-4, 18), (-2, 34)], [(13, 5), (6, 12), (0, 12)], [(16, 26), (8, 32), (-4, 30)]]
HORNS = [
    {"line": [(-112, -84), (-146, -124), (-168, -168), (-163, -212), (-126, -234), (-84, -216), (-68, -196)], "wide": 34, "chip": 0.5},
    {"line": [(34, -98), (30, -146), (38, -196), (66, -231), (104, -230), (124, -196), (126, -176)], "wide": 35, "chip": None},
]
HORN_FULL = 0.93
RIDGES = (0.32, 0.4, 0.485, 0.575, 0.67, 0.77, 0.875)
CRACKS = [
    [(-112, -84), (-96, -72), (-90, -84), (-74, -76), (-66, -84), (-50, -78)],
    [(-90, -84), (-78, -100), (-60, -98), (-48, -116), (-52, -132)],
    [(-112, -84), (-128, -62), (-120, -44), (-136, -26), (-130, -4), (-144, 14)],
    [(34, -98), (18, -88), (20, -72), (6, -66)],
    [(18, -88), (2, -96), (-6, -116), (-20, -120)],
    [(34, -98), (58, -86), (52, -66), (68, -50), (58, -28), (70, -6), (60, 18), (76, 42)],
    [(68, -50), (90, -60), (100, -84)],
    [(58, -28), (42, -16), (46, 4), (32, 16)],
    [(60, 18), (46, 36), (52, 58), (38, 78)],
]
PLATE_R = [(74, 154, 1), (94, 122), (126, 107), (178, 114), (234, 137, 1), (232, 146, 1), (118, 149)]
PLATE_L = [(-58, 152, 1), (-80, 126), (-112, 113), (-155, 120), (-198, 146, 1), (-190, 154, 1), (-100, 155)]
PLATE_LINES = [
    [(80, 146), (150, 141), (228, 140)], [(97, 145), (106, 128), (122, 109)], [(130, 142), (138, 124), (146, 110)], [(162, 140), (170, 126), (176, 114)], [(192, 139), (198, 128), (202, 122)],
    [(-64, 147), (-120, 146), (-192, 149)], [(-92, 146), (-96, 130), (-106, 114)], [(-122, 146), (-126, 130), (-134, 115)], [(-152, 147), (-156, 133), (-162, 123)],
]
TORSO = [(-78, 156, 1), (-106, 168), (-122, 196), (-118, 230), (-104, 300, 1), (112, 300, 1), (124, 230), (126, 196), (108, 168), (78, 154, 1)]
TORSO_LINES = [
    [(-72, 176), (-66, 204), (-44, 214), (-26, 208)], [(8, 208), (30, 216), (58, 206), (70, 178)], [(-98, 184), (-88, 206), (-90, 236)], [(104, 184), (92, 206), (94, 236)],
    [(-46, 230), (-30, 236), (-18, 232)], [(6, 232), (22, 236), (38, 230)], [(-42, 250), (-28, 255), (-18, 251)], [(6, 251), (20, 255), (34, 250)],
]
NECK = [(-58, 156, 1), (-30, 170), (6, 174), (44, 168), (66, 154, 1), (70, 164, 1), (44, 181), (4, 188), (-34, 184), (-64, 168, 1)]

COMB = [(-26, -14, 1), (-16, -26), (-10, -36, 1), (-5, -27), (3, -40, 1), (8, -30), (17, -42, 1), (21, -32), (31, -37, 1), (28, -26), (8, -18), (-10, -8), (-23, -3, 1)]
COMB_HARD = [(-26, -8, 1), (-14, -24), (-9, -36, 1), (-3, -28), (5, -44, 1), (10, -34), (20, -49, 1), (24, -38), (36, -46, 1), (32, -32), (10, -18), (-9, -4), (-23, 3, 1)]
RUFF_DOWN = [
    (6, 20), (30, 42), (70, 58, 1), (48, 63, 1), (67, 73, 1), (43, 75, 1), (59, 89, 1), (33, 88, 1), (46, 104, 1), (24, 102, 1), (31, 121, 1), (14, 116, 1), (18, 136, 1), (3, 131, 1), (6, 150, 1), (-7, 145, 1),
    (-15, 178, 1), (-24, 203, 1), (-32, 176, 1), (-39, 202, 1), (-46, 156, 1), (-57, 158, 1), (-57, 140, 1), (-70, 120, 1), (-79, 122, 1), (-81, 101, 1), (-97, 104, 1), (-98, 83, 1), (-115, 84, 1), (-104, 73, 1), (-122, 63, 1), (-99, 60, 1), (-116, 47, 1), (-88, 41), (-62, 22),
]
RUFF_WIDE = [
    (6, 14), (36, 34), (80, 46, 1), (58, 55, 1), (79, 68, 1), (54, 73, 1), (70, 90, 1), (43, 92, 1), (55, 111, 1), (33, 110, 1), (39, 131, 1), (20, 127, 1), (23, 148, 1), (6, 143, 1), (7, 163, 1), (-7, 157, 1),
    (-14, 190, 1), (-24, 216, 1), (-33, 188, 1), (-41, 214, 1), (-49, 168, 1), (-61, 170, 1), (-63, 150, 1), (-77, 130, 1), (-88, 132, 1), (-91, 110, 1), (-108, 113, 1), (-109, 91, 1), (-127, 90, 1), (-115, 77, 1), (-133, 65, 1), (-109, 59, 1), (-126, 40, 1), (-94, 32), (-62, 16),
]
RUFF, RUFF_OPEN = RUFF_DOWN[::-1], RUFF_WIDE[::-1]
SLIVER = [(-26, 20, 1), (-62, 31), (-101, 46, 1), (-95, 35), (-60, 21), (-36, 13, 1)]

FACES |= {
    "horned": {
        "brows": [mirror(COMB, -30), COMB], "eyes": [(-51, 4, 21, 21), (-9, 4, 21, 21)], "lid": 0.36,
        "nose": SLIVER, "beard": RUFF, "mouth": (-30, 58, 0.8), "rings": True,
    },
    "roar": {
        "brows": [mirror(COMB_HARD, -30), COMB_HARD], "eyes": [(-52, 5, 23, 22), (-8, 5, 23, 22)], "lid": 0.5,
        "nose": SLIVER, "beard": RUFF_OPEN, "mouth": (-30, 72, 1.12), "rings": True,
    },
}

for name, lines in {
    "glare": [[(-46, 58), (-48, 100), (-50, 142)], [(-70, 66), (-72, 104), (-66, 134)], [(-34, 74), (-34, 104), (-37, 128)]],
    "smirk": [[(-46, 74), (-48, 108), (-52, 148)], [(-76, 76), (-78, 108), (-71, 138)], [(-32, 80), (-32, 108), (-37, 130)]],
    "shout": [[(-30, 110), (-30, 146), (-24, 182)], [(-62, 108), (-62, 130), (-52, 156)], [(2, 108), (4, 128), (-4, 154)]],
    "horned": [[(-44, 96), (-42, 122), (-34, 150)], [(-16, 98), (-16, 124), (-20, 148)], [(-74, 72), (-70, 92), (-58, 110)], [(18, 72), (14, 92), (4, 110)], [(-92, 58), (-84, 68), (-76, 72)], [(38, 56), (30, 66), (22, 70)]],
    "roar": [[(-44, 124), (-42, 144), (-34, 168)], [(-16, 124), (-16, 146), (-20, 168)], [(-84, 78), (-80, 100), (-66, 124)], [(26, 78), (22, 100), (8, 124)], [(-102, 62), (-94, 74), (-84, 78)], [(48, 60), (40, 70), (32, 76)]],
}.items():
    FACES[name]["hair"] = lines
FACES["brood"] = {**FACES["glare"], "brows": [[(p[0], p[1] + 12, *p[2:]) for p in brow] for brow in FACES["glare"]["brows"]], "eyes": [(-83, -20, 17, 3.2), (-50, -20, 17, 3.2)], "lid": 0.0}
FACES["stare"] = {**FACES["glare"], "eyes": [(-84, -27, 19, 19), (-49, -27, 19, 19)], "lid": 0.36}
FACES["doubt"]["hair"] = FACES["glare"]["hair"]


def eye(cx, cy, rx, ry, lid, inner, low=0, count=26):
    pts = []
    for i in range(count):
        a = 2 * math.pi * i / count
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        if lid is not None:
            top = cy - ry * 0.62 + (1 - abs(x - inner) / (2.2 * rx)) * ry * lid * 1.7
            y = max(y, min(top, cy + ry * 0.5))
        if low:
            y = min(y, cy + ry - low + abs(x - cx) * 0.12)
        pts.append((x, y))
    return corners(thin([*pts, pts[0]], 0.55)[:-1], 0.9)


def mouth(pen, kind, x, y, k):
    if kind == "shut":
        pen.line(at([(-34, 9), (-18, -3), (0, -7), (18, -3), (34, 9)], x, y, k))
        pen.line(at([(-12, 14), (0, 11), (12, 14)], x, y, k), 2)
        return
    sizes = {"clench": (37, 15), "small": (27, 17), "wide": (38, 30), "yell": (43, 39), "grin": (45, 25)}
    w, h = sizes[kind]
    if kind == "grin":
        lip = [(-w, -h * 0.62, 1), (0, -h * 0.34), (w, -h * 0.62, 1), (w * 0.72, h * 0.44), (0, h), (-w * 0.72, h * 0.44)]
    else:
        lip = [(-w * 0.86, -h * 0.72), (0, -h), (w * 0.86, -h * 0.72), (w, h * 0.35), (w * 0.72, h), (0, h * 0.84), (-w * 0.72, h), (-w, h * 0.35)]
    pen.shape(at(lip, x, y, k), "§maw", 3.6)
    if kind in ("yell", "wide"):
        pen.shape(at([(-w * 0.6, h * 0.8), (-w * 0.42, h * 0.3), (-w * 0.16, h * 0.02), (0, h * 0.16), (w * 0.16, h * 0.02), (w * 0.42, h * 0.3), (w * 0.6, h * 0.8), (0, h * 0.72)], x, y, k), "§gum", 0)
        pen.brush(at([(0, h * 0.2), (1, h * 0.45), (0, h * 0.68)], x, y, k), 2.4, "§maw")
    edge = flat(at(lip, x, y, k), True, 6)
    span = 7 if kind in ("wide", "yell", "grin", "clench") else 5

    def bound(px, top):
        ys = []
        for a, b in zip(edge, edge[1:] + edge[:1]):
            if (a[0] - px) * (b[0] - px) <= 0 and a[0] != b[0]:
                ys.append(a[1] + (b[1] - a[1]) * (px - a[0]) / (b[0] - a[0]))
        return min(ys) if top else max(ys)

    reach = w * k * 0.9
    for top in (True, False):
        bite = h * k * (0.98 if kind == "clench" else 0.62 if kind in ("small", "grin") else 0.5)
        count = span if top else span - 1
        side = reach if top else reach * 0.86
        for i in range(count):
            a, b = x - side + 2 * side * i / count, x - side + 2 * side * (i + 1) / count
            mid = (a + b) / 2
            tall = bite * (1.0 if i % 2 == 0 else 0.78) * (1 - 0.35 * abs(mid - x) / side)
            ya, yb, ym = bound(a, top), bound(b, top), bound(mid, top)
            tip = ym + tall if top else ym - tall
            pen.shape([(a, ya, 1), (mid, ym, 1), (b, yb, 1), (mid, tip, 1)], BONE, 0)


def eyes_svg(pen, f, blink=0):
    inner = sum(e[0] for e in f["eyes"]) / 2
    shapes = []
    for cx, cy, rx, ry in f["eyes"]:
        if blink:
            continue
        shapes.append(ink(pen.shake(eye(cx, cy, rx, ry, f.get("lid"), inner, f.get("low", 0)))))
    if blink:
        for cx, cy, rx, ry in f["eyes"]:
            pen.line([(cx - rx, cy + 2), (cx, cy + ry * 0.45), (cx + rx, cy + 2)], 3.6)
        return
    d = "".join(shapes)
    pen.raw(f'<path d="{d}" fill="§ember" stroke="§ember" stroke-width="{25 * GRAIN}" stroke-linejoin="round"/>')
    pen.raw(f'<path d="{d}" fill="§crimson" stroke="§crimson" stroke-width="{12 * GRAIN}" stroke-linejoin="round"/>')
    pen.raw(f'<path d="{d}" fill="{BONE}"/>')


WHISKERS = [
    [(-62, 16), (-94, 32), (-126, 40, 1), (-109, 59, 1), (-133, 65, 1), (-115, 77, 1), (-127, 90, 1), (-109, 91, 1), (-124, 87, 1), (-111, 77, 1), (-127, 65, 1), (-105, 58, 1), (-120, 42, 1), (-92, 36)],
    [(6, 14), (36, 34), (80, 46, 1), (58, 55, 1), (79, 68, 1), (54, 73, 1), (70, 90, 1), (43, 92, 1), (66, 87, 1), (50, 73, 1), (73, 67, 1), (54, 54, 1), (74, 47, 1), (34, 38)],
]


def pose_face(name, other=None, t=0):
    f = dict(FACES[name])
    if not other:
        return f
    g = FACES[other]
    for key in ("nose", "beard"):
        f[key] = mix(f[key], g[key], t)
    f["brows"] = [mix(a, b, t) for a, b in zip(f["brows"], g["brows"])]
    f["eyes"] = [tuple(p + (q - p) * t for p, q in zip(a, b)) for a, b in zip(f["eyes"], g["eyes"])]
    f["lid"] = (f.get("lid") or 0) + ((g.get("lid") or 0) - (f.get("lid") or 0)) * t
    f["low"] = f.get("low", 0) * (1 - t) + g.get("low", 0) * t
    f["mouth"] = tuple(p + (q - p) * t for p, q in zip(f["mouth"], g["mouth"]))
    f["join"] = tuple(p + (q - p) * t for p, q in zip(joint(FACES[name]), joint(g)))
    if "tash" in f and "tash" in g:
        f["tash"] = [mix(a, b, t) for a, b in zip(f["tash"], g["tash"])]
    elif "tash" in f:
        f["tash"] = [mix(a, b, t) for a, b in zip(f["tash"], WHISKERS)] if t < 0.97 else []
    f["hair"] = [mix(a, b, t, False)[::9] for a, b in zip(f["hair"], g["hair"])] if t < 0.97 else g["hair"]
    for key in ("bags", "strain", "rings"):
        f[key] = (g if t > 0.5 else f).get(key)
    return f


def joint(f):
    return (f["brows"][0][0][0] + f["brows"][1][0][0]) / 2, f["brows"][1][0][1]


def face(f, seed, blink=0):
    pen = Pen(seed)
    pen.solid(f["beard"], 3.6, 7, deep=None, count=70)
    for line in f.get("hair", []):
        pen.brush(line, 3)
    a, b = f["eyes"]
    if f.get("rings"):
        for e, side in ((a, -1), (b, 1)):
            pen.brush([(e[0] + side * 30, e[1] - 18), (e[0] + side * 37, e[1]), (e[0] + side * 29, e[1] + 19)], 3.4)
    eyes_svg(pen, f, blink)
    if f.get("bags") and not blink:
        for (cx, cy, rx, ry), out in ((a, -1), (b, 1)):
            pen.brush([(cx + out * (rx + 5), cy + 2), (cx + out * (rx + 2), cy + ry * 0.8), (cx + out * rx * 0.4, cy + ry + 5)], 2.2)
    if f.get("strain"):
        for side, x in ((-1, a[0] - 30), (1, b[0] + 30)):
            for dy in (-9, 0, 9):
                pen.brush([(x, a[1] + dy * 0.7), (x + side * 7, a[1] + dy * 1.1), (x + side * 15, a[1] + dy * 1.6)], 3.2, count=5)
    drop = 7 if blink else 0
    for brow in f["brows"]:
        pen.solid([(p[0], p[1] + drop, *p[2:]) for p in brow], 3.2, 4, deep=None)
    x, y = f.get("join") or joint(f)
    pen.line([(x - 3, y - 11 + drop), (x - 1, y + 2 + drop)], 2.6)
    pen.line([(x + 4, y - 12 + drop), (x + 3, y + 1 + drop)], 2.6)
    for tash in f.get("tash", []):
        pen.solid(tash, 3.4, 5, deep=None)
    return pen.done()


def lips(f, kind, seed):
    pen = Pen(seed)
    mouth(pen, kind, *f["mouth"])
    pen.shape(f["nose"])
    return pen.done()


def glare(f, seed, blink=0):
    pen = Pen(seed)
    eyes_svg(pen, f, blink)
    return pen.done()


def clip_line(points, part):
    line = resample(flat([(*p[:2], 1) for p in points], False, 4), 40, False)
    keep = line[: max(2, round(40 * part))]
    out = [p for p in points if any(math.dist(p, q) < 2.5 for q in keep)]
    return [(*p[:2], 1) for p in out] + ([(*keep[-1], 1)] if math.dist(out[-1], keep[-1]) > 2 else []) if out else keep


def branch_start(crack):
    for other in CRACKS:
        if crack[0] in other[1:]:
            i = other.index(crack[0])
            legs = [math.dist(a, b) for a, b in zip(other, other[1:])]
            before = branch_start(other)
            return before + (1 - before) * sum(legs[:i]) / sum(legs)
    return 0


def cracks(part, seed, heat=1.0):
    if part <= 0:
        return ""
    pen = Pen(seed, 0.5)
    for colour, width in (("§ember", 17), ("§crimson", 9), ("§fire5", 4)):
        for i, crack in enumerate(CRACKS):
            late = branch_start(crack)
            grown = min(1, max(0, (part - late) / (1 - late)))
            if grown < 0.06:
                continue
            line = clip_line(crack, grown)
            if len(line) > 1:
                pen.dice.seed(seed * 100 + i)
                spread(pen, line, width * heat * (0.55 + 0.45 * grown), colour)
    return pen.done()


def spread(pen, line, width, colour):
    count = len(line)
    sides = [], []
    for i, p in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(count - 1, i + 1)]
        size = math.dist(a, b) or 1
        fat = width / 2 * (1 - i / (count - 1)) ** 0.7
        nx, ny = -(b[1] - a[1]) / size * fat, (b[0] - a[0]) / size * fat
        sides[0].append((p[0] + nx, p[1] + ny, 1))
        sides[1].append((p[0] - nx, p[1] - ny, 1))
    pen.shape(sides[0] + sides[1][::-1], colour, 0)


def horn(pen, spec, grown):
    line = resample(flat(spec["line"], False), 101, False)
    bx, by = spec["line"][0]
    swell = min(1, grown / 0.09)
    wide = spec["wide"]
    lean = math.atan2(line[8][1] - by, line[8][0] - bx) + math.pi / 2
    c, s = math.cos(lean), math.sin(lean)

    def local(points):
        return [(bx + p[0] * c - p[1] * s, by + p[0] * s + p[1] * c, *p[2:]) for p in points]

    if grown <= 0.1:
        tall = 24 * swell
        pen.solid(local([(-wide * 0.9, 6), (-wide * 0.5, -tall * 0.75), (0, -tall), (wide * 0.5, -tall * 0.75), (wide * 0.9, 6), (0, 11)]), 3, 6, count=30)
        return

    def girth(deep):
        base = wide * (max(0, deep) / HORN_FULL) ** 0.66
        return base * (1 + 0.05 * math.cos(2 * math.pi * deep * 11)) if deep > 0.25 else base

    def spot(deep):
        k = max(0, min(100, (grown - deep) * 100))
        i = min(99, int(k))
        f = k - i
        x, y = (line[i][j] + (line[i + 1][j] - line[i][j]) * f for j in (0, 1))
        a, b = line[max(0, i - 2)], line[min(100, i + 3)]
        size = math.dist(a, b)
        return x, y, (b[0] - a[0]) / size, (b[1] - a[1]) / size

    depths = [d for d in (0.03, 0.09, 0.17, 0.25, *RIDGES[1:]) if d < grown - 0.03] + [grown]
    left, right, bare = [], [], []
    for d in depths:
        x, y, tx, ty = spot(d)
        g = girth(d)
        left.append((x + ty * g, y - tx * g))
        right.append((x - ty * g, y + tx * g))
        bare.append(left[-1])
        if spec["chip"] and d == 0.575 and grown > d + 0.05:
            left[-1:] = [(x + tx * 13 + ty * g, y + ty * 13 - tx * g, 1), (x + ty * g * 0.42, y - tx * g * 0.42, 1), (x - tx * 5 + ty * g * 1.04, y - ty * 5 - tx * g * 1.04, 1)]
    x, y, tx, ty = spot(0)
    foot = spot(grown)
    left[-1], right[-1] = (*left[-1][:2], 1), (*right[-1][:2], 1)
    pen.solid([(x, y, 1), *left, (foot[0] - foot[2] * 12, foot[1] - foot[3] * 12), *right[::-1]], 4, 0, deep=None)
    for share, colour in ((0.5, "§dusk"), (0.27, "§rim")):
        inner = [((r[0] + (l[0] - r[0]) * share), (r[1] + (l[1] - r[1]) * share)) for l, r in zip(bare, right)]
        outer = [((r[0] + (l[0] - r[0]) * 0.05), (r[1] + (l[1] - r[1]) * 0.05)) for l, r in zip(bare, right)]
        pen.shape([(*outer[0], 1), *outer[1:-1], (*outer[-1], 1), *inner[-2:0:-1], (*inner[0], 1)], colour, 0)
    for d in RIDGES:
        if d < grown - 0.05:
            x, y, tx, ty = spot(d)
            g = girth(d) * 0.9
            pen.brush([(x + ty * g, y - tx * g), (x + ty * g * 0.4 - tx * 6, y - tx * g * 0.4 - ty * 6), (x - ty * g * 0.45 - tx * 6, y + tx * g * 0.45 - ty * 6), (x - ty * g * 0.96, y + tx * g * 0.96)], 3.2, lead=0.42)
    for side in (-1, 1):
        pen.brush(local([(side * (wide + 9), -8), (side * (wide + 14), 6), (side * (wide + 4), 19)]), 3.2)
    pen.brush(local([(-wide * 0.7, 23), (0, 29), (wide * 0.7, 23)]), 3.2)


STAR = [(0, -34, 1), (4, -9, 1), (24, 0, 1), (5, 6, 1), (0, 32, 1), (-5, 8, 1), (-22, -1, 1), (-5, -8, 1)]


def head(seed):
    pen = Pen(seed, 0.4)
    pen.solid([(159 * math.cos(2 * math.pi * i / 20), 154 * math.sin(2 * math.pi * i / 20)) for i in range(20)], 4.2, 17, count=60)
    pen.lit([(159 * math.cos(2 * math.pi * i / 20), 154 * math.sin(2 * math.pi * i / 20)) for i in range(20)], 7, "§rim", (-0.95, 0.3), 2)
    return pen.done()


def horns(seed, grown):
    if grown <= 0:
        return ""
    pen = Pen(seed, 0.4)
    for spec in HORNS:
        horn(pen, spec, grown * HORN_FULL)
    mark = min(1, max(0, (grown - 0.55) / 0.45))
    if mark > 0.05:
        pen.shape(at(STAR, 98, -26, mark, 6), BONE, 0)
        for x, y in ((112, 60), (124, 66), (106, 72), (118, 78), (130, 76), (124, 86)):
            pen.dot(x, y, round(1.9 * mark, 1))
    return pen.done()


def limb(pen, x1, y1, w1, x2, y2, w2, bulge=0):
    a = math.atan2(y2 - y1, x2 - x1) + math.pi / 2
    c, s = math.cos(a), math.sin(a)

    def cross(u, w):
        return x1 + (x2 - x1) * u + c * w, y1 + (y2 - y1) * u + s * w

    fat = (w1 + w2) / 2 + bulge
    pen.solid([(*cross(0, w1), 1), cross(0.4, fat + 3), cross(0.72, (fat + w2) / 2 + 2), (*cross(1, w2), 1), (*cross(1, -w2), 1), cross(0.78, -(fat + w2) / 2), cross(0.45, -fat - 3), (*cross(0, -w1), 1)], 4, 9)
    pen.brush([cross(0.92, w2 * 0.35), cross(0.72, w2 * 0.1), cross(0.5, w1 * 0.24)], 3)
    pen.brush([cross(0.62, -w2 * 0.7), cross(0.45, -w1 * 0.5), cross(0.28, -w1 * 0.55)], 3)


def grow_plate(points, grown, foot):
    if grown >= 1:
        return points
    return [(foot[0] + (p[0] - foot[0]) * grown, foot[1] + (p[1] - foot[1]) * (0.35 + 0.65 * grown), *p[2:]) for p in points]


def armour(pen, grown=1.0):
    pen.solid(TORSO, 4, 15)
    for line in TORSO_LINES:
        pen.brush(line, 3.6)
    if grown > 0.05:
        for plate, foot, side in ((PLATE_L, (-58, 150), -1), (PLATE_R, (74, 150), 1)):
            pen.solid(grow_plate(plate, grown, foot), 4, 8, PLATE, tone="§shine", deep=None, light=(0.5, -0.86))
        for i, line in enumerate(PLATE_LINES):
            pen.brush(grow_plate(line, grown, (-58, 150) if i > 4 else (74, 150)), 3.2)
        wide = min(1, grown * 1.3)
        pen.shape([(3 + (p[0] - 3) * wide, *p[1:]) for p in NECK], PLATE, 3)


def shrivel(points, left, foot):
    return points if left >= 1 else [(foot[0] + (p[0] - foot[0]) * left, foot[1] + (p[1] - foot[1]) * left**1.4, *p[2:]) for p in points]


def robe(pen, left=1.0):
    if left > 0.1:
        for collar, fold, foot in ((COLLAR_L, [(-108, 146), (-142, 116), (-178, 76)], (-84, 160)), (COLLAR_R, [(108, 146), (146, 116), (188, 80)], (84, 160))):
            pen.solid(shrivel(collar, left, foot), 4, 9)
            pen.brush(shrivel(fold, left, foot), 3.4)
    pen.solid(ROBE, 4, 15)
    for line in ROBE_LINES:
        pen.brush(line, 3.8, count=6)


HOLE = [1.0, 0.86, 1.08, 0.9, 1.14, 0.84, 1.02, 0.93, 1.12, 0.88, 1.05, 0.8, 1.1, 0.9, 1.0, 0.85, 1.12, 0.92, 1.04, 0.87, 1.13, 0.94]


def burning(seed, part):
    pen = Pen(seed)
    armour(pen, min(1.0, max(0, (part - 0.26) / 0.62)))
    if part >= 1:
        return pen.done()
    under = pen.done()
    cloth = Pen(seed)
    left = 1 - min(1, max(0, (part - 0.12) / 0.26)) ** 1.2
    robe(cloth, left)
    dice = random.Random(seed)
    size = 12 + 290 * part**1.15
    hole = []
    for i, k in enumerate(HOLE):
        a = 2 * math.pi * i / len(HOLE)
        r = size * k * dice.uniform(0.95, 1.05)
        hole.append((-8 + r * math.cos(a) * 1.05, 196 + r * math.sin(a) * 0.9, 1) if i % 2 else (-8 + r * math.cos(a) * 1.05, 196 + r * math.sin(a) * 0.9))
    d = ink(hole)
    name = f"x{seed}t{round(part * 1000)}"
    box = 420 * GRAIN
    cloak = ink(shrivel(COLLAR_L, left, (-84, 160))) + ink(shrivel(COLLAR_R, left, (84, 160))) + ink(ROBE) + ink(TORSO)
    rim = "".join(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{w * GRAIN}"/>' for colour, w in (("§ember", 30), ("§crimson", 18), ("§fire5", 7)))
    return (
        f'<clipPath id="{name}c"><path d="{d}"/></clipPath><g clip-path="url(#{name}c)">{under}</g><clipPath id="{name}a"><path clip-rule="evenodd" d="M-{box}-{box}h{2 * box}v{2 * box}h-{2 * box}z{d}"/></clipPath><clipPath id="{name}b"><path d="{cloak}"/></clipPath>'
        f'<g clip-path="url(#{name}a)">{cloth.done()}<g clip-path="url(#{name}b)">{rim}</g></g>'
    )


def blast(step):
    dice = random.Random(9)
    pen = Pen(3, 0)
    t = (step + 1) / 14
    reach = 120 + 330 * (1 - (1 - t) ** 2.2)
    thick = 26 * (1 - t) ** 1.3 + 1
    outer, inner = [], []
    for i in range(36):
        a = 2 * math.pi * i / 36
        k = 1 + 0.05 * math.sin(3 * a + 1) + 0.03 * math.sin(7 * a + step)
        outer.append((reach * k * math.cos(a), reach * k * 0.94 * math.sin(a)))
        inner.append(((reach * k - thick * (0.6 + 0.5 * math.sin(5 * a + 2))) * math.cos(a), (reach * k - thick * (0.6 + 0.5 * math.sin(5 * a + 2))) * 0.94 * math.sin(a)))
    pen.raw(f'<path d="{ink(outer)}{ink(inner[::-1])}" fill="§fire5"/>')
    for i in range(22):
        a = 2 * math.pi * (i + dice.uniform(-0.3, 0.3)) / 22
        long, start = dice.uniform(60, 150) * (1 - t * 0.7), 150 + dice.uniform(0, 40) + 300 * t**0.8
        w = dice.uniform(0.012, 0.03) * (1 - t)
        pen.shape([(start * math.cos(a), start * math.sin(a), 1), ((start + long * 0.7) * math.cos(a - w), (start + long * 0.7) * math.sin(a - w), 1), ((start + long) * math.cos(a), (start + long) * math.sin(a), 1), ((start + long * 0.7) * math.cos(a + w), (start + long * 0.7) * math.sin(a + w), 1)], "§fire4", 0)
    return pen.done()


def body(kind, seed, part=None):
    if kind == "burn":
        return burning(seed, part)
    pen = Pen(seed)
    (robe if kind == "robe" else armour)(pen)
    return pen.done()


ARMS = {
    "rest": [(-150, 470, 26, -150, 390, 18, 1.1, 0), (120, 470, 26, 120, 390, 18, 1.1, 0)],
    "steeple": [(-178, 380, 32, -84, 238, 16, 0.74, 24), (84, 380, 32, -10, 238, 16, 0.74, 24)],
    "clench": [(-134, 380, 34, -176, 176, 18, 1.12, -10), (150, 380, 34, 96, 190, 18, 1.05, 8)],
    "armour": [(-104, 380, 34, -152, 226, 17, 1.1, -6), (112, 380, 34, 156, 226, 17, 1.1, -6)],
    "power": [(-106, 380, 38, -172, 178, 19, 1.22, -8), (112, 380, 38, 176, 178, 19, 1.22, -8)],
    "orb": [(-190, 390, 34, -104, 236, 16, 0.95, 16), (134, 390, 34, 48, 236, 16, 0.95, 16)],
}
OPEN = {"steeple", "orb"}


def arms(kind, seed, other=None, t=0, orb=0):
    pen = Pen(seed)
    sides = ARMS[kind]
    palm = kind in OPEN
    if other:
        sides = [tuple(p + (q - p) * t for p, q in zip(a, b)) for a, b in zip(sides, ARMS[other])]
        palm = (other if t > 0.45 else kind) in OPEN
    if orb:
        cx, cy = -28, 188
        for r, colour in ((1.42, "§ember"), (1.2, "§crimson"), (1.0, BONE)):
            ring = []
            for i in range(28):
                a = 2 * math.pi * i / 28
                size = orb * r * (1 if r == 1.0 else 1 + (0.11 if i % 2 else -0.03) + pen.dice.uniform(-0.03, 0.05))
                ring.append((cx + size * math.cos(a), cy + size * math.sin(a), 1)[: 2 if r == 1.0 else 3])
            pen.shape(ring, colour, 0)
    for (ex, ey, ew, wx, wy, ww, size, turn), flip in zip(sides, (1, -1)):
        if wy > 330:
            continue
        limb(pen, ex, ey, ew, wx, wy, ww, 4)
        if palm:
            pen.solid(at(PALM, wx + flip * 10 * size, wy - 32 * size, size, turn * flip, flip), 3.6, 6)
            for line in PALM_LINES:
                pen.brush(at(line, wx + flip * 10 * size, wy - 32 * size, size, turn * flip, flip), 2.8)
        else:
            pen.solid(at(FIST, wx - flip * 2, wy - 25 * size, size, turn * flip, flip), 4, 7)
            for line in FIST_LINES:
                pen.brush(at(line, wx - flip * 2, wy - 25 * size, size, turn * flip, flip), 3.2)
            pen.solid(at(THUMB, wx - flip * 2, wy - 25 * size, size, turn * flip, flip), 3.2, 4, deep=None)
    return pen.done()


ACTS = {
    "brood": ("robe", "rest", 0), "stare": ("robe", "rest", 0),
    "glare": ("robe", "rest", 0), "doubt": ("robe", "rest", 0), "smirk": ("robe", "steeple", 0), "shout": ("robe", "clench", 0),
    "horned": ("armour", "armour", 1), "roar": ("armour", "power", 1), "orb": ("armour", "orb", 1),
}


def still(act, talk="shut", seed=1, orb=46):
    kind, reach, grown = ACTS[act]
    f = pose_face("horned" if act == "orb" else act)
    return body(kind, seed) + head(seed + 20) + horns(seed + 20, grown) + face(f, seed + 40) + lips(f, talk, seed + 60) + arms(reach, seed + 80, orb=orb if act == "orb" else 0)
