"""Vector drawing pieces for the white-winemaking Reel: grapes, steel tanks, barrels, glasses, thermometers, particles.
Everything draws onto a float32 frame (H x W x 3) with the reel_lib primitives and is a pure function of time."""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from reel_lib import fill_poly as _fill_poly, round_rect as _round_rect, stroke_path as _stroke_path

# ---- optional view transform: art drawn at its natural size can be scaled about (ox, oy) and moved to (dx, dy) without touching the drawing code
_Z = None


class zoom:
    def __init__(self, ox, oy, s, dx, dy):
        self.z = (ox, oy, s, dx, dy)

    def __enter__(self):
        global _Z
        self.prev, _Z = _Z, self.z
        return self

    def __exit__(self, *a):
        global _Z
        _Z = self.prev


def zp(x, y):
    if _Z is None:
        return x, y
    ox, oy, s, dx, dy = _Z
    return dx + (x - ox) * s, dy + (y - oy) * s


def zs(v):
    return v if _Z is None else v * _Z[2]


def _zpts(pts):
    return pts if _Z is None else [zp(x, y) for x, y in pts]


def fill_poly(f, pts, color, a=1.0):
    _fill_poly(f, _zpts(pts), color, a)


def round_rect(f, x0, y0, x1, y1, r, color, a=1.0):
    x0, y0 = zp(x0, y0)
    x1, y1 = zp(x1, y1)
    _round_rect(f, x0, y0, x1, y1, r if _Z is None else r * _Z[2], color, a)


def stroke_path(f, pts, color, width, a=1.0, glow=0.0, glow_color=None):
    _stroke_path(f, _zpts(pts), color, max(1, int(round(zs(width)))), a, glow=zs(glow), glow_color=glow_color)

STEEL_DARK, STEEL_MID, STEEL_LIGHT = (62, 72, 82), (132, 146, 158), (214, 224, 232)
JUICE, JUICE_DEEP, WINE_PALE, WINE_GOLD = (238, 226, 148), (214, 178, 84), (226, 232, 150), (232, 190, 84)
GRAPE, GRAPE_HI = (176, 200, 104), (232, 244, 170)
OAK, OAK_DARK, OAK_OLD, OAK_NEW = (186, 116, 52), (92, 52, 22), (118, 98, 82), (216, 132, 50)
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
    pts = _zpts(pts)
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
    if _Z is not None:
        cx, cy = zp(cx, cy)
        rx, ry = rx * _Z[2], ry * _Z[2]
        thick = thick if thick < 0 else max(1, int(round(thick * _Z[2])))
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


def floor_shadow(f, cx, y, rx, a=1.0, ry=11):
    ellipse(f, cx, y, rx * 1.08, ry * 1.3, (0, 0, 0), 0.18 * a)
    ellipse(f, cx, y, rx, ry, (0, 0, 0), 0.34 * a)


def _tank_outline(x0, x1, top, yb, tx0, tx1, bot, r):
    pts = []
    for cx_, cy_, a0 in ((x1 - r, top + r, -90), (x0 + r, top + r, 180)):
        for i in range(7):
            ang = math.radians(a0 + 90 * i / 6)
            pts.append((cx_ + r * math.cos(ang), cy_ + r * math.sin(ang)))
    right = [(x1, top + r), (x1, yb), (tx1, bot)]
    left = [(tx0, bot), (x0, yb), (x0, top + r)]
    # order: top-right arc, right side, cone, left side, top-left arc
    arc_r = pts[:7]
    arc_l = pts[7:]
    return arc_r + right + left + arc_l


