"""Vector drawing pieces for the white-winemaking Reel: grapes, steel tanks, barrels, glasses, thermometers, particles.
Everything draws onto a float32 frame (H x W x 3) with the reel_lib primitives and is a pure function of time."""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from reel_lib import fill_poly, round_rect, stroke_path

STEEL_DARK, STEEL_MID, STEEL_LIGHT = (62, 72, 82), (132, 146, 158), (214, 224, 232)
JUICE, JUICE_DEEP, WINE_PALE, WINE_GOLD = (238, 226, 148), (214, 178, 84), (226, 232, 150), (232, 190, 84)
GRAPE, GRAPE_HI = (176, 200, 104), (232, 244, 170)
OAK, OAK_DARK, OAK_OLD = (186, 116, 52), (92, 52, 22), (126, 98, 70)
LEES_COL = (166, 128, 72)


def lerp(a, b, p):
    return a + (b - a) * p


def mix(c1, c2, p):
    return tuple(lerp(x, y, p) for x, y in zip(c1, c2))


def _mask(pts, dims, pad=3):
    pts = np.asarray(pts, np.float64)
    DW, DH = dims
    x0 = int(max(math.floor(pts[:, 0].min()) - pad, 0)); x1 = int(min(math.ceil(pts[:, 0].max()) + pad, DW))
    y0 = int(max(math.floor(pts[:, 1].min()) - pad, 0)); y1 = int(min(math.ceil(pts[:, 1].max()) + pad, DH))
    if x0 >= x1 or y0 >= y1:
        return None
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    p = np.round((pts - [x0, y0]) * 16).astype(np.int32)
    cv2.fillPoly(m, [p], 255, lineType=cv2.LINE_AA, shift=4)
    return x0, y0, x1, y1, m.astype(np.float32) / 255.0


def grad_poly(f, pts, stops, a=1.0, axis="y"):
    """Fill a polygon with a linear gradient. stops: [(pos 0..1, (r,g,b)), ...] along the polygon's bounding box on the given axis."""
    r = _mask(pts, (f.shape[1], f.shape[0]))
    if r is None or a <= 0:
        return
    x0, y0, x1, y1, m = r
    n = (y1 - y0) if axis == "y" else (x1 - x0)
    t = np.linspace(0, 1, max(n, 2), dtype=np.float32)
    pos = [s[0] for s in stops]
    cols = np.stack([np.interp(t, pos, [s[1][k] for s in stops]) for k in range(3)], -1)
    g = cols[:, None, :] if axis == "y" else cols[None, :, :]
    g = np.broadcast_to(g, (y1 - y0, x1 - x0, 3))
    al = m[..., None] * a
    f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - al) + g * al


def rr_pts(x0, y0, x1, y1, r, n=10):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ellipse(f, cx, cy, rx, ry, color, a=1.0, thick=-1, rot=0):
    if a <= 0 or rx < 0.5 or ry < 0.5:
        return
    x0, y0 = int(cx - max(rx, ry) - 6), int(cy - max(rx, ry) - 6)
    x1, y1 = int(cx + max(rx, ry) + 6), int(cy + max(rx, ry) + 6)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, f.shape[1]), min(y1, f.shape[0])
    if X0 >= X1 or Y0 >= Y1:
        return
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    cv2.ellipse(m, (int(round((cx - X0) * 16)), int(round((cy - Y0) * 16))), (int(rx * 16), int(ry * 16)), rot, 0, 360, 255, thick,
                lineType=cv2.LINE_AA, shift=4)
    al = m.astype(np.float32)[..., None] / 255.0 * a
    f[Y0:Y1, X0:X1] = f[Y0:Y1, X0:X1] * (1 - al) + np.array(color, np.float32) * al


def glow_dot(f, x, y, r, color, a=1.0, glow=2.2):
    ellipse(f, x, y, r * glow, r * glow, color, a * 0.16)
    ellipse(f, x, y, r * 1.45, r * 1.45, color, a * 0.30)
    ellipse(f, x, y, r, r, color, a)


