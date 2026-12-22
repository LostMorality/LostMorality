import math
import random

import icons
from build import LABELS, LOGIN, Card, measure, percent, star_label, warnings, wrap
from figure import Pen
from stage import FIRE, FPS, Show, flames, parse, percent as mark, strip

BIG, BODY, BOLD = "s", "c", "b"
LEFT, RIGHT = 40, 800


def sheet(o, height, th, dark=False):
    c = Card(o["_id"], 840, height, th)
    c.shared_defs = ""
    back, line = ("§void", "§bone") if dark else ("§panel", "§line")
    dice = random.Random(o["_id"])
    corners = [(4, 4), (836, 4), (836, height - 4), (4, height - 4)]
    path = []
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        path.append((ax + dice.uniform(-1.5, 1.5), ay + dice.uniform(-1.5, 1.5), 1))
        for t in (0.33, 0.67):
            path.append((ax + (bx - ax) * t + dice.uniform(-1.4, 1.4), ay + (by - ay) * t + dice.uniform(-1.4, 1.4)))
    pen = Pen(3, 0)
    pen.shape(path, back, 3, line)
    c.defs.append(f'<clipPath id="card"><rect x="5" y="5" width="830" height="{height - 10}"/></clipPath>')
    c.edge = f'<g transform="scale(.25)" stroke-linejoin="round">{pen.done()}</g>'
    c.add(c.edge)
    return c


def frame_again(c):
    c.add(c.edge.replace('fill="§void"', 'fill="none"').replace('fill="§panel"', 'fill="none"'))


def lines_of(c, x, y, text, font=BODY, size=21, fill="§text", width=None, lead=None):
    lead = lead or size * 1.36
    for line in wrap(text, font, size, width or RIGHT - x):
        c.text(x, y, line, font, size, fill, limit=RIGHT + 8)
        y += lead
    return y


def height_of(text, size, width, font=BODY, lead=None):
    return len(wrap(text, font, size, width)) * (lead or size * 1.36)


def slash(c, x, y, width, colour="§crimson", seed=1):
    pen = Pen(seed, 0)
    dice = random.Random(seed)
    top, low = [], []
    for i in range(9):
        t = i / 8
        top.append((x + width * t, y - 3.2 * math.sin(math.pi * min(1, t * 1.15 + 0.1)) - dice.uniform(0, 1.2)))
        low.append((x + width * t, y + 2.2 * math.sin(math.pi * min(1, t * 1.05 + 0.05)) + dice.uniform(0, 1.2)))
    pen.shape(top + low[::-1], colour, 0)
    c.add(f'<g transform="scale(.25)">{pen.done()}</g>')


def star(cx, cy, r):
    points = []
    for i in range(10):
        a = math.pi * (i / 5 - 0.5)
        k = r if i % 2 == 0 else r * 0.44
        points.append(f"{cx + k * math.cos(a):.1f} {cy + k * math.sin(a):.1f}")
    return "M" + "L".join(points) + "Z"


def split_rows(words, size, width):
    def wide(group):
        return measure(" ".join(w[0] for w in group), BIG, size)

    if wide(words) <= width:
        return [words]
    cuts = [i for i in range(1, len(words)) if wide(words[:i]) <= width and wide(words[i:]) <= width]
    if cuts:
        change = [i for i in cuts if words[i][1] != words[i - 1][1]]
        best = min(change or cuts, key=lambda i: max(wide(words[:i]), wide(words[i:])))
        return [words[:best], words[best:]]
    rows, row = [], []
    for word in words:
        if row and wide([*row, word]) > width:
            rows.append(row)
            row = []
        row.append(word)
    return [*rows, row]


