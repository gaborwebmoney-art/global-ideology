"""Builds fonts/ug-glyphs.woff2: hand-cut, slightly wobbly versions of the unicode symbols the game uses as icons
(★ ☆ ✕ ✗ ✓ ▲ ▼ ▸ ▶ › ← → ⚠ ⓘ ● ○ ♫ ☰ ⋯). The theme puts this font first in every font stack with a unicode-range,
so all existing strings (HTML and JS) show cut-paper icons instead of system glyphs. Geometry only, made here.
usage: python3 tools/tissue/glyphs.py"""
import math, os, random
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
UPM = 1000
R = random.Random(7)


def wob(pts, amt=14, seed=None):
    r = random.Random(seed) if seed is not None else R
    return [(x + r.uniform(-amt, amt), y + r.uniform(-amt, amt)) for x, y in pts]


def area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


def orient(p, cw=True):
    # TrueType: outer contours clockwise (negative area in y-up), holes counter-clockwise
    a = area(p)
    return p if (a < 0) == cw else p[::-1]


def circle(cx, cy, r, n=28, amt=10, seed=1):
    rr = random.Random(seed)
    return [(cx + math.cos(t) * (r + rr.uniform(-amt, amt)), cy + math.sin(t) * (r + rr.uniform(-amt, amt)))
            for t in [i * 2 * math.pi / n for i in range(n)]]


def star(cx, cy, ro, ri, seed=3):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        r = ro if i % 2 == 0 else ri
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return wob(pts, 16, seed)


def stroke(p0, p1, w0, w1, seed=5, n=6):
    """brush stroke from p0 to p1, width w0 -> w1, with ragged sides"""
    rr = random.Random(seed)
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; px, py = -uy, ux
    left, right = [], []
    for i in range(n + 1):
        t = i / n; w = (w0 + (w1 - w0) * t) / 2
        cx, cy = x0 + dx * t, y0 + dy * t
        left.append((cx + px * (w + rr.uniform(-8, 8)), cy + py * (w + rr.uniform(-8, 8))))
        right.append((cx - px * (w + rr.uniform(-8, 8)), cy - py * (w + rr.uniform(-8, 8))))
    tip = (x1 + ux * 10, y1 + uy * 10); tail = (x0 - ux * 6, y0 - uy * 6)
    return [tail] + left + [tip] + right[::-1]


def poly(pts, seed=9, amt=12):
    return wob(pts, amt, seed)


B = 280  # baseline-ish centre y for icons (x-height middle ~ 350)
GL = {}
GL[0x2605] = (900, [star(450, 330, 400, 175, 3)])                                              # ★
GL[0x2606] = (900, [star(450, 330, 400, 175, 4), ('H', star(450, 330, 290, 120, 4))])  # ☆ (hole)
GL[0x2715] = (820, [stroke((110, 40), (720, 640), 150, 110, 11), stroke((120, 650), (700, 30), 140, 120, 12)])  # ✕
GL[0x2717] = GL[0x2715]
GL[0x2713] = (860, [stroke((90, 330), (330, 60), 140, 150, 21), stroke((300, 60), (790, 660), 150, 100, 22)])  # ✓
GL[0x25B2] = (820, [poly([(80, 40), (410, 660), (740, 40)], 31)])          # ▲
GL[0x25BC] = (820, [poly([(80, 640), (740, 640), (410, 20)], 32)])         # ▼
GL[0x25B8] = (620, [poly([(90, 110), (90, 590), (530, 350)], 33, 10)])     # ▸
GL[0x25B6] = (820, [poly([(80, 20), (80, 680), (740, 350)], 34)])          # ▶
GL[0x203A] = (520, [stroke((90, 620), (400, 350), 120, 110, 41), stroke((400, 350), (90, 80), 110, 120, 42)])   # ›
GL[0x2192] = (980, [stroke((60, 350), (700, 350), 110, 120, 51), poly([(600, 600), (920, 350), (600, 100)], 52)])  # →
GL[0x2190] = (980, [stroke((920, 350), (280, 350), 110, 120, 53), poly([(380, 600), (60, 350), (380, 100)], 54)])  # ←
warn_out = poly([(40, 0), (460, 760), (880, 0)], 61, 10)
warn_bar = ('H', poly([(410, 230), (510, 230), (490, 560), (430, 560)], 62, 6))
warn_dot = ('H', circle(460, 120, 55, 12, 6, 63))
GL[0x26A0] = (920, [warn_out, warn_bar, warn_dot])                          # ⚠
GL[0x24D8] = (900, [circle(450, 330, 410, 30, 12, 71), ('H', circle(450, 330, 320, 30, 10, 72)),
                    poly([(390, 80), (510, 80), (500, 430), (400, 430)], 73, 8), circle(450, 540, 62, 14, 6, 74)])  # ⓘ (i is outer-oriented so it fills inside the hole)