def tank(f, cx, top, bot, w, level, liquid_stops, t, a=1.0, bubbles=True, jacket=True, bubble_rate=1.0, cold=0.0, cone=0.22, sediment=0.0, sed_stops=None):
    """Cut-away stainless steel tank: cylinder with a conical bottom, legs, racking valve, top hatch, cooling jacket bands and a window showing the wine.
    level and sediment are fractions of the window height. Returns the window (ix0, iy0, ix1, iy_cyl_bottom, iy_bottom)."""
    x0, x1 = cx - w / 2, cx + w / 2
    H = bot - top
    yb = bot - cone * H
    tw = 0.15 * w
    floor_shadow(f, cx, bot + 30, w * 0.50, a)
    # legs behind the body
    for lx, sp in ((x0 + 22, -10), (x1 - 22, 10), (cx, 0)):
        if sp == 0:
            continue
        fill_poly(f, [(lx - 8, yb - 8), (lx + 8, yb - 8), (lx + sp + 10, bot + 30), (lx + sp - 10, bot + 30)], STEEL_DARK, a)
        fill_poly(f, [(lx + sp - 16, bot + 28), (lx + sp + 16, bot + 28), (lx + sp + 16, bot + 34), (lx + sp - 16, bot + 34)], (40, 46, 54), a)
    # racking valve under the cone
    stroke_path(f, [(cx, bot - 4), (cx, bot + 14), (cx + 34, bot + 14)], STEEL_MID, 10, a)
    ellipse(f, cx, bot + 14, 11, 11, (200, 60, 50), a)
    ellipse(f, cx, bot + 14, 11, 11, (255, 255, 255), 0.5 * a, thick=2)
    body = _tank_outline(x0, x1, top, yb, cx - tw, cx + tw, bot, 26)
    grad_poly(f, body, [(0, STEEL_DARK), (0.16, STEEL_LIGHT), (0.40, STEEL_MID), (0.76, (96, 108, 120)), (1, STEEL_DARK)], a, axis="x")
    # top hatch
    round_rect(f, cx - 22, top - 12, cx + 22, top + 4, 6, STEEL_MID, a)
    ellipse(f, cx, top - 12, 22, 5, STEEL_LIGHT, 0.8 * a)
    # window
    m = 15
    ix0, ix1, iy0 = x0 + m, x1 - m, top + 18
    iyb = bot - 12
    win = _tank_outline(ix0, ix1, iy0, yb - 4, cx - tw + 8, cx + tw - 8, iyb, 12)
    grad_poly(f, win, [(0, (8, 12, 12)), (1, (8, 12, 12))], 0.92 * a)
    ly = lerp(iyb, iy0, level)
    liq = [(x, max(y, ly)) for x, y in win]
    grad_poly(f, liq, liquid_stops, a)

    def half(y):
        if y <= yb - 4:
            return (ix1 - ix0) / 2
        return lerp((ix1 - ix0) / 2, tw - 8, clamp01((y - (yb - 4)) / max(iyb - (yb - 4), 1)))
    ellipse(f, cx, ly, max(half(ly) - 2, 4), 7, mix(liquid_stops[0][1], (255, 255, 255), 0.35), 0.55 * a)
    if sediment > 0:
        ys = lerp(iyb, iy0, sediment)
        sed = [(x, max(y, ys)) for x, y in win]
        grad_poly(f, sed, sed_stops or [(0, (190, 150, 86)), (1, (116, 84, 44))], a)
        ellipse(f, cx, ys, max(half(ys) - 2, 4), 5, (206, 168, 100), 0.55 * a)
    if bubbles:
        for k in range(14):
            ph = (t * 0.30 * bubble_rate + k * 0.173) % 1.0
            by = iyb - 10 - ph * max(iyb - ly - 18, 1)
            hw_ = max(half(by) - 12, 4)
            bx = cx - hw_ + ((k * 0.6180339) % 1.0) * 2 * hw_ + math.sin(t * 2.0 + k) * 4
            ellipse(f, bx, by, 3 + (k % 3), 3 + (k % 3), (255, 255, 245), 0.55 * a * min(1.0, ph * 8))
    # glass highlight on the window
    stroke_path(f, [(ix0 + 12, iy0 + 20), (ix0 + 12, yb - 20)], (255, 255, 255), 4, 0.22 * a)
    if jacket:
        for yy in (top + (yb - top) * 0.30, top + (yb - top) * 0.72):
            stroke_path(f, [(x0 - 4, yy), (x1 + 4, yy)], (120, 200, 255), 9, (0.55 + 0.30 * cold) * a, glow=6, glow_color=(80, 170, 255))
            stroke_path(f, [(x0 - 4, yy - 2), (x1 + 4, yy - 2)], (220, 244, 255), 2, 0.55 * a)
        for yy in (top + (yb - top) * 0.30, top + (yb - top) * 0.72):
            ellipse(f, x1 + 6, yy, 7, 7, (120, 200, 255), 0.9 * a)
    ellipse(f, cx, top + 2, w / 2 - 24, 9, STEEL_LIGHT, 0.45 * a)
    return ix0, iy0, ix1, yb - 4, iyb


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def glass_tub(f, cx, y0, y1, w, a=1.0):
    """A clear glass collecting jug drawn over whatever fills it: rim, faint body, outline and a window highlight."""
    round_rect(f, cx - w / 2, y0, cx + w / 2, y1, 16, (236, 242, 240), 0.10 * a)
    pts = rr_pts(cx - w / 2, y0, cx + w / 2, y1, 16)
    stroke_path(f, pts + [pts[0]], (236, 242, 240), 3, 0.70 * a)
    stroke_path(f, [(cx - w / 2 + 14, y0 + 14), (cx - w / 2 + 14, y1 - 14)], (255, 255, 255), 4, 0.32 * a)
    ellipse(f, cx, y0, w / 2, 7, (236, 242, 240), 0.55 * a, thick=2)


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


def barrel(f, cx, cy, w, h, liquid_stops, oak, a=1.0, level=0.78, t=0.0, hoops=(0.14, 0.34, 0.66, 0.86), wave=0.0, cold=0.0, wear=0.0, sediment=0.0, hoop=(60, 66, 74)):
    """Cut-away oak barrel: shaded staves, iron hoops, bung and a window of wine; wear 0..1 greys the oak and adds tartrate streaks.
    Returns the window (left x at top, right x at top, wine surface y, window bottom y)."""
    pts, left, right = barrel_pts(cx, cy, w, h)
    floor_shadow(f, cx, cy + h / 2 + 22, w * 0.46, a)
    # chime (the rim ring below the belly) and rocking feet
    for sx_ in (-1, 1):
        round_rect(f, cx + sx_ * w * 0.30 - 16, cy + h / 2 - 4, cx + sx_ * w * 0.30 + 16, cy + h / 2 + 20, 5, mix(oak, (0, 0, 0), 0.55), a)
    body_col = mix(oak, (128, 124, 116), 0.35 * wear)
    grad_poly(f, pts, [(0, mix(body_col, (0, 0, 0), 0.50)), (0.14, mix(body_col, (0, 0, 0), 0.18)), (0.30, mix(body_col, (255, 226, 170), 0.26)),
                       (0.52, body_col), (0.80, mix(body_col, (0, 0, 0), 0.34)), (1, mix(body_col, (0, 0, 0), 0.62))], a, axis="x")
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
    if sediment > 0:
        ys = lerp(y1, y0, sediment)
        grad_poly(f, [(x, max(y, ys)) for x, y in round_pts], [(0, (190, 150, 86)), (1, (116, 84, 44))], 0.95 * a)
    stroke_path(f, [(wl[0][0] + 10, y0 + 14), (wl[-1][0] + 10, y1 - 14)], (255, 255, 255), 4, 0.20 * a)
    # staves
    for k in range(1, 7):
        s_ = k / 7.0
        stroke_path(f, [(lerp(l[0], r[0], s_), l[1]) for l, r in zip(left, right)], (0, 0, 0), 2, 0.26 * a)
    if wear > 0:
        rg = np.random.default_rng(5)
        for k in range(9):
            s_ = float(rg.uniform(0.08, 0.92))
            ya, yb_ = int(rg.integers(1, 8)), int(rg.integers(10, 17))
            stroke_path(f, [(lerp(left[i][0], right[i][0], s_) + 3 * math.sin(i + k), left[i][1]) for i in range(ya, yb_)], (222, 214, 200), 5, 0.26 * wear * a)
    # hoops (shaded, with a dark underside)
    for hs in hoops:
        i = int(hs * 18)
        stroke_path(f, [(left[i][0] - 3, left[i][1] + 3), (cx, left[i][1] + 9), (right[i][0] + 3, right[i][1] + 3)], (20, 22, 26), 14, 0.55 * a)
        stroke_path(f, [(left[i][0] - 3, left[i][1]), (cx, left[i][1] + 5), (right[i][0] + 3, right[i][1])], hoop, 12, a)
        stroke_path(f, [(left[i][0] - 3, left[i][1] - 3), (cx, left[i][1] + 2), (right[i][0] + 3, right[i][1] - 3)], mix(hoop, (255, 255, 255), 0.6), 3, 0.7 * a)
    ellipse(f, cx, cy - h / 2, w / 2 * 0.80, 9, mix(body_col, (255, 220, 160), 0.25), 0.9 * a)
    ellipse(f, cx, cy - h / 2, w / 2 * 0.80, 9, mix(body_col, (0, 0, 0), 0.5), 0.8 * a, thick=2)
    # bung
    ellipse(f, cx + w * 0.17, cy - h / 2 + h * 0.065, 9, 5, (30, 24, 20), 0.9 * a)
    ellipse(f, cx + w * 0.17, cy - h / 2 + h * 0.065, 11, 7, mix(body_col, (255, 230, 190), 0.4), 0.8 * a, thick=2)
    return wl[0][0], wr[0][0], ly, y1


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