def speech(c, show, x, base, size, width, lead):
    n, seconds = len(show.steps), show.seconds()
    glide = 8
    for i, line in enumerate(show.lines):
        rows = []
        for group in split_rows(line["words"], size, width):
            used = x
            rows.append([])
            for word in group:
                rows[-1].append((*word, used))
                used += measure(word[0] + " ", BIG, size)
        if len(rows) > 2:
            warnings.append(f"{c.id}: the line \"{' '.join(w[0] for w in line['words'])}\" needs {len(rows)} rows. Shorten it to fit 2.")
        for r, row in enumerate(rows):
            y = base + r * lead
            clip = f"say{r}"
            box = f'<clipPath id="{clip}"><rect x="{x - 4}" y="{y - size * 0.95:g}" width="{width + 30}" height="{size * 1.24:g}"/></clipPath>'
            if box not in c.defs:
                c.defs.append(box)
            c.add(f'<g clip-path="url(#{clip})">')
            for word, loud, at, wx in row:
                name = f"w{i}x{at}"
                hide = round(size * 1.3)
                begin, end = max(0, at - 2), min(n - 1, line["end"] - 4 + 2 * r)
                stop = min(n, end + 6)
                frames = [f"0%,{mark(begin, n)}{{transform:translateY({hide}px);animation-timing-function:cubic-bezier(.16,1.3,.4,1)}}"]
                if begin == 0:
                    frames = [f"0%{{transform:translateY({hide}px);animation-timing-function:cubic-bezier(.16,1.3,.4,1)}}"]
                frames.append(f"{mark(begin + glide, n)}{{transform:none}}")
                frames.append(f"{mark(end, n)}{{transform:none;animation-timing-function:cubic-bezier(.6,0,.9,.4)}}")
                frames.append(f"{mark(stop, n)}{'' if stop == n else ',100%'}{{transform:translateY(-{hide}px)}}")
                still = "none" if i == 0 else f"translateY({hide}px)"
                c.css.append(f"@keyframes {name}{{{''.join(frames)}}}.{name}{{transform:{still};animation:{name} {seconds:g}s linear infinite}}")
                c.add(f'<g class="{name}">')
                c.text(wx, y, word, BIG, size, "§crimson" if loud else "§bone")
                c.add("</g>")
            c.add("</g>")


def sparks(c, x0, x1, bottom, count=9):
    dice = random.Random(5)
    c.css.append("@keyframes up{0%{transform:none;opacity:0}8%{opacity:1}60%{opacity:1}100%{transform:translate(-34px,-330px) rotate(220deg);opacity:0}}.up{opacity:0;animation:up 4s linear infinite;transform-box:fill-box;transform-origin:center}")
    for i in range(count):
        x, r = dice.uniform(x0, x1), dice.uniform(2.2, 4.4)
        c.add(f'<path class="up" style="animation-delay:-{dice.uniform(0, 6):.2f}s;animation-duration:{dice.uniform(3.2, 5.8):.2f}s" d="M{x:.0f} {bottom - r:.1f}l{r:.1f} {r:.1f}l-{r:.1f} {r:.1f}l-{r:.1f}-{r:.1f}z" fill="§fire{dice.choice((3, 4))}"/>')