def berry(f, x, y, r, a=1.0, sy=1.0, col=GRAPE):
    ellipse(f, x, y + 2, r + 2, (r + 2) * sy, (10, 16, 8), 0.30 * a)
    ellipse(f, x, y, r, r * sy, col, a)
    ellipse(f, x - r * 0.28, y - r * 0.30 * sy, r * 0.52, r * 0.46 * sy, mix(col, GRAPE_HI, 0.8), 0.60 * a)
    ellipse(f, x - r * 0.34, y - r * 0.38 * sy, r * 0.20, r * 0.16 * sy, (255, 255, 240), 0.80 * a)


def bunch_layout(rows=6):
    out = []
    for r in range(rows):
        n = r + 2 if r < rows - 1 else 3
        w = (n - 1) * 1.0
        for i in range(n):
            out.append(((i - w / 2) * 1.0 + (0.12 if r % 2 else -0.12), r * 0.86))
    return out


BUNCH = bunch_layout(6)


def bunch(f, cx, top, rad, a=1.0, sy=1.0, stem=True, sway=0.0, spread=1.0, sl=1.0):
    """A bunch of white grapes hanging from `top`; sy < 1 squashes it (pressing)."""
    d = rad * 2.0 * 0.96
    if stem:
        stroke_path(f, [(cx + sway * 0.2, top - rad * 2.6 * sl), (cx + sway * 0.1, top - rad * 0.9 * sl), (cx, top)], (112, 84, 50), max(4, int(rad * 0.30)), a)
        stroke_path(f, [(cx, top - rad * 1.4 * sl), (cx + rad * 1.6, top - rad * 2.2 * sl)], (112, 84, 50), max(3, int(rad * 0.20)), a * 0.9)
    for (dx, dy) in BUNCH:
        berry(f, cx + dx * d * spread + sway * dy * 0.12, top + rad + dy * d * sy, rad, a, sy if sy < 0.75 else 1.0 - (1 - sy) * 0.3)


def steel_body(f, x0, y0, x1, y1, r=22, a=1.0):
    grad_poly(f, rr_pts(x0, y0, x1, y1, r), [(0, STEEL_DARK), (0.18, STEEL_LIGHT), (0.42, STEEL_MID), (0.78, (96, 108, 120)), (1, STEEL_DARK)], a, axis="x")


def tank(f, cx, top, bot, w, level, liquid_stops, t, a=1.0, bubbles=True, jacket=True, bubble_rate=1.0, cold=0.0):
    """Cut-away stainless steel tank: steel shell with a window showing the wine, a cooling jacket (blue bands) and rising bubbles."""
    x0, x1 = cx - w / 2, cx + w / 2
    steel_body(f, x0, top, x1, bot, 26, a)
    ix0, ix1, iy0, iy1 = x0 + 16, x1 - 16, top + 16, bot - 16
    round_rect(f, ix0, iy0, ix1, iy1, 14, (8, 12, 12), 0.92 * a)
    ly = lerp(iy1, iy0, level)
    grad_poly(f, rr_pts(ix0, ly, ix1, iy1, 12), liquid_stops, a)
    ellipse(f, cx, ly, (ix1 - ix0) / 2 - 2, 7, mix(liquid_stops[0][1], (255, 255, 255), 0.35), 0.55 * a)
    if bubbles:
        for k in range(14):
            ph = (t * 0.30 * bubble_rate + k * 0.173) % 1.0
            bx = ix0 + 14 + ((k * 0.6180339) % 1.0) * (ix1 - ix0 - 28) + math.sin(t * 2.0 + k) * 5
            by = iy1 - 8 - ph * max(iy1 - ly - 14, 1)
            ellipse(f, bx, by, 3 + (k % 3), 3 + (k % 3), (255, 255, 245), 0.55 * a * min(1.0, ph * 8))
    if jacket:
        for yy in (top + (bot - top) * 0.30, top + (bot - top) * 0.70):
            stroke_path(f, [(x0 - 4, yy), (x1 + 4, yy)], (120, 200, 255), 7, (0.55 + 0.30 * cold) * a, glow=6, glow_color=(80, 170, 255))
    ellipse(f, cx, top + 2, w / 2 - 22, 10, STEEL_LIGHT, 0.55 * a)
    # legs
    for lx in (x0 + 26, x1 - 26):
        fill_poly(f, [(lx - 7, bot - 2), (lx + 7, bot - 2), (lx + 11, bot + 26), (lx - 11, bot + 26)], STEEL_DARK, a)


