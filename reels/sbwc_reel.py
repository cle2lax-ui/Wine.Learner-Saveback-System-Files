"""Instagram Reel: SANTA BARBARA WINE COUNTRY EXPLAINED (standalone explainer; no series logo).
1080x1920, 30 fps, 2025 frames (67.5 s), 96 BPM so every scene is a whole number of 2.5-second bars (27 bars).
Story: the Transverse Ranges run east-west, so Pacific fog funnels inland; the Santa Maria Bench; soils; the heat ramp from Sta. Rita Hills to Happy Canyon.
Facts (every on-screen claim traces to one of these; see CAPTION_SANTA_BARBARA_EXPLAINED.md for the verification block):
  WSET Diploma D3 ch. 23 (California), pp. 426-427: Transverse Ranges, an east-west orientation of the Southern Coast Ranges; the valleys' western sides face the Pacific and
    funnel cooling breezes and fog eastward; western sides cooler and windier than eastern. Santa Maria Valley runs west to east, 100-250 m, sandy clay shale loam.
    Sta. Rita Hills: cool, calcium-rich soils, framed by the Purisima Hills (north) and Santa Rosa Hills (south), first area to receive the fog. Pinot Noir with medium (+) to high acidity.
    Ballard Canyon: runs north-south, sheltered from breezes, overnight fog; Syrah and Grenache. Los Olivos: alluvial terraces, low diurnal range.
    Happy Canyon: easternmost, valley turns north-south and blocks Pacific breezes, warm; high altitude and afternoon winds give a high diurnal range; Cabernet Sauvignon, Sauvignon Blanc.
  Santa Maria Bench: santamariavalley.com (eastern edge of the AVA, Tepusquet foothills along the Sisquoc River; shallow, rocky alluvial soils; Cambria and Byron on the bench).
  Heat ramp: about 1 degree F per mile eastward and about 25 F between Sta. Rita Hills and Happy Canyon on a summer day (Decanter, Jancis Robinson).
  27 miles: measured here from the west edge of the Sta. Rita Hills AVA to the east edge of the Happy Canyon AVA polygon (UC Davis AVA Project).
  Planted acres by variety and "over 70 varieties": sbcountywines.com (Facts & Figures, Fact Sheet).
MAPS: appellation boundaries UC Davis AVA Project (CC0); coast, islands, county Natural Earth (public domain). Fog paths are SCHEMATIC and labelled so.
PHOTOS: Tim Mossholder (Pexels, Unsplash), Mason Field (Unsplash), Jester7777 (Wikimedia Commons, public domain). Credits on screen.
Usage:  python3 sbwc_reel.py --preview 0.0,1.0,... [DIR]   |   --render OUT.mp4 SCENE_INDEX
"""
import math
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_lib import (W, H, FPS, Photo, clamp, darken, finish, font, in_out_cubic, out_back, out_cubic, prog,  # noqa: E402
                      round_rect, sheen, stroke_path, text, text_width, vgrad)
import sbwc_geo as G                                                                                         # noqa: E402
from sbwc_timing import DUR, SCENES, OFF, VO_AT, VO_DUR, VO_TEXT, VO_PAUSES, VO_ORDER                              # noqa: E402

N = int(DUR * FPS)
SHADE = (6, 10, 14)
WHITE, MUTED, GOLD, INK = (255, 255, 255), (186, 200, 212), (226, 186, 104), (24, 24, 30)
CHIP_FILL = (28, 92, 128)
OCEAN, OCEAN_DEEP = (14, 44, 70), (8, 28, 48)
LAND, LAND_EDGE = (66, 74, 58), (176, 204, 196)
FOG = (236, 244, 250)
C_SM, C_SRH, C_BAL, C_LO, C_HC = (96, 206, 226), (84, 166, 255), (92, 214, 168), (236, 204, 96), (255, 138, 64)
CHIP_Y, HEAD_Y0, NODE_Y, CREDIT_Y = 165, 318, 1598, 1886
LIT_AT = [5.0, 20.0, 32.5, 45.0]
FILL_DONE = [20.0, 32.5, 45.0]
NODE_LABELS = ["FOG", "BENCH", "SOILS", "HEAT"]
NODE_GAP = 230
R0 = 85.0                    # recap start on the scene clock (global 82.5 s)


# ------------------------------------------------------------------------------------------ photos
_photos = {}


def grade(a):
    """One light grade for every photograph (a touch more contrast, cool shadows, warm highlights): a consistent treatment across sources."""
    x = a / 255.0
    x = np.clip((x - 0.5) * 1.05 + 0.5, 0, 1)
    lum = x.mean(-1, keepdims=True)
    x = x + (1 - lum) * np.array([-0.012, 0.008, 0.016], np.float32) + lum * np.array([0.012, 0.004, -0.012], np.float32)
    return np.clip(x * 255, 0, 255).astype(np.float32)


def ph(name, cover=1.3, size=None):
    key = (name, size, cover)
    if key not in _photos:
        p = Photo(name, cover, size)
        p.img = grade(p.img)
        _photos[key] = p
    return _photos[key]


# ------------------------------------------------------------------------------------------ text pieces
def fit(txt, fname, size, maxw, tracking=0):
    while size > 30 and text_width(txt, fname, size, tracking) > maxw:
        size -= 2
    return size


def T(dst, txt, fname, size, color, x, y, **kw):
    return text(dst, txt, fname, size, color, x, y, glow=(9, (0, 0, 0), 0.75), **kw)


def chip(dst, label, u, D, y=CHIP_Y, delay=0.0, fill=None):
    """Page title kicker (the AVA name or topic): plain white all-caps sans, no pill."""
    p = out_cubic(prog(u, delay, delay + 0.45))
    if p <= 0:
        return
    size = fit(label, "cond", 70, 1000, 3)
    a = p * (1.0 - clamp(prog(u, D - 0.3, D)))
    T(dst, label, "cond", size, WHITE, 540, y + 20 + (1 - p) * 40, align="center", tracking=3, alpha=a)


def headline(dst, lines, u, D, y0=HEAD_Y0, size=96, delay=0.12, colors=(WHITE, WHITE)):
    size = int(size * 1.3)
    for i, ln in enumerate(lines):
        s = fit(ln, "cond", size, 1000, 1)
        p = out_cubic(prog(u, delay + 0.08 * i, delay + 0.55 + 0.08 * i))
        T(dst, ln, "cond", s, colors[min(i, len(colors) - 1)], 540 + (1 - p) * 70, y0 + 40 + i * (size + 4), align="center", tracking=1,
          alpha=p * (1.0 - clamp(prog(u, D - 0.3, D))))


def credit(dst, txt, a=1.0, y=CREDIT_Y):
    text(dst, txt, "med", 20, (214, 226, 236), 540, y, align="center", alpha=0.85 * a, glow=(5, (0, 0, 0), 0.8))


def nodes(dst, t):
    return  # progress rail removed at Steve's request
    """Four nodes, one per beat: EMPTY at t=0, one lights per beat and the gold line fills toward the next; every node filled and ringed from the recap on."""
    xs = [540 + (i - 1.5) * NODE_GAP for i in range(4)]
    cv2.line(dst, (int(xs[0]), NODE_Y), (int(xs[-1]), NODE_Y), (120, 138, 152), 4, cv2.LINE_AA)
    fill_to = xs[0]
    for i in range(3):
        if t >= LIT_AT[i]:
            fill_to = xs[i] + NODE_GAP * clamp(prog(t, FILL_DONE[i] - 0.9, FILL_DONE[i]))
    if t >= R0:
        fill_to = xs[-1]
    if fill_to > xs[0]:
        cv2.line(dst, (int(xs[0]), NODE_Y), (int(min(fill_to, xs[-1])), NODE_Y), GOLD, 6, cv2.LINE_AA)
    for i, x in enumerate(xs):
        q = out_back(prog(t, LIT_AT[i], LIT_AT[i] + 0.35))
        cv2.circle(dst, (int(x), NODE_Y), 29, (150, 168, 182), 3, cv2.LINE_AA)
        if q > 0:
            cv2.circle(dst, (int(x), NODE_Y), max(1, int(29 * q)), GOLD, -1, cv2.LINE_AA)
            text(dst, str(i + 1), "black", 34, INK, x, NODE_Y + 12, align="center", alpha=min(1, q))
        text(dst, NODE_LABELS[i], "condb", 32, GOLD if t >= LIT_AT[i] else (170, 186, 200), x, NODE_Y + 56, align="center", tracking=2)
    if t >= R0:
        a = clamp(prog(t, R0, R0 + 0.5))
        cv2.circle(dst, (int(xs[-1]), NODE_Y), 38, GOLD, 3, cv2.LINE_AA) if a > 0.5 else None


def shade(f, top=0.0, bottom=0.0):
    a = vgrad(100, 760, top, 0.0) + vgrad(1180, 1700, 0.0, bottom)
    darken(f, np.clip(a, 0, 0.92), SHADE)


# ------------------------------------------------------------------------------------------ map engine
class Cam:
    def __init__(self, lon, lat, ppd):
        self.lon, self.my, self.ppd = lon, float(G.merc(lat)), ppd

    def xy(self, lon, lat):
        lon = np.asarray(lon, np.float64)
        return np.stack([W / 2 + (lon - self.lon) * self.ppd, H / 2 - (G.merc(lat) - self.my) * self.ppd], -1)


def cam_at(keys, t):
    """keys: [(t, lon, lat, ppd)], in-out easing between keys, log-zoom."""
    if t <= keys[0][0]:
        return Cam(*keys[0][1:])
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b[0]:
            p = in_out_cubic(prog(t, a[0], b[0]))
            c = Cam(a[1] + (b[1] - a[1]) * p, 0, math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * p))
            c.my = float(G.merc(a[2])) + (float(G.merc(b[2])) - float(G.merc(a[2]))) * p
            return c
    return Cam(*keys[-1][1:])


def _px(ring, cam):
    p = cam.xy(ring[:, 0], ring[:, 1])
    return np.round(np.clip(p, -3e4, 3e4) * 16).astype(np.int32)


def _vis(ring, cam, pad=40):
    p = cam.xy(ring[:, 0], ring[:, 1])
    return not (p[:, 0].max() < -pad or p[:, 0].min() > W + pad or p[:, 1].max() < -pad or p[:, 1].min() > H + pad)


def mask_of(polys, cam):
    m = np.zeros((H, W), np.uint8)
    for rings in polys:
        if _vis(rings[0], cam):
            cv2.fillPoly(m, [_px(r, cam) for r in rings], 255, lineType=cv2.LINE_AA, shift=4)
    return m


_noise = {}


def tex(scale, seed, oct=4):
    """Fractal noise that tiles in both directions."""
    if (scale, seed) not in _noise:
        rg = np.random.default_rng(seed)
        out, amp, tot = np.zeros((H, W), np.float32), 1.0, 0.0
        for o in range(oct):
            s = max(4, int(scale / (2 ** o)))
            g = rg.random((max(2, H // s), max(2, W // s))).astype(np.float32)
            big = cv2.resize(np.tile(g, (3, 3)), (3 * W, 3 * H), interpolation=cv2.INTER_CUBIC)
            out += big[H:2 * H, W:2 * W] * amp
            tot += amp
            amp *= 0.5
        n = out / tot
        _noise[(scale, seed)] = (n - n.min()) / (n.max() - n.min())
    return _noise[(scale, seed)]


_CA = []
_CLIP = (-121.9116, -117.4, 32.9, 36.4)


def _coast_runs(ring, cam):
    """Pixel runs of a land ring with the data window's straight clip edges left out (they are not coast)."""
    a, b = ring, np.roll(ring, -1, axis=0)
    on = (((np.abs(a[:, 0] - b[:, 0]) < 1e-6) & ((np.abs(a[:, 0] - _CLIP[0]) < 1e-3) | (np.abs(a[:, 0] - _CLIP[1]) < 1e-3))) |
          ((np.abs(a[:, 1] - b[:, 1]) < 1e-6) & ((np.abs(a[:, 1] - _CLIP[2]) < 1e-3) | (np.abs(a[:, 1] - _CLIP[3]) < 1e-3))))
    if not on.any():
        return [_px(ring, cam)]
    idx = np.where(~on)[0]
    runs, start = [], None
    keep = ~on
    i, n = 0, len(ring)
    out = []
    cur = []
    for i in range(n):
        if keep[i]:
            cur.append(i)
        else:
            if cur:
                cur.append(i)
                out.append(cur)
                cur = []
    if cur:
        out.append(cur + [(cur[-1] + 1) % n])
    return [_px(ring[np.array(c) % n], cam) for c in out if len(c) > 1]


def california():
    """Whole-state outline (data/geo/california.geojson) for the opening wide shot; the detailed Natural Earth coast takes over as the camera closes in."""
    if not _CA:
        import json
        d = json.load(open(os.path.join(G.HERE, "..", "data", "geo", "california.geojson")))
        g = d["features"][0]["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        _CA.extend([[np.array(r, np.float64) for r in poly] for poly in polys])
    return _CA


def base_map(cam, t):
    """Ocean + land with coast glow. Returns the float frame and the land mask (float 0.. 1)."""
    D = G.load()
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    f = (np.array(OCEAN, np.float32) * (1 - yy) + np.array(OCEAN_DEEP, np.float32) * yy) * np.ones((H, W, 1), np.float32)
    f *= 0.94 + 0.12 * tex(260, 3)[..., None]
    ml = mask_of(D["land"], cam).astype(np.float32)[..., None] / 255.0
    wca = 1.0 if cam.ppd < 1500 else 0.0
    rect = None
    if wca > 0:                                                  # outside the detailed-coast window the whole-state outline supplies the land
        rect = np.zeros((H, W), np.float32)
        (xa, ya), (xb, yb) = cam.xy(_CLIP[0], _CLIP[3]), cam.xy(_CLIP[1], _CLIP[2])
        rect[max(0, int(ya) + 3):max(0, min(H, int(yb) - 3)), max(0, int(xa) + 3):max(0, min(W, int(xb) - 3))] = 1.0
        ml = np.maximum(ml, mask_of(california(), cam).astype(np.float32)[..., None] / 255.0 * (1 - rect[..., None]))
    land = np.array(LAND, np.float32) * (0.90 + 0.22 * tex(90, 5)[..., None] + 0.10 * tex(26, 8)[..., None] - 0.1)
    f = f * (1 - ml) + land * ml
    edge = np.zeros((H, W), np.uint8)
    for rings in D["land"]:
        if _vis(rings[0], cam):
            for run in _coast_runs(rings[0], cam):
                cv2.polylines(edge, [run], False, 255, 2, cv2.LINE_AA, 4)
    e = edge.astype(np.float32) / 255.0
    g = cv2.GaussianBlur(e, (0, 0), 7)
    f += (g[..., None] * 0.5 + e[..., None] * 0.6) * np.array(LAND_EDGE, np.float32) * 0.8
    if wca > 0:
        e2 = np.zeros((H, W), np.uint8)
        for rings in california():
            if _vis(rings[0], cam):
                cv2.polylines(e2, [_px(rings[0], cam)], True, 255, 2, cv2.LINE_AA, 4)
        e2 = e2.astype(np.float32) / 255.0 * (1 - rect)
        f += (cv2.GaussianBlur(e2, (0, 0), 6)[..., None] * 0.5 + e2[..., None] * 0.6) * np.array(LAND_EDGE, np.float32) * 0.8
    return f, ml


AVA_COL = {"Santa Maria Valley": C_SM, "Sta. Rita Hills": C_SRH, "Ballard Canyon": C_BAL, "Los Olivos District": C_LO, "Happy Canyon of Santa Barbara": C_HC,
           "Alisos Canyon": (190, 170, 220), "Santa Ynez Valley": WHITE}


def draw_avas(f, cam, names, a_fill=0.34, a_line=0.9, lw=2, colors=None, alphas=None):
    D = G.load()["avas"]
    for n in names:
        col = (colors or AVA_COL)[n]
        af = (alphas or {}).get(n, a_fill)
        polys = D[n]["polys"]
        m = mask_of(polys, cam).astype(np.float32)[..., None] / 255.0
        f[:] = f * (1 - m * af) + np.array(col, np.float32) * m * af
        e = np.zeros((H, W), np.uint8)
        for rings in polys:
            if _vis(rings[0], cam):
                cv2.polylines(e, [_px(rings[0], cam)], True, 255, lw, cv2.LINE_AA, 4)
        ee = e.astype(np.float32)[..., None] / 255.0 * a_line * min(1.0, af * 3 + 0.25)
        f[:] = f * (1 - ee) + np.array(col, np.float32) * ee


def label(f, cam, txt, lon, lat, size=34, color=WHITE, dy=0, dx=0, a=1.0, fname="condb", tracking=2, align="center"):
    x, y = cam.xy(lon, lat)
    if -200 < x < W + 200 and -50 < y < H + 50:
        T(f, txt, fname, size, color, x + dx, y + dy, align=align, tracking=tracking, alpha=a)


def dot(f, cam, lon, lat, r=9, color=WHITE, a=1.0):
    x, y = cam.xy(lon, lat)
    cv2.circle(f, (int(x), int(y)), r + 3, (10, 14, 18), -1, cv2.LINE_AA)
    cv2.circle(f, (int(x), int(y)), r, color, -1, cv2.LINE_AA)


# ------------------------------------------------------------------------------------------ fog flows (schematic particles along valley axes)
class Flow:
    def __init__(self, pts, n, speed, spread, seed, trail=0.10):
        pts = np.asarray(pts, np.float64)
        self.P = np.stack([pts[:, 0], G.merc(pts[:, 1])], -1)
        d = np.hypot(*np.diff(self.P, axis=0).T)
        self.cum = np.concatenate([[0], np.cumsum(d)])
        self.L = self.cum[-1]
        rg = np.random.default_rng(seed)
        self.phi, self.off = rg.random(n), (rg.random(n) - 0.5) * 2 * spread
        self.spd = speed * (0.8 + 0.4 * rg.random(n))
        self.n, self.trail = n, trail

    def at(self, s):
        s = np.clip(s, 0, 1) * self.L
        x, y = np.interp(s, self.cum, self.P[:, 0]), np.interp(s, self.cum, self.P[:, 1])
        s2, s1 = np.clip(s + 0.02 * self.L, 0, self.L), np.clip(s - 0.02 * self.L, 0, self.L)
        dx = np.interp(s2, self.cum, self.P[:, 0]) - np.interp(s1, self.cum, self.P[:, 0])
        dy = np.interp(s2, self.cum, self.P[:, 1]) - np.interp(s1, self.cum, self.P[:, 1])
        nn = np.hypot(dx, dy) + 1e-9
        return x - dy / nn * self.off, y + dx / nn * self.off

    def draw(self, ov, cam, t, alpha=1.0, grow=1.0, rad=5):
        s0 = (self.phi + self.spd * t) % 1.0
        K = 10
        for k in range(K):
            s = s0 - self.trail * k / K
            ok = (s > 0) & (s < grow)
            if not ok.any():
                continue
            x, y = self.at(s)
            px = W / 2 + (x - cam.lon) * cam.ppd
            py = H / 2 - (y - cam.my) * cam.ppd
            env = np.sin(np.clip(s, 0, 1) * math.pi) ** 0.55
            for i in np.nonzero(ok)[0]:
                a = alpha * env[i] * (1 - k / K) ** 1.4
                if a > 0.03 and -20 < px[i] < W + 20 and -20 < py[i] < H + 20:
                    cv2.circle(ov, (int(px[i]), int(py[i])), max(2, int(rad * (1 - 0.5 * k / K))), (a, a, a), -1, cv2.LINE_AA)


# Valley axes: through the real AVA centroids (schematic: arrows of flow, not measured wind)
def _axis(*names, start, end):
    D = G.load()["avas"]
    return [start] + [D[n]["centroid"] for n in names] + [end]


FLOWS = {}


def flows():
    if not FLOWS:
        FLOWS["sm"] = Flow([(-120.95, 34.99), (-120.62, 34.95), (-120.43, 34.915), G.load()["avas"]["Santa Maria Valley"]["centroid"], (-120.10, 34.895)], 34, 0.075, 0.020, 4)
        FLOWS["sy"] = Flow(_axis("Sta. Rita Hills", "Ballard Canyon", "Los Olivos District", "Happy Canyon of Santa Barbara", start=(-120.95, 34.62), end=(-119.93, 34.668)),
                           40, 0.070, 0.018, 9)
        FLOWS["sy"].P[1, 1] = float(G.merc(34.60))
    return FLOWS


def fog_overlay(f, cam, t, a=1.0, grow=1.0, wide=1.0):
    """Soft fog: a drifting noise bank hugging the west, plus the particle streams."""
    ov = np.zeros((H, W, 3), np.float32)
    for k, fl in flows().items():
        fl.draw(ov, cam, t, alpha=a, grow=grow, rad=int(5 * wide + 2))
    glow = cv2.GaussianBlur(ov, (0, 0), 9)
    f += (ov * 150 + glow * 210) * (np.array(FOG, np.float32) / 255.0)


# ------------------------------------------------------------------------------------------ scenes
COLLAGE = [("sbwc_cm_hills_vineyard.jpg", 0.50, 0.50), ("sbwc_us_santa_maria_vines.jpg", 0.50, 0.50), ("sbwc_cm_syv_ridge.jpg", 0.50, 0.45),
           ("sbwc_pd_santa_ynez.jpg", 0.50, 0.50), ("sbwc_us_sb_valley.jpg", 0.50, 0.50), ("sbwc_px_smv_farmland.jpg", 0.50, 0.50),
           ("sbwc_cm_trees_road.jpg", 0.50, 0.50)]
COL_STEP, COL_T0, COL_STAG = 0.34, 0.26, 0.06
HOOK_CREDIT = "Photos: T. Mossholder, M. Field, burlap, Z3lvs, Jester7777 · Pexels, Unsplash, Wikimedia Commons"


def hook_photo(t):
    """A 2 x 3 collage of Santa Barbara County photos that cut to new pictures tile by tile, fast."""
    f = np.zeros((H, W, 3), np.float32)
    tw, th = W // 2, H // 3
    for k in range(6):
        n = int(max(0, math.floor((t - COL_T0 - COL_STAG * k) / COL_STEP) + 1))
        nm, fx, fy = COLLAGE[(k + n * 2) % len(COLLAGE)]
        ts = t - (COL_T0 + COL_STAG * k + (n - 1) * COL_STEP) if n else t
        img = ph(nm, 1.3, (tw, th)).view(1.0 + 0.10 * clamp(ts / 1.2), fx, fy).astype(np.float32)
        if n and ts < 0.07:
            img = img * 1.0 + 38.0 * (1 - ts / 0.07)
        x0, y0 = (k % 2) * tw, (k // 2) * th
        f[y0:y0 + th, x0:x0 + tw] = img
    f[:, W // 2 - 3:W // 2 + 3] = (10, 14, 18)
    for r in (1, 2):
        f[r * th - 3:r * th + 3, :] = (10, 14, 18)
    return np.clip(f * 0.80, 0, 255)


def hook_layers(f, t):
    shade(f, top=0.62, bottom=0.70)
    sz = min(fit(x, "cond", 190, 1000, 2) for x in ("SANTA BARBARA", "WINE COUNTRY", "EXPLAINED"))
    T(f, "SANTA BARBARA", "cond", sz, WHITE, 540, 520, align="center", tracking=2)
    T(f, "WINE COUNTRY", "cond", sz, WHITE, 540, 520 + sz + 14, align="center", tracking=2)
    T(f, "EXPLAINED", "cond", sz, WHITE, 540, 520 + 2 * (sz + 14), align="center", tracking=2)
    cv2.line(f, (300, 520 + 2 * (sz + 14) + 56), (780, 520 + 2 * (sz + 14) + 56), GOLD, 6, cv2.LINE_AA)
    T(f, "How a mountain range steers the fog", "med", 46, WHITE, 540, 520 + 2 * (sz + 14) + 130, align="center")


def scene0(t):
    f = hook_photo(t)
    hook_layers(f, t)
    credit(f, HOOK_CREDIT, y=CREDIT_Y)
    nodes(f, t)
    return f


def photo_card(f, name, t, t0, t1, fx, fy, cap, cred, y0=520, h=830, zoom=1.0, move=0.06):
    """A rounded photo card that slides up from the bottom, holds, and drops away; location caption only when geodata is confirmed."""
    a_in = out_cubic(prog(t, t0, t0 + 0.5))
    a_out = clamp(prog(t, t1 - 0.4, t1))
    if a_in <= 0 or a_out >= 1:
        return
    p = ph(name, 1.35, (900, h))
    img = p.view(zoom + move * clamp(prog(t, t0, t1)), fx, fy)
    off = (1 - a_in) * 900 + a_out * 900
    x0, y0c = 90, y0 + off
    mask = np.zeros((h, 900), np.float32)
    cv2.rectangle(mask, (0, 0), (900, h), 1.0, -1)
    m = np.zeros((h * 2, 900 * 2), np.uint8)
    from PIL import ImageDraw
    im = Image.fromarray(m)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, 1800 - 1, h * 2 - 1], radius=64, fill=255)
    mk = np.asarray(im.resize((900, h), Image.LANCZOS), np.float32)[..., None] / 255.0
    yi = int(y0c)
    ys0, ys1 = max(0, yi), min(H, yi + h)
    if ys1 <= ys0:
        return
    sub = img[ys0 - yi:ys1 - yi]
    mm = mk[ys0 - yi:ys1 - yi]
    shadow = np.zeros((H, W), np.float32)
    cv2.rectangle(shadow, (x0 - 6, yi - 6), (x0 + 906, yi + h + 14), 0.55, -1)
    shadow = cv2.GaussianBlur(shadow, (0, 0), 18)
    f *= (1 - shadow[..., None] * 0.7)
    f[ys0:ys1, x0:x0 + 900] = f[ys0:ys1, x0:x0 + 900] * (1 - mm) + sub * mm
    if cap:
        yb = min(yi + h - 28, H - 20)
        T(f, cap.upper(), "cond", 40, WHITE, x0 + 36, yb - 6, tracking=2)
    credit(f, cred, a=1 - a_out, y=CREDIT_Y)


def map_scene_common(t, cam, u, D, head, chipt, labels=True):
    f, ml = base_map(cam, t)
    return f, ml


# ---- bottle cards: the bottle appears as its producer is named. Photo slots fill from photos/ (Steve supplies bottle photography); no photo, no frame.
PHOTOS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "photos")
BOTTLES = {"bien_nacido": ("sbwc_bottle_bien_nacido.png", "BIEN NACIDO", "Pinot Noir · Chardonnay", "Santa Maria Valley AVA", C_SM),
           "sanford": ("bb_sanford_sb.png", "SANFORD", "Sanford & Benedict Pinot Noir", "Sta. Rita Hills AVA", C_SRH),
           "stolpman": ("sbwc_bottle_stolpman.png", "STOLPMAN VINEYARDS", "Estate Syrah", "Ballard Canyon AVA", C_BAL),
           "brave_maiden": ("sbwc_bottle_brave_maiden.png", "BRAVE & MAIDEN", "Cabernet Sauvignon", "Santa Ynez Valley AVA", C_LO),
           "star_lane": ("sbwc_bottle_star_lane.png", "STAR LANE", "Cabernet Sauvignon · Sauvignon Blanc", "Happy Canyon of Santa Barbara AVA", C_HC)}
_bott = {}


def bottle_img(fname, hh):
    if (fname, hh) not in _bott:
        p = os.path.join(PHOTOS_DIR, fname)
        if not os.path.exists(p):
            _bott[(fname, hh)] = None
        else:
            im = Image.open(p).convert("RGBA")
            s = min(hh / im.height, 250 / im.width)
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            a = np.asarray(im).astype(np.float32)
            _bott[(fname, hh)] = a
    return _bott[(fname, hh)]


def bottle_card(f, t, t0, t1, key, y=940, h=400):
    fname, name, wine, app, col = BOTTLES[key]
    a_in = out_cubic(prog(t, t0, t0 + 0.55))
    a_out = clamp(prog(t, t1 - 0.35, t1))
    al = a_in * (1 - a_out)
    if al <= 0:
        return
    y0 = int(y + (1 - a_in) * 70 + a_out * 70)
    round_rect(f, 50, y0, 1030, y0 + h, 30, (8, 14, 20), 0.86 * al)
    cv2.rectangle(f, (50, y0 + 20), (60, y0 + h - 20), tuple(int(c * al) for c in col), -1)
    img = bottle_img(fname, h - 36)
    x = 96
    if img is not None:
        gx, gy = 96 + img.shape[1] // 2, y0 + h // 2
        gl = np.zeros((h, 400), np.float32)
        cv2.circle(gl, (96 + img.shape[1] // 2 - 60, h // 2), 120, 1.0, -1)
        gl = cv2.GaussianBlur(gl, (0, 0), 46)[:, :400]
        reg = f[y0:y0 + h, 60:460]
        reg += (np.array((230, 220, 200), np.float32) - reg) * (gl[..., None] * 0.30 * al)
    if img is not None:
        ih, iw = img.shape[:2]
        by = y0 + (h - ih) // 2
        rgb, aa = img[..., :3], img[..., 3:4] / 255.0 * al
        f[by:by + ih, 96:96 + iw] = f[by:by + ih, 96:96 + iw] * (1 - aa) + rgb * aa
        x = 96 + iw + 44
    wmax = 1000 - x
    s1 = fit(name, "cond", 66, wmax, 1)
    T(f, name, "cond", s1, GOLD, x, y0 + 140, tracking=1, alpha=al)
    s2 = fit(wine, "med", 36, wmax)
    T(f, wine, "med", s2, WHITE, x, y0 + 204, alpha=al)
    s3 = fit(app, "condb", 32, wmax, 1)
    T(f, app, "condb", s3, tuple(min(255, int(c * 1.1)) for c in col), x, y0 + 262, tracking=1, alpha=al)


def info_row(f, t, t0, t1, i, title, sub, col, y=1070):
    a = out_cubic(prog(t, t0, t0 + 0.6)) * (1 - clamp(prog(t, t1 - 0.3, t1)))
    if a <= 0:
        return
    yy = y + i * 84 - (1 - a) * 30
    round_rect(f, 60, yy - 4, 1020, yy + 68, 22, (8, 14, 20), 0.80 * a)
    cv2.rectangle(f, (60, int(yy - 4)), (70, int(yy + 68)), tuple(int(c * a) for c in col), -1)
    text(f, title, "condb", 34, WHITE, 100, yy + 32, tracking=1, alpha=a)
    text(f, sub, "med", 30, (236, 226, 190), 100, yy + 64, alpha=a)


def sched_note(f, t, t0, t1):
    a = clamp(prog(t, t0, t0 + 0.5)) * (1 - clamp(prog(t, t1 - 0.4, t1)))
    if a > 0:
        T(f, "fog paths: schematic", "med", 30, (200, 216, 228), 540, 1366, align="center", alpha=a)


def fit_cam(bb, wpx=900, hpx=520):
    dlon, dlat = bb[2] - bb[0], bb[3] - bb[1]
    ppd = min(wpx / dlon, hpx / (dlat * 1.216))
    return ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, ppd)


def anim_arrow(f, p0, p1, color, t, t0, t1, width=8, speed=140.0):
    """An arrow that draws itself on from p0 to p1 starting at t0, then streams moving dashes along its length until it fades out at t1."""
    g = out_cubic(prog(t, t0, t0 + 1.3)) * (1 - clamp(prog(t, t1, t1 + 1.0)))
    grow = out_cubic(prog(t, t0, t0 + 1.3))
    if g <= 0:
        return
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    e = L * grow
    col = tuple(int(c * g) for c in color)
    xe, ye = x0 + ux * e, y0 + uy * e
    cv2.line(f, (int(x0), int(y0)), (int(xe), int(ye)), col, width, cv2.LINE_AA)
    if grow > 0.98:                                              # streaming chevrons: the direction of the ranges
        per = 110.0
        off = (t * speed) % per
        d = off
        while d < L - 40:
            cx, cy = x0 + ux * d, y0 + uy * d
            a = math.sin(math.pi * d / L)
            pts = np.array([[cx - ux * 22 - uy * 18, cy - uy * 22 + ux * 18], [cx, cy], [cx - ux * 22 + uy * 18, cy - uy * 22 - ux * 18]], np.int32)
            cv2.polylines(f, [pts], False, tuple(int(255 * g * a) for _ in range(3)), 5, cv2.LINE_AA)
            d += per
    hx, hy = xe, ye
    head = np.array([[hx, hy], [hx - ux * 40 - uy * 24, hy - uy * 40 + ux * 24], [hx - ux * 40 + uy * 24, hy - uy * 40 - ux * 24]], np.int32)
    cv2.fillPoly(f, [head], col, cv2.LINE_AA)


def mountains(f, cam, lon0, lon1, lat, t, t0, t1, n=13, seed=5):
    """A row of little peaks marching west to east (schematic icons), each popping up in turn."""
    rg = np.random.default_rng(seed)
    out = 1 - clamp(prog(t, t1, t1 + 0.8))
    for i in range(n):
        s = i / (n - 1)
        a = out_back(prog(t, t0 + 1.6 * s, t0 + 1.6 * s + 0.45)) * out
        if a <= 0:
            continue
        x, y = cam.xy(lon0 + (lon1 - lon0) * s, lat + 0.012 * math.sin(s * 5.0))
        if not (60 < x < W - 60 and 120 < y < H - 20):
            continue
        h = (88 + 62 * math.sin(math.pi * s) + rg.uniform(-12, 14)) * min(1.0, a)
        w = h * 0.95
        base = [(x - w, y), (x + w, y)]
        peak = (x + rg.uniform(-6, 6), y - h)
        dark = (74, 70, 66)
        lit = (176, 164, 140)
        m = min(1.0, max(0.0, a))
        cv2.fillPoly(f, [np.array([(x - w, y), peak, (x + w, y)], np.int32)], tuple(int(c * m + f[int(y) - 2, int(x)][k] * (1 - m)) for k, c in enumerate(dark)), cv2.LINE_AA)
        cv2.fillPoly(f, [np.array([(x - w, y), peak, (x + w * 0.05, y)], np.int32)], tuple(int(c * m + f[int(y) - 2, int(x)][k] * (1 - m)) for k, c in enumerate(lit)), cv2.LINE_AA)
        if h > 70:
            cv2.fillPoly(f, [np.array([(peak[0] - 0.22 * h, peak[1] + 0.26 * h), peak, (peak[0] + 0.2 * h, peak[1] + 0.24 * h), (peak[0], peak[1] + 0.17 * h)], np.int32)], (244, 246, 250), cv2.LINE_AA)


# ---- scene 1: the climate, the Transverse Ranges and the fog funnel
S1_KEYS = [(5.0, -119.3, 37.6, 78), (6.9, -119.3, 37.6, 78), (9.4, -120.9, 34.62, 340), (12.2, -120.9, 34.62, 340), (15.0, -120.45, 34.76, 980), (22.5, -120.35, 34.74, 1250)]


def scene1(t):
    u = t - 5.0
    cam = cam_at(S1_KEYS, t)
    f, ml = base_map(cam, t)
    fade_ava = clamp(prog(t, 14.0, 15.2))
    draw_avas(f, cam, ["Santa Maria Valley", "Santa Ynez Valley", "Sta. Rita Hills"], a_fill=0.26 * fade_ava, a_line=0.85 * fade_ava)
    g = clamp(prog(t, 12.0, 16.5))
    if g > 0:
        fog_overlay(f, cam, t, a=clamp(prog(t, 12.0, 13.2)), grow=g)
    x0, y0 = cam.xy(-120.62, 35.75)
    x1, y1 = cam.xy(-120.62, 35.15)
    anim_arrow(f, (x0, y0), (x1, y1), GOLD, t, 9.0, 11.8)
    wl = clamp(prog(t, 9.6, 10.4)) * (1 - clamp(prog(t, 11.8, 12.6)))
    if wl > 0:
        T(f, "COAST RANGES", "condb", 34, GOLD, x0 + 34, y0 + 70, tracking=3, alpha=wl)
        T(f, "run north to south", "med", 30, WHITE, x0 + 34, y0 + 112, alpha=wl)
    a0, b0 = cam.xy(-120.42, 34.55)
    a1, b1 = cam.xy(-119.55, 34.55)
    anim_arrow(f, (a0, b0), (a1, b1), C_SRH, t, 9.8, 11.8)
    if wl > 0:
        T(f, "TRANSVERSE RANGES", "condb", 34, C_SRH, (a0 + a1) / 2, b0 - 80, align="center", tracking=3, alpha=wl)
        T(f, "run east to west", "med", 30, WHITE, (a0 + a1) / 2, b0 - 38, align="center", alpha=wl)
    mountains(f, cam, -120.64, -120.0, 34.50, t, 18.0, 99.0, n=11)
    ml_a = clamp(prog(t, 18.0, 18.8))
    if ml_a > 0:
        xm, ym = cam.xy(-120.32, 34.50)
        T(f, "TRANSVERSE RANGES", "cond", 44, WHITE, xm, ym - 215, align="center", tracking=3, alpha=ml_a)
    wide = 1 - clamp(prog(t, 6.9, 8.6))
    if wide > 0:
        D = G.load()
        ec = np.zeros((H, W), np.uint8)
        for rings in D["county"]:
            if _vis(rings[0], cam):
                cv2.polylines(ec, [_px(rings[0], cam)], True, 255, 3, cv2.LINE_AA, 4)
        ec = ec.astype(np.float32)[..., None] / 255.0 * wide
        f[:] = f * (1 - ec) + np.array(GOLD, np.float32) * ec
        mx, my_ = cam.xy(-120.2, 34.65)
        pr = (t * 0.9) % 1.0
        for k in range(2):
            q = (pr + k * 0.5) % 1.0
            ov = f.copy()
            cv2.circle(ov, (int(mx), int(my_)), int(10 + 46 * q), GOLD, 4, cv2.LINE_AA)
            f[:] = f * (1 - (1 - q) * wide) + ov * ((1 - q) * wide)
        ov = f.copy()
        cv2.circle(ov, (int(mx), int(my_)), 10, GOLD, -1, cv2.LINE_AA)
        f[:] = f * (1 - wide) + ov * wide
        T(f, "SANTA BARBARA", "cond", 44, WHITE, mx + 60, my_ - 6, align="left", tracking=2, alpha=wide * clamp(prog(t, 5.6, 6.4)))
        T(f, "WINE COUNTRY", "cond", 44, WHITE, mx + 60, my_ + 40, align="left", tracking=2, alpha=wide * clamp(prog(t, 5.8, 6.6)))
        cx_, cy_ = cam.xy(-120.4, 39.2)
        T(f, "CALIFORNIA", "cond", 64, WHITE, cx_, cy_, align="center", tracking=6, alpha=wide * clamp(prog(t, 5.1, 5.8)) * 0.9)
    label(f, cam, "PACIFIC OCEAN", -121.15 if t < 12 else -120.95, 34.40 if t < 12 else 34.45, 36, (150, 190, 220), tracking=6, a=clamp(prog(t, 8.6, 9.6)) * 0.9, fname="med")
    tl = clamp(prog(t, 15.0, 16.0))
    if tl > 0:
        label(f, cam, "SANTA MARIA VALLEY", -120.28, 34.985, 40, WHITE, a=tl, tracking=2)
        label(f, cam, "SANTA YNEZ VALLEY", -120.17, 34.575, 40, WHITE, a=tl * (1 - clamp(prog(t, 17.4, 18.0))), tracking=2)
    sched_note(f, t, 15.0, 22.5)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "A CLIMATE LIKE NO OTHER", u, 17.5)
    headline(f, ["MOUNTAINS THAT RUN", "EAST TO WEST"], u, 17.5, delay=0.3)
    photo_card(f, "sbwc_us_sb_valley.jpg", t, 19.9, 22.5, 0.5, 0.45, "Santa Barbara, California", "Photo: Mason Field / Unsplash", y0=860, h=480, zoom=1.0)
    if t < 19.9:
        credit(f, "Boundaries: UC Davis AVA Project (CC0) · Coast: Natural Earth · mountain icons and arrows: schematic", a=0.85)
    return f


# ---- scene 2: Santa Maria Valley, the benchlands, Bien Nacido
S2_KEYS = [(22.5, -120.45, 34.74, 1250), (25.0, -120.30, 34.935, 2900), (35.0, -120.28, 34.93, 3000)]


def profile_card(f, t, u, u0=3.0, u1=8.4):
    """Schematic west-to-east profile of the Santa Maria Valley (labelled schematic): open valley, floor, then the Bench in the Tepusquet foothills."""
    a = out_cubic(prog(u, u0, u0 + 0.6)) * (1 - clamp(prog(u, u1, u1 + 0.3)))
    if a <= 0:
        return
    y0, y1 = 1020, 1330
    round_rect(f, 60, y0, 1020, y1, 30, (8, 14, 20), 0.80 * a)
    xs = np.linspace(110, 970, 60)
    prof = []
    for x in xs:
        s = (x - 110) / 860
        h = 36 + 120 * (s ** 3) * 1.0 + 12 * math.sin(s * 9)
        if s < 0.18:
            h = 104 - s / 0.18 * 52 + 28 * math.sin(s * 22)
        prof.append((x, y1 - 76 - h))
    poly = [(110, y1 - 70)] + prof + [(970, y1 - 70)]
    from reel_lib import fill_poly
    fill_poly(f, poly, (88, 98, 66), 0.95 * a)
    stroke_path(f, prof, (210, 226, 200), 4, a)
    rg = np.random.default_rng(2)
    for _ in range(46):
        s = rg.uniform(0.62, 0.97)
        x = 110 + s * 860
        yy = y1 - 70 - rg.uniform(4, 34)
        cv2.circle(f, (int(x), int(yy)), int(rg.uniform(3, 7)), tuple(int(c * a) for c in (196, 182, 160)), -1, cv2.LINE_AA)
    for _ in range(60):
        s = rg.uniform(0.2, 0.6)
        x = 110 + s * 860
        yy = y1 - 70 - rg.uniform(2, 20)
        cv2.circle(f, (int(x), int(yy)), 2, tuple(int(c * a) for c in (226, 208, 150)), -1, cv2.LINE_AA)
    text(f, "WEST", "condb", 30, MUTED, 110, y0 + 52, tracking=3, alpha=a)
    text(f, "EAST", "condb", 30, MUTED, 970, y0 + 52, align="right", tracking=3, alpha=a)
    text(f, "SANTA MARIA VALLEY, SCHEMATIC", "condb", 30, GOLD, 540, y0 + 52, align="center", tracking=2, alpha=a)
    cv2.arrowedLine(f, (150, y0 + 100), (420, y0 + 100), tuple(int(c * a) for c in FOG), 6, cv2.LINE_AA, tipLength=0.15)
    text(f, "fog rolls in", "med", 30, FOG, 440, y0 + 112, alpha=a)
    text(f, "sandy clay shale loam", "med", 30, (234, 218, 160), 300, y1 - 18, align="center", alpha=a)
    text(f, "THE BENCHLANDS", "condb", 32, WHITE, 822, y0 + 108, align="center", tracking=1, alpha=a)
    text(f, "higher, rocky shale", "med", 30, (226, 214, 190), 822, y1 - 18, align="center", alpha=a)


def scene2(t):
    u = t - 22.5
    cam = cam_at(S2_KEYS, t)
    f, ml = base_map(cam, t)
    draw_avas(f, cam, ["Santa Maria Valley"], a_fill=0.30, a_line=0.95, lw=3)
    fog_overlay(f, cam, t, a=1.0, grow=1.0, wide=1.6)
    lon, lat = G.TOWNS["Santa Maria"]
    dot(f, cam, lon, lat, 8)
    label(f, cam, "Santa Maria", lon, lat, 30, WHITE, dy=-26, fname="med", tracking=0, a=1 - clamp(prog(u, 3.0, 3.6)))
    lab = clamp(prog(u, 1.8, 2.6)) * (1 - clamp(prog(u, 3.0, 3.6)))
    label(f, cam, "SANTA MARIA VALLEY AVA", -120.28, 34.985, 40, WHITE, a=lab, tracking=2)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "SANTA MARIA VALLEY", u, 12.5)
    headline(f, ["FOG MEETS", "THE BENCHLANDS"], u, 12.5, delay=0.3, size=90)
    sched_note(f, t, 22.5 + 2.0, 22.5 + 8.6)
    profile_card(f, t, u, 3.0, 7.6)
    photo_card(f, "sbwc_us_santa_maria_vines.jpg", t, 22.5 + 8.2, 35.0, 0.5, 0.5, "Santa Maria Valley AVA", "Photo: Tim Mossholder / Unsplash", y0=520, h=440, zoom=1.0)
    bottle_card(f, t, 22.5 + 8.6, 35.0, "bien_nacido")
    if t < 22.5 + 8.2:
        credit(f, "Benchlands per santamariavalley.com · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    return f


# ---- scene 3: Sta. Rita Hills, Sanford
S3_KEYS = [(35.0, -120.28, 34.74, 1800), (37.5, -120.30, 34.57, 2700), (47.5, -120.30, 34.57, 2700)]


def scene3(t):
    u = t - 35.0
    cam = cam_at(S3_KEYS, t)
    f, ml = base_map(cam, t)
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.08, a_line=0.55, lw=2)
    draw_avas(f, cam, ["Sta. Rita Hills", "Ballard Canyon", "Los Olivos District"], a_fill=0.28, a_line=0.95, lw=3)
    draw_avas(f, cam, ["Santa Maria Valley"], a_fill=0.16, a_line=0.7, lw=2)
    fog_overlay(f, cam, t, a=0.9, grow=1.0, wide=1.2)
    for nm in ("Lompoc", "Buellton"):
        lon, lat = G.TOWNS[nm]
        dot(f, cam, lon, lat, 7)
        label(f, cam, nm, lon, lat, 30, WHITE, dy=-22 if nm == "Lompoc" else 44, fname="med", tracking=0)
    a1 = clamp(prog(u, 1.8, 2.6))
    label(f, cam, "PURISIMA HILLS", -120.32, 34.695, 30, WHITE, a=a1, tracking=3)
    label(f, cam, "SANTA ROSA HILLS", -120.33, 34.553, 30, WHITE, a=a1, tracking=3)
    label(f, cam, "STA. RITA HILLS", -120.33, 34.665, 42, WHITE, a=a1, tracking=2)
    ea = clamp(prog(u, 3.2, 4.2)) * (1 - clamp(prog(u, 8.0, 8.4)))        # the east-west aspect, open to the sea
    if ea > 0:
        ax, ay = cam.xy(-120.425, 34.60)
        bx, by = cam.xy(-120.235, 34.60)
        cv2.arrowedLine(f, (int(bx), int(by)), (int(ax), int(ay)), tuple(int(c * ea) for c in WHITE), 7, cv2.LINE_AA, tipLength=0.10)
        T(f, "EAST–WEST ASPECT", "condb", 32, WHITE, (ax + bx) / 2, ay + 46, align="center", tracking=2, alpha=ea)
        T(f, "open to the Pacific", "med", 30, FOG, (ax + bx) / 2, ay + 84, align="center", alpha=ea)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "STA. RITA HILLS", u, 12.5)
    headline(f, ["FIRST TO MEET", "THE FOG"], u, 12.5, delay=0.3, size=92)
    sched_note(f, t, 35.0 + 2.0, 35.0 + 8.0)
    info_row(f, t, 35.0 + 4.6, 35.0 + 8.4, 0, "DIATOMACEOUS EARTH", "from ancient sea beds", C_SRH)
    info_row(f, t, 35.0 + 6.4, 35.0 + 8.4, 1, "CALCIUM-RICH SOILS", "a diverse mix, with limestone", C_SRH)
    bottle_card(f, t, 35.0 + 8.6, 47.5, "sanford")
    credit(f, "WSET D3 · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    return f


# ---- scene 4: Ballard Canyon, Stolpman
def _ballard_keys():
    c = fit_cam(G.load()["avas"]["Ballard Canyon"]["bbox"], 620, 520)
    return [(47.5, -120.30, 34.57, 2700), (50.2, c[0], c[1] + 0.0, c[2]), (60.0, c[0], c[1], c[2])]


def scene4(t):
    u = t - 47.5
    keys = _ballard_keys()
    cam = cam_at(keys, t)
    f, ml = base_map(cam, t)
    D = G.load()["avas"]
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.06, a_line=0.5, lw=2)
    draw_avas(f, cam, ["Sta. Rita Hills", "Los Olivos District"], a_fill=0.14, a_line=0.6, lw=2)
    draw_avas(f, cam, ["Ballard Canyon"], a_fill=0.34, a_line=1.0, lw=4)
    fog_overlay(f, cam, t, a=0.30, grow=1.0, wide=1.0)
    bb = D["Ballard Canyon"]["bbox"]
    la = clamp(prog(u, 2.8, 3.6)) * (1 - clamp(prog(u, 11.8, 12.4)))
    if la > 0:
        cx = (bb[0] + bb[2]) / 2
        x0, y0 = cam.xy(cx, bb[3] - 0.004)
        x1, y1 = cam.xy(cx, bb[1] + 0.004)
        cv2.arrowedLine(f, (int(x0), int(y0)), (int(x1), int(y1)), tuple(int(c * la) for c in WHITE), 7, cv2.LINE_AA, tipLength=0.10)
        xr, yr = cam.xy(bb[2] + 0.004, (bb[1] + bb[3]) / 2)
        T(f, "NORTH–SOUTH", "condb", 32, WHITE, min(xr, W - 190), yr - 6, align="center", tracking=2, alpha=la)
        T(f, "canyon", "med", 30, FOG, min(xr, W - 190), yr + 32, align="center", alpha=la)
    lx, ly = cam.xy((bb[0] + bb[2]) / 2, bb[1])
    T(f, "BALLARD CANYON", "cond", 42, WHITE, 540, ly + 52, align="center", tracking=2, alpha=clamp(prog(u, 2.2, 3.0)) * (1 - clamp(prog(u, 6.4, 6.8))))
    shade(f, top=0.70, bottom=0.62)
    chip(f, "BALLARD CANYON", u, 12.5)
    headline(f, ["SHELTERED", "AND WARMER"], u, 12.5, delay=0.3, size=96)
    info_row(f, t, 47.5 + 3.4, 47.5 + 6.7, 0, "LIMESTONE AND CLAY", "the canyon's typical mix, with sandy loam", C_BAL)
    info_row(f, t, 47.5 + 5.0, 47.5 + 6.7, 1, "WARMER", "sheltered from the cool Pacific breezes", C_BAL)
    bottle_card(f, t, 47.5 + 6.9, 60.0, "stolpman")
    credit(f, "WSET D3 · Decanter · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    return f


# ---- scene 5: the Santa Ynez Valley, Brave & Maiden
def _syv_keys():
    c = fit_cam(G.load()["avas"]["Santa Ynez Valley"]["bbox"], 940, 480)
    b = _ballard_keys()[-1]
    return [(60.0, b[1], b[2], b[3]), (62.6, c[0], c[1], c[2]), (70.0, c[0], c[1], c[2])]


def scene5(t):
    u = t - 60.0
    cam = cam_at(_syv_keys(), t)
    f, ml = base_map(cam, t)
    D = G.load()["avas"]
    polys = D["Santa Ynez Valley"]["polys"]
    m = mask_of(polys, cam).astype(np.float32)[..., None] / 255.0
    bb = D["Santa Ynez Valley"]["bbox"]
    x_w, _ = cam.xy(bb[0], bb[1])
    x_e, _ = cam.xy(bb[2], bb[1])
    gx = np.clip((np.arange(W, dtype=np.float32) - x_w) / max(1.0, x_e - x_w), 0, 1)[None, :, None]
    cool, warm = np.array((70, 150, 230), np.float32), np.array((255, 138, 64), np.float32)
    wash = cool * (1 - gx) + warm * gx
    k = clamp(prog(u, 2.4, 5.0))
    f[:] = f * (1 - m * (0.14 + 0.34 * k)) + wash * m * (0.14 + 0.34 * k)
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.0, a_line=1.0, lw=4, colors={"Santa Ynez Valley": WHITE})
    draw_avas(f, cam, ["Sta. Rita Hills", "Ballard Canyon", "Los Olivos District", "Happy Canyon of Santa Barbara"], a_fill=0.0, a_line=0.45, lw=2)
    fog_overlay(f, cam, t, a=0.7 * (1 - clamp(prog(u, 3.0, 6.0))), grow=1.0, wide=1.1)
    ya = cam.xy(bb[0], bb[1])[1] + 70
    ra = clamp(prog(u, 3.2, 5.2))
    if ra > 0 and u < 5.1:
        cx = x_w + (x_e - x_w) * ra
        cv2.arrowedLine(f, (int(x_w), int(ya)), (int(cx), int(ya)), GOLD, 7, cv2.LINE_AA, tipLength=0.04)
        T(f, "COOLER", "condb", 32, (150, 200, 255), x_w + 80, ya + 48, align="center", tracking=2, alpha=ra)
        T(f, "WARMER", "condb", 32, (255, 170, 110), x_e - 80, ya + 48, align="center", tracking=2, alpha=ra)
        T(f, "about +1°F per mile east", "med", 32, WHITE, 540, ya + 52, align="center", alpha=clamp(prog(u, 4.6, 5.4)))
    label(f, cam, "SANTA YNEZ VALLEY", (bb[0] + bb[2]) / 2, bb[3] + 0.03, 34, WHITE, a=clamp(prog(u, 1.6, 2.4)), tracking=2)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "SANTA YNEZ VALLEY", u, 10.0)
    headline(f, ["SUNNIER,", "WARMER DAYS"], u, 10.0, delay=0.3, size=96)
    sched_note(f, t, 60.0 + 2.0, 60.0 + 5.0)
    info_row(f, t, 60.0 + 2.6, 60.0 + 5.0, 0, "COOL COASTAL TO WARM INLAND", "one of California's most varied AVAs", C_LO)
    bottle_card(f, t, 60.0 + 5.2, 70.0, "brave_maiden")
    credit(f, "WSET D3 · Decanter · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    return f


# ---- scene 6: Happy Canyon, Star Lane, then the 27 miles
RAMP = [("Sta. Rita Hills", "STA. RITA HILLS", C_SRH), ("Ballard Canyon", "BALLARD CANYON", C_BAL),
        ("Los Olivos District", "LOS OLIVOS DISTRICT", C_LO), ("Happy Canyon of Santa Barbara", "HAPPY CANYON", C_HC)]


def _hc_keys():
    c = fit_cam(G.load()["avas"]["Happy Canyon of Santa Barbara"]["bbox"], 560, 520)
    s = _syv_keys()[-1]
    return [(70.0, s[1], s[2], s[3]), (72.6, c[0], c[1], c[2]), (79.0, c[0], c[1], c[2]), (81.6, -120.19, 34.535, 1900), (85.0, -120.19, 34.535, 1900)]


def scene6(t):
    u = t - 70.0
    cam = cam_at(_hc_keys(), t)
    f, ml = base_map(cam, t)
    D = G.load()["avas"]
    wide = clamp(prog(u, 9.2, 11.6))
    cols = {n: c for n, _l, c in RAMP}
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.0, a_line=0.5, lw=2)
    for i, (n, _l, c) in enumerate(RAMP):
        hc = n.startswith("Happy")
        draw_avas(f, cam, [n], a_fill=(0.40 if hc else 0.12 + 0.30 * wide), a_line=1.0 if hc else 0.8 * wide + 0.3, lw=4 if hc else 3, colors=cols)
    fog_overlay(f, cam, t, a=0.45 * (1 - wide), grow=1.0, wide=1.0)
    bb = D["Happy Canyon of Santa Barbara"]["bbox"]
    hl = clamp(prog(u, 2.4, 3.2)) * (1 - wide) * (1 - clamp(prog(u, 4.8, 5.2)))
    label(f, cam, "HAPPY CANYON", (bb[0] + bb[2]) / 2, bb[1], 42, WHITE, dy=52, a=hl, tracking=2)
    xw, xe = D["Sta. Rita Hills"]["bbox"][0], bb[2]
    ax, ay = cam.xy(xw, 34.545)
    bx, by = cam.xy(xe, 34.545)
    ay = 905.0
    rl = clamp(prog(u, 11.0, 13.2))
    if rl > 0 and wide > 0.9:
        mid = (ax + bx) / 2
        cx = ax + (bx - ax) * rl
        stroke_path(f, [(ax, ay), (min(cx, mid - 105), ay)], GOLD, 6, 1.0)
        if cx > mid + 105:
            stroke_path(f, [(mid + 105, ay), (cx, ay)], GOLD, 6, 1.0)
        cv2.line(f, (int(ax), int(ay - 20)), (int(ax), int(ay + 20)), GOLD, 6, cv2.LINE_AA)
        if rl > 0.98:
            cv2.line(f, (int(bx), int(ay - 20)), (int(bx), int(ay + 20)), GOLD, 6, cv2.LINE_AA)
        T(f, "27 miles", "cond", 58, GOLD, mid, ay + 20, align="center", alpha=clamp(prog(u, 11.8, 12.4)), tracking=1)
        T(f, "about 25°F warmer by a summer afternoon", "med", 32, WHITE, 540, ay + 72, align="center", alpha=clamp(prog(u, 12.6, 13.4)))
    if wide > 0.5:                                                      # legend west to east, in the polygon colors
        for i, (n, nm, c) in enumerate(RAMP):
            a = clamp(prog(u, 11.2 + 0.25 * i, 11.8 + 0.25 * i))
            x = 70 + (i % 2) * 500
            y = 1070 + (i // 2) * 62
            cv2.circle(f, (x + 14, int(y - 10)), 14, tuple(int(v * a) for v in c), -1, cv2.LINE_AA)
            text(f, f"{i + 1}  {nm}" if False else nm, "condb", 34, WHITE, x + 44, y, tracking=1, alpha=a)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "HAPPY CANYON", u, 15.0)
    headline(f, ["WARM DAYS,", "COOL NIGHTS"], u, 15.0, delay=0.3, size=96)
    sched_note(f, t, 70.0 + 0.6, 70.0 + 4.6)
    info_row(f, t, 70.0 + 2.4, 70.0 + 5.2, 0, "HIGH ALTITUDE", "and afternoon winds cool the nights", C_HC)
    info_row(f, t, 70.0 + 3.6, 70.0 + 5.2, 1, "HIGH DIURNAL RANGE", "warm, sunny days; cool nights", C_HC)
    bottle_card(f, t, 70.0 + 5.4, 70.0 + 9.2, "star_lane")
    credit(f, "WSET D3 · Decanter · Jancis Robinson · UC Davis AVA Project (CC0)", a=0.85)
    return f


# ---- scene 5: recap, then back to the opening picture
ACRES = [("Chardonnay", 3200), ("Pinot Noir", 2898), ("Sauvignon Blanc", 878), ("Syrah", 835), ("Cabernet Sauvignon", 499)]


def scene7(t):
    u = t - R0
    p = in_out_cubic(prog(u, 0.0, 7.5))
    f = ph("sbwc_pd_santa_ynez.jpg", 1.3).view(1.10 - 0.05 * p, 0.5, 0.55).copy()
    shade(f, top=0.60, bottom=0.78)
    darken(f, np.full((H, 1, 1), 0.34, np.float32), SHADE)
    cards_a = clamp(prog(t, R0 + 0.1, R0 + 0.5)) * (1.0 - clamp(prog(t, R0 + 5.0, R0 + 5.5)))
    if cards_a > 0:
        chip(f, "27 MILES, OVER 70 VARIETIES", 9.0, 99.0, fill=CHIP_FILL)
        T(f, "PLANTED ACRES", "cond", 110, WHITE, 540, 340, align="center", alpha=cards_a, tracking=1)
        mx = 3200.0
        for i, (nm, ac) in enumerate(ACRES):
            q = out_cubic(prog(t, R0 + 0.5 + 0.22 * i, R0 + 1.2 + 0.22 * i))
            y = 480 + i * 150
            round_rect(f, 70, y, 1010, y + 122, 26, (8, 14, 20), 0.80 * q * cards_a)
            wbar = 360 * (ac / mx) * q
            round_rect(f, 90, y + 78, 90 + max(8, wbar), y + 100, 10, GOLD if i < 2 else (214, 170, 96), q * cards_a)
            text(f, nm.upper(), "cond", 52, WHITE, 90, y + 62, tracking=1, alpha=q * cards_a)
            text(f, f"{int(ac * q):,}", "cond", 60, GOLD, 990, y + 62, align="right", tracking=1, alpha=q * cards_a)
        credit(f, "Source: Santa Barbara County Vintners, sbcountywines.com", a=cards_a, y=CREDIT_Y)
    fa = clamp(prog(t, R0 + 5.0, R0 + 5.5)) * (1.0 - clamp(prog(t, R0 + 6.4, R0 + 6.8)))
    if fa > 0:
        q = out_back(prog(t, R0 + 5.0, R0 + 5.5))
        round_rect(f, 540 - 250 * q, 1000 - 78 * q, 540 + 250 * q, 1000 + 78 * q, 78, GOLD, fa)
        text(f, "FOLLOW", "cond", 110, INK, 540, 1038, align="center", tracking=4, alpha=fa * min(1, q * 1.2), scale=q)
        T(f, "The Field Guide", "med", 52, WHITE, 540, 1150, align="center", alpha=fa)
        T(f, "more wine, explained", "med", 40, MUTED, 540, 1210, align="center", alpha=fa)
    hook_a = clamp(prog(t, R0 + 6.4, R0 + 7.4))
    if hook_a > 0:
        g = hook_photo(0.0)
        hook_layers(g, 0.0)
        f[:] = f * (1 - hook_a) + g * hook_a
        credit(f, HOOK_CREDIT, a=hook_a, y=CREDIT_Y)
    nodes(f, t)
    return f


# ------------------------------------------------------------------------------------------ captions: the full script, in a block of its own
CAP_SIZE, CAP_W, CAP_LEAD = 44, 830, 52
_caps = []


def _wrap(txt):
    lines, cur = [], ""
    for w in txt.split():
        c = (cur + " " + w).strip()
        if cur and text_width(c, "med", CAP_SIZE) > CAP_W:
            lines.append(cur)
            cur = w
        else:
            cur = c
    lines.append(cur)
    if len(lines) == 2:
        w = txt.split()
        i = min(range(1, len(w)), key=lambda k: max(text_width(" ".join(w[:k]), "med", CAP_SIZE), text_width(" ".join(w[k:]), "med", CAP_SIZE)))
        lines = [" ".join(w[:i]), " ".join(w[i:])]
    return lines


def _fit_cards(txt):
    if len(_wrap(txt)) <= 2:
        return [txt]
    w = txt.split()
    best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return _fit_cards(" ".join(w[:best])) + _fit_cards(" ".join(w[best:]))


def build_captions():
    out = []
    for lid in VO_ORDER:
        txt, at, dur = VO_TEXT[lid], VO_AT[lid], VO_DUR[lid]
        segs = re.split(r"(?<!Sta\.)(?<=[,.:;!?])\s+", txt.strip())
        cards, cur = [], ""
        for sg in segs:
            cand = (cur + " " + sg).strip()
            if cur and (len(_wrap(cand)) > 2 or (cur[-1] in ".!?" and not cur.endswith("Sta."))):
                cards.append(cur)
                cur = sg
            else:
                cur = cand
        cards.append(cur)
        cards = [c for cc in cards for c in _fit_cards(cc)]
        tot = sum(len(c) for c in cards)
        s0, s1 = 0.03, max(0.2, dur - 0.10)
        bounds, acc = [0.0], 0
        for c in cards[:-1]:
            acc += len(c)
            rr = s0 + (acc / tot) * (s1 - s0)
            near = [pc for pc, pl in VO_PAUSES[lid] if abs(pc - rr) < 0.5]
            if near:
                rr = min(near, key=lambda pc: abs(pc - rr))
            bounds.append(max(rr, bounds[-1] + 0.25))
        bounds.append(dur + 0.30)
        for c, a, b in zip(cards, bounds[:-1], bounds[1:]):
            out.append((at + a - (0.05 if a == 0.0 else 0.0), at + b, c))
    return out


def draw_captions(f, t):
    if not _caps:
        _caps.extend(build_captions())
    for t0, t1, c in _caps:
        if t0 <= t < t1:
            a = clamp(prog(t, t0, t0 + 0.12)) if t0 > 0.1 else 1.0          # frame 1 carries its caption: the hook is complete at t=0
            lines = _wrap(c)
            n = len(lines)
            base = 1456 - (n - 1) * CAP_LEAD / 2 + 14
            wd = max(text_width(ln, "med", CAP_SIZE) for ln in lines) + 64
            top, bot = base - CAP_SIZE - 20, base + (n - 1) * CAP_LEAD + 22
            round_rect(f, 540 - wd / 2, top, 540 + wd / 2, bot, 30, (4, 8, 12), 0.62 * a)
            for i, ln in enumerate(lines):
                T(f, ln, "med", CAP_SIZE, WHITE, 540, base - 8 + i * CAP_LEAD, align="center", alpha=a)
            return


# ------------------------------------------------------------------------------------------ driver
FUNCS = [scene0, scene1, scene2, scene3, scene4, scene5, scene6, scene7]


def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if t < b - 1e-9:
            return i
    return len(SCENES) - 1


def frame_at(fi):
    t = fi / FPS
    i = scene_of(t)
    f = FUNCS[i](t + (OFF if i >= 1 else 0.0))
    draw_captions(f, t)
    return finish(f, fi)


def render(out, idx):
    a, b = SCENES[idx]
    f0, f1 = int(round(a * FPS)), int(round(b * FPS))
    tmp = out.replace(".mp4", ".part.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "30", "-an", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(frame_at(fi).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.rename(tmp, out)
        print("scene", idx, "frames", f1 - f0, "->", out)
    else:
        raise SystemExit("ffmpeg failed")


if __name__ == "__main__":
    if sys.argv[1] == "--preview":
        import time
        outdir = sys.argv[3] if len(sys.argv) > 3 else "/home/claude/sb/prev"
        os.makedirs(outdir, exist_ok=True)
        for s in sys.argv[2].split(","):
            tt = float(s)
            t0 = time.time()
            Image.fromarray(frame_at(int(round(tt * FPS)))).save(f"{outdir}/t{tt:06.2f}.png")
            print(f"t={tt:6.2f}  {time.time() - t0:.2f}s", flush=True)
    elif sys.argv[1] == "--render":
        render(sys.argv[2], int(sys.argv[3]))