def motes(c, show, x, y):
    if show.burst is None:
        return
    n, seconds, dice = len(show.steps), show.seconds(), random.Random(12)
    for i in range(16):
        a = math.radians(dice.uniform(-115, 115))
        far, r = dice.uniform(190, 260), dice.uniform(3.6, 7)
        px, py = x + far * math.cos(a), y + far * 0.8 * math.sin(a)
        begin = show.burst - 74 + round(i * 3.1) + dice.randint(0, 5)
        end = min(show.burst - 4, begin + dice.randint(18, 28))
        c.css.append(
            f"@keyframes g{i}{{0%,{mark(begin, n)}{{transform:scale(0);animation-timing-function:ease-out}}{mark(begin + 6, n)}{{transform:none;animation-timing-function:cubic-bezier(.6,0,.9,.5)}}"
            f"{mark(end, n)},100%{{transform:translate({(x - 30 - px) * 0.8:.0f}px,{(y - 20 - py) * 0.8:.0f}px) scale(0)}}}}.g{i}{{transform:scale(0);transform-box:fill-box;transform-origin:center;animation:g{i} {seconds:g}s infinite}}"
        )
        c.add(f'<circle class="g{i}" cx="{px:.0f}" cy="{py:.0f}" r="{r:.1f}" fill="§fire{dice.choice((3, 4, 5))}"/>')
    for i in range(20):
        a = math.radians(-90 + dice.uniform(-105, 105))
        far, r = dice.uniform(150, 330), dice.uniform(3, 8)
        dx, dy = far * math.cos(a), far * 0.75 * math.sin(a)
        if dx < -190:
            dx = -dx
        begin, end = show.burst + dice.randint(0, 4), show.burst + dice.randint(44, 78)
        half = begin + round((end - begin) * 0.35)
        px, py = x + dx * 0.25, y + 120 + dy * 0.2
        spin = dice.randint(-300, 300)
        c.css.append(
            f"@keyframes k{i}{{0%,{mark(begin, n)}{{transform:scale(0);animation-timing-function:cubic-bezier(.1,.7,.4,1)}}{mark(half, n)}{{transform:translate({dx:.0f}px,{dy:.0f}px) rotate({spin}deg);animation-timing-function:cubic-bezier(.5,0,.9,.7)}}"
            f"{mark(end, n)},100%{{transform:translate({dx * 1.15:.0f}px,{dy + 170:.0f}px) rotate({spin * 2}deg) scale(0)}}}}.k{i}{{transform:scale(0);transform-box:fill-box;transform-origin:center;animation:k{i} {seconds:g}s infinite}}"
        )
        c.add(f'<path class="k{i}" d="M{px:.0f} {py:.0f}l{r:.1f} {-r * 0.7:.1f} {r * 0.8:.1f} {r:.1f} {-r * 1.1:.1f} {r * 0.6:.1f}z" fill="§{dice.choice(("fire3", "fire4", "fire5", "ember"))}"/>')


def hero(th, d, o):
    c = sheet(o, 440, th, True)
    c.weight = 2_400_000
    show = Show(o["script"])
    fire, him, shade, glow, css = show.layers("p", 0.8, 610, 226, (330, 0, 510, 440))
    c.css.append(css)
    c.defs.append('<radialGradient id="warm"><stop offset="0" stop-color="§fire3" stop-opacity=".42"/><stop offset=".5" stop-color="§fire2" stop-opacity=".26"/><stop offset="1" stop-color="§fire1" stop-opacity="0"/></radialGradient>')
    c.defs.append('<linearGradient id="veil"><stop offset="0" stop-color="§void"/><stop offset=".45" stop-color="§void" stop-opacity=".8"/><stop offset="1" stop-color="§void" stop-opacity="0"/></linearGradient>')
    c.add(f'<g clip-path="url(#card)"><ellipse class="po" cx="620" cy="250" rx="330" ry="300" fill="url(#warm)"/><g class="pz">{fire}</g><rect x="300" y="0" width="150" height="440" fill="url(#veil)"/><rect width="301" height="440" fill="§void"/><g class="pz">')
    sparks(c, 470, 800, 430)
    c.add(f"{him}</g>{shade}<g class=\"pz\">{glow}")
    motes(c, show, 610, 226)
    c.add("</g></g>")
    prefix, name = o.get("prefix", ""), o["name"]
    c.text(LEFT, 60, LOGIN, BOLD, 21, "§ash")
    size = 104
    while measure(prefix + name, BIG, size) > 345:
        size -= 2
    used = c.text(LEFT - 3, 158, prefix, BIG, size, "§crimson") if prefix else 0
    c.text(LEFT - 3 + used, 158, name, BIG, size, "§bone")
    c.text(LEFT, 196, o["sub"], BODY, 23, "§bone")
    slash(c, LEFT, 222, 150)
    speech(c, show, LEFT, 296, 54, 350, 60)
    c.text(LEFT, 408, o["aka"], BODY, 19, "§ash", limit=470)
    frame_again(c)
    said = " ".join(line["say"].replace("*", "") for line in o["script"] if line.get("say"))
    c.alt = [f"{prefix}{name} ({LOGIN}). {o['sub']} {said} {o['aka']}"]
    return c


