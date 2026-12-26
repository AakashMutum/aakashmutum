"""Draws the last year of contributions as a city seen from a window.

One building per week. The taller it is, the more contributions that week.
Each building has seven windows, one per day, lit when something happened.
Lightning hits the three busiest weeks.

GITHUB_TOKEN=... python skyline.py <user> <out.svg>
"""
import json
import math
import os
import random
import sys
import urllib.request

W, H = 440, 156
GROUND = 100
INK, NIGHT, DESK, SHADE = "#05040f", "#130e23", "#211a30", "#2e2442"
RUST, ORANGE, GOLD, CREAM = "#804840", "#f78c5c", "#fcc068", "#fff4b4"

FONT = {
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ..##. .#... #.... #####",
    "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    "a": ".... .... .##. ...# .### #..# .###",
    "b": "#... #... ###. #..# #..# #..# ###.",
    "c": ".... .... .### #... #... #... .###",
    "d": "...# ...# .### #..# #..# #..# .###",
    "e": ".... .... .##. #..# #### #... .###",
    "g": ".... .... .### #..# #..# .### ...# .##.",
    "h": "#... #... ###. #..# #..# #..# #..#",
    "i": "# . # # # # #",
    "k": "#... #... #..# #.#. ##.. #.#. #..#",
    "l": "# # # # # # #",
    "m": "..... ..... ##.#. #.#.# #.#.# #.#.# #.#.#",
    "n": ".... .... ###. #..# #..# #..# #..#",
    "o": ".... .... .##. #..# #..# #..# .##.",
    "r": "... ... #.# ##. #.. #.. #..",
    "s": ".... .... .### #... .##. ...# ###.",
    "t": ".#. .#. ### .#. .#. .#. .##",
    "u": ".... .... #..# #..# #..# #..# .###",
    "y": ".... .... #..# #..# #..# .### ...# .##.",
    " ": "...",
}

CAT = """
.#......#....
.##....##....
.########....
.########....
.########....
.########....
..######.....
...#####.....
..#######....
.#########...
.##########..
.###########.
############.
############.
############.
############.
############.
.###########.
"""

MUG = """
.########...
.##########.
.########..#
.########..#
.########..#
.##########.
.########...
..######....
"""


