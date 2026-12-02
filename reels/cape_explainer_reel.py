"""Instagram Reel: HOW THE BENGUELA CURRENT, FALSE BAY AND THE COAST MOUNTAINS SHAPE THE CAPE (Arc 5, Wines of South Africa).
1080x1920, 30 fps, 1350 frames (45 s), 96 BPM so every scene is a whole number of 2.5-second bars (18 bars).
Facts: WSET Diploma D3 ch. 30 (South Africa) only; every on-screen number is in the textbook:
  cold Benguela Current flows north from Antarctica, the main cooling influence; warm Agulhas flows down the east coast; they meet at Cape Agulhas (p. 505)
  warm moist air over the cold surface makes early-morning fog that usually clears by mid-morning; the Cape Doctor, a strong south-easterly, spring and summer (p. 505)
  Constantia: False Bay is 10 km away, 1,000 mm of rain (p. 513); Stellenbosch's low Bottelary Hills and south-east are cooled by False Bay winds; Simonsberg 1,390 m (p. 514)
  rain falls toward the north "due to the decrease in the impact of the Benguela Current, and the protection of the mountains that follow the coastline": Swartland 400 mm (p. 506);
  Durbanville about 500 mm "due to the protection of the hills" (p. 514); Paarl 800-900 mm (p. 515); Olifants River 150-250 mm (p. 519)
MAPS are drawn from data: land and ocean-depth contours (Natural Earth 10 m, public domain), Wine of Origin districts and wards (Wine and Spirit Board / SAWIS, VinPro layer, credited on screen).
  The 10 km line is measured on the map (Constantia ward centre to the nearest False Bay shore vertex: 10.2 km), and matches the textbook.
  The current paths are SCHEMATIC (arrows, not measured flow); the screen says so.
PHOTOS: NASA only (public domain) plus one CC0: SRTM/Landsat perspective of the Cape Peninsula (NASA/JPL PIA04961), Space Shuttle STS-63 photograph of Cape Town and False Bay (rotated north-up),
  NASA MODIS true-color of the Cape south coast (2018-11-19), Hottentots Holland mountains (Abu Shawka, CC0). Nothing share-alike, because a video is a derivative work.
Beats (hard cuts between, motion inside, the spec in guides/REELS_SPEC_v2.md; progress strip EMPTY at frame 0 and COMPLETE on the last frame, which returns to frame 0's picture):
   0-5     HOOK       NASA perspective of the Cape; "One coast. Many climates."; legible on frame 1
   5-17.5  1 CURRENT  southern Africa map, Benguela (cold, north) and Agulhas (warm, south-west) meet at Cape Agulhas; zoom to the Cape; morning fog rolls in and lifts; the Cape Doctor
  17.5-27.5 2 BAY     False Bay: breezes to Constantia (10 km, measured) and Stellenbosch (Simonsberg 1,390 m); dissolve to the Shuttle photograph
  27.5-37.5 3 MOUNTAINS  satellite view of ranges following the coast; the rainfall ladder (Constantia 1,000 mm down to the Olifants River 150-250 mm)
  37.5-45  RECAP     three forces, follow card, back to the opening picture
Usage:  python3 cape_explainer_reel.py --preview 0.0,1.0,...   |   --render OUT.mp4 SCENE_INDEX
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_lib import (W, H, FPS, Photo, clamp, darken, finish, font, in_out_cubic, out_back, out_cubic, out_expo, prog,  # noqa: E402
                      round_rect, sheen, stroke_path, text, text_width, vgrad)
import cape_geo as G                                                  # noqa: E402
from cape_timing import DUR, SCENES, VO_AT, VO_DUR, VO_TEXT, VO_PAUSES, VO_ORDER  # noqa: E402

N = int(DUR * FPS)
GROUND, SHADE = (8, 14, 11), (5, 11, 9)
WHITE, MUTED, GOLD, INK = (255, 255, 255), (176, 196, 184), (214, 178, 104), (28, 24, 26)
CHIP_FILL = (36, 110, 70)
COLD, WARM, WIND = (96, 204, 255), (255, 140, 66), (238, 246, 242)
OCEAN, OCEAN_MID, OCEAN_DEEP = (15, 50, 72), (10, 36, 58), (6, 24, 42)
LAND, LAND_EDGE = (62, 78, 62), (160, 200, 176)
CHIP_Y, HEAD_Y0, SUB_Y, NODE_Y = 205, 318, 1440, 1598
CREDIT_Y, TAG_Y = 1558, 1326      # the caption block owns y 1395-1530; nothing else is drawn there

def wt(line, word, nth=0):
    """Approximate time (s) a word is spoken: its place in the line's characters, scaled to the line's length."""
    txt = VO_TEXT[line]
    i = -1
    for _ in range(nth + 1):
        i = txt.index(word, i + 1)
    return VO_AT[line] + 0.18 + (VO_DUR[line] - 0.3) * (i / len(txt))


# ------------------------------------------------------------------------------------------ photos
_photos = {}


def grade(a):
    """One light grade for every photograph: a touch more contrast, cool-green shadows, warm highlights (spec: a consistent treatment)."""
    x = a / 255.0
    x = np.clip((x - 0.5) * 1.05 + 0.5, 0, 1)
    lum = x.mean(-1, keepdims=True)
    x = x + (1 - lum) * np.array([-0.012, 0.010, 0.012], np.float32) + lum * np.array([0.010, 0.004, -0.012], np.float32)
    return np.clip(x * 255, 0, 255).astype(np.float32)


def ph(name, cover=1.25, size=None):
    key = (name, size, cover)
    if key not in _photos:
        p = Photo(name, cover, size)
        p.img = grade(p.img)
        _photos[key] = p
    return _photos[key]


# ------------------------------------------------------------------------------------------ text pieces
def fit(txt, fname, size, maxw, tracking=0):
    while size > 28 and text_width(txt, fname, size, tracking) > maxw:
        size -= 2
    return size


def T(dst, txt, fname, size, color, x, y, **kw):
    return text(dst, txt, fname, size, color, x, y, glow=(9, (0, 0, 0), 0.75), **kw)


def fade_io(u, D, fin=0.25, fout=0.3):
    return clamp(prog(u, 0, fin)) * (1.0 - clamp(prog(u, D - fout, D)))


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


def headline(dst, lines, u, D, y0=HEAD_Y0, size=84, delay=0.12, colors=(GOLD, WHITE)):
    for i, ln in enumerate(lines):
        s = fit(ln, "serif_x", size, 960)
        p = out_cubic(prog(u, delay + 0.08 * i, delay + 0.55 + 0.08 * i))
        T(dst, ln, "serif_x", s, colors[min(i, len(colors) - 1)], 540 + (1 - p) * 70, y0 + i * (size + 8), align="center",
          alpha=p * (1.0 - clamp(prog(u, D - 0.3, D))))


def sub(dst, txt, u, D, y=SUB_Y, delay=0.4, size=50, color=WHITE):
    p = out_cubic(prog(u, delay, delay + 0.4))
    s = fit(txt, "med", size, 940)
    T(dst, txt, "med", s, color, 540, y + (1 - p) * 24, align="center", alpha=p * (1.0 - clamp(prog(u, D - 0.3, D))))


def credit(dst, txt, a=1.0, y=CREDIT_Y):
    text(dst, txt, "med", 32, (214, 226, 218), 540, y, align="center", alpha=0.92 * a, glow=(7, (0, 0, 0), 0.8))


NODE_LABELS = ["CURRENT", "BAY", "MOUNTAINS", "WALKER BAY"]
LIT_AT = [5.0, 17.5, 27.5, 37.5]
FILL_DONE = [17.5, 27.5, 37.5]
NODE_GAP = 230


def nodes(dst, t, a=1.0):
    """Four nodes, one per beat: EMPTY at t=0, one lights per beat and the gold line fills toward the next; complete from Walker Bay to the end."""
    xs = [540 + (i - 1.5) * NODE_GAP for i in range(4)]
    cv2.line(dst, (int(xs[0]), NODE_Y), (int(xs[-1]), NODE_Y), (120, 140, 128), 4, cv2.LINE_AA)
    fill_to = xs[0]
    for i in range(3):
        if t >= LIT_AT[i]:
            fill_to = xs[i] + NODE_GAP * clamp(prog(t, FILL_DONE[i] - 0.9, FILL_DONE[i]))
    if fill_to > xs[0]:
        cv2.line(dst, (int(xs[0]), NODE_Y), (int(min(fill_to, xs[-1])), NODE_Y), GOLD, 6, cv2.LINE_AA)
    for i, x in enumerate(xs):
        q = out_back(prog(t, LIT_AT[i], LIT_AT[i] + 0.35))
        cv2.circle(dst, (int(x), NODE_Y), 29, (150, 170, 158), 3, cv2.LINE_AA)
        if q > 0:
            cv2.circle(dst, (int(x), NODE_Y), max(1, int(29 * q)), GOLD, -1, cv2.LINE_AA)
            text(dst, str(i + 1), "black", 34, INK, x, NODE_Y + 12, align="center", alpha=min(1, q))
        lit = t >= LIT_AT[i]
        text(dst, NODE_LABELS[i], "condb", 32, GOLD if lit else (170, 190, 178), x, NODE_Y + 56, align="center", tracking=2, alpha=1.0)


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

    def inv_lat(self, y):
        my = self.my - (y - H / 2) / self.ppd
        return float(np.degrees(2 * np.arctan(np.exp(np.radians(my))) - np.pi / 2))


def cam_at(keys, t):
    """keys: [(t, lon, lat, ppd)], smooth in-out easing between keys, log-zoom."""
    if t <= keys[0][0]:
        k = keys[0]
        return Cam(k[1], k[2], k[3])
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b[0]:
            p = in_out_cubic(prog(t, a[0], b[0]))
            lon = a[1] + (b[1] - a[1]) * p
            my = float(G.merc(a[2])) + (float(G.merc(b[2])) - float(G.merc(a[2]))) * p
            ppd = math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * p)
            c = Cam(lon, 0, ppd)
            c.my = my
            return c
    k = keys[-1]
    return Cam(k[1], k[2], k[3])


def _px_rings(rings, cam):
    out = []
    for r in rings:
        p = cam.xy(r[:, 0], r[:, 1])
        out.append(np.round(np.clip(p, -3e4, 3e4) * 16).astype(np.int32))
    return out


def _visible(rings, cam, pad=40):
    p = cam.xy(rings[0][:, 0], rings[0][:, 1])
    return not (p[:, 0].max() < -pad or p[:, 0].min() > W + pad or p[:, 1].max() < -pad or p[:, 1].min() > H + pad)


def mask_of(polys, cam):
    m = np.zeros((H, W), np.uint8)
    for rings in polys:
        if _visible(rings, cam):
            cv2.fillPoly(m, _px_rings(rings, cam), 255, lineType=cv2.LINE_AA, shift=4)
    return m


_noise = {}


def tex(key, scale, seed, oct=4):
    """Fractal noise that tiles seamlessly in both directions (so rolling it never shows a seam)."""
    if (key, scale) not in _noise:
        rg = np.random.default_rng(seed)
        out = np.zeros((H, W), np.float32)
        amp, tot = 1.0, 0.0
        for o in range(oct):
            s = max(4, int(scale / (2 ** o)))
            gh, gw = max(2, H // s), max(2, W // s)
            g = rg.random((gh, gw)).astype(np.float32)
            big = cv2.resize(np.tile(g, (3, 3)), (3 * W, 3 * H), interpolation=cv2.INTER_CUBIC)
            out += big[H:2 * H, W:2 * W] * amp
            tot += amp
            amp *= 0.5
        n = out / tot
        _noise[(key, scale)] = (n - n.min()) / (n.max() - n.min())
    return _noise[(key, scale)]


def ocean_base(cam, a_wards=0.0):
    D = G.load()
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    f = np.array(OCEAN, np.float32) * (1 - 0.0 * y) * np.ones((H, W, 1), np.float32)
    f *= (1.0 + 0.10 * (0.5 - y))
    for key, col in (("b200", OCEAN_MID), ("b1000", OCEAN_DEEP)):
        m = mask_of(D[key], cam).astype(np.float32)[..., None] / 255.0
        f = f * (1 - m) + np.array(col, np.float32) * m
    return f


def draw_land(f, cam):
    D = G.load()
    ml = mask_of(D["land"], cam)
    m = ml.astype(np.float32)[..., None] / 255.0
    t = tex("land", 120, 5)[..., None]
    land = np.array(LAND, np.float32) * (0.97 + 0.10 * t)
    f[:] = f * (1 - m) + land * m
    # coast: a bright hairline with a soft glow, and a soft shadow on the water side
    edge = np.zeros((H, W), np.uint8)
    for rings in D["land"]:
        if _visible(rings, cam):
            for r in rings[:1]:
                cv2.polylines(edge, _px_rings([r], cam), True, 255, 2, cv2.LINE_AA, 4)
    e = edge.astype(np.float32) / 255.0
    g = cv2.GaussianBlur(e, (0, 0), 7)
    col = np.array(LAND_EDGE, np.float32)
    f += (g[..., None] * 0.55 + e[..., None] * 0.55) * col * 0.8
    return ml


def draw_wards(f, cam, sel, fill=GOLD, a_fill=0.25, a_line=0.5, lw=1, names=None):
    """Wine of Origin polygons chosen by level (e.g. 'District') or by names."""
    D = G.load()["wards"]
    polys, lines = [], []
    for nm, w in D.items():
        if (names and nm in names) or (not names and w["level"] in sel):
            polys += w["polys"]
    m = mask_of(polys, cam)
    mf = m.astype(np.float32)[..., None] / 255.0
    f[:] = f * (1 - mf * a_fill) + np.array(fill, np.float32) * mf * a_fill
    if a_line > 0:
        e = np.zeros((H, W), np.uint8)
        for rings in polys:
            if _visible(rings, cam):
                cv2.polylines(e, _px_rings(rings[:1], cam), True, 255, lw, cv2.LINE_AA, 4)
        ee = e.astype(np.float32)[..., None] / 255.0 * a_line
        f[:] = f * (1 - ee) + np.array(GOLD, np.float32) * ee
    return m


def add_glow(f, ov, sigma=10, k=0.9):
    """Additive layer: overlay (float, premultiplied by colour) plus its blur."""
    g = cv2.GaussianBlur(ov, (0, 0), sigma)
    f += ov + g * k


# ------------------------------------------------------------------------------------------ flows (particles on schematic paths)
class Flow:
    def __init__(self, pts, n, speed, spread, seed, trail=0.07, lw=3):
        pts = np.asarray(pts, np.float64)
        my = G.merc(pts[:, 1])
        self.P = np.stack([pts[:, 0], my], -1)
        d = np.hypot(*np.diff(self.P, axis=0).T)
        self.cum = np.concatenate([[0], np.cumsum(d)])
        self.L = self.cum[-1]
        rg = np.random.default_rng(seed)
        self.phi = rg.random(n)
        self.off = (rg.random(n) - 0.5) * 2 * spread
        self.spd = speed * (0.8 + 0.4 * rg.random(n))
        self.n, self.trail, self.lw = n, trail, lw

    def at(self, s, off):
        s = np.clip(s, 0, 1) * self.L
        x = np.interp(s, self.cum, self.P[:, 0])
        y = np.interp(s, self.cum, self.P[:, 1])
        s2 = np.clip(s + 0.02 * self.L, 0, self.L)
        s1 = np.clip(s - 0.02 * self.L, 0, self.L)
        dx = np.interp(s2, self.cum, self.P[:, 0]) - np.interp(s1, self.cum, self.P[:, 0])
        dy = np.interp(s2, self.cum, self.P[:, 1]) - np.interp(s1, self.cum, self.P[:, 1])
        nn = np.hypot(dx, dy) + 1e-9
        return x - dy / nn * off, y + dx / nn * off, dx / nn, dy / nn

    def px(self, s, cam, off=None):
        x, y, dx, dy = self.at(s, self.off if off is None else off)
        return np.stack([W / 2 + (x - cam.lon) * cam.ppd, H / 2 - (y - cam.my) * cam.ppd], -1), (dx, -dy)

    def draw(self, ov, cam, t, color, alpha=1.0, grow=1.0):
        """Comets along the path. grow (0..1) is how far along the path the stream has been released."""
        K = 9
        s0 = (self.phi + self.spd * t) % 1.0
        for k in range(K - 1):
            sa, sb = s0 - self.trail * k / K, s0 - self.trail * (k + 1) / K
            ok = (sb > 0) & (sa < grow)
            if not ok.any():
                continue
            pa, _ = self.px(np.clip(sa, 0, 1), cam)
            pb, _ = self.px(np.clip(sb, 0, 1), cam)
            env = np.sin(np.clip(sa, 0, 1) * math.pi) ** 0.6
            for i in np.nonzero(ok)[0]:
                a = alpha * env[i] * (1 - k / K) ** 1.3
                if a < 0.03:
                    continue
                c = (color[0] * a, color[1] * a, color[2] * a)
                cv2.line(ov, tuple(np.round(pa[i] * 16).astype(int)), tuple(np.round(pb[i] * 16).astype(int)), c, self.lw, cv2.LINE_AA, 4)

    def chevrons(self, ov, cam, t, color, n=5, size=22, alpha=1.0, grow=1.0, speed=0.045):
        for j in range(n):
            s = (j / n + t * speed) % 1.0
            if s > grow:
                continue
            p, (dx, dy) = self.px(np.array([s]), cam, off=np.array([0.0]))
            x, y = p[0]
            ang = math.atan2(dy[0], dx[0])
            a = alpha * math.sin(s * math.pi) ** 0.7
            pts = np.array([[x + math.cos(ang) * size, y + math.sin(ang) * size],
                            [x + math.cos(ang + 2.5) * size, y + math.sin(ang + 2.5) * size],
                            [x + math.cos(ang) * size * 0.2, y + math.sin(ang) * size * 0.2],
                            [x + math.cos(ang - 2.5) * size, y + math.sin(ang - 2.5) * size]])
            cv2.fillPoly(ov, [np.round(pts * 16).astype(np.int32)], (color[0] * a, color[1] * a, color[2] * a), cv2.LINE_AA, 4)

    def band(self, ov, cam, color, alpha, width):
        """A broad soft corridor under the comets (the schematic 'current')."""
        p, _ = self.px(np.linspace(0, 1, 60), cam, off=np.zeros(60))
        tmp = np.zeros((H, W), np.float32)
        cv2.polylines(tmp, [np.round(p * 16).astype(np.int32)], False, 1.0, int(width), cv2.LINE_AA, 4)
        tmp = cv2.GaussianBlur(tmp, (0, 0), width * 0.45)
        ov += tmp[..., None] * np.array(color, np.float32) * alpha


# schematic current paths (lon, lat). Benguela: from the south, then north along the west coast, offshore. Agulhas: down the east coast to Cape Agulhas.
BENGUELA = [(11.0, -42.0), (14.0, -38.2), (15.3, -35.6), (15.4, -33.0), (14.5, -30.0), (13.3, -27.0), (12.2, -24.0), (11.6, -21.5)]
AGULHAS = [(35.0, -23.5), (33.5, -26.0), (32.2, -28.5), (30.4, -31.4), (27.8, -33.6), (25.3, -35.2), (22.8, -36.0), (20.9, -35.6), (20.1, -35.0)]
CAPE_AGULHAS = (20.0167, -34.8333)
_flows = {}


def flows():
    if not _flows:
        _flows["ben"] = Flow(BENGUELA, 150, 0.060, 0.85, 3, trail=0.075, lw=3)
        _flows["agu"] = Flow(AGULHAS, 150, 0.060, 0.85, 4, trail=0.075, lw=3)
    return _flows


def label_card(dst, x, y, title, subtitle, color, p, w=470, side="r", dy=0, tsize=44):
    """A pin on the map with a leader line and a card that slides out. (x, y) is the pin; p is 0..1."""
    if p <= 0:
        return
    pe = out_cubic(p)
    cx = x + (60 if side == "r" else -60)
    cy = y + dy
    x0 = cx if side == "r" else cx - w
    if x0 < 28 or x0 + w > W - 28:                         # a card never leaves the screen: it slides back in and the leader follows
        x0 = min(max(x0, 28), W - 28 - w)
        cx = x0 if x0 > x else x0 + w
    h = 134 if subtitle else 82
    cv2.circle(dst, (int(x), int(y)), int(10 * out_back(p)), color, -1, cv2.LINE_AA)
    cv2.circle(dst, (int(x), int(y)), int(18 * out_back(p)), color, 2, cv2.LINE_AA)
    cv2.line(dst, (int(x), int(y)), (int(cx), int(cy)), color, 3, cv2.LINE_AA)
    round_rect(dst, x0, cy - h / 2, x0 + w * pe, cy + h / 2, 18, (10, 22, 17), 0.82 * pe)
    round_rect(dst, x0, cy - h / 2, x0 + 8, cy + h / 2, 4, color, pe)
    if pe > 0.6:
        a = clamp((pe - 0.6) / 0.4)
        if subtitle:
            text(dst, title, "cond", tsize, WHITE, x0 + 30, cy - 10, alpha=a, tracking=1)
            text(dst, subtitle, "med", 36, color, x0 + 30, cy + 42, alpha=a)
        else:
            text(dst, title, "cond", tsize, WHITE, x0 + 30, cy + 15, alpha=a, tracking=1)


def pulse_ring(dst, x, y, t, color, r0=14, r1=90, period=1.4, alpha=1.0):
    for k in range(2):
        p = ((t / period) + k * 0.5) % 1.0
        r = r0 + (r1 - r0) * p
        ov = dst
        cv2.circle(ov, (int(x), int(y)), int(r), tuple(c * (1 - p) * alpha for c in color), 3, cv2.LINE_AA)


def peak(dst, x, y, size, color=WHITE, a=1.0):
    pts = np.array([[x, y - size], [x + size * 0.9, y + size * 0.6], [x - size * 0.9, y + size * 0.6]])
    cv2.fillPoly(dst, [np.round(pts * 16).astype(np.int32)], tuple(c * a for c in color), cv2.LINE_AA, 4)
    cv2.polylines(dst, [np.round(pts * 16).astype(np.int32)], True, (20, 30, 24), 2, cv2.LINE_AA, 4)


# ------------------------------------------------------------------------------------------ SCENE 0: hook
def photo_scene(name, t, u, D, zoom, fx, fy, cover=1.3):
    return ph(name, cover).view(zoom, fx, fy).copy()


def scene0(t):
    u = t
    f = photo_scene("nasa_cape_srtm.jpg", t, u, 5.0, 1.04 + 0.10 * (u / 5.0), 0.63 - 0.05 * (u / 5.0), 0.50)
    shade(f, top=0.55, bottom=0.78)
    hook_scrim(f)
    hook_layers(f, t, u)
    return f


_flag = {}
SA_RED, SA_BLUE, SA_GREEN, SA_GOLD, SA_BLACK, SA_WHITE = (224, 60, 49), (0, 20, 137), (0, 119, 73), (255, 184, 28), (0, 0, 0), (255, 255, 255)


def flag_texture(w=210, h=140, S=4):
    """The South African flag, drawn from its construction (2:3; red over blue; a white-edged green Y; a gold-edged black triangle at the hoist)."""
    from PIL import Image as _I, ImageDraw as _D
    im = _I.new("RGB", (w * S, h * S), SA_RED)
    d = _D.Draw(im)
    d.rectangle([0, h * S // 2, w * S, h * S], fill=SA_BLUE)
    jx = 0.37 * w * S
    cy = h * S / 2.0
    g, wt_ = h * S / 5.0, h * S / 3.0

    def arms(width, color):
        ext = 0.6                                           # run the arms past the corners so the band is square-cut at the edge
        for sgn in (-1, 1):
            x0, y0 = -ext * jx, cy + sgn * (cy + ext * cy)
            d.line([(x0, y0), (jx, cy), (w * S + 20, cy)], fill=color, width=int(width), joint="curve")
    arms(wt_, SA_WHITE)
    arms(g, SA_GREEN)
    # the triangle: bounded by the inner edges of the green arms
    dx, dy = jx, cy
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n                                 # top arm direction (down-right)
    nx, ny = -uy, ux                                        # unit normal, toward the hoist side (down-left)

    def tri(off):
        px, py = nx * off, ny * off                         # a point on the offset top arm
        sx = -px / ux
        y_hoist = py + sx * uy                              # where it meets the hoist edge
        sa = (cy - py) / uy
        x_apex = px + sa * ux                               # where it meets the centre line
        return [(0, y_hoist), (0, h * S - y_hoist), (x_apex, cy)]
    d.polygon(tri(g / 2.0), fill=SA_GOLD)
    d.polygon(tri(g / 2.0 + h * S * 0.075), fill=SA_BLACK)
    im = im.resize((w, h), _I.LANCZOS)
    return np.asarray(im, np.float32)


def draw_flag(f, cx, cy, w, t, a=1.0):
    """A small flag with a slow ripple (its phase repeats every 2 s, so the last frame matches the first)."""
    h = int(w * 2 / 3)
    if "tex" not in _flag:
        _flag["tex"] = flag_texture(w, h)
    tex_ = _flag["tex"]
    ph_ = 2 * math.pi * t / 2.0
    xs = np.arange(w, dtype=np.float32)
    k = 2 * math.pi / (w * 0.85)
    amp = 5.0 * (xs / w)
    wave = np.sin(k * xs - ph_)
    dyrow = (amp * wave).astype(np.float32)
    pad = 10
    mx = np.tile(xs[None, :], (h + 2 * pad, 1))
    my = np.arange(h + 2 * pad, dtype=np.float32)[:, None] - dyrow[None, :]
    dy = dyrow[None, :]
    big = np.zeros((h + 2 * pad, w, 3), np.float32)
    big[pad:pad + h] = tex_
    big[:pad] = tex_[0]
    big[pad + h:] = tex_[-1]
    out = cv2.remap(big, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    shade_ = (1.0 + 0.13 * np.cos(k * xs - ph_ + 0.6) * (xs / w))[None, :, None]
    out = np.clip(out * shade_, 0, 255)
    alpha = np.ones((h + 2 * pad, w), np.float32)
    alpha[:pad + 0] = 0.0
    alpha[pad + h:] = 0.0
    top = np.clip(pad + dy[0], 0, None)
    shifted = np.zeros_like(alpha)
    for xi in range(w):                                      # the waving edge: alpha follows the displaced top and bottom
        y0 = int(round(pad + dy[0, xi]))
        shifted[y0:y0 + h, xi] = 1.0
    alpha = cv2.GaussianBlur(shifted, (0, 0), 0.8) * a
    x0, y0 = int(cx - w / 2), int(cy - h / 2 - pad)
    sh = cv2.GaussianBlur(shifted, (0, 0), 7) * 0.55 * a
    reg = f[y0 + 6:y0 + 6 + h + 2 * pad, x0:x0 + w]
    reg[:] = reg * (1 - sh[..., None]) + np.array(SHADE, np.float32) * sh[..., None]
    reg = f[y0:y0 + h + 2 * pad, x0:x0 + w]
    reg[:] = reg * (1 - alpha[..., None]) + out * alpha[..., None]


def hook_scrim(f, a=1.0):
    """Extra dark behind the title block so the gold line reads over the busy terrain."""
    darken(f, np.clip(vgrad(240, 940, 0.50, 0.0), 0, 0.9) * a, SHADE)


def hook_layers(f, t, u, a=1.0):
    """The hook: complete and legible on frame 1; the flag's ripple, the sheen and the slow push keep it moving."""
    chip(f, "THE CAPE, EXPLAINED", 9.0, 99.0)
    draw_flag(f, 540, 372, 240, t, a)
    for i, (ln, col) in enumerate((("SOUTH AFRICA'S", GOLD), ("WINE COUNTRY", WHITE))):
        s = fit(ln, "serif_x", 112, 960)
        T(f, ln, "serif_x", s, col, 540, 590 + i * 124, align="center", alpha=a)
        sheen(f, ln, "serif_x", s, 540, 590 + i * 124, prog(u % 4.2, 1.0, 2.6), align="center", strength=0.55)
    T(f, "One coast. Many climates.", "med", 56, (230,238, 232), 540, 800, align="center", alpha=a)


