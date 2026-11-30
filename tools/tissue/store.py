"""Store art in painted tissue: app icons and the itch cover. Same textures, tear and pictures as the game.
Writes: art/tissue/store/icon-512.png, icon-192.png, icon-maskable-512.png, itch-cover-630x500.png, feature-1024x500.png
(copy into icons/ and store/ when the art is approved).
usage: python3 tools/tissue/store.py"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tissue import Canvas, ART, ROOT

OUT = os.path.join(ART, 'store')
TTF_DISPLAY = os.environ.get('GI_TTF_DISPLAY', '/home/claude/caveatbrush.ttf')
TTF_BODY = os.environ.get('GI_TTF_BODY', '/home/claude/alegreya700.ttf')


def ttf(src_woff2, dst):
    if not os.path.exists(dst):
        from fontTools.ttLib import TTFont
        f = TTFont(src_woff2); f.flavor = None; f.save(dst)
    return dst


def text_mask(h, w, text, font, xy, anchor='la', rot=0.0):
    L = Image.new('L', (w, h), 0); d = ImageDraw.Draw(L)
    d.text(xy, text, font=font, fill=255, anchor=anchor)
    if rot: L = L.rotate(rot, resample=Image.BICUBIC, center=xy)
    return np.array(L) > 110


def paste_rgba(c, im, x, y):
    """composite an RGBA picture onto a Canvas."""
    a = np.array(im).astype(float) / 255
    h, w = a.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(c.w, x + w), min(c.h, y + h)
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
    k = sub[..., 3:4]
    c.img[y0:y1, x0:x1] = c.img[y0:y1, x0:x1] * (1 - k) + sub[..., :3] * k


def ug_head(size):
    head = Image.open(os.path.join(ART, 'pic', 'ug-head.png')).convert('RGBA')
    head = head.crop(head.getbbox())
    k = size / max(head.size)
    return head.resize((int(head.size[0] * k), int(head.size[1] * k)), Image.LANCZOS)


def icons():  # Ug's head is upscaled from pic/ug.png; re-render pictures larger for a final icon
    for name, S, safe in (('icon-512', 512, 0.86), ('icon-maskable-512', 512, 0.62)):
        c = Canvas(S, S, 'paper-ochre', 3, 0.7)
        m = np.zeros((S, S), bool); r = int(S * 0.39)
        yy, xx = np.mgrid[0:S, 0:S]; m = (xx - S / 2) ** 2 + (yy - S * 0.53) ** 2 < r * r
        c.piece(m, 'paper', amp=9, scale=7, seed=5)
        head = ug_head(int(S * safe * 0.92))
        paste_rgba(c, head, (S - head.size[0]) // 2, int(S * 0.53 - head.size[1] * 0.52))
        im = c.save(os.path.join(OUT, name + '.png'))
        if name == 'icon-512': im.resize((192, 192), Image.LANCZOS).save(os.path.join(OUT, 'icon-192.png'))


def cover(W, H, name):
    c = Canvas(H, W, 'board', 9, 0.8)
    valley = Image.open(os.path.join(ART, 'map', 'valley.webp')).convert('RGB')
    vw, vh = valley.size
    crop = valley.crop((int(vw * 0.16), int(vh * 0.12), int(vw * 0.86), int(vh * 0.86)))
    mw = int(W * (0.66 if W < 800 else 0.5)); mh = int(mw * crop.size[1] / crop.size[0])
    mapim = np.array(crop.resize((mw, mh), Image.LANCZOS)).astype(float) / 255
    # the map is a torn sheet laid on the board
    ox, oy = (int(W * 0.03), int(H - mh * 0.92)) if W < 800 else (int(W * 0.36), int(H * 0.04))
    I = 22   # tear inside the picture so the torn edge never shows empty paper
    m = np.zeros((H, W), bool); m[max(0, oy) + I:oy + mh - I, ox + I:ox + mw - I] = True
    full = c.img.copy(); full[max(0, oy):oy + mh, ox:ox + mw] = mapim[max(0, -oy):max(0, -oy) + min(mh, H - max(0, oy))]
    a = c.piece(m, 'paper', amp=8, scale=9, seed=11)
    c.img = c.img * (1 - a[..., None]) + full * a[..., None]
    # title: letters torn from red tissue
    fs = int(H * 0.2)
    f = ImageFont.truetype(TTF_DISPLAY, fs)
    tm = text_mask(H, W, 'Ug Goes', f, (int(W * 0.05), int(H * 0.03)), 'la', 3)
    c.piece(tm, 'paper-red', amp=1.8, scale=2.2, seed=21, rim=1.6, shadow=0.35)
    tm = text_mask(H, W, 'Marry', f, (int(W * 0.09), int(H * 0.03) + int(fs * 0.86)), 'la', 2)
    c.piece(tm, 'paper-red', amp=1.8, scale=2.2, seed=22, rim=1.6, shadow=0.35)
    # Ug on the right
    ug = Image.open(os.path.join(ART, 'pic', 'ug.png')).convert('RGBA')
    uh = int(H * 0.82); ug = ug.resize((int(ug.size[0] * uh / ug.size[1]), uh), Image.LANCZOS)
    paste_rgba(c, ug, int(W * 0.97 - ug.size[0]), int(H * 0.12))
    # one line, hand-lettered, no tagline formula
    f2 = ImageFont.truetype(TTF_DISPLAY, int(H * 0.07))
    tm = text_mask(H, W, 'win over all 16 tribes', f2, (int(W * 0.56), int(H * 0.1)) if W < 800 else (int(W * 0.06), int(H * 0.66)), 'la', -2)
    c.stroke(lambda d: None, (0, 0, 0), 0)  # noop keeps API uniform
    k = np.clip(np.array(Image.fromarray((tm * 255).astype(np.uint8)).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(0.6))) / 255, 0, 1)
    c.img = c.img * (1 - k[..., None]) + np.array((0.18, 0.13, 0.09)) * k[..., None]
    c.save(os.path.join(OUT, name + '.png'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    ttf(os.path.join(ROOT, 'fonts', 'caveat-brush-latin-400-normal.woff2'), TTF_DISPLAY)
    icons(); print('icons')
    cover(630, 500, 'itch-cover-630x500'); print('cover')
    cover(1024, 500, 'feature-1024x500'); print('feature')