def barrel_pts(cx, cy, w, h, n=18):
    left, right = [], []
    for i in range(n + 1):
        s = i / n
        bulge = math.sin(math.pi * s) ** 0.8
        hw = w / 2 * (0.80 + 0.20 * bulge)
        y = cy - h / 2 + s * h
        left.append((cx - hw, y))
        right.append((cx + hw, y))
    return left + right[::-1], left, right


def barrel(f, cx, cy, w, h, liquid_stops, oak, a=1.0, level=0.78, t=0.0, hoops=(0.14, 0.34, 0.66, 0.86), wave=0.0, cold=0.0):
    """Cut-away oak barrel: staves and iron hoops over a window of wine."""
    pts, left, right = barrel_pts(cx, cy, w, h)
    grad_poly(f, pts, [(0, mix(oak, (0, 0, 0), 0.35)), (0.2, mix(oak, (255, 220, 160), 0.18)), (0.5, oak), (0.85, mix(oak, (0, 0, 0), 0.30)), (1, mix(oak, (0, 0, 0), 0.5))], a, axis="x")
    # window of wine
    ins = 0.20
    wl = [(lx + (cx - lx) * ins, y) for lx, y in left[3:-3]]
    wr = [(rx - (rx - cx) * ins, y) for rx, y in right[3:-3]]
    win = wl + wr[::-1]
    y0, y1 = wl[0][1], wl[-1][1]
    ly = lerp(y1, y0, level)
    round_pts = [(x, y) for x, y in win]
    grad_poly(f, round_pts, [(0, (10, 12, 12)), (1, (10, 12, 12))], 0.88 * a)
    liq = [(x, max(y, ly)) for x, y in round_pts]
    grad_poly(f, liq, liquid_stops, a)
    if wave > 0:
        xs = np.linspace(wl[0][0] + 8, wr[0][0] - 8, 24)
        stroke_path(f, [(x, ly + 18 + math.sin(t * 2.6 + x * 0.045) * 7 * wave) for x in xs], (255, 244, 200), 4, 0.55 * a * wave)
        stroke_path(f, [(x, ly + 46 + math.sin(t * 2.2 + x * 0.05 + 1.6) * 7 * wave) for x in xs], (255, 244, 200), 4, 0.40 * a * wave)
    # staves
    for k in range(1, 7):
        s = k / 7.0
        stroke_path(f, [(lerp(l[0], r[0], s), l[1]) for l, r in zip(left, right)], (0, 0, 0), 2, 0.22 * a)
    # hoops
    for hs in hoops:
        i = int(hs * 18)
        stroke_path(f, [(left[i][0] - 3, left[i][1]), (cx, left[i][1] + 5), (right[i][0] + 3, right[i][1])], (60, 66, 74), 12, a)
        stroke_path(f, [(left[i][0] - 3, left[i][1] - 3), (cx, left[i][1] + 2), (right[i][0] + 3, right[i][1] - 3)], (176, 188, 198), 3, 0.7 * a)
    ellipse(f, cx, cy - h / 2, w / 2 * 0.80, 9, mix(oak, (255, 220, 160), 0.25), 0.9 * a)