# ------------------------------------------------------------------------------------------ SCENE 1: the current, the fog, the Cape Doctor
S1_CAM = [(5.0, 23.5, -31.0, 37.0), (10.3, 23.0, -31.6, 40.0), (12.0, 19.3, -34.3, 250.0), (17.5, 19.0, -34.2, 290.0)]


def fog_layer(f, cam, ml, dens, t):
    """Morning fog: drifting fractal noise, thickest over the cold sea and creeping inland, scaled by dens (0..1)."""
    if dens <= 0.01:
        return
    land = cv2.GaussianBlur(ml.astype(np.float32) / 255.0, (0, 0), 70)
    sea = 1.0 - land
    n1 = tex("fogA", 260, 21, 4)
    n2 = tex("fogB", 150, 22, 4)
    sx, sy = int(t * 38) % W, int(t * 14) % H
    a = np.roll(n1, (sy, sx), (0, 1))
    b = np.roll(n2, (-sy, sx // 2), (0, 1))
    n = 0.62 * a + 0.38 * b
    d = np.clip((n - 0.40) * 3.2, 0, 1) * (0.30 + 0.70 * sea) * dens
    d = np.clip(d * 1.05, 0, 0.88)[..., None]
    f[:] = f * (1 - d) + np.array((226, 234, 238), np.float32) * d


def sun_clock(f, t, a):
    """A small sunrise gauge: a sun climbing its arc from dawn to mid-morning, with the hour."""
    cx, cy, r = 880, 430, 86
    cv2.ellipse(f, (cx, cy), (r, r), 0, 180, 360, (150, 170, 158), 3, cv2.LINE_AA)
    cv2.line(f, (cx - r - 14, cy), (cx + r + 14, cy), (150, 170, 158), 3, cv2.LINE_AA)
    p = clamp(prog(t, 11.6, 15.6))
    ang = math.pi * (1 - 0.62 * p)
    sx, sy = cx + r * math.cos(ang), cy - r * math.sin(ang)
    cv2.circle(f, (int(sx), int(sy)), 20, (255, 214, 120), -1, cv2.LINE_AA)
    cv2.circle(f, (int(sx), int(sy)), 34, (255, 200, 110), 2, cv2.LINE_AA)
    lab = "DAWN" if p < 0.45 else "MID-MORNING"
    text(f, lab, "condb", 36, (255, 226, 160), cx, cy + 56, align="center", tracking=2, alpha=a)


def graticule(f, cam, a):
    if a <= 0:
        return
    for lon in range(5, 41, 5):
        x = W / 2 + (lon - cam.lon) * cam.ppd
        cv2.line(f, (int(x), 0), (int(x), H), (140, 170, 160), 1, cv2.LINE_AA) if False else None
        f[:, int(np.clip(x, 0, W - 1)):int(np.clip(x, 0, W - 1)) + 1] += 9 * a
    for lat in range(-45, -14, 5):
        y = cam.xy(20.0, lat)[1]
        f[int(np.clip(y, 0, H - 1)):int(np.clip(y, 0, H - 1)) + 1, :] += 9 * a
    for nm, lon, lat in (("Indian Ocean", 31.5, -37.4),):
        p = cam.xy(lon, lat)
        text(f, nm, "serif_it", 44, (170, 206, 220), p[0], p[1], align="center", alpha=0.75 * a)


def scene1(t):
    u = t - 5.0
    D = 12.5
    cam = cam_at(S1_CAM, t)
    fl = flows()
    f = ocean_base(cam)
    wide = clamp(1.0 - prog(t, 9.8, 11.6))
    ml = draw_land(f, cam)
    graticule(f, cam, clamp(1.0 - prog(t, 10.4, 11.8)))
    # wine districts: a gold glow where the vineyards are
    mw = draw_wards(f, cam, ("District",), GOLD, 0.55 if cam.ppd < 100 else 0.20, 0.0 if cam.ppd < 100 else 0.55, 1)
    ov = np.zeros((H, W, 3), np.float32)
    ben_on = prog(t, 5.3, 8.4)
    agu_on = prog(t, 8.5, 10.6)
    nb = np.zeros((H, W, 3), np.float32)
    k_cur = 1.0 - clamp(prog(t, 11.0, 12.2))
    if k_cur > 0:
        fl["ben"].band(nb, cam, COLD, 0.22 * ben_on * k_cur, 90 * cam.ppd / 40 if cam.ppd < 100 else 300)
        fl["agu"].band(nb, cam, WARM, 0.20 * agu_on * k_cur, 90 * cam.ppd / 40 if cam.ppd < 100 else 300)
        f += nb
        fl["ben"].draw(ov, cam, t, COLD, alpha=1.0 * k_cur, grow=ben_on * 1.15)
        fl["agu"].draw(ov, cam, t, WARM, alpha=1.0 * k_cur, grow=agu_on * 1.15)
        fl["ben"].chevrons(ov, cam, t, COLD, 5, 24, alpha=k_cur, grow=ben_on * 1.1)
        fl["agu"].chevrons(ov, cam, t, WARM, 5, 24, alpha=k_cur, grow=agu_on * 1.1)
    # Cape Doctor: white streaks from the south-east toward the north-west
    wind_p = prog(t, 14.4, 15.4)
    if wind_p > 0:
        rg = np.random.default_rng(31)
        n = 70
        x0, y0 = rg.random(n) * (W + 600), rg.random(n) * (H + 600) - 300
        spd = 330 + 220 * rg.random(n)
        for i in range(n):
            p = ((t * spd[i] + x0[i] + y0[i] * 0.3) % (W + 900)) / (W + 900)
            x = x0[i] - p * (W + 900) * 0.85 + 500
            y = y0[i] - p * (W + 900) * 0.62 + 300
            L = 120 + 120 * rg.random()
            a = wind_p * math.sin(p * math.pi) * 0.9
            if 0 <= x < W + 200 and -200 < y < H + 200 and a > 0.03:
                cv2.line(ov, (int(x), int(y)), (int(x - L * 0.8), int(y - L * 0.6)), tuple(c * a for c in WIND), 3, cv2.LINE_AA)
    add_glow(f, ov, 9, 0.85)
    # fog: rolls in at dawn, lifts by mid-morning
    dens = clamp(prog(t, 11.4, 13.4)) * (1.0 - clamp(prog(t, 14.2, 15.8))) if t > 11.0 else 0.0
    fog_layer(f, cam, ml, dens * 0.95, t)
    darken(f, np.clip(vgrad(0, 640, 0.62, 0.0) + vgrad(1250, 1760, 0.0, 0.80), 0, 0.92), SHADE)
    # labels (positions follow the map)
    if t < 11.6:
        pb = cam.xy(*BENGUELA[3])
        pa = cam.xy(*AGULHAS[1])
        label_card(f, pb[0], pb[1], "BENGUELA CURRENT", "COLD · flows north", COLD, prog(t, 5.9, 6.5) * (1 - prog(t, 10.8, 11.3)), w=560, side="r", dy=-30, tsize=42)
        label_card(f, pa[0], pa[1], "AGULHAS CURRENT", "WARM · Indian Ocean", WARM, prog(t, 8.9, 9.5) * (1 - prog(t, 10.8, 11.3)), w=520, side="l", dy=-60, tsize=42)
        pc = cam.xy(*CAPE_AGULHAS)
        pr = prog(t, 9.8, 10.3)
        if pr > 0:
            pulse_ring(f, pc[0], pc[1], t, (255, 255, 255), 10, 80 * max(1.0, cam.ppd / 90), alpha=pr * (1 - prog(t, 11.0, 11.8)))
            cv2.circle(f, (int(pc[0]), int(pc[1])), 9, WHITE, -1, cv2.LINE_AA)
    if 10.4 < t < 13.0:
        pc = cam.xy(*CAPE_AGULHAS)
        label_card(f, pc[0], pc[1], "CAPE AGULHAS", "where the two meet", WHITE, prog(t, 10.4, 11.0) * (1 - prog(t, 12.3, 12.9)), w=440, side="l", dy=90, tsize=40)
    # headline, chip, subs
    chip(f, "1 · THE BENGUELA CURRENT", u, D, delay=0.05)
    if t < 11.4:
        headline(f, ("COLD WATER,", "WARM VINEYARDS"), u, 6.4, size=78, delay=0.25)
    else:
        a2 = fade_io(t - 11.4, 6.1, 0.35, 0.3)
        T(f, "MORNING FOG", "serif_x", 84, WHITE, 540, HEAD_Y0, align="center", alpha=a2 * (1.0 - prog(t, 14.2, 14.6)))
        T(f, "THE CAPE DOCTOR", "serif_x", 84, GOLD, 540, HEAD_Y0, align="center", alpha=clamp(prog(t, 14.5, 14.9)))
    # the three tags (the full script is in the captions), laid out as one centred row
    if t >= 15.2:
        tags = ("COOLS VINES", "CURBS DISEASE", "LOWERS YIELDS")
        wds = [text_width(tg, "black", 32, 1) + 44 for tg in tags]
        gap = 16
        x = 540 - (sum(wds) + gap * 2) / 2
        for i, tg in enumerate(tags):
            q = out_back(prog(t, 15.2 + 0.28 * i, 15.6 + 0.28 * i))
            xc = x + wds[i] / 2
            if q > 0:
                round_rect(f, xc - wds[i] / 2 * q, TAG_Y - 32 * q, xc + wds[i] / 2 * q, TAG_Y + 32 * q, 30, (36, 110, 70) if i < 2 else (150, 84, 40), 0.96)
                text(f, tg, "black", 32, WHITE, xc, TAG_Y + 11, align="center", tracking=1, alpha=min(1, q * 1.2), scale=q)
            x += wds[i] + gap
    if 10.8 < t < 15.8:
        sun_clock(f, t, fade_io(t - 10.8, 5.0, 0.4, 0.4))
    credit(f, "Schematic currents · Natural Earth · SAWIS", y=CREDIT_Y)
    nodes(f, t)
    return f


# ------------------------------------------------------------------------------------------ SCENE 2: False Bay
S2_CAM = [(17.5, 18.62, -34.02, 690.0), (24.8, 18.70, -33.97, 760.0), (27.5, 18.70, -33.97, 790.0)]
_bay = {}


def false_bay_poly():
    """False Bay's water polygon, found by flood-filling a fine raster of the real coastline from inside the bay, with the mouth closed
    by a line from Cape Point to Cape Hangklip. Also the shore point nearest Constantia's centre, and its distance (the textbook's 10 km)."""
    if "p" not in _bay:
        D = G.load()
        lon0, lon1, lat0, lat1, res = 18.25, 19.05, -34.45, -33.85, 0.0004
        w, h = int((lon1 - lon0) / res), int((lat1 - lat0) / res * -1) if False else int((lat1 - lat0) / res * -1)
        h = int(abs(lat1 - lat0) / res)
        img = np.zeros((h, w), np.uint8)

        def to(lon, lat):
            return (np.asarray(lon) - lon0) / res, (lat1 - np.asarray(lat)) / res

        for rings in D["land"]:
            r = rings[0]
            if r[:, 0].max() < lon0 or r[:, 0].min() > lon1 or r[:, 1].max() < lat0 or r[:, 1].min() > lat1:
                continue
            x, y = to(r[:, 0], r[:, 1])
            cv2.fillPoly(img, [np.round(np.stack([x, y], -1) * 16).astype(np.int32)], 255, cv2.LINE_8, 4)
        (xa, ya), (xb, yb) = to(18.455, -34.340), to(18.840, -34.378)
        cv2.line(img, (int(xa), int(ya)), (int(xb), int(yb)), 255, 9)
        sx, sy = to(18.66, -34.20)
        cv2.floodFill(img, np.zeros((h + 2, w + 2), np.uint8), (int(sx), int(sy)), 128)
        bay = (img == 128).astype(np.uint8) * 255
        cs, _ = cv2.findContours(bay, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float64)
        ring = np.stack([lon0 + c[:, 0] * res, lat1 - c[:, 1] * res], -1)
        _bay["p"] = [[ring]]
        _bay["area_km2"] = float(cv2.contourArea(c.astype(np.float32)) * (res * 111.0) ** 2 * math.cos(math.radians(34.2)))
        cen = np.vstack(D["wards"]["Constantia"]["polys"][0]).mean(0)
        shore = ring[(ring[:, 1] > -34.30) & (ring[:, 0] < 18.62)]
        d = G.haversine_km(cen[0], cen[1], shore[:, 0], shore[:, 1])
        _bay["c"], _bay["shore"], _bay["km"] = cen, shore[int(np.argmin(d))], float(d.min())
    return _bay


def simonsberg_pt():
    w = G.load()["wards"]
    a = np.vstack(w["Simonsberg-Stellenbosch"]["polys"][0])
    b = np.vstack(w["Simonsberg-Paarl"]["polys"][0])
    best, bd = None, 9
    for p in a[::3]:
        d = np.hypot(b[:, 0] - p[0], b[:, 1] - p[1]).min()
        if d < bd:
            bd, best = d, p
    return best


def breeze_flows():
    if "br1" not in _flows:
        bay = false_bay_poly()
        c = bay["c"]
        _flows["br1"] = Flow([(18.60, -34.30), (18.52, -34.16), (18.45, -34.07), (c[0] + 0.01, c[1] + 0.01)], 70, 0.12, 0.020, 8, trail=0.22, lw=3)
        _flows["br2"] = Flow([(18.66, -34.25), (18.74, -34.12), (18.80, -34.00), (18.86, -33.93), (18.93, -33.88)], 80, 0.10, 0.025, 9, trail=0.2, lw=3)
        _flows["br3"] = Flow([(18.58, -34.28), (18.62, -34.12), (18.66, -34.02), (18.70, -33.93)], 60, 0.11, 0.022, 10, trail=0.2, lw=3)
    return _flows


def scene2(t):
    u = t - 17.5
    D = 10.0
    cam = cam_at(S2_CAM, t)
    bay = false_bay_poly()
    br = breeze_flows()
    f = ocean_base(cam)
    ml = draw_land(f, cam)
    draw_wards(f, cam, ("District",), GOLD, 0.18, 0.35, 1)
    draw_wards(f, cam, (), (240, 200, 110), 0.55, 0.95, 2, names=("Constantia",))
    st = clamp(prog(t, 22.2, 22.9))
    if st > 0:
        draw_wards(f, cam, (), (240, 200, 110), 0.30 * st, 0.9 * st, 2, names=("Stellenbosch",))
    # False Bay highlight
    mb = mask_of(bay["p"], cam).astype(np.float32)[..., None] / 255.0
    bp = clamp(prog(t, 17.7, 18.6)) * (0.75 + 0.25 * math.sin(t * 3.0))
    f[:] = f * (1 - mb * 0.38 * bp) + np.array(COLD, np.float32) * mb * 0.38 * bp
    ov = np.zeros((H, W, 3), np.float32)
    for key, t0 in (("br1", 19.7), ("br3", 20.6), ("br2", 22.0)):
        g = clamp(prog(t, t0, t0 + 2.0))
        if g > 0:
            br[key].draw(ov, cam, t, (200, 240, 255), alpha=1.0 * (1 - clamp(prog(t, 25.0, 25.8))), grow=g * 1.2)
            br[key].chevrons(ov, cam, t, (200, 240, 255), 3, 20, alpha=0.9 * (1 - clamp(prog(t, 25.0, 25.8))), grow=g * 1.1, speed=0.07)
    add_glow(f, ov, 8, 0.8)
    darken(f, np.clip(vgrad(0, 640, 0.62, 0.0) + vgrad(1250, 1760, 0.0, 0.80), 0, 0.92), SHADE)
    # labels
    pbay = cam.xy(18.66, -34.22)
    label_card(f, pbay[0] + 40, pbay[1] - 40, "FALSE BAY", None, COLD, prog(t, 18.0, 18.6) * (1 - prog(t, 25.0, 25.5)), w=330, side="r", dy=70, tsize=46)
    pc = cam.xy(*bay["c"])
    ps = cam.xy(*bay["shore"])
    m = clamp(prog(t, 20.3, 21.2))
    if m > 0:
        e = (ps[0] + (pc[0] - ps[0]) * out_cubic(m), ps[1] + (pc[1] - ps[1]) * out_cubic(m))
        a = 1.0 - clamp(prog(t, 25.0, 25.5))
        cv2.line(f, (int(ps[0]), int(ps[1])), (int(e[0]), int(e[1])), tuple(c * a for c in WHITE), 4, cv2.LINE_AA)
        cv2.circle(f, (int(ps[0]), int(ps[1])), 8, tuple(c * a for c in WHITE), -1, cv2.LINE_AA)
        mx, my = (ps[0] + pc[0]) / 2, (ps[1] + pc[1]) / 2
        if m > 0.8:
            round_rect(f, mx - 150, my - 44, mx - 10, my + 4, 12, (10, 22, 17), 0.85 * a)
            text(f, "10 km", "cond", 44, WHITE, mx - 80, my - 8, align="center", alpha=a)
    label_card(f, pc[0], pc[1], "CONSTANTIA", "1,000 mm of rain", (240, 200, 110), prog(t, 19.6, 20.2) * (1 - prog(t, 25.0, 25.5)), w=440, side="r", dy=-150, tsize=42)
    pst = cam.xy(18.866, -33.935)
    label_card(f, pst[0], pst[1], "STELLENBOSCH", "cooled by False Bay winds", (240, 200, 110), prog(t, 22.9, 23.5) * (1 - prog(t, 25.0, 25.5)), w=540, side="l", dy=-300, tsize=42)
    sp = simonsberg_pt()
    pp = cam.xy(sp[0], sp[1])
    q = prog(t, 23.9, 24.4) * (1 - prog(t, 25.0, 25.5))
    if q > 0:
        peak(f, pp[0], pp[1], 17 * out_back(q), WHITE, q)
        text(f, "SIMONSBERG 1,390 m", "condb", 38, WHITE, pp[0] + 30, pp[1] - 24, alpha=q, glow=(6, (0, 0, 0), 0.8))
    chip(f, "2 · FALSE BAY", u, 7.6, delay=0.05)
    headline(f, ("A BAY THAT", "COOLS THE VINES"), u, 7.6, size=82, delay=0.25)
    # the photograph: a dissolve from the map to the Shuttle's view
    pa = clamp(prog(t, 24.9, 25.9))
    if pa > 0:
        z = 1.04 + 0.10 * clamp(prog(t, 24.9, 27.5))
        pimg = ph("nasa_false_bay_n.jpg", 1.3).view(z, 0.62 - 0.05 * clamp(prog(t, 24.9, 27.5)), 0.52).copy()
        darken(pimg, np.clip(vgrad(0, 640, 0.55, 0.0) + vgrad(1250, 1760, 0.0, 0.78), 0, 0.92), SHADE)
        f[:] = f * (1 - pa) + pimg * pa
        chip(f, "FALSE BAY, FROM ORBIT", t - 25.3, 99.0, y=CHIP_Y)
    credit(f, "Space Shuttle STS-63, NASA (public domain)" if t > 25.6 else "Natural Earth · Wine of Origin: SAWIS", y=CREDIT_Y)
    nodes(f, t)
    return f


# ------------------------------------------------------------------------------------------ SCENE 3: the coast mountains and the rainfall ladder
RAIN = [  # name, solid mm, range-to mm (or None), label, note, tint
    ("Constantia", 1000, None, "1,000", "10 km from False Bay", (70, 150, 232)),
    ("Paarl", 800, 900, "800–900", "north, warmer", (84, 160, 214)),
    ("Stellenbosch", 700, None, "700+", "False Bay winds", (100, 168, 196)),
    ("Durbanville", 500, None, "about 500", "hills give shelter", (150, 176, 160)),
    ("Swartland", 400, None, "400", "mountains shield it", (190, 178, 124)),
    ("Olifants River", 150, 250, "150–250", "far north, irrigated", (214, 178, 104)),
]


def blurred_backdrop(name, zoom, fx, fy, dark, sigma=22):
    key = ("blur", name, round(zoom, 2), round(fx, 2))
    if key not in _photos:
        p = ph(name, 1.15).view(zoom, fx, fy)
        small = cv2.resize(p, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), sigma / 4)
        _photos[key] = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC) * dark
    return _photos[key].copy()