def key(th, d, o):
    c = sheet(o, 112, th)
    c.w = 412
    c.span = (0, 412)
    c.parts.clear()
    pen = Pen(3, 0)
    pen.shape([(4, 5, 1), (140, 3), (280, 5), (408, 4, 1), (409, 60), (408, 108, 1), (270, 109), (130, 107), (3, 108, 1), (4, 50)], "§panel", 3, "§line")
    c.add(f'<g transform="scale(.25)" stroke-linejoin="round">{pen.done()}</g>')
    art, css = icons.pick(o["icon"], o["_id"])("k", 24, 18)
    c.add(art)
    c.css.append(css)
    c.text(126, 47, o["small"], BODY, 20, "§soft", limit=396)
    c.text(126, 86, o["big"], BIG, 38, "§text", limit=370)
    c.css.append("@keyframes go{0%,70%,100%{transform:none}80%{transform:translateX(7px)}88%{transform:translateX(-2px)}}.go{animation:go 3.4s ease-in-out infinite}")
    c.add('<path class="go" d="M370 60l14 13-14 13" transform-origin="0 0" fill="none" stroke="§crimson" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    c.alt = [f"{o['small']}: {o['big']}"]
    return c


def shelf_label(th, d, o):
    c = Card(o["_id"], 840, 74, th)
    c.shared_defs = ""
    w = c.text(420, 52, o["words"], BIG, 42, "§text", "middle")
    slash(c, 20, 38, 400 - w / 2 - 24, seed=4)
    slash(c, 420 + w / 2 + 24, 38, 400 - w / 2 - 24, seed=9)
    c.alt = [o["words"]]
    return c


def chips(c, x, y, labels, limit):
    for label in labels:
        w = measure(label, BOLD, 19) + 24
        if x + w > limit:
            continue
        c.add(f'<rect x="{x:g}" y="{y}" width="{w:.0f}" height="33" rx="4" fill="none" stroke="§line" stroke-width="2"/>')
        c.text(x + 12, y + 23, label, BOLD, 19, "§text")
        x += w + 9


def button(c, right, y, words, fill="§accent", ink="§panel"):
    w = measure(words, BOLD, 19) + 46
    x = right - w
    c.add(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="35" rx="4" fill="{fill}"/>')
    c.text(x + 13, y + 24, words, BOLD, 19, ink)
    c.add(f'<path d="M{right - 22:.0f} {y + 10}l7 7.5-7 7.5" fill="none" stroke="{ink}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>')
    return x


def work_order(th, d, o):
    tag_x, gap = 176, 16
    wide = RIGHT - tag_x
    rows = [(label, text) for label, text in o["rows"]]
    rows += [(LABELS["goes_back"], o["back"]), (LABELS["warning"], o["warning"])]
    heights = [height_of(text, 21, 620 - tag_x if i == 0 else wide, lead=28) for i, (_, text) in enumerate(rows)]
    heights[0] = max(heights[0], 56)
    top = 176
    total = top + sum(heights) + gap * len(rows) + 42
    c = sheet(o, round(total), th)
    size = o["name_size"]
    while measure(o["repo"], BIG, size) > 565:
        size -= 2
    c.text(LEFT - 2, 74, o["repo"], BIG, size, "§text", limit=630)
    chips(c, LEFT, 92, [f for f in o["fits"] if "unreleased" not in f] + star_label(d, o["repo"]), 636)
    if o.get("sketch"):
        art, css = icons.pick(o["sketch"], o["_id"])("i", 646, 28)
        c.add(art)
        c.css.append(css)
    if o.get("sketch_note"):
        c.text(722, 192, o["sketch_note"], BOLD, 19, "§accent", "middle", limit=828)
    y = top
    for i, ((label, text), tall) in enumerate(zip(rows, heights)):
        hot = label == LABELS["warning"]
        c.text(LEFT, y, label, BOLD, 19, "§accent" if hot else "§soft", limit=tag_x - 4)
        lines_of(c, tag_x, y, text, BODY, 21, "§text", 620 - tag_x if i == 0 else wide, 28)
        y += tall + gap
    button(c, RIGHT, total - 60, LABELS["get_it"])
    c.alt = [f"{o['repo']}. {' '.join(o['fits'])}."] + [f"{a}: {b}" for a, b in rows]
    return c


def drawer(th, d, o):
    c = sheet(o, 274, th)
    art, css = icons.drawer("d", 606, 40)
    c.add(art)
    c.css.append(css)
    c.text(LEFT - 2, 74, o["repo"], BIG, 54, "§text", limit=590)
    c.text(LEFT, 104, o["sub"], BODY, 21, "§soft")
    y = 140
    for text, weight in o["lines"]:
        c.text(LEFT, y, text, BOLD if weight == "bold" else BODY, 21, "§text", limit=590)
        y += 25
    c.text(588, 104, " ".join(o["scrawl"]), BOLD, 19, "§accent", "end")
    button(c, 588, 217, LABELS["get_it"])
    c.alt = [f"{o['repo']}. {o['sub']}."] + [text for text, _ in o["lines"]] + o["scrawl"]
    return c


def house_calls(th, d, o):
    jobs = d["_jobs"][: o["show"]]
    c = sheet(o, 118 + 66 * len(jobs), th)
    c.text(LEFT - 2, 66, o["title"], BIG, 46, "§text")
    c.text(RIGHT, 44, o["sub"], BODY, 20, "§soft", "end")
    c.text(RIGHT, 70, o["scrawl"], BOLD, 19, "§accent", "end")
    c.css.append("@keyframes hit{0%,2%{transform:scale(1.9);opacity:0}5%{transform:scale(.93);opacity:1}7%,100%{transform:none}}.hit{animation:hit 9s ease-in infinite;transform-box:fill-box;transform-origin:center}")
    y = 112
    for i, job in enumerate(jobs):
        title = o.get("names", {}).get(job["id"], job["title"])
        stamp = measure(o["stamp"], BIG, 25) + 24
        c.text(LEFT, y, job["repo"], BOLD, 20, "§soft", limit=RIGHT - stamp - 12)
        rows = wrap(title, BODY, 22, RIGHT - stamp - 12 - LEFT)
        c.text(LEFT, y + 28, rows[0] if len(rows) == 1 else rows[0] + "...", BODY, 22, "§text", limit=RIGHT)
        c.add(f'<g transform="rotate(-4 {RIGHT - stamp / 2:.0f} {y + 6})"><g class="hit" style="animation-delay:{i * 0.35:.2f}s"><rect x="{RIGHT - stamp:.0f}" y="{y - 12}" width="{stamp:.0f}" height="38" rx="3" fill="none" stroke="§accent" stroke-width="3"/>')
        c.text(RIGHT - stamp / 2, y + 16, o["stamp"], BIG, 25, "§accent", "middle")
        c.add("</g></g>")
        y += 66
    c.alt = [f"{o['title']}. {o['sub']} {o['scrawl']}"] + [f"{j['repo']}: {o.get('names', {}).get(j['id'], j['title'])}." for j in jobs]
    return c


def tick(c, x, y, label, on):
    c.add(f'<rect x="{x}" y="{y - 17}" width="20" height="20" rx="2" fill="none" stroke="§line" stroke-width="2.4"/>')
    if on:
        c.add(f'<path d="M{x + 3} {y - 8}l6 7 13-19" fill="none" stroke="§accent" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>')
    return x + 32 + c.text(x + 32, y, label, BODY, 21, "§text", limit=RIGHT)


def manual(th, d, o):
    unit = height_of(o["unit_text"], 21, RIGHT - LEFT, lead=28)
    boxes = [box for row in o["tools"] for box in row]
    c = sheet(o, round(350 + unit + 44 * len(o["reviews"]) + 56), th)
    c.text(LEFT - 2, 66, o["title"], BIG, 46, "§text")
    x = RIGHT - measure(o["question"], BOLD, 21) - sum(50 + measure(label, BODY, 21) for label, _ in o["answers"])
    x += c.text(x, 66, o["question"], BOLD, 21, "§text") + 18
    for label, on in o["answers"]:
        x = tick(c, round(x), 66, label, on) + 18
    y = 106
    c.text(LEFT, y, o["model"], BOLD, 20, "§accent")
    y = lines_of(c, LEFT, y + 34, o["unit_text"], lead=28)
    y += 26
    c.text(LEFT - 1, y, o["tools_title"], BIG, 32, "§text")
    c.text(LEFT, y + 32, o["tools_intro"], BODY, 21, "§text")
    x, y = LEFT, y + 66
    for label, on in boxes:
        if x + 32 + measure(label, BODY, 21) > RIGHT:
            x, y = LEFT, y + 34
        x = round(tick(c, x, y, label, on)) + 20
    y += 32
    c.text(LEFT, y, " ".join(o["tools_notes"]), BOLD, 20, "§accent")
    y += 48
    c.text(LEFT - 1, y, o["reviews_title"], BIG, 32, "§text")
    seconds = 11
    n = seconds * FPS
    c.alt = [o["title"], o["model"], o["question"], *(f"{a}: {'yes' if on else 'no'}." for a, on in o["answers"]), o["unit_text"], o["tools_intro"]]
    c.alt += [f"{a}: {'yes' if on else 'no'}." for a, on in boxes] + o["tools_notes"]
    y += 38
    for r, (subject, stars, comment) in enumerate(o["reviews"]):
        c.text(LEFT, y, subject, BOLD, 21, "§text", limit=292)
        start = 8 + r * 24
        for i in range(5):
            cx = 312 + i * 30
            c.add(f'<path d="{star(cx, y - 7, 12)}" fill="none" stroke="§soft" stroke-width="1.8" stroke-linejoin="round"/>')
            if i < stars:
                c.add(f'<path d="{star(cx, y - 7, 13)}" fill="§crimson"/>')
            elif i < 4:
                on, off = start + i * 2, start + 16 - i * 2
                name = f"s{r}{i}"
                c.css.append(f"@keyframes {name}{{0%{{opacity:0}}{mark(on, n)}{{opacity:1}}{mark(off, n)}{{opacity:0}}}}.{name}{{opacity:0;animation:{name} {seconds}s step-end infinite}}")
                c.add(f'<path class="{name}" d="{star(cx, y - 7, 13)}" fill="§crimson"/>')
        c.text(472, y, comment, BODY, 21, "§text", limit=RIGHT + 6)
        c.alt.append(f"{subject}: {stars} of 5 stars. {comment}")
        y += 44
    c.h = round(y - 6)
    c.parts[0] = sheet(o, c.h, th).parts[0]
    return c


def stock(th, d, o):
    c = sheet(o, 104 + 48 * len(o["bins"]), th)
    c.text(LEFT - 2, 66, o["title"], BIG, 46, "§text")
    c.text(RIGHT, 60, o["note"], BODY, 20, "§soft", "end")
    whole = sum(d["_sizes"].values())
    c.alt = [f"{o['title']}. {o['note']}"]
    y = 112
    c.css.append("@keyframes lap{0%{transform:none}100%{transform:translateX(-32px)}}.lap{animation:lap 1.3s steps(8) infinite}")
    for r, item in enumerate(o["bins"]):
        part = sum(d["_sizes"].get(lang, 0) for lang in item["languages"])
        share = part / whole if whole else 0
        note = " ".join(item["note"])
        c.text(LEFT, y, item["name"], BOLD, 21, "§text", limit=204)
        full = 250
        c.add(f'<rect x="206" y="{y - 20}" width="{full}" height="26" rx="3" fill="§faint"/>')
        w = max(8, full * share)
        c.defs.append(f'<clipPath id="b{r}"><rect x="206" y="{y - 24}" width="{w:.0f}" height="30"/></clipPath>')
        waves = "".join(f"q8-{9 if i % 2 else 5} 16 0" for i in range(20))
        c.add(f'<g clip-path="url(#b{r})"><g class="lap"><path d="M206 {y - 12}{waves}V{y + 6}H206z" fill="§crimson"/><path d="M198 {y - 3}{waves}V{y + 6}H198z" fill="§fire4"/></g></g>')
        c.add(f'<rect x="206" y="{y - 20}" width="{full}" height="26" rx="3" fill="none" stroke="§line" stroke-width="2.4"/>')
        c.text(470, y, percent(part, whole), BIG, 25, "§text")
        c.text(548, y, note, BODY, 20, "§soft", limit=RIGHT + 10)
        c.alt.append(f"{item['name']} {percent(part, whole)}. {note}")
        y += 48
    return c


def timecard(th, d, o):
    c = sheet(o, 344, th)
    c.text(LEFT - 2, 66, o["title"], BIG, 46, "§text")
    c.text(RIGHT, 44, o["filled"], BODY, 20, "§soft", "end")
    c.text(RIGHT, 70, o["machine"], BODY, 20, "§soft", "end")
    x = LEFT
    for label, value in o["columns"]:
        w = c.text(x, 126, value, BIG, 46, "§accent")
        x += w + 12
        x += c.text(x, 126, label, BODY, 21, "§text") + 34
    weeks = d["_weeks"]
    top = max((day["c"] for week in weeks for day in week), default=0)
    step = (RIGHT - LEFT) / 53
    y0 = 162
    c.css.append("@keyframes pass{0%{transform:translateX(-160px)}60%,100%{transform:translateX(860px)}}.pass{animation:pass 7s linear infinite}")
    c.defs.append('<linearGradient id="heat"><stop offset="0" stop-color="§fire4" stop-opacity="0"/><stop offset=".6" stop-color="§fire4"/><stop offset="1" stop-color="§fire4" stop-opacity="0"/></linearGradient>')
    dull, warm, hot, best = [], [], [], None
    for i, week in enumerate(weeks):
        for day in week:
            cx, cy = LEFT + step * (i + 0.5), y0 + step * day["w"] + 5
            if not day["c"]:
                dull.append(f"M{cx - 1.6:.1f} {cy:.1f}h3.2")
                continue
            heat = math.sqrt(day["c"] / top)
            r = 3 + 3.6 * heat
            shape = f"M{cx:.1f} {cy - r:.1f}l{r:.1f} {r:.1f}-{r:.1f} {r:.1f}-{r:.1f}-{r:.1f}z"
            (hot if heat > 0.55 else warm).append(shape)
            if day["c"] == top:
                best = (cx, cy)
    c.add(f'<path d="{"".join(dull)}" stroke="§faint" stroke-width="3.2" stroke-linecap="round"/><path d="{"".join(warm)}" fill="§fire2"/><path d="{"".join(hot)}" fill="§crimson"/>')
    c.defs.append(f'<clipPath id="lit"><path d="{"".join(warm + hot)}"/></clipPath>')
    c.add(f'<g clip-path="url(#lit)"><rect class="pass" x="0" y="{y0 - 10}" width="150" height="{step * 7 + 8:.0f}" fill="url(#heat)" transform="translate(-160)"/></g>')
    if best:
        art, css = strip("t", [(1, i) for i in range(12)], lambda k: flames(FIRE["ember"][k[0]][k[1]]), 1, 4000)
        c.css.append(css)
        c.add(f'<g transform="translate({best[0]:.1f} {best[1]:.1f}) scale(.3)">{art}</g>')
    c.text(LEFT, 312, o["legend"], BODY, 20, "§soft")
    c.alt = [f"{o['title']}. {o['name']}."] + [f"{label}: {value}." for label, value in o["columns"]] + [o["filled"], o["machine"]]
    return c


def closer(th, d, o):
    c = sheet(o, 330, th, True)
    c.weight = 500_000
    show = Show(o["script"], fire=False)
    _, him, shade, glow, css = show.layers("q", 0.62, 640, 168, (440, 0, 400, 330))
    c.css.append(css)
    c.add(f'<g clip-path="url(#card)">{him}{shade}{glow}</g>')
    c.text(LEFT - 2, 88, o["sign"], BIG, 72, "§bone")
    c.text(LEFT, 124, " ".join(o["scrawl"]), BOLD, 21, "§crimson")
    y = lines_of(c, LEFT, 178, o["note"], BOLD, 25, "§bone", 420, 33)
    lines_of(c, LEFT, y + 10, o["note_bold"], BODY, 21, "§ash", 410, 29)
    button(c, LEFT + measure(o["button"], BOLD, 19) + 46, 268, o["button"], "§crimson", "§bone")
    frame_again(c)
    c.alt = [f"{o['sign']}. {' '.join(o['scrawl'])} {o['note']} {o['note_bold']}"]
    return c


STYLES = {
    "hero": hero, "key": key, "shelf_label": shelf_label, "work_order": work_order, "drawer": drawer, "manual": manual,
    "stock": stock, "timecard": timecard, "closer": closer, "house_calls": house_calls,
}
