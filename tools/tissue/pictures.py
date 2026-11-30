"""Cut-tissue pictures for the UI: skill-path icons, Meat, Ug for the briefings. Same textures and tear as the map,
so everything shares one palette, one edge and one paper. Output: art/tissue/pic/*.png (RGBA).
usage: python3 tools/tissue/pictures.py"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tissue import ACanvas, ART

PIC = os.path.join(ART, 'pic')
S = 512
SKIN = (0.93, 0.80, 0.66)


def M(fn, size=S):
    L = Image.new('L', (size, size), 0); fn(ImageDraw.Draw(L)); return np.array(L) > 127


def capsule(d, x0, y0, x1, y1, w):
    d.line([(x0, y0), (x1, y1)], fill=255, width=int(w))
    for x, y in ((x0, y0), (x1, y1)): d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)


def rot(pts, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def hand(d, cx, cy, sc=1.0, a=0.0):
    pts = []
    d.ellipse([cx - 78 * sc, cy - 40 * sc, cx + 78 * sc, cy + 110 * sc], fill=255)
    for k, (dx, ln, ang) in enumerate(((-62, 105, -0.32), (-24, 140, -0.08), (14, 150, 0.04), (52, 128, 0.16), (95, 85, 0.85))):
        x0, y0 = cx + dx * sc, cy - 10 * sc + (40 * sc if k == 4 else 0)
        x1, y1 = x0 + math.sin(ang) * ln * sc, y0 - math.cos(ang) * ln * sc
        capsule(d, x0, y0, x1, y1, 34 * sc)


def save(c, name, size=192):
    c.save(os.path.join(PIC, name + '.png'), (size, size))


def legend():   # story by the fire: logs + three flames
    c = ACanvas(S, S, 11)
    c.piece(M(lambda d: d.polygon([(90, 400), (420, 470), (430, 440), (100, 365)], fill=255)), 'rock', amp=4, scale=4, seed=1, tint=(0.8, 0.7, 0.6))
    c.piece(M(lambda d: d.polygon([(80, 460), (410, 370), (420, 405), (95, 495)], fill=255)), 'rock', amp=4, scale=4, seed=2)
    c.piece(M(lambda d: d.polygon([(256, 40), (380, 260), (330, 400), (180, 400), (130, 260)], fill=255)), 'paper-red', amp=7, scale=5, seed=3)
    c.piece(M(lambda d: d.polygon([(250, 140), (330, 300), (300, 395), (205, 395), (175, 300)], fill=255)), 'paper-ochre', amp=6, scale=5, seed=4)
    c.piece(M(lambda d: d.polygon([(262, 245), (300, 330), (285, 392), (235, 392), (222, 330)], fill=255)), 'beach', amp=4, scale=4, seed=5)
    save(c, 'path-ideo')


def barter():   # woven basket with a shell
    c = ACanvas(S, S, 12)
    c.piece(M(lambda d: d.arc([130, 70, 382, 330], 180, 360, fill=255, width=26)), 'rock', amp=3, scale=3, seed=1)
    c.piece(M(lambda d: d.polygon([(70, 210), (442, 210), (390, 450), (122, 450)], fill=255)), 'sand', amp=5, scale=5, seed=2)
    for k in range(4):
        y = 250 + k * 50
        c.piece(M(lambda d, y=y: d.polygon([(80 + k * 10, y), (432 - k * 10, y), (428 - k * 11, y + 18), (84 + k * 11, y + 18)], fill=255)), 'paper-ochre', amp=2.5, scale=3, seed=10 + k, rim=1.2, shadow=0.2, tint=(0.82, 0.68, 0.5))
    c.piece(M(lambda d: d.ellipse([200, 140, 330, 230], fill=255)), 'snow', amp=3, scale=3, seed=20, tint=(1, 0.93, 0.88))
    save(c, 'path-eco')


def muscle():   # club with a binding
    c = ACanvas(S, S, 13)
    club = [(140, 470), (100, 430), (300, 150), (330, 70), (430, 60), (460, 150), (370, 230), (175, 490)]
    c.piece(M(lambda d: d.polygon(club, fill=255)), 'rock', amp=6, scale=5, seed=1, tint=(0.95, 0.85, 0.75))
    for k, (x, y, r) in enumerate(((360, 120, 22), (410, 160, 18), (395, 95, 15))):
        c.piece(M(lambda d, x=x, y=y, r=r: d.ellipse([x - r, y - r, x + r, y + r], fill=255)), 'paper-ink', amp=2, scale=2, seed=5 + k, rim=0, shadow=0.15)
    c.piece(M(lambda d: d.polygon([(170, 380), (210, 330), (240, 350), (200, 405)], fill=255)), 'paper-ochre', amp=2, scale=2, seed=9, rim=1.4)
    save(c, 'path-mil')


def drumstick(c, cx, cy, sc=1.0, a=-0.7, seed=0):
    def meat(d):
        pts = [(cx + x * sc, cy + y * sc) for x, y in ((-150, -30), (-100, -95), (0, -105), (90, -60), (120, 10), (70, 70), (-20, 85), (-120, 50))]
        d.polygon(rot(pts, cx, cy, a), fill=255)
    bx, by = rot([(cx + 205 * sc, cy + 60 * sc)], cx, cy, a)[0]
    jx, jy = rot([(cx + 80 * sc, cy + 25 * sc)], cx, cy, a)[0]
    c.piece(M(lambda d: (capsule(d, jx, jy, bx, by, 34 * sc), d.ellipse([bx - 20 * sc, by - 34 * sc, bx + 26 * sc, by + 10 * sc], fill=255), d.ellipse([bx - 30 * sc, by - 8 * sc, bx + 16 * sc, by + 34 * sc], fill=255))), 'snow', amp=3, scale=3, seed=seed + 1, tint=(1, 0.96, 0.9))
    c.piece(M(meat), 'paper-red', amp=6, scale=5, seed=seed + 2, tint=(0.86, 0.62, 0.5))
    c.piece(M(lambda d: d.polygon(rot([(cx - 70 * sc, cy - 60 * sc), (cx - 20 * sc, cy - 90 * sc), (cx + 30 * sc, cy - 70 * sc), (cx - 40 * sc, cy - 35 * sc)], cx, cy, a), fill=255)), 'paper-ochre', amp=3, scale=3, seed=seed + 3, rim=0, shadow=0, opacity=0.7)


def feasting():  # bowl with a drumstick
    c = ACanvas(S, S, 14)
    drumstick(c, 300, 200, 0.95, -0.5, 30)
    c.piece(M(lambda d: d.chord([60, 160, 452, 470], 0, 180, fill=255)), 'sand', amp=5, scale=5, seed=2, tint=(0.85, 0.7, 0.55))
    c.piece(M(lambda d: d.polygon([(70, 300), (442, 300), (436, 330), (76, 330)], fill=255)), 'paper-ochre', amp=2.5, scale=3, seed=3, rim=1.2)
    save(c, 'path-dip')


def meat():
    c = ACanvas(S, S, 15)
    drumstick(c, 220, 270, 1.25, -0.55, 50)
    save(c, 'meat', 128)


def footprint(d, cx, cy, a, sc=1.0):
    pts = rot([(cx - 40 * sc, cy - 70 * sc), (cx + 40 * sc, cy - 70 * sc), (cx + 46 * sc, cy + 40 * sc), (cx + 20 * sc, cy + 95 * sc), (cx - 26 * sc, cy + 95 * sc), (cx - 46 * sc, cy + 30 * sc)], cx, cy, a)
    d.polygon(pts, fill=255)
    for k, (dx, dy, r) in enumerate(((-44, -100, 17), (-14, -116, 18), (16, -112, 16), (40, -98, 14), (56, -78, 12))):
        x, y = rot([(cx + dx * sc, cy + dy * sc)], cx, cy, a)[0]
        d.ellipse([x - r * sc, y - r * sc, x + r * sc, y + r * sc], fill=255)


def wanderers():
    c = ACanvas(S, S, 16)
    c.piece(M(lambda d: footprint(d, 170, 330, -0.35, 1.05)), 'paper-ink', amp=4, scale=4, seed=1, tint=(1.4, 1.3, 1.2))
    c.piece(M(lambda d: footprint(d, 340, 190, -0.25, 1.05)), 'paper-ink', amp=4, scale=4, seed=2, tint=(1.4, 1.3, 1.2))
    save(c, 'path-faith')


def mischief():  # trickster mask: eye holes and a grin cut out
    c = ACanvas(S, S, 17)
    face = M(lambda d: d.ellipse([90, 60, 422, 470], fill=255))
    holes = M(lambda d: (d.polygon([(150, 210), (240, 190), (230, 250), (160, 255)], fill=255), d.polygon([(272, 190), (362, 210), (352, 255), (282, 250)], fill=255),
                         d.polygon([(150, 330), (200, 360), (256, 340), (312, 360), (362, 330), (330, 410), (256, 430), (182, 410)], fill=255)))
    c.piece(face & ~holes, 'paper-ochre', amp=5, scale=5, seed=1)
    c.piece(M(lambda d: d.polygon([(100, 150), (60, 40), (190, 100)], fill=255)), 'paper-red', amp=3, scale=3, seed=2)
    c.piece(M(lambda d: d.polygon([(412, 150), (452, 40), (322, 100)], fill=255)), 'paper-red', amp=3, scale=3, seed=3)
    save(c, 'path-covert')


def cave():
    c = ACanvas(S, S, 18)
    c.piece(M(lambda d: d.chord([30, 70, 482, 620], 180, 360, fill=255) or d.rectangle([30, 330, 482, 460], fill=255)), 'rock', amp=7, scale=6, seed=1)
    c.piece(M(lambda d: d.chord([150, 210, 362, 560], 180, 360, fill=255) or d.rectangle([150, 380, 362, 460], fill=255)), 'paper-ink', amp=4, scale=4, seed=2, rim=0, shadow=0.0)
    c.piece(M(lambda d: d.polygon([(256, 330), (285, 400), (256, 440), (228, 400)], fill=255)), 'paper-ochre', amp=2.5, scale=3, seed=3, rim=0, shadow=0)
    c.piece(M(lambda d: d.polygon([(30, 455), (482, 455), (470, 480), (40, 485)], fill=255)), 'grass', amp=3, scale=3, seed=4)
    save(c, 'path-under')


def wallpaint():   # red handprint on a rock slab
    c = ACanvas(S, S, 19)
    c.piece(M(lambda d: d.polygon([(60, 90), (450, 60), (480, 430), (40, 460)], fill=255)), 'rock', amp=6, scale=6, seed=1, tint=(1.12, 1.05, 0.98))
    c.piece(M(lambda d: hand(d, 250, 290, 1.05, 0)), 'paper-red', amp=3, scale=3, seed=2, rim=0, shadow=0.12)
    save(c, 'path-spin')


def guard():   # Big Cousins: two big figures
    c = ACanvas(S, S, 20)
    for k, (x, sc) in enumerate(((170, 1.0), (330, 1.1))):
        c.piece(M(lambda d, x=x, sc=sc: (d.ellipse([x - 55 * sc, 90 - 40 * sc, x + 55 * sc, 90 + 60 * sc], fill=255))), 'beach', amp=3, scale=3, seed=10 + k, tint=SKIN)
        c.piece(M(lambda d, x=x, sc=sc: d.polygon([(x - 95 * sc, 470), (x - 75 * sc, 180), (x + 75 * sc, 180), (x + 95 * sc, 470)], fill=255)), 'rock', amp=5, scale=4, seed=20 + k, tint=(1.0, 0.85, 0.7))
    save(c, 'guard')


def ug(name='ug', club=True, size=360, body=True, res=1):
    """Ug: stocky, round head, heavy brow, hide tunic with a ragged hem, a club. Gender left open.
    body=False draws the head only (app icon); res>1 draws on a bigger sheet for sharp large output."""
    W, H = 600, (760 if body else 345)
    c = ACanvas(H * res, W * res, 21, 0.6 * res)
    def m(fn):
        L = Image.new('L', (W, H), 0); fn(ImageDraw.Draw(L))
        if res != 1: L = L.resize((W * res, H * res), Image.BILINEAR)
        return np.array(L) > 127
    A = lambda v: v * res
    if body:
        c.piece(m(lambda d: (d.polygon([(220, 520), (280, 520), (275, 705), (215, 705)], fill=255), d.polygon([(320, 520), (380, 520), (385, 705), (325, 705)], fill=255))), 'beach', amp=A(4), scale=A(4), seed=1, tint=SKIN)
        c.piece(m(lambda d: (d.ellipse([180, 680, 290, 735], fill=255), d.ellipse([310, 680, 420, 735], fill=255))), 'rock', amp=A(3), scale=A(3), seed=2, tint=(0.8, 0.65, 0.5))
        c.piece(m(lambda d: (capsule(d, 165, 330, 120, 500, 62), capsule(d, 435, 330, 480, 470, 62))), 'beach', amp=A(4), scale=A(4), seed=3, tint=SKIN)
        hem = [(150, 560)] + [(150 + i * 30, 560 + (28 if i % 2 else -6)) for i in range(1, 11)] + [(450, 560)]
        c.piece(m(lambda d: d.polygon([(190, 300), (410, 300), (460, 560)] + hem[::-1][1:-1] + [(140, 560)], fill=255)), 'rock', amp=A(5), scale=A(5), seed=4, tint=(1.02, 0.86, 0.7))
        c.piece(m(lambda d: d.polygon([(190, 300), (300, 300), (360, 560), (300, 575), (250, 330)], fill=255)), 'sand', amp=A(3), scale=A(4), seed=5, tint=(0.75, 0.6, 0.45), rim=0, shadow=0.15, opacity=0.8)
    c.piece(m(lambda d: d.ellipse([175, 70, 425, 330], fill=255)), 'beach', amp=A(4), scale=A(5), seed=6, tint=SKIN, rim=2.2 * res)
    c.piece(m(lambda d: d.polygon([(170, 190), (175, 100), (220, 55), (300, 40), (380, 55), (430, 110), (430, 190), (400, 135), (360, 105), (300, 120), (240, 105), (200, 140)], fill=255)), 'paper-ink', amp=A(6), scale=A(4), seed=7, rim=2.2 * res)
    c.piece(m(lambda d: d.polygon([(205, 172), (395, 172), (385, 207), (215, 207)], fill=255)), 'beach', amp=A(3), scale=A(3), seed=8, tint=(0.72, 0.54, 0.42), rim=1.0 * res, shadow=0.3)
    c.piece(m(lambda d: (d.arc([228, 205, 278, 245], 200, 340, fill=255, width=9), d.arc([322, 205, 372, 245], 200, 340, fill=255, width=9))), 'paper-ink', amp=A(1), scale=A(2), seed=9, rim=0, shadow=0)
    c.piece(m(lambda d: d.ellipse([268, 222, 335, 272], fill=255)), 'beach', amp=A(2), scale=A(2), seed=10, tint=(0.86, 0.68, 0.55), rim=0.8 * res, shadow=0.25)
    c.piece(m(lambda d: d.arc([240, 245, 360, 300], 20, 160, fill=255, width=10)), 'paper-red', amp=A(1), scale=A(2), seed=11, rim=0, shadow=0, tint=(0.6, 0.35, 0.3))
    if body and club:
        c.piece(m(lambda d: d.polygon([(470, 470), (500, 455), (560, 230), (575, 150), (540, 130), (505, 160), (480, 230)], fill=255)), 'rock', amp=A(5), scale=A(4), seed=12, tint=(0.9, 0.78, 0.68))
        c.piece(m(lambda d: d.ellipse([455, 430, 515, 495], fill=255)), 'beach', amp=A(2), scale=A(2), seed=13, tint=SKIN)
    c.save(os.path.join(PIC, name + '.png'), (int(W * size / H), size))


def build():
    os.makedirs(PIC, exist_ok=True)
    for f in (legend, barter, muscle, feasting, meat, wanderers, mischief, cave, wallpaint, guard): f(); print(f.__name__)
    ug(); ug('ug-head', size=600, body=False, res=2); print('ug')


if __name__ == '__main__':
    build()