def card_photo(f, name, x, y, w, h, t_u, zoom0, zoom1, fx0, fx1, fy, alpha=1.0, r=26):
    p = ph(name, 1.35, (w, h))
    img = p.view(zoom0 + (zoom1 - zoom0) * t_u, fx0 + (fx1 - fx0) * t_u, fy)
    pad = 6
    mk = np.zeros((h + 2 * pad, w + 2 * pad), np.uint8)
    cv2.rounded_rectangle = None
    from PIL import Image as _I, ImageDraw as _D
    m = _I.new("L", ((w + 2 * pad) * 2, (h + 2 * pad) * 2), 0)
    _D.Draw(m).rounded_rectangle([pad * 2, pad * 2, (w + pad) * 2, (h + pad) * 2], radius=r * 2, fill=255)
    a = np.asarray(m.resize((w + 2 * pad, h + 2 * pad), _I.LANCZOS), np.float32)[..., None] / 255.0 * alpha
    x0, y0 = int(x) - pad, int(y) - pad
    y1, x1 = min(y0 + h + 2 * pad, H), min(x0 + w + 2 * pad, W)
    # soft shadow
    sh = cv2.GaussianBlur(a[..., 0], (0, 0), 16)[..., None] * 0.55
    sy0, sx0 = max(y0 + 14, 0), max(x0, 0)
    sub_sh = sh[sy0 - (y0 + 14) + 0:, :][: y1 - sy0, : x1 - sx0] if False else None
    base = f[y0:y1, x0:x1]
    pimg = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.float32)
    pimg[pad:pad + h, pad:pad + w] = img
    aa = a[: y1 - y0, : x1 - x0]
    f[y0:y1, x0:x1] = base * (1 - aa) + pimg[: y1 - y0, : x1 - x0] * aa
    # thin white frame
    cv2.rectangle(f, (int(x), int(y)), (int(x + w), int(y + h)), (255, 255, 255), 0)