def fetch_days(user, token):
    query = """query($user: String!) { user(login: $user) { contributionsCollection {
      contributionCalendar { weeks { contributionDays { contributionCount } } } } } }"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"user": user}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        sys.exit(f"GitHub said: {reply['errors']}")
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[day["contributionCount"] for day in week["contributionDays"]] for week in calendar["weeks"]]


def streaks(days):
    longest = run = 0
    for count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # nothing yet today doesn't end the streak
    current = 0
    for count in reversed(days if days[-1] else days[:-1]):
        if not count:
            break
        current += 1
    return current, longest


def box(x, y, w, h, fill):
    return f'<path fill="{fill}" d="M{x} {y}h{w}v{h}h-{w}z"/>'


def sprite(rows, x, y, fill, size=1):
    d = ""
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            end = c
            while end < len(row) and row[end] == "#":
                end += 1
            if end > c:
                w = (end - c) * size
                d += f"M{x + c * size} {y + r * size}h{w}v{size}h-{w}z"
            c = end + 1
    return f'<path fill="{fill}" d="{d}"/>'


def text(words, x, y, fill, size=1):
    out = ""
    for letter in words:
        rows = FONT[letter].split()
        if letter != " ":
            out += sprite(rows, x, y, fill, size)
        x += (len(rows[0]) + 1) * size
    return out, x


def sky():
    out = box(0, 0, W, GROUND, "#1c1430")
    for y, fill in ((34, "#2c1d3a"), (54, "#432a40"), (72, "#603743"), (88, RUST)):
        out += box(0, y, W, GROUND - y, fill)
        out += f'<path stroke="{fill}" stroke-dasharray="1 1" d="M0 {y - 1.5}h{W}M1 {y - 3.5}h{W}"/>'
    return out


def rain():
    rng = random.Random(7)
    out = ""
    for group in range(3):
        d = "".join(f"M{rng.randrange(8, W - 8)}.5 {rng.randrange(-90, 90)}v3" for _ in range(26))
        out += f'<path class="rain r{group}" stroke="{CREAM}" stroke-opacity=".45" d="{d}"/>'
    return out


def building_height(week, best):
    return 14 + round(46 * math.sqrt(sum(week) / best))


def lightning(weeks):
    best = max(1, max(map(sum, weeks)))
    busiest = sorted(range(len(weeks)), key=lambda i: sum(weeks[i]), reverse=True)[:3]
    out = ""
    for strike, i in enumerate(busiest):
        if not sum(weeks[i]):
            break
        rng = random.Random(i * 1000 + sum(weeks[i]))
        # drawn upwards from the roof (the tallest one has a mast) to the clouds
        x, y = 11 + i * 8, GROUND - building_height(weeks[i], best) - (7 if strike == 0 else 0)
        lean = 1 if x < W / 2 else -1
        d = f"M{x} {y}"
        side = lean
        while y > 17:
            leg = min(rng.randint(6, 11), y - 17)
            # one long stroke of a zigzag, a pixel or two across for every two up
            for step in range(0, leg, 2):
                rise = min(2, leg - step)
                d += f"v-{rise}h{side * (2 if side == lean else 1)}"
            y -= leg
            side = -side
        out += f'<g class="bolt b{strike}">{box(0, 0, W, GROUND, "#fff4b430")}'
        out += f'<path fill="none" stroke="{CREAM}" stroke-width="1.5" d="{d}"/></g>'
    return out


def city(weeks):
    best = max(1, max(map(sum, weeks)))
    tallest = max(range(len(weeks)), key=lambda i: sum(weeks[i]))
    out = ""
    for i, week in enumerate(weeks):
        x = 8 + i * 8
        height = building_height(week, best)
        top = GROUND - height
        out += box(x, top, 7, height, NIGHT) + box(x + 7, top + 2, 1, height - 2, INK)
        if i == tallest:
            out += box(x + 3, top - 6, 1, 6, NIGHT)
            out += f'<path class="blink" fill="{ORANGE}" d="M{x + 3} {top - 7}h1v1h-1z"/>'
        for day, count in enumerate(week):
            fill = SHADE if not count else ORANGE if count < 5 else GOLD if count < 20 else CREAM
            out += box(x + 1 + day % 2 * 3, top + 2 + day // 2 * 3, 2, 2, fill)
    return out


def room():
    out = box(0, 0, 8, GROUND, INK) + box(W - 8, 0, 8, GROUND, INK)
    for y in range(0, 15, 3):
        out += box(8, y, W - 16, 2, CREAM) + box(8, y + 2, W - 16, 1, GOLD)
    out += box(8, 15, W - 16, 2, RUST)
    out += box(0, GROUND, W, 24, DESK) + box(0, GROUND, W, 1, SHADE)
    out += box(0, GROUND + 24, W, H - GROUND - 24, "#0d0919") + box(0, GROUND + 24, W, 1, ORANGE)

    x = W - 62
    out += f'<path class="tail" fill="none" stroke="{INK}" stroke-width="2" d="M{x + 11} 119h8v-3h3v-5h-2"/>'
    cat = CAT.split()
    out += sprite(cat, x + 1, 102, ORANGE) + sprite(cat, x, 102, INK)

    x = W - 100
    out += sprite(MUG.split(), x + 1, 110, ORANGE) + sprite(MUG.split(), x, 110, RUST)
    out += box(x + 1, 110, 8, 1, INK)
    out += f'<path class="steam" fill="none" stroke="{CREAM}" stroke-opacity=".5" d="M{x + 3}.5 107v-2h1v-3M{x + 6}.5 108v-3h1v-2"/>'

    cord = f'<path stroke="{CREAM}" d="M40.5 17v40"/>' + box(39, 57, 3, 1, GOLD) + box(39, 58, 3, 5, RUST) + box(38, 58, 1, 5, ORANGE)
    return out + f'<g class="cord">{cord}</g>'


def numbers(weeks):
    days = [count for week in weeks for count in week]
    current, longest = streaks(days)
    out = ""
    columns = ((14, sum(days), "contributions in the last year"), (206, current, "current streak"), (326, longest, "longest streak"))
    for x, value, label in columns:
        digits, end = text(str(value), x, 129, CREAM, 2)
        out += digits
        if x > 14:
            out += text("day" if value == 1 else "days", end + 2, 136, ORANGE)[0]
        out += text(label, x, 146, ORANGE)[0]
    return out, f"{sum(days)} contributions in the last year, {current} day streak, longest {longest} days"


STYLE = """
.rain{animation:fall 1.5s linear infinite}.r1{animation-duration:1.9s}.r2{animation-duration:2.4s}
.bolt{opacity:0;animation:b0 31s linear infinite}.b1{animation-name:b1}.b2{animation-name:b2}
.blink{animation:blink 2.4s steps(1) infinite}
.tail{animation:tail 3.6s steps(1) infinite}
.steam{animation:steam 3s steps(4) infinite}
.cord{transform-origin:40.5px 17px;animation:swing 5s ease-in-out infinite alternate}
@keyframes fall{from{transform:translateY(-10px)}to{transform:translateY(90px)}}
@keyframes b0{0%,13%{opacity:0}13.2%{opacity:1}13.7%{opacity:.35}14%{opacity:.9}15.4%,100%{opacity:0}}
@keyframes b1{0%,47%{opacity:0}47.2%{opacity:1}47.7%{opacity:.35}48%{opacity:.9}49.4%,100%{opacity:0}}
@keyframes b2{0%,71%{opacity:0}71.2%{opacity:1}71.7%{opacity:.35}72%{opacity:.9}73.4%,100%{opacity:0}}
@keyframes blink{50%{opacity:.15}}
@keyframes tail{70%{transform:translate(0,1px)}85%{transform:translate(1px,0)}}
@keyframes steam{from{opacity:1}to{transform:translateY(-3px);opacity:.1}}
@keyframes swing{from{transform:rotate(-1.5deg)}to{transform:rotate(1.5deg)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def draw(weeks):
    stats, summary = numbers(weeks)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 2}" height="{H * 2}" '
        f'shape-rendering="crispEdges" role="img"><title>{summary}</title><style>{STYLE}</style>'
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="4"/></clipPath><g clip-path="url(#c)">'
        f"{sky()}{lightning(weeks)}{rain()}{city(weeks)}{room()}{stats}</g></svg>\n"
    )


if __name__ == "__main__":
    user, path = sys.argv[1:]
    svg = draw(fetch_days(user, os.environ["GITHUB_TOKEN"]))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        file.write(svg)
