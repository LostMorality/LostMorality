import json
import math
import re
from pathlib import Path

import figure
from figure import GRAIN

FIRE = json.loads(Path(__file__).with_name("fire.json").read_text(encoding="utf-8"))
FPS = 24
WIDE = 9000
FLAMES = ("§fire1", "§fire2", "§fire3", "§fire4")
LOW, FULL, HIGH = 1, 5, 8
EASE = (-0.07, 0.16, 0.5, 0.84, 1.09, 1.04)
VOWELS = {"a": "wide", "i": "wide", "e": "clench", "y": "clench", "o": "small", "u": "small"}


def flames(cel):
    return "".join(f'<path d="{d}" fill="{colour}"/>' for d, colour in zip(cel, FLAMES) if d)


def percent(i, n):
    return f"{100 * i / n:.3f}".rstrip("0").rstrip(".") + "%"


def track(name, values, seconds):
    n = len(values)
    frames = [f"{percent(i, n)}{{{v}}}" for i, v in enumerate(values) if i == 0 or v != values[i - 1]]
    return f"@keyframes {name}{{{''.join(frames)}}}.{name}{{animation:{name} {seconds:g}s step-end infinite}}"


def strip(name, keys, draw, seconds=None, wide=WIDE):
    order = {}
    for key in keys:
        order.setdefault(key, len(order))
    cels = "".join(f'<g transform="translate({i * wide})">{draw(key)}</g>' if i else f"<g>{draw(key)}</g>" for key, i in order.items())
    if len(order) == 1:
        return cels, ""
    moves = [f"transform:translate({-order[key] * wide}px)" if order[key] else "transform:none" for key in keys]
    return f'<g class="{name}">{cels}</g>', track(name, moves, seconds or len(keys) / FPS)


def smooth(name, values, seconds, form):
    n = len(values)
    keep = [0]
    for i in range(1, n):
        last = keep[-1]
        if i == n - 1 or any(abs(values[last][j] + (values[i + 1][j] - values[last][j]) * (k - last) / (i + 1 - last) - values[k][j]) > 0.0016 for j in range(len(values[i])) for k in range(last + 1, i + 1)):
            keep.append(i)
    frames = [f"{percent(i, n)}{{{form(values[i])}}}" for i in keep] + [f"100%{{{form(values[0])}}}"]
    return f"@keyframes {name}{{{''.join(frames)}}}.{name}{{animation:{name} {seconds:g}s linear infinite}}"


def beats(word):
    bare = re.sub(r"[^a-z]", "", word.lower())
    found = [m.group(0)[0] for m in re.finditer(r"[aeiouy]+", re.sub(r"(?<=[^aeiou])e(d?)$", r"\1", bare))]
    return found or ["e"]


def talk(word, act, loud):
    out = []
    for vowel in beats(word):
        open_mouth = VOWELS[vowel]
        if act in ("smirk", "orb") and open_mouth == "wide":
            open_mouth = "grin"
        if act == "roar" and loud:
            open_mouth = "yell"
        out += [open_mouth, open_mouth, "clench" if open_mouth != "clench" else "small"]
    if re.search(r"[bmp][^a-z]*$", word.lower()):
        out.append("shut")
    pause = 5 if word.endswith((".", "?", "!")) else 4 if word.endswith(",") else 0
    return out + ["shut"] * pause


def parse(say):
    words, loud = [], False
    for bit in re.split(r"(\*)", say):
        if bit == "*":
            loud = not loud
        else:
            words += [(w, loud) for w in bit.split()]
    return words


class Show:
    def __init__(self, script, fire=True, start="dark"):
        self.fire = fire
        self.steps = []
        self.lines = []
        self.burst = None
        for line in script:
            if line.get("act") not in figure.ACTS and line.get("act") != "dark":
                raise SystemExit(f'script: act "{line.get("act")}" doesn\'t exist. Choose from: {", ".join(dict.fromkeys([*figure.ACTS, "dark"]))}')
        visible = [line["act"] for line in script if line["act"] != "dark"]
        if not visible:
            raise SystemExit('script: add at least one line with an act other than "dark".')
        first = script[0]["act"]
        self.now = {"act": first if first != "dark" else visible[-1], "level": FULL if fire else None, "shade": 0.0, "orb": 0, "talk": "shut", "blink": 0, "lift": 0, "nod": 0, "zoom": 1.0, "warm": 1.0 if fire else 0.0, "crack": 0.0}
        if first == "dark":
            self.now |= {"shade": 1.0, "level": None, "warm": 0.0}
        self.opening = dict(self.now)
        for i, line in enumerate(script):
            self.play(line, script[(i + 1) % len(script)])
        self.close()

    def put(self, count=1, **changes):
        extra = {k: changes.pop(k) for k in ("blend", "own", "ring") if k in changes}
        self.now |= changes
        for _ in range(count):
            self.steps.append(dict(self.now, blend=extra.get("blend"), own=extra.get("own"), ring=extra.get("ring")))

    def hold(self, count=1, **changes):
        self.put(2 * count, **changes)

    def shift(self, act, frames=EASE):
        old = self.now["act"]
        if old == act:
            return
        for t in frames:
            self.put(act=old, blend=(act, t))
        self.now["act"] = act

    def enter(self, act):
        old = figure.ACTS[self.now["act"]][0]
        if act == "dark":
            if self.now["shade"] < 1:
                sizes = [s for s in (43, 38, 32, 26, 20, 14, 9, 5, 2, 0) if s < self.now["orb"]] or [0]
                shades = [0.04, 0.1, 0.18, 0.28, 0.4, 0.52, 0.64, 0.76, 0.86, 0.94, 0.98, 1.0]
                for i, shade in enumerate(shades):
                    self.now["orb"] = sizes[min(i, len(sizes) - 1)]
                    if self.now["level"] is not None and i % 2:
                        self.now["level"] = max(0, self.now["level"] - 1) if i < 11 else None
                    self.put(2, shade=shade, warm=1 - shade)
                self.now["level"] = None
            return
        new = figure.ACTS[act][0]
        if self.now["shade"] >= 1:
            self.now["act"] = act
            if act == "orb":
                for i, size in enumerate((2, 4, 6, 9, 12, 15, 19, 23, 27, 31, 36, 41, 45, 48, 50, 49, 47, 46)):
                    self.put(2, orb=size, shade=max(0.0, round(1 - (i / 15) ** 1.6, 3)))
                return
            self.light()
            return
        if old == "robe" and new == "armour":
            self.transform()
        if act == "orb":
            self.shift("orb")
            for size in (3, 6, 10, 15, 21, 27, 33, 39, 44, 48, 51, 51, 49, 47, 46):
                self.put(1, orb=size)
            return
        self.now["orb"] = 0
        self.shift(act)

    def light(self):
        for i in range(12):
            self.put(2, level=self.level(min(FULL, i // 2)), shade=round((1 - (i + 1) / 12) ** 1.3, 3), warm=(i + 1) / 12 if self.fire else 0.0)

    def transform(self):
        level = self.level
        start = self.now["level"] or FULL
        down = [0, 0.2, 0.5, 0.8, 1.0, 1.06, 1.02, 1.0]
        for i, t in enumerate(down):
            self.put(2, blend=("brood", t), nod=round(26 * t), lift=round(5 * t), level=level(max(LOW, start - i // 2)), shade=round(0.5 * min(1, t), 2), warm=1 - 0.85 * min(1, t), zoom=1 + 0.035 * min(1, t))
        self.now["act"] = "brood"
        self.put(10, level=level(0), zoom=1.04)
        for i in range(11):
            t = i / 10
            self.put(2, own={"face": ("brood", None, 0), "arms": ("rest", "clench", t * t * (3 - 2 * t))}, crack=round(0.3 * t, 3), lift=5 + i % 2, zoom=1.04 + 0.03 * t)
        fists = {"arms": ("clench", None, 0)}
        for t in (0.2, 0.55, 0.85, 1.06, 1.0):
            self.put(2, own={**fists, "face": ("brood", "stare", t)}, nod=round(26 - 16 * t), lift=5, crack=round(0.3 + 0.1 * t, 3), shade=round(0.5 - 0.08 * t, 3))
        self.now["act"] = "stare"
        rise = 25
        for i in range(rise):
            t = i / (rise - 1)
            shiver = (0, 1, 0, -1)[i // 1 % 4] * (1 + t * 1.4)
            self.put(2, own={**fists, "face": ("stare", "shout", 0.06 * (i // 6)), "horns": 0.02 * (max(0, i - 4) // 4)}, talk="shut" if t < 0.3 else "clench",
                     nod=round(10 - 4 * t + shiver * 0.6), lift=round(5 + 3 * t + shiver * 0.5), crack=round(0.4 + 0.6 * t, 3),
                     level=level(round(4 * t)), shade=round(0.42 - 0.24 * t, 3), warm=0.15 + 0.5 * t, zoom=1.07 + 0.09 * t * t)
        for i, t in enumerate((0.3, 0.7, 1.0, 1.05)):
            self.put(2, own={**fists, "face": ("stare", "brood", t * 0.8), "horns": 0.1}, talk="clench", nod=round(6 + 16 * t), lift=round(8 + 8 * t), level=level(3 - i // 2), shade=0.2, zoom=1.16 + 0.012 * i)
        self.put(3, own={**fists, "face": ("stare", "brood", 0.8), "horns": 0.1}, nod=22, lift=17)
        self.burst = len(self.steps)
        span = 26
        for i in range(span):
            t = (i + 1) / span
            out = 1 - (1 - t) ** 2.6
            grown = 0.1 + 1.0 * min(1, out * 1.02) if i < 17 else (1.09, 1.075, 1.055, 1.035, 1.02, 1.01, 1.005, 1.0, 1.0)[i - 17]
            face = ("stare", "shout", (0.35, 0.75, 1.0)[i]) if i < 3 else ("shout", "roar", (0, 0.03, 0.08, 0.16, 0.27, 0.4, 0.55, 0.7, 0.84, 0.95, 1.04, 1.08, 1.06, 1.03, 1.0)[min(14, i - 3)])
            self.put(1, own={"face": face, "arms": ("clench", "power", min(1.06, -0.08 + 1.2 * t * 1.3) if i < 22 else 1.0), "horns": round(grown, 3), "body": round(min(1, (i + 1) / 24), 3)}, ring=i if i < 14 else None,
                     talk="wide" if i < 2 else "yell", nod=round(22 - 40 * min(1, (i + 1) / 5)) if i < 5 else round(-18 + 6 * (i - 5) / 20), lift=round(17 - 31 * min(1, (i + 1) / 5)) if i < 5 else round(-14 + 5 * (i - 5) / 20),
                     crack=1.0, level=level(min(HIGH, 3 + i)), shade=max(0.0, round(0.2 - 0.07 * i, 2)), warm=1.0, zoom=1.2 - 0.05 * min(1, (i + 1) / 6))
        self.now["act"] = "roar"
        for i in range(16):
            self.put(2, nod=-12 + round(1.2 * (i % 2)), lift=-9 + (i % 2), crack=round(1 - i / 15, 3), zoom=1.15 - 0.012 * i / 15)
        for i in range(10):
            t = (i + 1) / 10
            ease = t * t * (3 - 2 * t)
            self.put(2, nod=round(-12 + 12 * ease), lift=round(-9 + 9 * ease), level=level(HIGH - round(2 * ease)), talk="wide" if i < 2 else "small" if i < 4 else "clench", crack=0.0, zoom=1.138 - 0.05 * ease)
        for beat in range(2):
            for i in range(9):
                self.put(2, lift=round(-5 * math.sin(math.pi * i / 9)), nod=round(-2 * math.sin(math.pi * i / 9)), talk="small" if 1 < i < 5 else "clench", zoom=1.088 - 0.088 * ((beat * 9 + i + 1) / 18) ** 0.8)

    def level(self, value):
        return value if self.fire else None

    def play(self, line, after):
        act = line["act"]
        self.enter(act)
        if line.get("say") and self.lines:
            self.put(max(0, self.lines[-1]["end"] + 8 - len(self.steps)))
        words = []
        begin = len(self.steps)
        if line.get("say"):
            for word, loud in parse(line["say"]):
                at = len(self.steps)
                for i, shape in enumerate(talk(word, self.now["act"], loud)):
                    dip = (3, 5, 4, 3, 1, 0)
                    self.put(1, talk=shape, lift=dip[2 * i] if loud and i < 3 else 0, nod=2 * dip[2 * i] if loud and i < 3 else 0)
                    self.put(1, lift=dip[2 * i + 1] if loud and i < 3 else 0, nod=2 * dip[2 * i + 1] if loud and i < 3 else 0)
                words.append((word, loud, at))
        self.hold(1, talk="shut", lift=0, nod=0)
        rest = int(line.get("hold", 9 if act != "dark" else 7))
        if act == "dark":
            self.hold(rest)
            self.hold(2, blink=1)
            self.hold(5, blink=0)
            self.hold(4, blink=1)
            if after["act"] != "dark":
                self.now["act"] = after["act"]
            self.hold(6, blink=0)
        else:
            if act == "roar":
                self.hold(rest + 3, talk="clench")
            else:
                self.hold(rest // 2)
                self.hold(2, blink=1)
                self.hold(rest - rest // 2, blink=0)
        if words:
            self.lines.append({"words": words, "begin": begin, "end": len(self.steps) - 1})

    def close(self):
        if self.opening["shade"] < 1 and self.now["shade"] >= 1:
            self.light()
        elif self.opening["act"] != self.now["act"]:
            self.shift(self.opening["act"])
        self.hold(3, **{k: v for k, v in self.opening.items()})

    def seconds(self):
        return len(self.steps) / FPS

    def layers(self, tag, scale, x, y, box):
        n = len(self.steps)
        seconds = self.seconds()
        css = []
        breaths = max(1, round(n / 52))

        def boil(i):
            return i // 6 % 3

        def form(step, i, part="face"):
            own = step["own"]
            if own and part in own:
                return (*own[part], 0)
            blend = step["blend"]
            return (step["act"], *(blend or (None, 0)), 0 if blend else boil(i))

        def body_key(step, i):
            own = step["own"]
            if own and "body" in own:
                return ("burn", i % 3, own["body"])
            return (figure.ACTS[step["act"]][0], boil(i), None)

        def horn_key(step, i):
            own = step["own"]
            if own and "horns" in own:
                return (round(own["horns"], 3), 0)
            grown = figure.ACTS[step["act"]][2]
            return (grown, boil(i) if grown else 0)

        def named(act):
            return "horned" if act == "orb" else act

        def posed(a, b, t):
            return figure.pose_face(named(a), named(b) if b and named(a) != named(b) else None, t)

        def arm_key(step, i):
            own = step["own"]
            if own and "arms" in own:
                a, b, t = own["arms"]
                return (a, b, round(t, 3), 0, 0 if b else boil(i))
            a, b, t, seed = form(step, i, None)
            ra, rb = figure.ACTS[a][1], figure.ACTS[b][1] if b else None
            if ra == rb or not b:
                return (ra, None, 0, step["orb"], 0 if ra == "rest" else boil(i))
            return (ra, rb, t, step["orb"], 0)

        def lips_key(step, i):
            a, b, t, seed = form(step, i)
            return (a, b, t, step["talk"], 0 if b or step["talk"] != "shut" else boil(i))

        rows = list(enumerate(self.steps))
        parts = {
            "b": ([body_key(s, i) for i, s in rows], lambda k: figure.body(k[0], 10 + k[1], k[2])),
            "h": ([boil(i) for i, s in rows], lambda k: figure.head(30 + k)),
            "u": ([horn_key(s, i) for i, s in rows], lambda k: figure.horns(30 + k[1], k[0])),
            "c": ([(round(s["crack"] * 16) / 16, i // 4 % 2) if s["crack"] else None for i, s in rows], lambda k: k and figure.cracks(k[0], 130 + k[1])),
            "g": ([(round(s["crack"] * 16) / 16, i // 4 % 2) if s["crack"] and s["shade"] else None for i, s in rows], lambda k: k and figure.cracks(k[0], 130 + k[1])),
            "f": ([(*form(s, i), s["blink"]) for i, s in rows], lambda k: figure.face(posed(*k[:3]), 50 + k[3], k[4])),
            "m": ([lips_key(s, i) for i, s in rows], lambda k: figure.lips(posed(*k[:3]), k[3], 70 + k[4])),
            "a": ([arm_key(s, i) for i, s in rows], lambda k: figure.arms(k[0], 90 + k[4], k[1], k[2], k[3])),
            "e": ([(*form(s, i), s["blink"]) if s["shade"] > 0 else None for i, s in rows], lambda k: k and not k[4] and figure.glare(posed(*k[:3]), 50 + k[3])),
            "w": ([s["ring"] for s in self.steps], lambda k: None if k is None else figure.blast(k)),
        }
        drawn = {}
        for name, (keys, draw) in parts.items():
            drawn[name], rule = strip(tag + name, keys, lambda k, d=draw: d(k) or "", seconds)
            css.append(rule)
        lift = [s["lift"] + round(1.6 * math.sin(2 * math.pi * breaths * (i // 2 * 2) / n) * (0 if s["own"] else 1)) for i, s in rows]
        css.append(track(tag + "l", [f"transform:translateY({v * GRAIN}px)" for v in lift], seconds))
        css.append(track(tag + "n", [f"transform:translateY({s['nod'] * GRAIN}px)" for s in self.steps], seconds))
        css.append(smooth(tag + "z", [(s["zoom"],) for s in self.steps], seconds, lambda v: f"transform:scale({v[0]:.4g})"))
        css.append(smooth(tag + "o", [(s["warm"],) for s in self.steps], seconds, lambda v: f"opacity:{v[0]:.3g}"))
        css.append(f".{tag}z{{transform-box:view-box;transform-origin:{x - 60 * scale:g}px {y + 10 * scale:g}px}}")
        fire = ""
        if any(s["level"] is not None for s in self.steps):
            spin = 16
            keys = [None if s["level"] is None else (s["level"], i // 2 % spin) for i, s in rows]
            fire, rule = strip(tag + "r", keys, lambda k: "" if k is None else flames(FIRE["him"][k[0]][k[1]]), seconds, 2400)
            css.append(rule)
        shade = ""
        if any(s["shade"] for s in self.steps):
            css.append(track(tag + "s", [f"opacity:{s['shade']:g}" for s in self.steps], seconds))
            bx, by, bw, bh = box
            shade = f'<rect class="{tag}s" x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="§void" opacity="{self.steps[0]["shade"]:g}"/>'
        place = f"translate({x} {y})"
        lines = f'<g transform="{place} scale({scale / GRAIN:g})" stroke-linejoin="round" stroke-linecap="round">'
        nod = f'<g class="{tag}n">'
        him = (
            f'{lines}{drawn["b"]}<g class="{tag}l">{drawn["h"]}{drawn["c"]}{drawn["u"]}{nod}{drawn["f"]}{drawn["m"]}</g></g>{drawn["a"]}</g>'
        )
        glow = f'{lines}<g class="{tag}l">{drawn["g"]}{nod}{drawn["e"]}</g></g></g>'
        back = (f'<g transform="{place} scale({scale:g})">{fire}</g>' if fire else "") + f'{lines}{drawn["w"]}</g>'
        return back, him, shade, glow, "".join(css)