def scene3(t):
    u = t - 27.5
    D = 10.0
    f = blurred_backdrop("cc0_hottentots_holland.jpg", 1.0, 0.5, 0.5, 0.55) if t < 30.4 else blurred_backdrop("nasa_cape_srtm.jpg", 1.0, 0.62, 0.5, 0.30)
    if t < 30.6:
        # slow parallax on the sunrise mountains behind the satellite card
        bg = ph("cc0_hottentots_holland.jpg", 1.3).view(1.0 + 0.06 * (u / 3.0), 0.5 - 0.04 * (u / 3.0), 0.5).copy()
        f = bg * 0.62
        darken(f, np.clip(vgrad(0, 700, 0.5, 0.0) + vgrad(1200, 1760, 0.0, 0.7), 0, 0.9), SHADE)
        q = out_cubic(prog(t, 27.55, 28.2))
        yoff = (1 - q) * 120
        cx0, cy0, cw, chh = 50, 560 + yoff, 980, 760
        k = clamp((t - 27.5) / 3.0)
        zoom, fx, fy = 2.0, 0.36 + 0.26 * in_out_cubic(k), 0.50
        card_photo(f, "nasa_modis_capecoast.jpg", cx0, cy0, cw, chh, 0.0, zoom, zoom, fx, fx, fy, alpha=q)
        pr = out_cubic(prog(t, 28.2, 29.6))
        f_before_lines = f.copy()
        if pr > 0 and q > 0.9:
            keep = f[int(cy0):int(cy0 + chh), cx0:cx0 + cw].copy()
            P = ph("nasa_modis_capecoast.jpg", 1.35, (cw, chh))
            for line, col, lab, la in ((RANGE_LINE, GOLD, "MOUNTAIN RANGES", 0), (COAST_LINE, (255, 255, 255), "COAST", 1)):
                pts = [card_xy(P, nx, ny, zoom, fx, fy, cx0, cy0) for nx, ny in line]
                n = max(2, int(round(len(pts) * pr)))
                stroke_path(f, pts[:n], col, 7, alpha=0.95, glow=9, glow_color=col)
                cv2.circle(f, (int(pts[n - 1][0]), int(pts[n - 1][1])), 11, col, -1, cv2.LINE_AA)
                if pr > 0.8:
                    mid = pts[len(pts) // 2]
                    T(f, lab, "condb", 36, col, mid[0], mid[1] + (-30 if la == 0 else 58), align="center", tracking=3, alpha=clamp((pr - 0.8) / 0.2))
            # lines and labels live inside the card only: restore everything outside its frame by compositing the card region back
            inner = f[int(cy0):int(cy0 + chh), cx0:cx0 + cw].copy()
            f[:] = f_before_lines
            f[int(cy0):int(cy0 + chh), cx0:cx0 + cw] = inner
        a1 = fade_io(t - 28.6, 1.9, 0.3, 0.3)
        T(f, "RANGES RUN PARALLEL TO THE COAST", "condb", 40, WHITE, 540, 1368, align="center", alpha=out_cubic(prog(t, 28.8, 29.4)) * (1.0 - prog(t, 30.1, 30.4)))
        credit(f, "NASA MODIS (public domain) · sunrise: Abu Shawka (CC0)", y=CREDIT_Y)
        chip(f, "3 · THE COAST MOUNTAINS", u, 99.0, delay=0.05)
        headline(f, ("A WALL THAT", "FOLLOWS THE COAST"), u, 2.9, size=80, delay=0.25)
    else:
        darken(f, np.clip(vgrad(0, 700, 0.35, 0.0), 0, 0.9), SHADE)
        v = t - 30.4
        chip(f, "3 · THE COAST MOUNTAINS", u, D, delay=0.0)
        headline(f, ("SAME COAST,", "VERY DIFFERENT RAIN"), v, 7.1, size=76, delay=0.05)
        T(f, "ANNUAL RAINFALL, MM", "condb", 36, (190, 206, 196), 70, 470, align="left", alpha=clamp(prog(v, 0.3, 0.8)), tracking=4)
        y0, dy = 590, 140
        maxw = 700
        for i, (nm, v0, v1, lab, note, tint) in enumerate(RAIN):
            y = y0 + i * dy
            t0 = 30.9 + 0.30 * i
            p = out_cubic(prog(t, t0, t0 + 1.2))
            pa = clamp(prog(t, t0 - 0.2, t0 + 0.3))
            if pa <= 0:
                continue
            hl = 0.0
            if nm == "Constantia":
                hl = math.exp(-((t - wt("v3b", "Constantia", 0)) / 0.9) ** 2)
            if nm == "Swartland":
                hl = math.exp(-((t - wt("v3b", "Swartland")) / 0.9) ** 2)
            nmu = nm.upper()
            text(f, nmu, "cond", 48, WHITE, 70, y, alpha=pa)
            text(f, note, "med", 34, (200, 214, 206), 70 + text_width(nmu, "cond", 48) + 24, y - 2, alpha=pa)
            bx, bh = 70, 36
            by = y + 20
            round_rect(f, bx, by, bx + maxw + 30, by + bh, 18, (255, 255, 255), 0.07 * pa)
            full = max(36.0, maxw * v0 / 1000.0 * p)
            round_rect(f, bx, by, bx + full, by + bh, 18, tint, pa)
            if v1:
                ext = maxw * v1 / 1000.0 * p
                round_rect(f, bx + full - 18, by + 7, bx + ext, by + bh - 7, 11, tuple(min(255, c + 40) for c in tint), 0.55 * pa)
            end = max(full, maxw * (v1 or v0) / 1000.0 * p)
            if hl > 0.02:
                round_rect(f, bx - 6, by - 6, bx + end + 6, by + bh + 6, 22, (255, 255, 255), 0.20 * hl)
            text(f, lab, "cond", 50, WHITE if hl < 0.3 else GOLD, bx + end + 22, by + 32, alpha=pa, scale=1.0 + 0.12 * hl)
        credit(f, "Rainfall: WSET D3, South Africa · NASA/JPL backdrop", y=CREDIT_Y)
    nodes(f, t)
    return f


# annotation lines in the MODIS image's own pixel coordinates (1280 x 1092), read off a gridded copy of the image; they track the camera
def _n(pts):
    return [(x / 1280.0, y / 1092.0) for x, y in pts]


RANGE_LINE = _n([(110, 455), (250, 440), (380, 462), (500, 474), (620, 478), (720, 470), (800, 462), (900, 452), (1000, 448), (1100, 450)])
COAST_LINE = _n([(250, 625), (330, 630), (400, 592), (500, 562), (600, 565), (700, 545), (760, 500), (850, 488), (950, 495), (1050, 505), (1150, 520)])


def card_xy(P, nx, ny, zoom, fx, fy, ox, oy):
    """Card-screen position of a point given in the image's normalized coordinates, for Photo.view(zoom, fx, fy)."""
    sc = P.base * zoom
    hw, hh = P.W / 2 / sc, P.H / 2 / sc
    cx = clamp(fx * P.sw, hw, P.sw - hw)
    cy = clamp(fy * P.sh, hh, P.sh - hh)
    return (ox + P.W / 2 + sc * (nx * P.sw - cx), oy + P.H / 2 + sc * (ny * P.sh - cy))


# ------------------------------------------------------------------------------------------ SCENE 4: Walker Bay, and why its styles differ
W0 = 37.5
WB_MAP_END, WB_PHOTO_END = 44.5, 48.4              # map -> valley photograph -> the three styles
WB_CAM = [(37.5, 18.72, -34.08, 300.0), (41.2, 19.30, -34.36, 520.0), (43.3, 19.27, -34.37, 1500.0), (44.5, 19.27, -34.38, 1800.0)]
HERMANUS, CAPE_TOWN = (19.2345, -34.4187), (18.4232, -33.9249)
WB_BREEZE = [(19.20, -34.58), (19.22, -34.47), (19.235, -34.415), (19.245, -34.385), (19.26, -34.355), (19.30, -34.335), (19.34, -34.325)]
HEMEL = ("Hemel-en-Aarde Valley", "Upper Hemel-en-Aarde Valley", "Hemel-en-Aarde Ridge")
WARM_C, WIND_C = (255, 140, 66), (200, 240, 255)
PILL_RED, PILL_WHITE = (150, 44, 66), (232, 226, 200)
STYLES = [  # key (voice line), name, why, pills (label, kind), colour
    ("wb1", "STELLENBOSCH", "WARM CLIMATE · COOLER MOUNTAIN SLOPES", (("CABERNET BLENDS", "red"), ("SHIRAZ", "red"), ("CHENIN BLANC", "white")), WARM_C),
    ("wb2", "CONSTANTIA", "COOL MARITIME · WINDY · HUMID", (("SAUVIGNON BLANC", "white"), ("CHARDONNAY", "white"), ("PINOT NOIR", "ghost")), WIND_C),
    ("wb3", "WALKER BAY", "OCEAN BREEZES · CLOUD COVER", (("PINOT NOIR", "red"), ("CHARDONNAY", "white")), COLD),
]
STYLE_NOTE = {"wb1": "premium-priced Cabernet and related blends", "wb2": "no Pinot Noir: it fares less well in the wind",
              "wb3": "fresher, brighter, and still distinctly ripe"}


def ward_centre(name):
    return np.vstack(G.load()["wards"][name]["polys"][0]).mean(0)


def pill(f, x, y, label, kind, a):
    size = 34
    if a <= 0.01:
        return text_width(label, "condb", size, 2) + 40
    wd = text_width(label, "condb", size, 2) + 40
    h = 54
    if kind == "ghost":
        round_rect(f, x, y, x + wd, y + h, 27, (255, 255, 255), 0.10 * a)
        text(f, label, "condb", size, (190, 204, 196), x + wd / 2, y + 38, align="center", tracking=2, alpha=0.95 * a)
        cv2.line(f, (int(x + 10), int(y + h / 2)), (int(x + wd - 10), int(y + h / 2)), tuple(c * a for c in (255, 120, 110)), 5, cv2.LINE_AA)
    else:
        col, ink = (PILL_RED, WHITE) if kind == "red" else (PILL_WHITE, INK)
        round_rect(f, x, y, x + wd, y + h, 27, col, a)
        text(f, label, "condb", size, ink, x + wd / 2, y + 38, align="center", tracking=2, alpha=a)
    return wd


def sceneW(t):
    u = t - W0
    if t < WB_MAP_END + 1.0:
        cam = cam_at(WB_CAM, t)
        f = ocean_base(cam)
        ml = draw_land(f, cam)
        draw_wards(f, cam, ("District",), GOLD, 0.16, 0.30, 1)
        wp = clamp(prog(t, 38.4, 39.4))
        draw_wards(f, cam, (), (240, 200, 110), 0.34 * wp, 0.9 * wp, 2, names=("Walker Bay",))
        hp = clamp(prog(t, 41.7, 42.6))
        if hp > 0:
            draw_wards(f, cam, (), (255, 226, 150), 0.62 * hp, 0.95 * hp, 2, names=HEMEL)
        ov = np.zeros((H, W, 3), np.float32)
        if "wb" not in _flows:
            _flows["wb"] = Flow(WB_BREEZE, 80, 0.11, 0.010, 12, trail=0.22, lw=3)
        g = clamp(prog(t, 41.8, 43.8)) * (1.0 - clamp(prog(t, 44.1, 44.6)))
        if g > 0:
            _flows["wb"].draw(ov, cam, t, WIND_C, alpha=1.0, grow=g * 1.2)
            _flows["wb"].chevrons(ov, cam, t, WIND_C, 4, 18 * max(1.0, cam.ppd / 700), alpha=0.9 * (1 - clamp(prog(t, 44.1, 44.6))), grow=g * 1.1, speed=0.07)
        add_glow(f, ov, 8, 0.8)
        darken(f, np.clip(vgrad(0, 640, 0.62, 0.0) + vgrad(1250, 1760, 0.0, 0.80), 0, 0.92), SHADE)
        out = 1.0 - clamp(prog(t, 44.1, 44.6))
        # pins and labels
        pct = cam.xy(*CAPE_TOWN)
        a_ct = prog(t, 37.8, 38.4) * (1 - prog(t, 40.6, 41.1))
        if a_ct > 0:
            cv2.circle(f, (int(pct[0]), int(pct[1])), 9, WHITE, -1, cv2.LINE_AA)
            T(f, "CAPE TOWN", "condb", 38, WHITE, pct[0] + 20, pct[1] - 20, alpha=a_ct, tracking=3)
        ph_ = cam.xy(*HERMANUS)
        label_card(f, ph_[0], ph_[1], "HERMANUS", "about 120 km from Cape Town", WHITE, prog(t, 38.7, 39.3) * (1 - prog(t, 41.2, 41.7)), w=580, side="r", dy=-70, tsize=42)
        pv = cam.xy(*ward_centre("Upper Hemel-en-Aarde Valley"))
        label_card(f, pv[0], pv[1], "HEMEL-EN-AARDE", "3 wards · planted 1975", (255, 226, 150), prog(t, 42.4, 43.0) * out, w=500, side="r", dy=-250, tsize=42)
        a_rn = prog(t, 43.0, 43.6) * out
        if a_rn > 0:
            T(f, "ABOUT 800 MM OF RAIN, ALL YEAR", "condb", 38, WHITE, 540, 1286, align="center", tracking=4, alpha=a_rn)
        a_br = prog(t, 43.3, 43.9) * out
        if a_br > 0:
            T(f, "COOLING OCEAN BREEZES", "condb", 40, WIND_C, 540, 1338, align="center", tracking=4, alpha=a_br)
        chip(f, "4 · WALKER BAY", u, 99.0, delay=0.05)
        headline(f, ("WALKER BAY:", "COOLED BY THE OCEAN"), u, WB_MAP_END - W0 + 0.2, size=76, delay=0.25)
        credit(f, "Natural Earth · SAWIS · breezes schematic", a=out, y=CREDIT_Y)
    if t >= WB_MAP_END:
        pa = clamp(prog(t, WB_MAP_END, WB_MAP_END + 0.9))                     # map -> photograph
        ap = 1.0 - clamp(prog(t, WB_PHOTO_END, WB_PHOTO_END + 0.7))           # photograph -> the three styles
        back = blurred_backdrop("nasa_cape_srtm.jpg", 1.0, 0.62, 0.5, 0.30)
        darken(back, np.clip(vgrad(0, 700, 0.35, 0.0), 0, 0.9), SHADE)
        if ap > 0:
            q = out_cubic(prog(t, WB_MAP_END + 0.1, WB_MAP_END + 0.9))
            bph = blurred_backdrop("wb_hemel_valley.jpg", 1.0, 0.5, 0.5, 0.45)
            darken(bph, np.clip(vgrad(0, 700, 0.45, 0.0), 0, 0.9), SHADE)
            card_photo(bph, "wb_hemel_valley.jpg", 50, 610 + (1 - q) * 100, 980, 735, clamp((t - WB_MAP_END) / 3.9), 1.0, 1.10, 0.5, 0.5, 0.5, alpha=q)
            back = back * (1 - ap) + bph * ap
        if t < WB_MAP_END + 1.0:
            f = f * (1 - pa) + back * pa
        else:
            f = back
        chip(f, "4 · WALKER BAY", t - W0, 99.0, delay=0.0)
        if ap > 0:
            headline(f, ("HEMEL-EN-AARDE", "UNDER CLOUD"), t - WB_MAP_END, WB_PHOTO_END - WB_MAP_END, size=80, delay=0.3)
            credit(f, "Hemel-en-Aarde: Amada44, Wikimedia Commons (CC0)", a=ap * pa, y=CREDIT_Y)
        if t >= WB_PHOTO_END:
            v = t - WB_PHOTO_END
            headline(f, ("SAME COAST,", "DIFFERENT STYLES"), v, 99.0, size=78, delay=0.2)
            for k, (lid, name, why, pills, col) in enumerate(STYLES):
                t0 = VO_AT["wb0"] + 0.15 * k
                q = out_cubic(prog(t, t0, t0 + 0.55))
                d = clamp(prog(t, VO_AT[lid] - 0.10, VO_AT[lid] + 0.35))
                if q <= 0:
                    continue
                y = 540 + k * 282
                x = 70 - (1 - q) * 170
                act = (clamp(prog(t, VO_AT[lid], VO_AT[lid] + 0.3)) * (1.0 - clamp(prog(t, VO_AT[lid] + VO_DUR[lid], VO_AT[lid] + VO_DUR[lid] + 0.5))))
                last = 1.0 if lid == "wb3" else 0.0
                hl = max(act, last * clamp(prog(t, VO_AT[lid], VO_AT[lid] + 0.5)))
                a = q
                round_rect(f, x, y, x + 940, y + 258, 28, (10, 22, 17), (0.74 + 0.12 * hl) * a)
                round_rect(f, x, y, x + 12, y + 258, 6, col, a)
                if hl > 0.02:
                    cv2.rectangle(f, (int(x), int(y)), (int(x + 940), int(y + 258)), tuple(c * hl * a * 0.9 for c in col), 3, cv2.LINE_AA)
                text(f, name, "cond", 62, WHITE, x + 48, y + 74, alpha=a * (0.55 + 0.45 * d), tracking=1)
                text(f, why, "condb", 34, col, x + 48, y + 120, alpha=a * d, tracking=2)
                px = x + 48
                for lab, kind in pills:
                    px += pill(f, px, y + 138, lab, kind, a * d) + 14
                text(f, STYLE_NOTE[lid], "med", 34, (206, 218, 210) if hl < 0.5 else WHITE, x + 48, y + 240, alpha=a * d)
            credit(f, "Styles: WSET D3, South Africa · NASA/JPL backdrop", y=CREDIT_Y)
    nodes(f, t)
    return f


# ------------------------------------------------------------------------------------------ SCENE 5: recap and loop
R0 = SCENES[5][0]


def icon_cold(f, cx, cy, r, a):
    cv2.circle(f, (int(cx), int(cy)), r, (14, 40, 58), -1, cv2.LINE_AA)
    for k in range(3):
        pts = np.array([[cx - r * 0.62 + i * r * 0.124, cy + (k - 1) * r * 0.30 + math.sin(i * 0.9 + k) * r * 0.10] for i in range(11)])
        cv2.polylines(f, [np.round(pts * 16).astype(np.int32)], False, COLD, 4, cv2.LINE_AA, 4)
    cv2.circle(f, (int(cx), int(cy)), r, COLD, 3, cv2.LINE_AA)


def icon_bay(f, cx, cy, r, a):
    cv2.circle(f, (int(cx), int(cy)), r, (14, 40, 58), -1, cv2.LINE_AA)
    cv2.ellipse(f, (int(cx), int(cy + r * 0.25)), (int(r * 0.55), int(r * 0.55)), 0, 190, 350, COLD, 6, cv2.LINE_AA)
    for k in range(3):
        cv2.line(f, (int(cx - r * 0.3 + k * r * 0.3), int(cy - r * 0.55)), (int(cx - r * 0.2 + k * r * 0.3), int(cy - r * 0.15)), (200, 240, 255), 3, cv2.LINE_AA)
    cv2.circle(f, (int(cx), int(cy)), r, COLD, 3, cv2.LINE_AA)


def icon_mtn(f, cx, cy, r, a):
    cv2.circle(f, (int(cx), int(cy)), r, (24, 40, 30), -1, cv2.LINE_AA)
    for dx, h, s in ((-0.28, 0.62, 0.5), (0.18, 0.80, 0.62), (0.52, 0.5, 0.42)):
        pts = np.array([[cx + r * dx, cy + r * 0.45 - r * h], [cx + r * (dx + s), cy + r * 0.45], [cx + r * (dx - s), cy + r * 0.45]])
        cv2.fillPoly(f, [np.round(pts * 16).astype(np.int32)], (214, 178, 104), cv2.LINE_AA, 4)
    cv2.circle(f, (int(cx), int(cy)), r, GOLD, 3, cv2.LINE_AA)


def icon_glass(f, cx, cy, r, a):
    cv2.circle(f, (int(cx), int(cy)), r, (40, 18, 26), -1, cv2.LINE_AA)
    cv2.ellipse(f, (int(cx), int(cy - r * 0.12)), (int(r * 0.40), int(r * 0.52)), 0, 0, 180, GOLD, -1, cv2.LINE_AA)
    cv2.line(f, (int(cx - r * 0.40), int(cy - r * 0.12)), (int(cx + r * 0.40), int(cy - r * 0.12)), GOLD, 4, cv2.LINE_AA)
    cv2.line(f, (int(cx), int(cy + r * 0.38)), (int(cx), int(cy + r * 0.62)), GOLD, 5, cv2.LINE_AA)
    cv2.line(f, (int(cx - r * 0.26), int(cy + r * 0.64)), (int(cx + r * 0.26), int(cy + r * 0.64)), GOLD, 5, cv2.LINE_AA)
    cv2.circle(f, (int(cx), int(cy)), r, GOLD, 3, cv2.LINE_AA)


CARDS = [
    ("THE COLD CURRENT", "Benguela: the main cooling influence", icon_cold, COLD, R0 + 0.6),
    ("THE COOL BAY", "False Bay breezes, 10 km away", icon_bay, COLD, R0 + 1.7),
    ("THE MOUNTAIN WALLS", "Shelter the north and shape the rain", icon_mtn, GOLD, R0 + 2.8),
    ("MANY STYLES", "Pinot, Cabernet, Sauvignon Blanc", icon_glass, GOLD, R0 + 3.9),
]


def scene4(t):
    u = t - R0
    p = in_out_cubic(prog(u, 0.0, 7.5))
    f = ph("nasa_cape_srtm.jpg", 1.3).view(1.14 - 0.10 * p, 0.58 + 0.05 * p, 0.5).copy()
    dark = 0.42 * (1 - clamp(prog(t, R0 + 5.7, R0 + 7.1)))
    shade(f, top=0.55, bottom=0.78)
    darken(f, np.full((H, 1, 1), dark, np.float32), SHADE)
    cards_a = clamp(prog(t, R0 + 0.1, R0 + 0.5)) * (1.0 - clamp(prog(t, R0 + 4.6, R0 + 5.2)))
    hook_a = clamp(prog(t, R0 + 5.7, R0 + 6.9))
    if cards_a > 0:
        a_head = (1.0 - clamp(prog(t, R0 + 4.6, R0 + 5.1)))
        chip(f, "THE CAPE, EXPLAINED", 9.0, 99.0)
        T(f, "THREE FORCES.", "serif_x", 100, GOLD, 540, 330, align="center", alpha=a_head)
        T(f, "ONE COAST.", "serif_x", 100, WHITE, 540, 440, align="center", alpha=a_head)
        for i, (ttl, sub_, icon, col, t0) in enumerate(CARDS):
            q = out_cubic(prog(t, t0, t0 + 0.55))
            if q <= 0:
                continue
            y = 590 + i * 190
            x = 70 - (1 - q) * 160
            a = q * (1.0 - clamp(prog(t, R0 + 4.6, R0 + 5.2)))
            round_rect(f, x, y, x + 940, y + 170, 28, (10, 22, 17), 0.80 * a)
            round_rect(f, x, y, x + 10, y + 170, 5, col, a)
            icon(f, x + 100, y + 85, 56, a)
            text(f, ttl, "cond", 56, WHITE, x + 190, y + 84, alpha=a, tracking=1)
            text(f, sub_, "med", 36, col, x + 190, y + 132, alpha=a)
    fa = clamp(prog(t, R0 + 5.2, R0 + 5.7)) * (1.0 - clamp(prog(t, R0 + 6.5, R0 + 7.0)))
    if fa > 0:
        q = out_back(prog(t, R0 + 5.2, R0 + 5.7))
        round_rect(f, 540 - 250 * q, 1020 - 78 * q, 540 + 250 * q, 1020 + 78 * q, 78, GOLD, fa)
        text(f, "FOLLOW", "cond", 110, INK, 540, 1058, align="center", tracking=4, alpha=fa * min(1, q * 1.2), scale=q)
        T(f, "for the full Field Guide to South Africa", "med", 44, WHITE, 540, 1170, align="center", alpha=fa)
    if hook_a > 0:
        hook_scrim(f, hook_a)
        hook_layers(f, t, t, hook_a)
    credit(f, "NASA/JPL SRTM and Landsat view (public domain)", a=0.8 * (1 - clamp(prog(t, R0 + 6.5, R0 + 7.0))), y=CREDIT_Y)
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
    if len(lines) == 2:                                   # balance the two lines so no single word is left alone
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
    """Every spoken line becomes one or more caption cards (two lines at most), timed across the line's speech and snapped to its real pauses."""
    import re
    out = []
    for lid in VO_ORDER:
        txt, at, dur = VO_TEXT[lid], VO_AT[lid], VO_DUR[lid]
        segs = re.split(r"(?<=[,.:;!?])\s+", txt.strip())
        cards, cur = [], ""
        for sg in segs:
            cand = (cur + " " + sg).strip()
            if cur and (len(_wrap(cand)) > 2 or cur[-1] in ".!?"):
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
            r = s0 + (acc / tot) * (s1 - s0)
            near = [pc for pc, pl in VO_PAUSES[lid] if abs(pc - r) < 0.5]
            if near:
                r = min(near, key=lambda pc: abs(pc - r))
            bounds.append(max(r, bounds[-1] + 0.25))
        bounds.append(dur + 0.30)
        for c, a, b in zip(cards, bounds[:-1], bounds[1:]):
            out.append((at + a - (0.05 if a == 0.0 else 0.0), at + b, c))
    return out


def draw_captions(f, t):
    """Two lines at most, in a dark pill, centred between y 1395 and 1530: nothing else on screen lives there (the credit sits just under it)."""
    if not _caps:
        _caps.extend(build_captions())
    for t0, t1, c in _caps:
        if t0 <= t < t1:
            a = clamp(prog(t, t0, t0 + 0.12))
            lines = _wrap(c)
            n = len(lines)
            base = 1456 - (n - 1) * CAP_LEAD / 2 + 14
            wd = max(text_width(ln, "med", CAP_SIZE) for ln in lines) + 64
            top, bot = base - CAP_SIZE - 20, base + (n - 1) * CAP_LEAD + 22
            round_rect(f, 540 - wd / 2, top, 540 + wd / 2, bot, 30, (4, 10, 8), 0.62 * a)
            for i, ln in enumerate(lines):
                T(f, ln, "med", CAP_SIZE, WHITE, 540, base - 8 + i * CAP_LEAD, align="center", alpha=a)
            return


# ------------------------------------------------------------------------------------------ driver
FUNCS = [scene0, scene1, scene2, scene3, sceneW, scene4]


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
        outdir = sys.argv[3] if len(sys.argv) > 3 else "/home/claude/reel45/prev"
        os.makedirs(outdir, exist_ok=True)
        for s in sys.argv[2].split(","):
            tt = float(s)
            t0 = time.time()
            im = frame_at(int(round(tt * FPS)))
            Image.fromarray(im).save(f"{outdir}/t{tt:06.2f}.png")
            print(f"t={tt:6.2f}  {time.time() - t0:.2f}s")
    elif sys.argv[1] == "--render":
        render(sys.argv[2], int(sys.argv[3]))