def thermometer(f, x, y0, y1, frac, color, a=1.0):
    """Vertical thermometer: tube from y0 (top) to y1 (bulb centre); frac = how full."""
    round_rect(f, x - 13, y0, x + 13, y1 + 4, 13, (236, 242, 240), 0.92 * a)
    round_rect(f, x - 7, y0 + 8, x + 7, y1, 7, (24, 30, 30), 0.95 * a)
    top = lerp(y1, y0 + 12, frac)
    round_rect(f, x - 7, top, x + 7, y1 + 2, 7, color, a)
    ellipse(f, x, y1 + 14, 25, 25, (236, 242, 240), 0.92 * a)
    ellipse(f, x, y1 + 14, 17, 17, color, a)


def glass(f, cx, foot_y, h, liquid, level, t, a=1.0, shimmer=True, rim=(235, 242, 240)):
    """A white-wine glass standing on a surface (no hands): bowl, stem and foot, wine with a moving highlight."""
    bowl_h, stem_h = h * 0.50, h * 0.40
    top = foot_y - h
    bot = top + bowl_h
    R = h * 0.215

    def hw(y):
        sv = min(max((y - top) / bowl_h, 0.0), 1.0)
        base = 0.80 + 0.20 * math.sin(math.pi * min(sv * 0.85 + 0.12, 1.0))
        tb = math.sqrt(min(max((1.0 - sv) / 0.30, 0.0), 1.0))
        return R * base * (0.14 + 0.86 * tb)
    ys = np.linspace(top, bot, 40)
    outline = [(cx - hw(y), y) for y in ys] + [(cx + hw(y), y) for y in ys[::-1]]
    grad_poly(f, outline, [(0, (255, 255, 255)), (1, (220, 232, 236))], 0.10 * a)
    ly = lerp(bot, top + bowl_h * 0.10, level)
    liq = [(cx - hw(y), y) for y in ys if y >= ly] + [(cx + hw(y), y) for y in ys[::-1] if y >= ly]
    if len(liq) > 3:
        grad_poly(f, liq, [(0, mix(liquid, (255, 255, 255), 0.30)), (1, mix(liquid, (0, 0, 0), 0.22))], 0.96 * a)
        ellipse(f, cx, ly, hw(ly), 7, mix(liquid, (255, 255, 255), 0.45), 0.8 * a)
        if shimmer:
            ph = (t % 2.0) / 2.0
            sx = lerp(cx - R * 1.1, cx + R * 1.1, ph)
            stroke_path(f, [(sx - 16, ly + 8), (sx + 10, bot - 6)], (255, 255, 255), 9, 0.20 * a * math.sin(math.pi * ph))
    stroke_path(f, [(cx - hw(y) + 3, y) for y in ys[3:30]], (255, 255, 255), 4, 0.55 * a)
    stroke_path(f, outline + [outline[0]], rim, 3, 0.65 * a)
    stroke_path(f, [(cx, bot - 2), (cx, foot_y - 8)], rim, 6, 0.85 * a)
    ellipse(f, cx, foot_y - 6, h * 0.17, 9, rim, 0.85 * a)
    ellipse(f, cx, foot_y - 6, h * 0.17, 9, (255, 255, 255), 0.5 * a, thick=2)


def rng_pts(n, seed):
    r = np.random.default_rng(seed)
    return r.random((n, 4))


def poly_morph(cx, cy, R, p, rot, n_tri=3, steps=36):
    """Triangle -> circle by interpolating the polar radius; p 0 = sharp triangle, 1 = round."""
    pts = []
    for k in range(steps):
        th = 2 * math.pi * k / steps
        q = ((th - rot) % (2 * math.pi / n_tri)) - math.pi / n_tri
        rt = R * math.cos(math.pi / n_tri) / math.cos(q)
        r = lerp(rt, R * 0.93, p)
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts
