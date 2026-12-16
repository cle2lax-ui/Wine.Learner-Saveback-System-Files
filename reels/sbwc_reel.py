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
from sbwc_timing import DUR, SCENES, VO_AT, VO_DUR, VO_TEXT, VO_PAUSES, VO_ORDER                              # noqa: E402

N = int(DUR * FPS)
SHADE = (6, 10, 14)
WHITE, MUTED, GOLD, INK = (255, 255, 255), (186, 200, 212), (226, 186, 104), (24, 24, 30)
CHIP_FILL = (28, 92, 128)
OCEAN, OCEAN_DEEP = (14, 44, 70), (8, 28, 48)
LAND, LAND_EDGE = (66, 74, 58), (176, 204, 196)
FOG = (236, 244, 250)
C_SM, C_SRH, C_BAL, C_LO, C_HC = (96, 206, 226), (84, 166, 255), (92, 214, 168), (236, 204, 96), (255, 138, 64)
CHIP_Y, HEAD_Y0, NODE_Y, CREDIT_Y = 205, 318, 1598, 1558
LIT_AT = [5.0, 20.0, 32.5, 45.0]
FILL_DONE = [20.0, 32.5, 45.0]
NODE_LABELS = ["FOG", "BENCH", "SOILS", "HEAT"]
NODE_GAP = 230
R0 = 60.0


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


def chip(dst, label, u, D, y=CHIP_Y, delay=0.0, fill=CHIP_FILL):
    q = out_back(prog(u, delay, delay + 0.4))
    if q <= 0:
        return
    size = fit(label, "black", 38, 900, 2)
    tw = text_width(label, "black", size, 2) + 64
    hh = size * 0.98
    a = 1.0 - clamp(prog(u, D - 0.3, D))
    round_rect(dst, 540 - tw / 2 * q, y - hh * q, 540 + tw / 2 * q, y + hh * q, int(hh), fill, a)
    text(dst, label, "black", size, WHITE, 540, y + size * 0.36, align="center", tracking=2, alpha=min(1, q * 1.2) * a, scale=q)


def headline(dst, lines, u, D, y0=HEAD_Y0, size=96, delay=0.12, colors=(GOLD, WHITE)):
    for i, ln in enumerate(lines):
        s = fit(ln, "cond", size, 960, 1)
        p = out_cubic(prog(u, delay + 0.08 * i, delay + 0.55 + 0.08 * i))
        T(dst, ln, "cond", s, colors[min(i, len(colors) - 1)], 540 + (1 - p) * 70, y0 + i * (size + 6), align="center", tracking=1,
          alpha=p * (1.0 - clamp(prog(u, D - 0.3, D))))


def credit(dst, txt, a=1.0, y=CREDIT_Y):
    text(dst, txt, "med", 30, (214, 226, 236), 540, y, align="center", alpha=0.92 * a, glow=(7, (0, 0, 0), 0.8))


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


def base_map(cam, t):
    """Ocean + land with coast glow. Returns the float frame and the land mask (float 0..1)."""
    D = G.load()
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    f = (np.array(OCEAN, np.float32) * (1 - yy) + np.array(OCEAN_DEEP, np.float32) * yy) * np.ones((H, W, 1), np.float32)
    f *= 0.94 + 0.12 * tex(260, 3)[..., None]
    ml = mask_of(D["land"], cam).astype(np.float32)[..., None] / 255.0
    land = np.array(LAND, np.float32) * (0.90 + 0.22 * tex(90, 5)[..., None] + 0.10 * tex(26, 8)[..., None] - 0.1)
    f = f * (1 - ml) + land * ml
    edge = np.zeros((H, W), np.uint8)
    for rings in D["land"]:
        if _vis(rings[0], cam):
            cv2.polylines(edge, [_px(rings[0], cam)], True, 255, 2, cv2.LINE_AA, 4)
    e = edge.astype(np.float32) / 255.0
    g = cv2.GaussianBlur(e, (0, 0), 7)
    f += (g[..., None] * 0.5 + e[..., None] * 0.6) * np.array(LAND_EDGE, np.float32) * 0.8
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
def hook_photo(t):
    return ph("sbwc_px_sunset_vineyard.jpg", 1.3).view(1.10 - 0.04 * clamp(t / 5.0), 0.42, 0.55).copy()


def hook_layers(f, t):
    shade(f, top=0.62, bottom=0.70)
    sz = min(fit(x, "cond", 150, 940, 2) for x in ("SANTA BARBARA", "WINE COUNTRY", "EXPLAINED"))
    T(f, "SANTA BARBARA", "cond", sz, GOLD, 540, 520, align="center", tracking=2)
    T(f, "WINE COUNTRY", "cond", sz, WHITE, 540, 520 + sz + 14, align="center", tracking=2)
    T(f, "EXPLAINED", "cond", sz, WHITE, 540, 520 + 2 * (sz + 14), align="center", tracking=2)
    cv2.line(f, (300, 520 + 2 * (sz + 14) + 56), (780, 520 + 2 * (sz + 14) + 56), GOLD, 6, cv2.LINE_AA)
    T(f, "How a mountain range steers the fog", "med", 46, WHITE, 540, 520 + 2 * (sz + 14) + 130, align="center")


def scene0(t):
    f = hook_photo(t)
    hook_layers(f, t)
    credit(f, "Photo: Tim Mossholder / Pexels", y=CREDIT_Y)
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
        round_rect(f, x0 + 28, yb - 52, x0 + 28 + text_width(cap, "condb", 32, 1) + 44, yb + 14, 30, (6, 12, 16), 0.72)
        text(f, cap, "condb", 32, WHITE, x0 + 50, yb - 8, tracking=1)
    credit(f, cred, a=1 - a_out, y=CREDIT_Y)


def map_scene_common(t, cam, u, D, head, chipt, labels=True):
    f, ml = base_map(cam, t)
    return f, ml


# ---- scene 1: the fog funnel
S1_KEYS = [(5.0, -120.9, 34.62, 340), (9.5, -120.9, 34.62, 340), (13.0, -120.45, 34.76, 980), (20.0, -120.35, 34.74, 1250)]


def scene1(t):
    u = t - 5.0
    cam = cam_at(S1_KEYS, t)
    f, ml = base_map(cam, t)
    D = G.load()
    fade_ava = clamp(prog(t, 12.0, 13.2))
    draw_avas(f, cam, ["Santa Maria Valley", "Santa Ynez Valley", "Sta. Rita Hills"], a_fill=0.26 * fade_ava, a_line=0.85 * fade_ava)
    # fog: streams appear when the camera has settled on the county
    g = clamp(prog(t, 10.0, 14.5))
    if g > 0:
        fog_overlay(f, cam, t, a=clamp(prog(t, 10.0, 11.2)), grow=g)
    # wide view labels: the coast runs north-south, then turns east at Point Conception
    wl = clamp(prog(t, 5.3, 6.2)) * (1 - clamp(prog(t, 9.5, 10.6)))
    if wl > 0:
        x0, y0 = cam.xy(-120.62, 35.75)
        x1, y1 = cam.xy(-120.62, 35.15)
        cv2.arrowedLine(f, (int(x0), int(y0)), (int(x1), int(y1)), tuple(int(c * wl) for c in GOLD), 8, cv2.LINE_AA, tipLength=0.22)
        T(f, "COAST RANGES", "condb", 34, GOLD, x0 + 34, y0 + 70, tracking=3, alpha=wl)
        T(f, "run north to south", "med", 30, WHITE, x0 + 34, y0 + 112, alpha=wl)
        a0, b0 = cam.xy(-120.42, 34.55)
        a1, b1 = cam.xy(-119.55, 34.55)
        cv2.arrowedLine(f, (int(a0), int(b0)), (int(a1), int(b1)), tuple(int(c * wl) for c in C_SRH), 8, cv2.LINE_AA, tipLength=0.14)
        T(f, "TRANSVERSE RANGES", "condb", 34, C_SRH, (a0 + a1) / 2, b0 - 80, align="center", tracking=3, alpha=wl)
        T(f, "run east to west", "med", 30, WHITE, (a0 + a1) / 2, b0 - 38, align="center", alpha=wl)
    label(f, cam, "PACIFIC OCEAN", -121.15 if t < 10 else -120.95, 34.40 if t < 10 else 34.45, 36, (150, 190, 220), tracking=6, a=clamp(prog(t, 5.5, 6.5)) * 0.9, fname="med")
    tl = clamp(prog(t, 13.0, 14.0))
    if tl > 0:
        label(f, cam, "SANTA MARIA VALLEY", -120.28, 34.985, 34, C_SM, a=tl, tracking=2)
        label(f, cam, "SANTA YNEZ VALLEY", -120.17, 34.52, 34, WHITE, a=tl, tracking=2)
        T(f, "fog paths: schematic", "med", 30, (200, 216, 228), 540, 1366, align="center", alpha=tl)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "THE FOG FUNNEL", u, 15.0)
    headline(f, ["MOUNTAINS THAT RUN", "EAST TO WEST"], u, 15.0, delay=0.3)
    photo_card(f, "sbwc_us_sb_valley.jpg", t, 15.4, 20.0, 0.5, 0.45, "Santa Barbara, California", "Photo: Mason Field / Unsplash", y0=540, h=760, zoom=1.0)
    if t < 15.4:
        credit(f, "Boundaries: UC Davis AVA Project (CC0) · Coast: Natural Earth", a=0.85)
    nodes(f, t)
    return f


# ---- scene 2: the Santa Maria Bench
S2_KEYS = [(20.0, -120.45, 34.74, 1250), (22.4, -120.30, 34.935, 2900), (32.5, -120.28, 34.93, 3000)]


def profile_card(f, t, u):
    """Schematic west-to-east profile of the Santa Maria Valley (labelled schematic): open valley, floor, then the Bench in the Tepusquet foothills."""
    a = out_cubic(prog(u, 4.4, 5.0)) * (1 - clamp(prog(u, 12.2, 12.5)))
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
            h = 104 - s / 0.18 * 52 + 28 * math.sin(s * 22)            # west: the low Solomon Hills
        prof.append((x, y1 - 76 - h))
    poly = [(110, y1 - 70)] + prof + [(970, y1 - 70)]
    fill = np.array((92, 104, 70), np.float32)
    from reel_lib import fill_poly
    fill_poly(f, poly, (88, 98, 66), 0.95 * a)
    stroke_path(f, prof, (210, 226, 200), 4, a)
    rg = np.random.default_rng(2)
    for _ in range(46):                                                 # rocky alluvium: stones on the bench (right), fine sand on the floor (middle)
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
    text(f, "fog, unblocked", "med", 30, FOG, 440, y0 + 112, alpha=a)
    text(f, "sandy clay shale loam", "med", 30, (234, 218, 160), 300, y1 - 18, align="center", alpha=a)
    text(f, "SANTA MARIA BENCH", "condb", 32, WHITE, 822, y0 + 108, align="center", tracking=1, alpha=a)
    text(f, "rocky alluvium", "med", 30, (226, 214, 190), 822, y1 - 18, align="center", alpha=a)


def scene2(t):
    u = t - 20.0
    cam = cam_at(S2_KEYS, t)
    f, ml = base_map(cam, t)
    draw_avas(f, cam, ["Santa Maria Valley"], a_fill=0.30, a_line=0.95, lw=3)
    fog_overlay(f, cam, t, a=1.0, grow=1.0, wide=1.6)
    for nm in ("Santa Maria",):
        lon, lat = G.TOWNS[nm]
        dot(f, cam, lon, lat, 8)
        label(f, cam, "Santa Maria", lon, lat, 30, WHITE, dy=-26, dx=0, fname="med", tracking=0, a=1 - clamp(prog(u, 4.0, 4.6)))
    lab = clamp(prog(u, 1.8, 2.6)) * (1 - clamp(prog(u, 4.0, 4.6)))
    label(f, cam, "SANTA MARIA VALLEY AVA", -120.28, 34.985, 34, C_SM, a=lab, tracking=2)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "THE SANTA MARIA BENCH", u, 12.5)
    headline(f, ["FOG POURS IN.", "THE BENCH ANSWERS."], u, 12.5, delay=0.3, size=86)
    T(f, "fog paths: schematic", "med", 30, (200, 216, 228), 540, 1366, align="center", alpha=1 - clamp(prog(u, 11.8, 12.3)))
    profile_card(f, t, u)
    photo_card(f, "sbwc_us_santa_maria_vines.jpg", t, 26.2, 30.2, 0.5, 0.5, "Santa Maria Valley AVA", "Photo: Tim Mossholder / Unsplash", y0=520, h=470, zoom=1.0)
    if t < 26.2 or t > 30.2:
        credit(f, "Bench per santamariavalley.com · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    nodes(f, t)
    return f


# ---- scene 3: soils, west to east
S3_KEYS = [(32.5, -120.28, 34.74, 1800), (35.0, -120.30, 34.57, 2700), (45.0, -120.30, 34.57, 2700)]
SOILS = [("SANTA MARIA VALLEY", "sandy clay shale loam", C_SM, (236, 214, 150)),
         ("STA. RITA HILLS", "calcium-rich, a diverse mix of soils", C_SRH, (236, 236, 226)),
         ("LOS OLIVOS DISTRICT", "alluvial terraces above the Santa Ynez River", C_LO, (214, 186, 140))]


def soil_swatch(f, x, y, kind, a):
    rg = np.random.default_rng(kind)
    base = [(150, 128, 82), (214, 212, 200), (126, 100, 70)][kind]
    cv2.rectangle(f, (x, y), (x + 76, y + 56), tuple(int(c * a) for c in base), -1)
    for _ in range(26):
        px, py = x + rg.uniform(4, 72), y + rg.uniform(4, 52)
        c = tuple(int(min(255, c * rg.uniform(0.55, 1.25)) * a) for c in base)
        cv2.circle(f, (int(px), int(py)), int(rg.uniform(2, 5)), c, -1, cv2.LINE_AA)


def scene3(t):
    u = t - 32.5
    cam = cam_at(S3_KEYS, t)
    f, ml = base_map(cam, t)
    names = ["Sta. Rita Hills", "Ballard Canyon", "Los Olivos District"]
    T(f, "fog paths: schematic", "med", 30, (200, 216, 228), 540, 1366, align="center", alpha=1 - clamp(prog(u, 11.8, 12.3)))
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.08, a_line=0.55, lw=2)
    draw_avas(f, cam, names, a_fill=0.28, a_line=0.95, lw=3)
    draw_avas(f, cam, ["Santa Maria Valley"], a_fill=0.16, a_line=0.7, lw=2)
    fog_overlay(f, cam, t, a=0.85, grow=1.0, wide=1.2)
    for nm in ("Lompoc", "Buellton"):
        lon, lat = G.TOWNS[nm]
        dot(f, cam, lon, lat, 7)
        label(f, cam, nm, lon, lat, 30, WHITE, dy=-22 if nm == "Lompoc" else 44, fname="med", tracking=0)
    a1 = clamp(prog(u, 1.8, 2.6))
    label(f, cam, "PURISIMA HILLS", -120.32, 34.72, 30, (206, 214, 176), a=a1, tracking=3)
    label(f, cam, "SANTA ROSA HILLS", -120.33, 34.553, 30, (206, 214, 176), a=a1, tracking=3)
    label(f, cam, "STA. RITA HILLS", -120.33, 34.634, 36, C_SRH, a=a1, tracking=2)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "SOIL VARIETY", u, 12.5)
    headline(f, ["FIRST TO MEET THE FOG:", "STA. RITA HILLS"], u, 12.5, delay=0.3, size=84)
    # soil strip: appears row by row, west to east
    for i, (nm, desc, col, sc) in enumerate(SOILS):
        a = out_cubic(prog(u, 5.2 + 1.9 * i, 5.8 + 1.9 * i)) * (1 - clamp(prog(u, 12.2, 12.5)))
        if a <= 0:
            continue
        y = 1070 + i * 84 - (1 - a) * 30
        round_rect(f, 60, y - 4, 1020, y + 68, 22, (8, 14, 20), 0.78 * a)
        cv2.rectangle(f, (60, int(y - 4)), (70, int(y + 68)), tuple(int(c * a) for c in col), -1)
        soil_swatch(f, 90, int(y + 4), i, a)
        text(f, nm, "condb", 34, WHITE, 190, y + 32, tracking=1, alpha=a)
        text(f, desc, "med", 30, sc, 190, y + 64, alpha=a)
    credit(f, "WSET D3 · Boundaries: UC Davis AVA Project (CC0)", a=0.85)
    nodes(f, t)
    return f


# ---- scene 4: the heat ramp
S4_KEYS = [(45.0, -120.30, 34.57, 2700), (47.5, -120.19, 34.535, 1900), (60.0, -120.19, 34.535, 1900)]
RAMP = [("Sta. Rita Hills", "STA. RITA HILLS", "Pinot Noir · Chardonnay", "fog and wind keep it coolest", C_SRH),
        ("Ballard Canyon", "BALLARD CANYON", "Syrah · Grenache", "overnight fog cools the nights", C_BAL),
        ("Los Olivos District", "LOS OLIVOS DISTRICT", "Bordeaux · Rhône · Italian", "low diurnal range", C_LO),
        ("Happy Canyon of Santa Barbara", "HAPPY CANYON", "Cabernet · Sauvignon Blanc", "high diurnal range", C_HC)]
RAMP_AT = [1.0, 4.4, 6.6, 8.3]


def scene4(t):
    u = t - 45.0
    cam = cam_at(S4_KEYS, t)
    f, ml = base_map(cam, t)
    D = G.load()["avas"]
    cols = {n: r[4] for n, r in zip([x[0] for x in RAMP], RAMP)}
    for i, (n, *_x) in enumerate(RAMP):                                 # the ramp paints west to east as each is named
        k = clamp(prog(u, RAMP_AT[i], RAMP_AT[i] + 0.9))
        draw_avas(f, cam, [n], a_fill=0.12 + 0.34 * k, a_line=0.95, lw=3, colors=cols)
    draw_avas(f, cam, ["Santa Ynez Valley"], a_fill=0.0, a_line=0.5, lw=2)
    fog_overlay(f, cam, t, a=0.8 * (1 - 0.7 * clamp(prog(u, 5, 9))), grow=1.0, wide=1.1)
    for i, (n, nm, vr, note, col) in enumerate(RAMP):                    # numbered badges on the real polygons
        a = clamp(prog(u, RAMP_AT[i], RAMP_AT[i] + 0.5)) * clamp(prog(u, 3.0, 3.6) + 0.0 if False else 1.0)
        if a > 0 and u > 2.6:
            bb = D[n]["bbox"]
            x, y = cam.xy((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
            cv2.circle(f, (int(x), int(y)), 26, (10, 14, 18), -1, cv2.LINE_AA)
            cv2.circle(f, (int(x), int(y)), 23, col, -1, cv2.LINE_AA)
            text(f, str(i + 1), "black", 32, INK, x, y + 12, align="center", alpha=a)
    la = clamp(prog(u, RAMP_AT[2] + 0.2, RAMP_AT[2] + 0.8))             # name label on the Los Olivos District polygon
    if la > 0:
        bb = D["Los Olivos District"]["bbox"]
        lx, ly = cam.xy((bb[0] + bb[2]) / 2 + 0.003, (bb[1] * 0.6 + bb[3] * 0.4) - 0.012)
        T(f, "LOS OLIVOS", "condb", 30, WHITE, lx, ly + 48, align="center", tracking=1, alpha=la)
        T(f, "DISTRICT", "condb", 30, WHITE, lx, ly + 80, align="center", tracking=1, alpha=la)
    # ruler: measured, west edge of Sta. Rita Hills to east edge of Happy Canyon
    xw = D["Sta. Rita Hills"]["bbox"][0]
    xe = D["Happy Canyon of Santa Barbara"]["bbox"][2]
    ax, ay = cam.xy(xw, 34.545)
    bx, by = cam.xy(xe, 34.545)
    ay = 905.0
    rl = clamp(prog(u, 9.6, 11.4))
    if rl > 0:
        cx = ax + (bx - ax) * rl
        mid = (ax + bx) / 2
        stroke_path(f, [(ax, ay), (min(cx, mid - 105), ay)], GOLD, 6, 1.0)
        if cx > mid + 105:
            stroke_path(f, [(mid + 105, ay), (cx, ay)], GOLD, 6, 1.0)
        for xx, ok in ((ax, True), (bx, rl > 0.98)):
            if ok:
                cv2.line(f, (int(xx), int(ay - 20)), (int(xx), int(ay + 20)), GOLD, 6, cv2.LINE_AA)
        T(f, "27 miles", "cond", 58, GOLD, mid, ay + 20, align="center", alpha=clamp(prog(u, 10.4, 11.0)), tracking=1)
        T(f, "about +1°F per mile · about 25°F by a summer afternoon", "med", 32, WHITE, 540, ay + 72, align="center", alpha=clamp(prog(u, 11.2, 11.9)))
    # four cards, west to east
    for i, (n, nm, vr, note, col) in enumerate(RAMP):
        a = out_cubic(prog(u, RAMP_AT[i] + 0.2, RAMP_AT[i] + 0.8))
        if a <= 0:
            continue
        x = 50 + (i % 2) * 500
        y = 1000 + (i // 2) * 168 + (1 - a) * 24
        round_rect(f, x, y, x + 480, y + 154, 24, (8, 14, 20), 0.80 * a)
        cv2.rectangle(f, (x, int(y)), (x + 10, int(y + 154)), tuple(int(c * a) for c in col), -1)
        cv2.circle(f, (x + 52, int(y + 40)), 26, tuple(int(c * a) for c in col), -1, cv2.LINE_AA)
        text(f, str(i + 1), "black", 32, INK, x + 52, y + 52, align="center", alpha=a)
        text(f, nm, "condb", 36, WHITE, x + 94, y + 52, tracking=1, alpha=a)
        text(f, vr, "med", 30, WHITE, x + 28, y + 98, alpha=a)
        text(f, note, "med", 30, tuple(min(255, int(c * 1.05)) for c in col), x + 28, y + 136, alpha=a)
    shade(f, top=0.70, bottom=0.62)
    chip(f, "THE HEAT RAMP", u, 15.0)
    headline(f, ["COOL COAST,", "WARM INTERIOR"], u, 15.0, delay=0.3)
    T(f, "fog paths: schematic", "med", 30, (200, 216, 228), 540, 1366, align="center", alpha=0.0)
    credit(f, "WSET D3 · Decanter · Jancis Robinson · UC Davis AVA Project (CC0)", a=0.85)
    nodes(f, t)
    return f


# ---- scene 5: recap, then back to the opening picture
ACRES = [("Chardonnay", 3200), ("Pinot Noir", 2898), ("Sauvignon Blanc", 878), ("Syrah", 835), ("Cabernet Sauvignon", 499)]


def scene5(t):
    u = t - R0
    p = in_out_cubic(prog(u, 0.0, 7.5))
    f = ph("sbwc_pd_santa_ynez.jpg", 1.3).view(1.10 - 0.05 * p, 0.5, 0.55).copy()
    shade(f, top=0.60, bottom=0.78)
    darken(f, np.full((H, 1, 1), 0.34, np.float32), SHADE)
    cards_a = clamp(prog(t, R0 + 0.1, R0 + 0.5)) * (1.0 - clamp(prog(t, R0 + 5.0, R0 + 5.5)))
    if cards_a > 0:
        chip(f, "27 MILES, OVER 70 VARIETIES", 9.0, 99.0, fill=CHIP_FILL)
        T(f, "PLANTED ACRES", "cond", 92, GOLD, 540, 340, align="center", alpha=cards_a, tracking=1)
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
        credit(f, "Photo: Tim Mossholder / Pexels", a=hook_a, y=CREDIT_Y)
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
FUNCS = [scene0, scene1, scene2, scene3, scene4, scene5]


def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if t < b - 1e-9:
            return i
    return len(SCENES) - 1


def frame_at(fi):
    t = fi / FPS
    f = FUNCS[scene_of(t)](t)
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
