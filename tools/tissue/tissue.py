"""Painted-tissue art pipeline (v41). One place that turns textures into every tissue asset of the game.

Textures: art/tissue/tex/<role>.png (512 px, tileable). Each comes from art/tissue/scans/<role>.(png|jpg|jpeg|webp)
if that scan exists (a photo of real painted tissue/paper), else from a procedural placeholder.
Scans: photograph flat in daylight, fill the frame, any size >= 800 px. The script crops the centre square,
makes it tileable and keeps its colours.

usage:
  python3 tools/tissue/tissue.py textures      # (re)build art/tissue/tex from scans or placeholders
  python3 tools/tissue/tissue.py ui            # panels, buttons, meter strips, page ground -> art/tissue/ui
  python3 tools/tissue/tissue.py map-world     # tissue background for the current world map (terrain/terrain.json)
  python3 tools/tissue/tissue.py map-valley    # map 1 'Valley and Bay' prototype (needs art/tissue/valley.npz)
  python3 tools/tissue/tissue.py all
"""
import os, sys, glob, json, re, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, binary_dilation

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ART = os.path.join(ROOT, 'art', 'tissue')
TEX, SCANS, UI, MAP = (os.path.join(ART, d) for d in ('tex', 'scans', 'ui', 'map'))
N = 512

# role: (main colour, second paint colour, streak 'h'|'v'|'d', strength)
ROLES = {
    'board':       ('#f2ede1', '#e8e0cf', 'd', 0.05),   # bristol board page ground
    'paper':       ('#fbf8f0', '#efe8d8', 'h', 0.06),   # cream tissue (panels, labels)
    'paper-ochre': ('#e9b55c', '#d9973f', 'h', 0.12),
    'paper-red':   ('#d3482f', '#b8362a', 'v', 0.12),
    'paper-blue':  ('#7fb0d4', '#5f93c2', 'h', 0.12),
    'paper-ink':   ('#3a2c22', '#2a1f19', 'd', 0.10),
    'grass':       ('#a3b04e', '#c2bd5c', 'd', 0.14),
    'meadow':      ('#c9c66e', '#d8cf72', 'h', 0.12),
    'sage':        ('#a6bd78', '#93ae68', 'v', 0.12),
    'forest':      ('#3d6a3c', '#2b5233', 'v', 0.16),
    'sand':        ('#df9a3e', '#e9ae55', 'h', 0.14),
    'beach':       ('#efd08a', '#e6c272', 'h', 0.10),
    'rock':        ('#8f6f66', '#7a5e55', 'v', 0.15),
    'snow':        ('#f4f6f2', '#dbe6ee', 'h', 0.06),
    'sea':         ('#3d63a6', '#35579a', 'h', 0.16),
    'shallow':     ('#79a9cf', '#8cb7d6', 'h', 0.12),
}


def hexrgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def tnoise(n, sx, sy, seed):
    """tileable gaussian-filtered noise, std 1. sx/sy = correlation length in px."""
    r = np.random.default_rng(seed)
    F = np.fft.fft2(r.standard_normal((n, n)))
    k = np.fft.fftfreq(n)
    ky, kx = np.meshgrid(k, k, indexing='ij')
    f = np.real(np.fft.ifft2(F * np.exp(-2 * math.pi ** 2 * ((kx * sx) ** 2 + (ky * sy) ** 2))))
    return (f - f.mean()) / (f.std() + 1e-9)


def procedural(role, seed):
    """placeholder painted tissue: wet base wash + a few hundred dry-brush strokes, drawn with wrap so it tiles."""
    from PIL import Image as _I, ImageDraw as _D
    c1, c2, d, amp = ROLES[role]
    a, b = hexrgb(c1), hexrgb(c2)
    r = np.random.default_rng(seed)
    blot = tnoise(N, 60, 60, seed + 2)[..., None]
    base = np.clip((a * 0.7 + b * 0.3) * (1 + amp * 0.5 * blot), 0, 1)
    im = _I.fromarray((base * 255).astype(np.uint8)).convert('RGBA')
    ang0 = {'h': 0.0, 'v': math.pi / 2, 'd': None}[d]
    nstroke = int(110 + amp * 520)
    for k in range(nstroke):
        lay = _I.new('RGBA', (N, N), (0, 0, 0, 0)); dr = _D.Draw(lay)
        ang = (ang0 if ang0 is not None else r.uniform(0, math.pi)) + r.normal(0, 0.28)
        L = r.uniform(70, 240); W = r.uniform(10, 34)
        cx, cy = r.uniform(0, N), r.uniform(0, N)
        col = a * (1 - (t := r.uniform(0, 1))) + b * t
        col = np.clip(col * r.uniform(1 - amp * 2.0, 1 + amp * 1.4), 0, 1)
        al = r.uniform(0.28, 0.62)
        ux, uy = math.cos(ang), math.sin(ang); px, py = -uy, ux
        nb = max(4, int(W / 1.6))
        for j in range(nb):
            off = (j / (nb - 1) - 0.5) * W
            s0 = r.uniform(0, 0.25) * L; s1 = L * r.uniform(0.7, 1.0)
            cj = np.clip(col * r.uniform(0.88, 1.10), 0, 1)
            rgba = tuple(int(v * 255) for v in cj) + (int(255 * al * r.uniform(0.5, 1.0)),)
            w = int(r.integers(1, 3))
            for ox in (-N, 0, N):
                for oy in (-N, 0, N):
                    x0 = cx + ox + px * off + ux * (s0 - L / 2); y0 = cy + oy + py * off + uy * (s0 - L / 2)
                    x1 = cx + ox + px * off + ux * (s1 - L / 2); y1 = cy + oy + py * off + uy * (s1 - L / 2)
                    if max(x0, x1) < -4 or min(x0, x1) > N + 4 or max(y0, y1) < -4 or min(y0, y1) > N + 4: continue
                    dr.line([(x0, y0), (x1, y1)], fill=rgba, width=w)
        im = _I.alpha_composite(im, lay)
    arr = np.array(im.convert('RGB')).astype(float) / 255
    # tissue fibres + fine grain
    fib = tnoise(N, 0.7, 0.7, seed + 9)
    arr = np.clip(arr * (1 + 0.025 * fib[..., None]), 0, 1)
    return (arr * 255).astype(np.uint8)