GL[0x25CF] = (760, [circle(380, 330, 300, 26, 16, 81)])                    # ●
GL[0x25CB] = (760, [circle(380, 330, 300, 26, 16, 82), ('H', circle(380, 330, 200, 26, 10, 83))])   # ○
GL[0x266B] = (900, [circle(230, 90, 120, 18, 10, 91), circle(650, 170, 120, 18, 10, 92),
                    stroke((330, 100), (330, 700), 70, 70, 93), stroke((750, 180), (750, 780), 70, 70, 94),
                    stroke((330, 690), (750, 770), 110, 110, 95)])           # ♫
GL[0x2630] = (900, [stroke((90, 600), (810, 610), 110, 100, 101), stroke((80, 350), (820, 340), 110, 110, 102),
                    stroke((100, 90), (800, 100), 100, 110, 103)])           # ☰
GL[0x22EF] = (1000, [circle(170, 300, 90, 14, 10, 111), circle(500, 300, 90, 14, 10, 112), circle(830, 300, 90, 14, 10, 113)])  # ⋯


def build():
    names = ['.notdef', 'space'] + ['u%04X' % cp for cp in GL]
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({0x20: 'space', **{cp: 'u%04X' % cp for cp in GL}})
    glyphs, metrics = {}, {}
    for n in ('.notdef', 'space'):
        glyphs[n] = TTGlyphPen(None).glyph(); metrics[n] = (500, 0)
    for cp, (adv, contours) in GL.items():
        pen = TTGlyphPen(None)
        first = True
        for c in contours:
            hole = isinstance(c, tuple) and c and c[0] == 'H'
            c = orient(c[1] if hole else c, cw=not hole)
            pts = [(int(round(x)), int(round(y))) for x, y in c]
            pen.moveTo(pts[0])
            for p in pts[1:]: pen.lineTo(p)
            pen.closePath()
        g = pen.glyph(); name = 'u%04X' % cp
        glyphs[name] = g; metrics[name] = (adv, 0)
    fb.setupGlyf(glyphs)
    for n, g in glyphs.items():
        if hasattr(g, 'recalcBounds'): g.recalcBounds(fb.font['glyf'])
    fb.setupHorizontalMetrics({n: (metrics[n][0], getattr(glyphs[n], 'xMin', 0) or 0) for n in names})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({'familyName': 'UgGlyphs', 'styleName': 'Regular'})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=900, usWinDescent=250)
    fb.setupPost()
    out = os.path.join(ROOT, 'fonts', 'ug-glyphs.woff2')
    fb.font.flavor = 'woff2'; fb.font.save(out)
    print(out, os.path.getsize(out))
    rng = ','.join('U+%04X' % cp for cp in GL)
    print('unicode-range:', rng)
    return rng


if __name__ == '__main__':
    # normalise orientation: contours not explicitly made holes become clockwise outers
    for cp, (adv, cs) in list(GL.items()):
        fixed = []
        for c in cs:
            fixed.append(c)
        GL[cp] = (adv, fixed)
    build()