def tileable(im):
    """cross-fade with a half-offset copy so the tile wraps."""
    a = im.astype(float); n = a.shape[0]
    b = np.roll(np.roll(a, n // 2, 0), n // 2, 1)
    t = np.linspace(0, 1, n)
    w = np.minimum(t, 1 - t) * 2
    m = np.minimum.outer(w, w)[..., None]
    m = np.clip(m * 3, 0, 1)
    return (a * m + b * (1 - m)).astype(np.uint8)


def build_textures():
    os.makedirs(TEX, exist_ok=True); os.makedirs(SCANS, exist_ok=True)
    rep = []
    for i, role in enumerate(ROLES):
        scan = [p for p in glob.glob(os.path.join(SCANS, role + '.*')) if p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
        if scan:
            im = Image.open(scan[0]).convert('RGB'); w, h = im.size; s = min(w, h)
            im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((N, N), Image.LANCZOS)
            arr = tileable(np.array(im)); src = 'scan ' + os.path.basename(scan[0])
        else:
            arr = procedural(role, 11 + i * 7); src = 'procedural'
        Image.fromarray(arr).save(os.path.join(TEX, role + '.png'), optimize=True)
        rep.append(f'{role}: {src}')
    open(os.path.join(TEX, 'SOURCES.txt'), 'w').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


_tc = {}
def tex(role):
    if role not in _tc:
        p = os.path.join(TEX, role + '.png')
        if not os.path.exists(p): build_textures()
        _tc[role] = np.array(Image.open(p).convert('RGB')).astype(float) / 255
    return _tc[role]


def tiled(role, h, w, scale=1.0, ox=0, oy=0):
    t = tex(role)
    if scale != 1.0:
        n = int(N * scale); t = np.array(Image.fromarray((t * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS)).astype(float) / 255
    n = t.shape[0]
    reps = (h // n + 2, w // n + 2)
    big = np.tile(t, (reps[0], reps[1], 1))
    return big[oy % n: oy % n + h, ox % n: ox % n + w]


# ---------------------------------------------------------------- compositing
class Canvas:
    def __init__(self, h, w, ground='board', seed=1, tex_scale=1.0):
        self.h, self.w = h, w
        self.img = tiled(ground, h, w, tex_scale).copy()
        self.rng = np.random.default_rng(seed)
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.ts = tex_scale

    def field(self, scale, seed):
        r = np.random.default_rng(seed)
        f = gaussian_filter(r.standard_normal((self.h, self.w)), scale)
        return f / (f.std() + 1e-9)

    def tear(self, mask, amp=5.0, scale=6.0, seed=0):
        dx = self.field(scale, seed) * amp; dy = self.field(scale, seed + 1) * amp
        m = map_coordinates(mask.astype(float), [self.yy + dy, self.xx + dx], order=1, mode='nearest')
        fine = self.field(1.2, seed + 2) * 0.12
        return np.clip((m + fine - 0.5) * 2.5 + 0.5, 0, 1) * (m > 0.02)

    def _over(self, rgb, a):
        a = a[..., None]
        self.img = self.img * (1 - a) + rgb * a

    def piece(self, mask, role, amp=5.0, scale=6.0, rim=2.2, shadow=0.32, seed=0, tex_off=None, opacity=1.0,
              multiply=False, rimcol=(0.985, 0.975, 0.95), tint=None, flat=None):
        """lay a torn tissue piece cut to mask. flat=(r,g,b) paints a solid colour instead of a texture."""
        a = self.tear(mask, amp, scale, seed)
        if rim > 0:
            d = distance_transform_edt(a < 0.5)
            rn = rim * (1 + 0.45 * self.field(2.0, seed + 5))
            ra = np.clip(rn - d + 0.5, 0, 1) * (a < 0.98)
            ra = np.maximum(ra, a)
            fib = np.clip(0.75 + 0.35 * self.field(0.7, seed + 6), 0, 1)
            ra_vis = np.clip(ra - a, 0, 1) * fib
        else:
            ra = a; ra_vis = np.zeros_like(a)
        if shadow > 0:
            g = gaussian_filter(ra, 2.2); sh = np.zeros_like(g); sh[3:, 2:] = g[:-3, :-2]
            self._over(np.zeros(self.img.shape) + np.array((0.17, 0.12, 0.08)), np.clip(shadow * sh * opacity, 0, 1))
        if rim > 0:
            self._over(np.zeros(self.img.shape) + np.array(rimcol), ra_vis * opacity)
        if flat is not None:
            t = np.zeros(self.img.shape) + np.array(flat)
        else:
            ox, oy = tex_off if tex_off else (int(self.rng.integers(0, N)), int(self.rng.integers(0, N)))
            t = tiled(role, self.h, self.w, self.ts, ox, oy)
        if tint is not None: t = t * np.array(tint)
        if multiply: t = self.img * t
        self._over(t, a * opacity)
        return a

    def stroke(self, draw_fn, col, width_alpha=1.0, seed=0, crayon=True):
        """crayon line: draw_fn(ImageDraw) draws white on black at canvas size."""
        L = Image.new('L', (self.w, self.h), 0); draw_fn(ImageDraw.Draw(L))
        a = np.array(L).astype(float) / 255
        a = gaussian_filter(a, 0.6)
        if crayon: a *= np.clip(0.55 + 0.7 * self.field(0.6, seed), 0, 1)
        a *= width_alpha
        self.img = self.img * (1 - a[..., None]) + np.array(col) * a[..., None]

    def save(self, path, q=82):
        im = Image.fromarray((np.clip(self.img, 0, 1) * 255).astype(np.uint8))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if path.endswith('.webp'): im.save(path, quality=q, method=6)
        else: im.save(path, optimize=True)
        return im


class ACanvas(Canvas):
    """transparent canvas (premultiplied over). save() writes RGBA PNG."""
    def __init__(self, h, w, seed=1, tex_scale=0.5):
        Canvas.__init__(self, h, w, 'paper', seed, tex_scale)
        self.img = np.zeros((h, w, 3)); self.alpha = np.zeros((h, w))

    def _over(self, rgb, a):
        a3 = a[..., None]
        self.img = rgb * a3 + self.img * (1 - a3)          # premultiplied colour
        self.alpha = a + self.alpha * (1 - a)

    def save(self, path, size=None):
        al = np.clip(self.alpha, 0, 1)
        rgb = np.where(al[..., None] > 1e-4, self.img / np.maximum(al, 1e-4)[..., None], 0)
        im = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), al]) * 255).astype(np.uint8), 'RGBA')
        if size: im = im.resize(size, Image.LANCZOS)
        os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path, optimize=True)
        return im


def alpha_piece(w, h, role, pad=14, amp=4.0, seed=0, rim=2.0, shadow=0.35, tex_scale=0.6):
    """a torn tissue piece on transparent ground (for UI 9-slices). returns RGBA Image."""
    c = Canvas(h, w, 'paper', seed, tex_scale)
    c.img[:] = 0
    m = np.zeros((h, w), bool); m[pad:h - pad, pad:w - pad] = True
    a = c.tear(m, amp, 5.0, seed)
    d = distance_transform_edt(a < 0.5)
    ra = np.maximum(np.clip(rim * (1 + 0.45 * c.field(2.0, seed + 5)) - d + 0.5, 0, 1), a)
    fib = np.clip(0.75 + 0.35 * c.field(0.7, seed + 6), 0, 1)
    sh = np.roll(np.roll(gaussian_filter(ra, 2.0), 3, 0), 2, 1) * shadow
    t = tiled(role, h, w, tex_scale, seed * 37, seed * 53)
    rimc = np.array((0.985, 0.975, 0.95))
    rgb = t * a[..., None] + rimc * ((ra - a) * fib)[..., None]
    alpha = np.clip(a + (ra - a) * fib, 0, 1)
    out_a = alpha + sh * (1 - alpha)
    rgb = np.where(out_a[..., None] > 0, rgb / np.maximum(out_a, 1e-6)[..., None] * 1.0, 0)
    rgb = rgb * (alpha / np.maximum(out_a, 1e-6))[..., None] + np.array((0.17, 0.12, 0.08)) * (sh * (1 - alpha) / np.maximum(out_a, 1e-6))[..., None]
    arr = np.dstack([np.clip(rgb, 0, 1), np.clip(out_a, 0, 1)])
    return Image.fromarray((arr * 255).astype(np.uint8), 'RGBA')


def build_ui():
    os.makedirs(UI, exist_ok=True)
    # 9-slice panels: 240x240, slice 40 (CSS border-image-slice:40 fill; border-image-repeat: round)
    for i, role in enumerate(('paper', 'paper-ochre', 'paper-red', 'paper-blue', 'paper-ink', 'snow', 'sand')):
        alpha_piece(240, 240, role, pad=12, amp=3.2, seed=3 + i).save(os.path.join(UI, f'panel-{role}.png'), optimize=True)
    # buttons: wider torn chips, slice 22
    for i, role in enumerate(('paper', 'paper-red', 'paper-ochre', 'paper-blue', 'paper-ink')):
        alpha_piece(160, 72, role, pad=8, amp=2.2, seed=40 + i, rim=1.6, shadow=0.3).save(os.path.join(UI, f'btn-{role}.png'), optimize=True)
    # meter strips (fills): long torn strips
    for i, role in enumerate(('paper-ochre', 'paper-red', 'paper-blue', 'grass', 'rock')):
        alpha_piece(480, 40, role, pad=6, amp=2.0, seed=60 + i, rim=1.2, shadow=0.0).save(os.path.join(UI, f'strip-{role}.png'), optimize=True)
    # page ground tile + panel texture tiles for CSS backgrounds
    for role in ('board', 'paper', 'paper-ochre', 'paper-blue', 'paper-red', 'paper-ink', 'sea'):
        Image.open(os.path.join(TEX, role + '.png')).convert('RGB').save(os.path.join(UI, f'tile-{role}.webp'), quality=80)
    print('ui ok')


# ---------------------------------------------------------------- maps
def parse_path(d, sx=1.0, sy=1.0):
    polys = []
    for sub in re.split(r'(?=M)', d):
        nums = re.findall(r'-?\d+(?:\.\d+)?', sub)
        if len(nums) >= 6:
            pts = [(float(nums[k]) * sx, float(nums[k + 1]) * sy) for k in range(0, len(nums) - 1, 2)]
            polys.append(pts)
    return polys


def raster(polys, h, w):
    L = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(L)
    for p in polys:
        if len(p) > 2: dr.polygon(p, fill=255)
    return np.array(L) > 127


def waves(c, sea_mask, n, seed, col=(0.92, 0.95, 0.97)):
    r = np.random.default_rng(seed); pts = []
    ys, xs = np.nonzero(sea_mask[::9, ::9])
    idx = r.permutation(len(xs))[:n]
    def fn(dr):
        for k in idx:
            x, y = xs[k] * 9, ys[k] * 9; w = r.uniform(12, 22) * c.w / 2048
            seg = [(x + t * w, y + math.sin(t * math.pi * 2) * 3.2 * c.w / 2048) for t in np.linspace(0, 1, 9)]
            dr.line(seg, fill=255, width=max(2, int(3 * c.w / 2048)), joint='curve')
    c.stroke(fn, col, 0.8, seed)


PAD = 160   # map units of extra sea around the 1024x596 map; the game draws the picture at -PAD,-PAD


def shift(polys, dx, dy): return [[(x + dx, y + dy) for x, y in p] for p in polys]


def map_world():
    T = json.load(open(os.path.join(ROOT, 'terrain', 'terrain.json')))
    s = 2.0; W, H = int((T['w'] + 2 * PAD) * s), int((T['h'] + 2 * PAD) * s)
    land = np.zeros((H, W), bool); terr = {}
    for k, d in T['territories'].items():
        m = raster(shift(parse_path(d, s, s), PAD * s, PAD * s), H, W); terr[k] = m; land |= m
    c = Canvas(H, W, 'sea', 5, 1.0)
    sea_d = distance_transform_edt(~land)
    waves(c, sea_d > 40, 260, 3)
    c.piece(sea_d < 26, 'shallow', amp=9, scale=10, seed=10)
    c.piece(land, 'grass', amp=4, scale=5, seed=20)
    for k, (role, sc, th, op) in enumerate((('meadow', 40, 0.4, .5), ('sage', 55, 0.55, .45))):
        f = gaussian_filter(np.random.default_rng(30 + k).standard_normal((H, W)), sc); f /= f.std()
        c.piece((f > th) & land, role, amp=6, scale=6, seed=31 + k, opacity=op, multiply=False, rim=0, shadow=0)
    out = os.path.join(MAP, 'world.webp'); im = c.save(out, 80); print(out, os.path.getsize(out))
    return im


def map_valley(out_name='valley.webp'):
    """map 1 from the v41 generator data (art/tissue/valley.npz: land, biome, lab, rivers, trees, peaks, dunes)."""
    Z = np.load(os.path.join(ART, 'valley.npz'), allow_pickle=True)
    B0 = Z['biome'].copy(); h0, w0 = B0.shape
    LAND0 = Z['land'].copy()
    # the generator left a 1-6 px sea/beach rim on the frame; overwrite it with the next inner row so mirrored land has no seam
    E = 6
    for arr in (B0, LAND0):
        arr[:E, :] = arr[E:E + 1, :]; arr[-E:, :] = arr[-E - 1:-E, :]; arr[:, :E] = arr[:, E:E + 1]; arr[:, -E:] = arr[:, -E - 1:-E]
    CW, CH = 2048, 1192; sx, sy = CW / w0, CH / h0; O = 2 * PAD
    W, H = CW + 2 * O, CH + 2 * O
    # land that touches the frame continues past it (mirrored), then breaks off in a ragged coast
    def padm(m): return np.pad(m, ((O, O), (O, O)), mode='reflect')
    def up(m): return padm(np.array(Image.fromarray((m * 255).astype(np.uint8)).resize((CW, CH), Image.BILINEAR)) > 127)
    B = padm(np.array(Image.fromarray(B0.astype(np.uint8)).resize((CW, CH), Image.NEAREST)))
    core = np.zeros((H, W), bool); core[O:O + CH, O:O + CW] = True
    rr = np.random.default_rng(77); nz = gaussian_filter(rr.standard_normal((H, W)), 28); nz /= nz.std()
    keep = core | (distance_transform_edt(~core) < 70 + 55 * nz)
    land = up(LAND0 & (B0 != 7)) & keep
    B = np.where(keep, B, 0)
    c = Canvas(H, W, 'sea', 7, 1.0)
    sea_d = distance_transform_edt(~land)
    waves(c, sea_d > 50, 240, 4)
    c.piece(sea_d < 34, 'shallow', amp=10, scale=10, seed=10)
    c.piece(land, 'grass', amp=4, scale=5, seed=20)
    grass = land & ~np.isin(B, [2, 3, 4, 5, 6])
    for k, (role, sc, th, op) in enumerate((('meadow', 60, 0.45, .5), ('sage', 70, 0.6, .45))):
        f = gaussian_filter(np.random.default_rng(40 + k).standard_normal((H, W)), sc); f /= f.std()
        c.piece((f > th) & grass, role, amp=6, scale=6, seed=41 + k, opacity=op, multiply=False, rim=0, shadow=0)
    sm = lambda m, r=4: gaussian_filter(m.astype(float), r) > 0.5
    for b, role in ((6, 'beach'), (3, 'sand'), (2, 'forest'), (5, 'rock'), (4, 'snow')):
        m = sm(B == b)
        if b == 6: m &= sea_d < 40          # no beach lines along the old frame edge
        if m.any(): c.piece(m, role, amp=5, scale=6, seed=50 + b)
    # lake
    lake = sm(B == 7)
    if lake.any(): c.piece(lake, 'shallow', amp=5, scale=6, seed=58)
    r = np.random.default_rng(9)
    # rivers: torn blue ribbons
    rv = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(rv)
    for line in Z['rivers']:
        dr.line([(x * sx + O, y * sy + O) for x, y in line], fill=255, width=14, joint='curve')
    c.piece(np.array(rv) > 127, 'shallow', amp=2.5, scale=3, seed=60, rim=1.6)
    # dunes
    du = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(du)
    for x, y in Z['dunes']:
        X, Y = x * sx + O, y * sy + O; w = r.uniform(30, 46)
        dr.chord([X - w, Y - 16, X + w, Y + 22], 200, 340, fill=255)
    c.piece(np.array(du) > 127, 'paper-ochre', amp=2, scale=3, seed=61, rim=1.4, tint=(0.88, 0.7, 0.5))
    # forest canopy: overlapping torn blobs in 4 batches
    fm = np.zeros((h0, w0), bool); fm[:] = B0 == 2
    from scipy.ndimage import binary_erosion
    fm = binary_erosion(fm, iterations=4); pts = []
    for y in range(0, h0, 13):
        for x in range((y // 13) % 2 * 7, w0, 14):
            if fm[y, x]: pts.append((x + r.uniform(-4, 4), y + r.uniform(-4, 4)))
    tints = [(0.75, 0.85, 0.75), (1.0, 1.0, 1.0), (0.62, 0.72, 0.66), (1.15, 1.1, 0.9)]
    for g in range(4):
        L = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(L)
        for k, (x, y) in enumerate(pts):
            if k % 4 != g: continue
            X, Y = x * sx + O, y * sy + O; rr = r.uniform(15, 21)
            dr.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=255)
        c.piece(np.array(L) > 127, 'forest', amp=2.5, scale=3, seed=70 + g, rim=0, shadow=0.35, tint=tints[g])
    # mountains: torn triangles with snow caps, back to front
    for x, y, hgt in sorted(Z['peaks'], key=lambda p: p[1]):
        X, Y = x * sx + O, y * sy + O; w = (40 + hgt * 32); ht = (44 + hgt * 52)
        L = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(L)
        dr.polygon([(X - w / 2, Y), (X + r.uniform(-5, 5), Y - ht), (X + w / 2, Y)], fill=255)
        c.piece(np.array(L) > 127, 'rock', amp=2.2, scale=3, seed=int(x * 7 + y), rim=1.6, tint=tuple(r.uniform(0.85, 1.08, 3)))
        if hgt > 0.7 or B0[int(min(y, h0 - 1)), int(x)] == 4:
            L = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(L)
            dr.polygon([(X - w * 0.2, Y - ht * 0.6), (X, Y - ht), (X + w * 0.2, Y - ht * 0.6)], fill=255)
            c.piece(np.array(L) > 127, 'snow', amp=1.6, scale=2.5, seed=int(x * 3 + y), rim=1.2, shadow=0.2)
    out = os.path.join(MAP, out_name); im = c.save(out, 80); print(out, os.path.getsize(out))
    return im


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd in ('textures', 'all'): build_textures()
    if cmd in ('ui', 'all'): build_ui()
    if cmd in ('map-world', 'all'): map_world()
    if cmd in ('map-valley', 'all') and os.path.exists(os.path.join(ART, 'valley.npz')): map_valley()
