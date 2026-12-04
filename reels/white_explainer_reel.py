"""Instagram Reel: FIVE CHOICES THAT DECIDE A WHITE WINE'S STYLE (white winemaking explainer).
1080x1920, 30 fps, 2100 frames (70 s), 96 BPM so every scene is a whole number of 2.5-second bars (28 bars).
Facts (WSET Diploma D1 ch. 16 "Specific Options for White Winemaking", pp. 180-187; ch. 13-14 pp. 129, 139-140, 148-149; ch. 21 pp. 214-219; D3 pp. 44, 568-569):
  whole-bunch pressing: gentlest, low solids and phenols, less oxidation (inert gas), only if hand-harvested, slower and smaller loads (D1 p. 181-182)
  crushed fruit: free-run juice (lowest solids, tannin, colour, higher acidity), press juice (more solids, tannin, colour; adds body and texture) (D1 p. 182)
  fermentation: fruity esters are best made and kept at about 15 C (59 F); steel for fruity, floral whites (Sauvignon Blanc, Veneto Pinot Grigio); aromatic fruity style 12-16 C (D1 p. 185, 216)
     warmer 17-25 C when fruity aromas are not the aim; small oak barrels (225 L barriques): deeper colour, fuller body, better-integrated oak, more lees contact (D1 p. 185)
  malolactic: malic -> lactic acid + CO2; lowers acidity, raises pH, modifies flavour; Riesling and Sauvignon Blanc avoid it, Chardonnay often chooses it (D1 p. 140, 186)
  lees: more body, softer mouthfeel; yoghurt, dough, biscuit, toasted bread; stirring (batonnage) releases more (D1 p. 148-149, 186-187)
  oak: new oak vanilla and clove (D1 p. 233 / D3 p. 44); oak alternatives staves and chips are cheaper and quick (D1 p. 148); barriques hold 225 L (D1 p. 185)
  recap rows: Marlborough Sauvignon Blanc typically = machine-picked, low-temperature steel, no malo, 2-3 months on lees, no oak (D3 p. 568-569, D1 p. 216);
     premium Chardonnay = whole-bunch option, barrel fermentation, malolactic full or partial, lees ageing and stirring, French oak (D1 p. 186-187, D3 p. 534)
PHOTOS: Wikimedia Commons, CC BY 2.0 or CC0 only (nothing share-alike: a video is a derivative work). Credit line on screen.
Beats (hard cuts between, motion inside; progress strip EMPTY at frame 0 and COMPLETE on the last frame, which returns to frame 0's picture):
   0-5     HOOK     two glasses, "Same grape. Different wine."
   5-17.5  1 PRESS    whole bunch vs destem and crush
  17.5-30  2 VESSEL   cool steel vs barrel
  30-40    3 MALO     no malo vs malo
  40-50    4 LEES     rack off vs stay on the lees (batonnage)
  50-60    5 OAK      none vs old vs new; staves as the budget shortcut
  60-70    RECAP    the choices stacked two ways, "plus skin contact, yeast, solids", follow card, back to the opening picture
Usage:  python3 white_explainer_reel.py --preview 0.0,1.0,... [DIR]   |   --render OUT.mp4 SCENE_INDEX
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reel_lib import (W, H, FPS, PHOTO_DIR, Photo, clamp, darken, finish, in_out_cubic, out_back, out_cubic, prog,  # noqa: E402
                      sheen, text as _text0, text_width, vgrad)
from white_timing import DUR, SCENES, VO_AT, VO_DUR, VO_TEXT, VO_PAUSES, VO_ORDER, VO_SEGS  # noqa: E402
import white_draw as D  # noqa: E402
from white_draw import fill_poly, round_rect, stroke_path  # noqa: E402  (these honour the D.zoom view transform)
import white_glass as G  # noqa: E402
import reel_lib  # noqa: E402

def text(dst, txt, fname, size, color, x, y, **kw):
    """reel_lib.text, honouring the D.zoom view transform (position, size and tracking scale together)."""
    if D._Z is not None:
        x, y = D.zp(x, y)
        size = int(round(size * D._Z[2]))
        if kw.get("tracking"):
            kw["tracking"] = kw["tracking"] * D._Z[2]
    return _text0(dst, txt, fname, size, color, x, y, **kw)


# sans serif throughout: the headline faces become Archivo (condensed black / black)
reel_lib.FONT_FILES.update({"serif_x": "ArchivoCond-Black.ttf", "serif": "ArchivoCond-Black.ttf", "serif_it": "Archivo-Bold.ttf"})

GROUND, SHADE = (12, 12, 10), (7, 8, 7)
WHITE, MUTED, GOLD, INK = (255, 255, 255), (186, 190, 180), (222, 184, 98), (28, 24, 20)
FRESH, RICH = (172, 218, 144), (232, 186, 94)
CHIP_FILL = (96, 84, 40)
CHIP_Y, HEAD_Y0, NODE_Y, CREDIT_Y = 205, 318, 1598, 1884
COLX = (285, 795)
PY0, PY1 = 500, 1195                                   # panels, the art inside them (scaled about its source centre), the label under it, then the pills
ART_SRC, ART_Y, LABEL_Y, PILL_Y0, PILL_STEP, VS_Y = 790, 840, 1150, 1220, 66, 847


def art(cx, s=1.15):
    return D.zoom(cx, ART_SRC, s, cx, ART_Y)
FOLLOW_AT = SCENES[6][0] + 7.5


def wt(line, word, nth=0, lead=0.0):
    """Approximate time (s) a word is spoken: its place in the characters of its phrase (phrases are the pieces between the voice's pauses)."""
    txt = VO_TEXT[line]
    i = -1
    for _ in range(nth + 1):
        i = txt.index(word, i + 1)
    segs = VO_SEGS.get(line)
    if segs:
        pos = 0
        for sg in segs:
            n = len(sg["text"])
            if i < pos + n + 1:
                return VO_AT[line] + sg["start"] + sg["dur"] * (max(0, i - pos) / max(n, 1)) + lead
            pos += n + 1
    return VO_AT[line] + 0.12 + (VO_DUR[line] - 0.2) * (i / len(txt)) + lead


# ------------------------------------------------------------------------------------------ photos
_photos = {}
CREDITS = {}
try:
    CREDITS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "white_photo_credits.json")))
except FileNotFoundError:
    pass


def grade(a):
    x = a / 255.0
    x = np.clip((x - 0.5) * 1.05 + 0.5, 0, 1)
    lum = x.mean(-1, keepdims=True)
    x = x + (1 - lum) * np.array([-0.010, 0.006, 0.014], np.float32) + lum * np.array([0.014, 0.006, -0.012], np.float32)
    return np.clip(x * 255, 0, 255).astype(np.float32)


def ph(name, cover=1.25, size=None):
    key = (name, size, cover)
    if key not in _photos:
        p = Photo(name, cover, size)
        p.img = grade(p.img)
        _photos[key] = p
    return _photos[key]


def have(name):
    return os.path.exists(f"{PHOTO_DIR}/{name}")


def backdrop(name, zoom, fx, fy, dark, sigma=9):
    """Blurred, darkened photo behind a scene (a flat dark ground if the photo is missing)."""
    if not name or not have(name):
        f = np.zeros((H, W, 3), np.float32)
        f[:] = GROUND
        return f
    key = ("blur", name, round(zoom, 2), round(fx, 2), round(fy, 2), dark)
    if key not in _photos:
        p = ph(name, 1.15).view(zoom, fx, fy)
        small = cv2.resize(p, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), sigma / 4)
        _photos[key] = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC) * dark
    return _photos[key].copy()


# ------------------------------------------------------------------------------------------ text pieces
def fit(txt, fname, size, maxw, tracking=0, floor=30):
    while size > floor and text_width(txt, fname, size, tracking) > maxw:
        size -= 2
    return size


def T(dst, txt, fname, size, color, x, y, **kw):
    return text(dst, txt, fname, size, color, x, y, glow=(9, (0, 0, 0), 0.75), **kw)


def chip(dst, label, u, Dd, y=CHIP_Y, delay=0.0, fill=CHIP_FILL):
    q = out_back(prog(u, delay, delay + 0.4))
    if q <= 0:
        return
    size = fit(label, "black", 38, 940, 2)
    tw = text_width(label, "black", size, 2) + 64
    hh = size * 0.98
    a = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    round_rect(dst, 540 - tw / 2 * q, y - hh * q, 540 + tw / 2 * q, y + hh * q, int(hh), fill, a)
    text(dst, label, "black", size, WHITE, 540, y + size * 0.36, align="center", tracking=2, alpha=min(1, q * 1.2) * a, scale=q)


def headline(dst, lines, u, Dd, y0=HEAD_Y0, size=84, delay=0.12, colors=(GOLD, WHITE)):
    for i, ln in enumerate(lines):
        ln = ln.replace(" ", "  ")                    # the condensed face sets its word space too tight
        s = fit(ln, "serif_x", size, 980, floor=60)
        p = out_cubic(prog(u, delay + 0.08 * i, delay + 0.55 + 0.08 * i))
        T(dst, ln, "serif_x", s, colors[min(i, len(colors) - 1)], 540 + (1 - p) * 70, y0 + i * (size + 8), align="center",
          alpha=p * (1.0 - clamp(prog(u, Dd - 0.3, Dd))))


def credit(dst, txt, a=1.0, y=CREDIT_Y):
    if txt:
        text(dst, txt, "med", 30, (214, 220, 212), 540, y, align="center", alpha=0.92 * a, glow=(7, (0, 0, 0), 0.8))


def cred(key):
    c = CREDITS.get(key)
    return f"Photo: {c['artist']}, {c['license']}" if c else ""


NODE_LABELS = ["PRESS", "VESSEL", "MALO", "LEES", "OAK"]
LIT_AT = [5.0, 17.5, 30.0, 40.0, 50.0]
FILL_DONE = [17.5, 30.0, 40.0, 50.0]
NODE_GAP = 200


def nodes(dst, t, a=1.0):
    """Five nodes, one per beat: EMPTY at t=0, one lights per beat and the gold line fills toward the next; complete from the oak beat to the end."""
    xs = [540 + (i - 2) * NODE_GAP for i in range(5)]
    cv2.line(dst, (int(xs[0]), NODE_Y), (int(xs[-1]), NODE_Y), (120, 124, 116), 4, cv2.LINE_AA)
    fill_to = xs[0]
    for i in range(4):
        if t >= LIT_AT[i]:
            fill_to = xs[i] + NODE_GAP * clamp(prog(t, FILL_DONE[i] - 0.9, FILL_DONE[i]))
    if fill_to > xs[0]:
        cv2.line(dst, (int(xs[0]), NODE_Y), (int(min(fill_to, xs[-1])), NODE_Y), GOLD, 6, cv2.LINE_AA)
    for i, x in enumerate(xs):
        q = out_back(prog(t, LIT_AT[i], LIT_AT[i] + 0.35))
        cv2.circle(dst, (int(x), NODE_Y), 29, (150, 152, 144), 3, cv2.LINE_AA)
        if q > 0:
            cv2.circle(dst, (int(x), NODE_Y), max(1, int(29 * q)), GOLD, -1, cv2.LINE_AA)
            text(dst, str(i + 1), "black", 34, INK, x, NODE_Y + 12, align="center", alpha=min(1, q))
        lit = t >= LIT_AT[i]
        text(dst, NODE_LABELS[i], "condb", 32, GOLD if lit else (170, 172, 164), x, NODE_Y + 56, align="center", tracking=2, alpha=1.0)


def shade(f, top=0.0, bottom=0.0):
    a = vgrad(100, 760, top, 0.0) + vgrad(1180, 1700, 0.0, bottom)
    f *= (1 - a)


# ------------------------------------------------------------------------------------------ choice-scene furniture
def act(t, a, b, e=0.25):
    return clamp(prog(t, a, a + e)) * (1.0 - clamp(prog(t, b - e, b)))


def side_alpha(t, enter, windows):
    """1 until the narration reaches this scene's comparison; then bright only while its own side is being described."""
    if t < enter:
        return 1.0
    return 0.42 + 0.58 * max([act(t, a, b) for a, b in windows] or [0.0])


def panel(f, cx, w, a, y0=PY0, y1=PY1, tint=None, header=None, hcol=WHITE):
    round_rect(f, cx - w / 2, y0, cx + w / 2, y1, 34, (10, 12, 11), 0.62 * a)
    if tint:
        round_rect(f, cx - w / 2, y0, cx + w / 2, y0 + 8, 4, tint, 0.9 * a)
    if header:
        text(f, header, "condb", 32, hcol, cx, y0 + 62, align="center", tracking=3, alpha=a)


def label(f, cx, y, txt, a, col=WHITE, size=60):
    s = fit(txt, "cond", size, 440, 1)
    T(f, txt, "cond", s, col, cx, y, align="center", tracking=1, alpha=a)


def pill(f, cx, y, txt, t, t0, col, ink=INK, size=34, a=1.0):
    q = out_back(prog(t, t0, t0 + 0.35))
    if q <= 0 or a <= 0.01:
        return
    wd = text_width(txt, "condb", size, 2) + 44
    hh = 27 * q
    round_rect(f, cx - wd / 2 * q, y + 27 - hh, cx + wd / 2 * q, y + 27 + hh, 27, col, min(1, q) * a)
    text(f, txt, "condb", size, ink, cx, y + 27 + size * 0.36, align="center", tracking=2, alpha=min(1, q * 1.2) * a, scale=q)


def pills(f, cx, items, t, col, y0=PILL_Y0, step=PILL_STEP, a=1.0, size=34):
    for k, (txt, t0) in enumerate(items):
        pill(f, cx, y0 + k * step, txt, t, t0, col, size=size, a=a)


def vs(f, t, u, Dd):
    q = out_back(prog(u, 0.5, 0.9)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    if q <= 0:
        return
    r = 44 * q
    cv2.circle(f, (540, VS_Y), int(r), GOLD, -1, cv2.LINE_AA)
    text(f, "VS", "black", 40, INK, 540, VS_Y + 14, align="center", alpha=min(1, q), scale=q)


def choice_frame(t, u, Dd, bg, chip_txt, head, bgkw=None):
    """The scene's photo opens nearly bright and sharp, then settles into the dim, soft backdrop as the panels arrive."""
    kw = dict(bgkw or dict(zoom=1.0, fx=0.5, fy=0.5, dark=0.34))
    p = in_out_cubic(prog(u, 0.3, 1.3))
    dim = backdrop(bg, **kw)
    if p < 1.0 and have(bg or ""):
        bright = backdrop(bg, **dict(kw, dark=0.80, sigma=2))
        f = bright * (1 - p) + dim * p
    else:
        f = dim
    shade(f, top=0.55, bottom=0.78 * p)
    darken(f, np.full((H, 1, 1), 0.30 * (0.30 + 0.70 * p), np.float32), SHADE)
    chip(f, chip_txt, u, Dd)
    headline(f, head, u, Dd)
    return f


# ------------------------------------------------------------------------------------------ scene 1: press
S1 = SCENES[1][0]


OAK_WOOD, OAK_WOOD_DK = (178, 122, 66), (120, 76, 38)


def s1_left(f, t, a):
    cx = COLX[0]
    t0 = VO_AT["p2"] + 0.1
    e = in_out_cubic(prog(t, t0, t0 + 3.4))
    base, rad = 850, 17
    full_h = 175
    plate_bot = D.lerp(662, 850 - full_h * 0.46 - 4, e)
    sy = clamp((base - plate_bot) / full_h, 0.46, 1.0)
    top = base - full_h * sy
    D.floor_shadow(f, cx, base + 40, 150, a)
    round_rect(f, cx - 118, 640, cx + 118, base, 8, (12, 18, 16), 0.85 * a)
    D.bunch(f, cx, top, rad, a, sy=sy, stem=True)
    # slatted basket: wooden staves with gaps that show the fruit, three steel hoops
    for k in range(13):
        x = cx - 112 + k * (224 / 12.0)
        stroke_path(f, [(x, 640), (x, base)], OAK_WOOD if k % 2 else OAK_WOOD_DK, 11, 0.96 * a)
        stroke_path(f, [(x - 3, 640), (x - 3, base)], (255, 226, 170), 2, 0.22 * a)
    for yy in (668, 745, 822):
        stroke_path(f, [(cx - 124, yy + 3), (cx + 124, yy + 3)], (20, 22, 26), 12, 0.5 * a)
        stroke_path(f, [(cx - 124, yy), (cx + 124, yy)], (96, 108, 120), 10, a)
        stroke_path(f, [(cx - 124, yy - 3), (cx + 124, yy - 3)], (214, 224, 232), 2, 0.7 * a)
    # base plate with a spout and the juice running out
    round_rect(f, cx - 150, base, cx + 150, base + 26, 8, OAK_WOOD_DK, a)
    round_rect(f, cx - 150, base, cx + 150, base + 8, 4, (214, 160, 96), 0.55 * a)
    round_rect(f, cx - 12, base + 22, cx + 12, base + 44, 5, D.STEEL_MID, a)
    # pressing plate, screw with threads, and the cross bar
    D.steel_body(f, cx - 112, plate_bot - 24, cx + 112, plate_bot, 8, a)
    round_rect(f, cx - 112, plate_bot - 24, cx + 112, plate_bot - 14, 5, OAK_WOOD, 0.9 * a)
    D.steel_body(f, cx - 12, 580, cx + 12, plate_bot - 22, 4, a)
    for yy in range(int(590), int(plate_bot - 26), 14):
        stroke_path(f, [(cx - 12, yy), (cx + 12, yy + 5)], (40, 46, 54), 2, 0.8 * a)
    D.steel_body(f, cx - 78, 566, cx + 78, 590, 8, a)
    tub_y0, tub_y1 = 905, 990
    round_rect(f, cx - 104, tub_y0, cx + 104, tub_y1, 16, (230, 236, 232), 0.06 * a)
    lvl = clamp(prog(t, t0 + 0.6, t0 + 4.0)) * 0.72
    if lvl > 0:
        D.grad_poly(f, D.rr_pts(cx - 100, D.lerp(tub_y1 - 4, tub_y0 + 8, lvl), cx + 100, tub_y1 - 4, 12), [(0, D.JUICE), (1, D.JUICE_DEEP)], a)
        D.ellipse(f, cx, D.lerp(tub_y1 - 4, tub_y0 + 8, lvl), 100, 6, (255, 250, 210), 0.55 * a)
    if sy < 0.97:
        for k in range(7):
            ph_ = (t * 1.3 + k * 0.31) % 1.0
            dx = (k - 3) * 22
            D.ellipse(f, cx + dx, base + 28 + ph_ * (tub_y0 + 20 - base - 28), 4, 7, D.JUICE, 0.85 * a * clamp((1 - sy) * 8))
    D.glass_tub(f, cx, tub_y0, tub_y1, 208, a)


def s1_right(f, t, a):
    cx = COLX[1]
    t0 = VO_AT["p3"] - 0.05
    # hopper + drum
    D.grad_poly(f, [(cx - 100, 700), (cx + 100, 700), (cx + 62, 758), (cx - 62, 758)], [(0, (96, 108, 120)), (1, (60, 70, 80))], a)
    D.ellipse(f, cx, 700, 100, 10, D.STEEL_LIGHT, 0.7 * a)
    drum_cy = 814
    D.ellipse(f, cx, drum_cy, 60, 60, (24, 30, 30), 0.95 * a)
    spin = 0.0 if t < t0 else (t - t0) * 5.2
    for k in range(8):
        ang = spin + k * math.pi / 4
        stroke_path(f, [(cx + 12 * math.cos(ang), drum_cy + 12 * math.sin(ang)), (cx + 52 * math.cos(ang), drum_cy + 52 * math.sin(ang))], (170, 182, 192), 6, 0.9 * a)
    D.ellipse(f, cx, drum_cy, 60, 60, D.STEEL_MID, a, thick=8)
    D.ellipse(f, cx, drum_cy, 10, 10, D.STEEL_LIGHT, a)
    # the bunch rests in the hopper, drops into the drum, berries fall out, stems are thrown aside
    drop = clamp(prog(t, t0, t0 + 0.9))
    if drop < 1.0:
        by = D.lerp(608, 690, in_out_cubic(drop))
        D.bunch(f, cx, by, 9, a * (1.0 - clamp(prog(drop, 0.7, 1.0))), sy=1.0, stem=True, sl=0.55)
    tub_y0, tub_y1 = 905, 1000
    D.floor_shadow(f, cx, 1030, 140, a * 0.7)
    round_rect(f, cx - 130, tub_y0, cx + 130, tub_y1, 20, (230, 236, 232), 0.06 * a)
    lv1 = clamp(prog(t, t0 + 1.0, t0 + 2.2)) * 0.40
    lv2 = clamp(prog(t, t0 + 2.0, t0 + 3.2)) * 0.30
    y_b = tub_y1 - 5
    span = y_b - (tub_y0 + 10)
    y1 = y_b - span * lv1
    y2 = y1 - span * lv2
    if lv1 > 0:
        D.grad_poly(f, D.rr_pts(cx - 126, y1, cx + 126, y_b, 14), [(0, D.JUICE), (1, D.JUICE)], a)
    if lv2 > 0:
        D.grad_poly(f, D.rr_pts(cx - 126, y2, cx + 126, y1, 6), [(0, (226, 190, 92)), (1, (214, 176, 78))], a)
    D.ellipse(f, cx, min(y1, y2) if lv2 > 0 else y1, 126, 6, (255, 250, 210), 0.5 * a)
    for k in range(14):
        ts = t0 + 0.9 + k * 0.07
        p = (t - ts) / 0.55
        if 0 < p < 1:
            bx = cx + math.sin(k * 2.3) * 36
            by = D.lerp(drum_cy + 58, y1 - 4, p * p)
            D.berry(f, bx, by, 8, a * (1.0 - clamp(prog(p, 0.85, 1.0))))
    for k in range(5):
        ts = t0 + 0.8 + k * 0.10
        p = (t - ts) / 1.1
        if 0 < p < 1:
            sx = cx + 66 + p * 140
            sy_ = drum_cy - 30 + p * 30 - math.sin(p * math.pi) * 60 + p * p * 120
            ang = (k * 0.9 + p * 7)
            stroke_path(f, [(sx - 20 * math.cos(ang), sy_ - 20 * math.sin(ang)), (sx + 20 * math.cos(ang), sy_ + 20 * math.sin(ang))], (112, 84, 50), 6, a * (1.0 - clamp(prog(p, 0.7, 1.0))))
    D.glass_tub(f, cx, tub_y0, tub_y1, 260, a)


def mix_(a, b, p):
    return D.mix(a, b, p)


def scene1(t):
    u, Dd = t - S1, SCENES[1][1] - SCENES[1][0]
    f = choice_frame(t, u, Dd, "wm_crusher.jpg", "1 · THE PRESS", ["Whole bunch,", "or destem & crush?"],
                     dict(zoom=1.0, fx=0.5, fy=0.5, dark=0.44))
    aL = side_alpha(t, VO_AT["p2"] - 0.2, [(VO_AT["p2"] - 0.1, VO_AT["p3"] - 0.2)])
    aR = side_alpha(t, VO_AT["p2"] - 0.2, [(VO_AT["p3"] - 0.1, SCENES[1][1])])
    pa = clamp(prog(u, 0.55, 1.0)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    for i, (cx, al, hdr, hc, tint) in enumerate(((COLX[0], aL, "GENTLE", FRESH, FRESH), (COLX[1], aR, "MORE EXTRACTION", RICH, RICH))):
        panel(f, cx, 470, pa * al, header=hdr, hcol=hc, tint=tint)
    with art(COLX[0]):
        s1_left(f, t, pa * aL)
    with art(COLX[1]):
        s1_right(f, t, pa * aR)
    label(f, COLX[0], LABEL_Y, "WHOLE BUNCH", pa * aL)
    label(f, COLX[1], LABEL_Y, "DESTEM + CRUSH", pa * aR)
    fo = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    pills(f, COLX[0], [("FEWER PHENOLS", wt("p2", "phenols", lead=-0.15)), ("LITTLE OXYGEN", wt("p2", "oxygen", lead=-0.1)),
                       ("HAND-PICKED ONLY", wt("p2", "oxygen", lead=0.9))], t, FRESH, a=fo)
    pills(f, COLX[1], [("SKIN CONTACT", wt("p3", "skin", lead=-0.1)), ("MORE PHENOLS", wt("p3", "phenols", lead=-0.1)),
                       ("AROMATIC INTENSITY", wt("p3", "aromatic", lead=-0.1))], t, RICH, a=fo, size=32)
    vs(f, t, u, Dd)
    credit(f, cred("wm_crusher.jpg"), a=0.85 * fo)
    return f


# ------------------------------------------------------------------------------------------ scene 2: vessel
S2 = SCENES[2][0]


def aroma(f, cx, y_top, t, a, n=16):
    cols = [(188, 232, 120), (244, 228, 130), (255, 170, 150), (196, 236, 190)]
    for k in range(n):
        ph_ = (t * 0.33 + k * 0.137) % 1.0
        x = cx + math.sin(k * 1.9 + t * 1.3) * (30 + 40 * ph_) + (k % 5 - 2) * 14
        y = y_top - ph_ * 70
        D.glow_dot(f, x, y, 5.5, cols[k % 4], a * math.sin(math.pi * ph_) ** 0.7)


def s2_left(f, t, a):
    cx = COLX[0]
    D.tank(f, cx, 650, 905, 190, 0.80, [(0, D.WINE_PALE), (1, D.JUICE)], t, a, cold=1.0, bubble_rate=1.5)
    D.thermometer(f, cx + 128, 655, 850, 0.20, (120, 210, 255), a)
    T(f, "15°C", "cond", 62, (150, 220, 255), cx, 1004, align="center", alpha=a, tracking=1)
    on = clamp(prog(t, VO_AT["f2"] + 1.0, VO_AT["f2"] + 1.8))
    aroma(f, cx, 650, t, a * (0.35 + 0.65 * on))


def s2_right(f, t, a):
    cx = COLX[1]
    w = clamp(prog(t, VO_AT["f3"], VO_AT["f3"] + 0.8))
    D.barrel(f, cx, 770, 250, 290, [(0, (240, 206, 112)), (1, (200, 150, 62))], D.OAK_NEW, a, level=0.78, t=t, wave=w)
    D.thermometer(f, cx + 150, 655, 850, 0.50, (255, 176, 90), a)
    T(f, "17–25°C", "cond", 62, (255, 196, 120), cx, 1004, align="center", alpha=a, tracking=1)
    for k in range(6):
        ph_ = (t * 0.25 + k * 0.17) % 1.0
        D.ellipse(f, cx - 70 + k * 28, 880 - ph_ * 180, 4, 4, (255, 255, 235), 0.4 * a * math.sin(math.pi * ph_))


def scene2(t):
    u, Dd = t - S2, SCENES[2][1] - SCENES[2][0]
    f = choice_frame(t, u, Dd, "wm_steel_wood.jpg", "2 · THE VESSEL", ["Cool steel", "or barrel?"], dict(zoom=1.0, fx=0.5, fy=0.5, dark=0.44))
    aL = side_alpha(t, VO_AT["f2"] - 0.2, [(VO_AT["f2"] - 0.1, VO_AT["f3"] - 0.2)])
    aR = side_alpha(t, VO_AT["f2"] - 0.2, [(VO_AT["f3"] - 0.1, SCENES[2][1])])
    pa = clamp(prog(u, 0.55, 1.0)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    panel(f, COLX[0], 470, pa * aL, header="FRESH & FRUITY", hcol=FRESH, tint=FRESH)
    panel(f, COLX[1], 470, pa * aR, header="RICH & TEXTURED", hcol=RICH, tint=RICH)
    with art(COLX[0]):
        s2_left(f, t, pa * aL)
    with art(COLX[1]):
        s2_right(f, t, pa * aR)
    label(f, COLX[0], LABEL_Y, "STAINLESS STEEL", pa * aL)
    label(f, COLX[1], LABEL_Y, "OAK BARREL", pa * aR)
    fo = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    pills(f, COLX[0], [("ABOUT 15°C", wt("f2", "fifteen", lead=-0.2)), ("FRUITY & FLORAL", wt("f2", "fresh", lead=-0.2)),
                       ("SAUVIGNON BLANC", wt("f2", "fruit", lead=0.2))], t, FRESH, a=fo)
    pills(f, COLX[1], [("FULLER BODY", wt("f3", "body", lead=-0.1)), ("MORE TEXTURE", wt("f3", "texture", lead=-0.1)),
                       ("OAK BLENDS IN", wt("f3", "oak", lead=-0.1))], t, RICH, a=fo)
    vs(f, t, u, Dd)
    credit(f, cred("wm_steel_wood.jpg"), a=0.85 * fo)
    return f


# ------------------------------------------------------------------------------------------ scene 3: malolactic
S3 = SCENES[3][0]
_PTS = D.rng_pts(13, 7)


MLF_WINE = [(0, (104, 112, 62)), (1, (92, 80, 42))]


def beaker(f, cx, a, t=0.0):
    """The MLF vessel: a small steel tank with a dark olive wine window the acid crystals and bacteria show up in."""
    D.tank(f, cx, 640, 905, 236, 0.92, MLF_WINE, t, a, bubbles=False, jacket=False, cone=0.16)


def gauge(f, x, frac, a, col):
    round_rect(f, x - 15, 640, x + 15, 890, 15, (236, 242, 240), 0.20 * a)
    top = D.lerp(886, 646, frac)
    round_rect(f, x - 11, top, x + 11, 886, 11, col, a)
    text(f, "ACID", "condb", 30, (236, 242, 240), x, 625, align="center", tracking=2, alpha=0.9 * a)


def s3_side(f, t, a, cx, morph, acid, bubbles):
    beaker(f, cx, a, t)
    for k, (rx, ry, ph_, sp) in enumerate(_PTS):
        px = cx - 82 + rx * 164 + math.sin(t * (0.7 + sp * 0.6) + ph_ * 6) * 12
        py = 700 + ry * 130 + math.cos(t * (0.6 + sp * 0.5) + ph_ * 5) * 10
        col = D.mix((196, 224, 72), (250, 234, 196), morph)
        pts = D.poly_morph(px, py, 17 - 2 * morph, morph, ph_ * 6 + t * (0.5 + sp * 0.4))
        D.fill_poly(f, pts, col, 0.95 * a)
        D.fill_poly(f, [(px + (x - px) * 0.55 - 2, py + (y - py) * 0.55 - 3) for x, y in pts], (255, 255, 240), 0.22 * a)
    if bubbles > 0:
        for k in range(10):
            ph_ = (t * 0.45 + k * 0.211) % 1.0
            D.ellipse(f, cx - 90 + ((k * 0.618) % 1.0) * 180, 840 - ph_ * 170, 4 + k % 3, 4 + k % 3, (255, 255, 245), 0.7 * a * bubbles * math.sin(math.pi * ph_) ** 0.5)
    gauge(f, cx + 164, acid, a, D.mix((186, 214, 80), (240, 226, 190), 1 - acid / 0.85))


def scene3(t):
    u, Dd = t - S3, SCENES[3][1] - SCENES[3][0]
    f = choice_frame(t, u, Dd, "intro_gazin.jpg", "3 · MALOLACTIC FERMENTATION", ["MLF,", "or no MLF?"], dict(zoom=1.0, fx=0.5, fy=0.5, dark=0.44))
    aL = side_alpha(t, VO_AT["m2"] - 0.2, [(VO_AT["m4"] - 0.1, SCENES[3][1])])
    aR = side_alpha(t, VO_AT["m2"] - 0.2, [(VO_AT["m2"] - 0.1, SCENES[3][1])])
    pa = clamp(prog(u, 0.55, 1.0)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    panel(f, COLX[0], 470, pa * aL, header="SHARP MALIC ACID", hcol=FRESH, tint=FRESH)
    panel(f, COLX[1], 470, pa * aR, header="SOFT LACTIC ACID", hcol=RICH, tint=RICH)
    m0 = VO_AT["m2"] + 0.3
    p = in_out_cubic(prog(t, m0, m0 + 2.6))
    with art(COLX[0]):
        s3_side(f, t, pa * aL, COLX[0] - 30, 0.0, 0.85, 0.0)
    with art(COLX[1]):
        s3_side(f, t, pa * aR, COLX[1] - 30, p, D.lerp(0.85, 0.45, p), 1.0 if 0.02 < p < 0.98 else 0.0)
    label(f, COLX[0], LABEL_Y, "NO MLF", pa * aL)
    label(f, COLX[1], LABEL_Y, "MLF", pa * aR)
    fo = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    pills(f, COLX[1], [("MALIC TO LACTIC", wt("m2", "malic", lead=-0.1)), ("SOFTER, CREAMIER", wt("m2", "soft", lead=-0.1)),
                       ("WARM + BACTERIA", wt("m3", "warmth", lead=-0.1))], t, RICH, a=fo, size=30)
    pills(f, COLX[0], [("SULFUR DIOXIDE", wt("m4", "sulfur", lead=-0.1)), ("COLD CELLAR", wt("m4", "cold", lead=-0.1)),
                       ("STERILE FILTER", wt("m4", "filtering", lead=-0.15))], t, FRESH, a=fo, size=30)
    vs(f, t, u, Dd)
    credit(f, cred("intro_gazin.jpg"), a=0.85 * fo)
    return f


# ------------------------------------------------------------------------------------------ scene 4: lees
S4 = SCENES[4][0]


def s4_left(f, t, a):
    cx = COLX[0] - 40
    rk = clamp(prog(t, VO_AT["l3"] + 0.3, VO_AT["l3"] + 1.8))
    D.tank(f, cx, 650, 905, 190, 0.80 - 0.26 * rk, [(0, (236, 240, 168)), (1, (226, 214, 128))], t, a, bubbles=False, jacket=False, sediment=0.22)
    vx = cx + 175
    round_rect(f, vx - 34, 760, vx + 34, 905, 14, (236, 242, 240), 0.16 * a)
    if rk > 0:
        top = D.lerp(900, 790, rk)
        D.grad_poly(f, D.rr_pts(vx - 30, top, vx + 30, 900, 10), [(0, (240, 244, 176)), (1, (226, 216, 134))], a)
        stroke_path(f, [(cx + 96, 700), (cx + 135, 660), (vx, 660), (vx, 800)], (200, 210, 214), 8, a * min(1.0, rk * 4))
        for k in range(4):
            q = (t * 1.4 + k * 0.25) % 1.0
            D.ellipse(f, vx, 670 + q * 120, 4, 6, (240, 244, 176), 0.9 * a * rk)


def s4_right(f, t, a):
    cx = COLX[1]
    st = clamp(prog(t, wt("l2", "Stirring", lead=-0.2), wt("l2", "Stirring", lead=0.4)))
    D.barrel(f, cx, 770, 250, 290, [(0, (232, 206, 130)), (1, (196, 150, 70))], D.OAK, a, level=0.80, t=t, wave=0.0, sediment=0.16 * (1 - st))
    for k in range(64):
        r0, r1, r2, r3 = np.random.default_rng(k + 11).random(4)
        spd = 0.5 + st * 2.6
        ang = r0 * 6.283 + t * spd * (0.6 + r1)
        rr_ = (0.25 + 0.75 * r2) * (1.0 if k % 3 else 0.8)
        px = cx + math.cos(ang) * 74 * rr_
        py = D.lerp(852 - 16 * r3, 735 + 100 * r3, st) + math.sin(ang) * 20 * rr_ * (0.3 + 0.7 * st)
        D.glow_dot(f, px, min(py, 858), 4.6 + (k % 4) * 1.2, D.LEES_COL, a * 0.95, glow=1.6)
    sx = cx + math.sin(t * 3.2) * 52 * st
    stroke_path(f, [(cx + 8, 612), (sx, 760)], (214, 220, 224), 9, a)
    D.ellipse(f, sx, 764, 12, 8, (214, 220, 224), a)


def scene4(t):
    u, Dd = t - S4, SCENES[4][1] - SCENES[4][0]
    f = choice_frame(t, u, Dd, "sa_boschendal_cellar.jpg", "4 · THE LEES", ["Stay on the lees,", "or rack them off?"], dict(zoom=1.0, fx=0.5, fy=0.55, dark=0.44))
    aL = side_alpha(t, VO_AT["l2"] - 0.2, [(VO_AT["l3"] - 0.1, SCENES[4][1])])
    aR = side_alpha(t, VO_AT["l2"] - 0.2, [(VO_AT["l2"] - 0.1, VO_AT["l3"] - 0.2)])
    pa = clamp(prog(u, 0.55, 1.0)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    panel(f, COLX[0], 470, pa * aL, header="CRISP & CLEAN", hcol=FRESH, tint=FRESH)
    panel(f, COLX[1], 470, pa * aR, header="BODY & TEXTURE", hcol=RICH, tint=RICH)
    with art(COLX[0]):
        s4_left(f, t, pa * aL)
    with art(COLX[1]):
        s4_right(f, t, pa * aR)
    label(f, COLX[0], LABEL_Y, "RACKED OFF", pa * aL)
    label(f, COLX[1], LABEL_Y, "ON THE LEES", pa * aR)
    fo = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    pills(f, COLX[1], [("MORE BODY", wt("l2", "body", lead=-0.1)), ("BREAD & BISCUIT", wt("l2", "bready", lead=-0.1)),
                       ("BÂTONNAGE: MORE", wt("l2", "bâtonnage", lead=-0.1))], t, RICH, a=fo)
    pills(f, COLX[0], [("CRISP, CLEAN FRUIT", wt("l3", "crisp", lead=-0.1)), ("LESS TEXTURE", wt("l3", "clean", lead=0.1))], t, FRESH, a=fo)
    vs(f, t, u, Dd)
    credit(f, cred("sa_boschendal_cellar.jpg"), a=0.85 * fo)
    return f


# ------------------------------------------------------------------------------------------ scene 5: oak
S5 = SCENES[5][0]
OX = (200, 540, 880)                                    # three panels, same 50 px margins as the two-panel scenes


def scene5(t):
    u, Dd = t - S5, SCENES[5][1] - SCENES[5][0]
    f = choice_frame(t, u, Dd, "intro_botti.jpg", "5 · THE OAK", ["New, old,", "or none?"], dict(zoom=1.0, fx=0.5, fy=0.5, dark=0.44))
    wo = VO_AT["o2"]
    aN = side_alpha(t, wo - 0.2, [(wt("o1", "none", lead=-0.2), wo - 0.1), (wt("o3", "Staves", lead=-0.3), SCENES[5][1])])
    aW = side_alpha(t, wo - 0.2, [(wt("o2", "Old", lead=-0.2), wo + 4.0)])
    aV = side_alpha(t, wo - 0.2, [(wo - 0.1, wt("o2", "Old", lead=-0.2))])
    pa = clamp(prog(u, 0.55, 1.0)) * (1.0 - clamp(prog(u, Dd - 0.3, Dd)))
    hdrs = (("NO OAK", FRESH), ("OLD OAK", (214, 196, 160)), ("NEW OAK", RICH))
    als = (aN, aW, aV)
    for cx, al, (h_, c_) in zip(OX, als, hdrs):
        panel(f, cx, 300, pa * al, header=h_, hcol=c_, tint=c_)
    with art(OX[0], 1.4):
        D.tank(f, OX[0], 690, 905, 140, 0.80, [(0, D.WINE_PALE), (1, D.JUICE)], t, pa * aN, bubbles=False, jacket=False)
    with art(OX[1], 1.4):
        D.barrel(f, OX[1], 790, 200, 232, [(0, (232, 206, 130)), (1, (200, 160, 80))], D.OAK_OLD, pa * aW, level=0.80, t=t, wear=1.0, hoop=(104, 84, 70))
    with art(OX[2], 1.4):
        D.barrel(f, OX[2], 790, 200, 232, [(0, (240, 206, 112)), (1, (206, 152, 62))], D.OAK_NEW, pa * aV, level=0.80, t=t)
    label(f, OX[2], LABEL_Y, "225 L", pa * aV, col=(255, 214, 150), size=56)
    fo = 1.0 - clamp(prog(u, Dd - 0.3, Dd))
    pills(f, OX[0], [("STAYS FRESH", wt("o1", "none", lead=0.0)), ("FRUIT FORWARD", wt("o1", "none", lead=0.5))], t, FRESH, size=32, a=fo)
    pills(f, OX[1], [("TEXTURE", wt("o2", "texture", lead=-0.1)), ("LESS FLAVOR", wt("o2", "Old", lead=0.2))], t, (214, 196, 160), size=32, a=fo)
    pills(f, OX[2], [("VANILLA", wt("o2", "vanilla", lead=-0.1)), ("CLOVE", wt("o2", "clove", lead=-0.1))], t, RICH, size=32, a=fo)
    q = out_back(prog(t, wt("o3", "Staves", lead=-0.2), wt("o3", "Staves", lead=0.3)))
    if q > 0:
        round_rect(f, 80, 1366 + 40 * (1 - q), 1000, 1446, 40, (10, 12, 11), 0.78 * min(1, q) * fo)
        round_rect(f, 80, 1366 + 40 * (1 - q), 92, 1446, 6, GOLD, min(1, q) * fo)
        text(f, "BUDGET SHORTCUT: STAVES & CHIPS IN STEEL", "condb", 38, GOLD, 540, 1418, align="center", tracking=2, alpha=min(1, q) * fo)
    credit(f, cred("intro_botti.jpg"), a=0.85 * fo)
    return f


# ------------------------------------------------------------------------------------------ hook (frame 0 = last frame)
HOOK_PHOTO = "wm_steel_wood.jpg"


def logo(f, a=1.0, S=1.0, cx=503.0, cy=195.0):
    """'In the Cellar' lockup (arched cellar vault around a wine glass, wordmark beside it). Drawn about (cx, cy) at scale S; S=1 is the cover size."""
    X = lambda x: cx + (x - 503.0) * S
    Y = lambda y: cy + (y - 195.0) * S
    P = lambda x, y: (X(x), Y(y))
    x0, y1 = 262, 262
    pts = [P(x0 - 52, y1), P(x0 - 52, y1 - 70)]
    for k in range(1, 20):
        th = math.pi * (1 - k / 20.0)
        pts.append(P(x0 + 52 * math.cos(th), y1 - 70 - 52 * math.sin(th)))
    pts += [P(x0 + 52, y1 - 70), P(x0 + 52, y1)]
    stroke_path(f, pts, GOLD, 7 * S, a, glow=6 * S, glow_color=(120, 90, 30))
    stroke_path(f, [P(x0 - 74, y1), P(x0 + 74, y1)], GOLD, 7 * S, a)
    arc = [P(x0 + 22 * math.cos(math.pi * (1 - k / 10.0)), y1 - 74 + 24 * math.sin(math.pi * k / 10.0)) for k in range(0, 11)]
    fill_poly(f, [P(x0 - 22, y1 - 74)] + arc, RICH, 0.9 * a)
    stroke_path(f, [P(x0 - 20, y1 - 96), P(x0 - 22, y1 - 74)] + arc[1:-1] + [P(x0 + 22, y1 - 74), P(x0 + 20, y1 - 96)], WHITE, 4 * S, a)
    stroke_path(f, [P(x0, y1 - 50), P(x0, y1 - 18), P(x0 - 14, y1 - 14), P(x0 + 14, y1 - 14)], WHITE, 4 * S, a)
    text(f, "IN THE", "condb", int(42 * S), GOLD, X(360), Y(y1 - 100), tracking=10 * S, alpha=a)
    text(f, "CELLAR", "black", int(104 * S), WHITE, X(352), Y(y1 - 8), tracking=2 * S, alpha=a)


def series_title(f, a=1.0):
    """Cover heading: 'WHITE WINEMAKING 101' across the top (white, with the 101 in gold) over a thin gold rule."""
    size = 90
    w1 = text_width("WHITE WINEMAKING ", "serif_x", size)
    w2 = text_width("101", "serif_x", size)
    x0 = 540 - (w1 + w2) / 2
    text(f, "WHITE WINEMAKING ", "serif_x", size, WHITE, x0, 232, alpha=a)
    text(f, "101", "serif_x", size, GOLD, x0 + w1, 232, alpha=a)
    cv2.line(f, (int(x0), 262), (int(x0 + w1 + w2), 262), tuple(float(c) * a for c in GOLD), 5, cv2.LINE_AA)


def hook_layers(f, t, a=1.0):
    """Logo lockup, two rendered glasses, one title: complete on frame 0. The only motion (a slow light sweep over the wine) repeats every 2 s, so the last frame equals the first."""
    sweep = 0.5 + 0.5 * math.sin(2 * math.pi * (t % 2.0) / 2.0)
    series_title(f, a)
    T(f, "SAME GRAPE.", "serif_x", 124, GOLD, 540, 440, align="center", alpha=a)
    T(f, "DIFFERENT WINE.", "serif_x", 124, WHITE, 540, 560, align="center", alpha=a)
    T(f, "FIVE CHOICES DECIDE THE STYLE", "med", 44, WHITE, 540, 632, align="center", alpha=a)
    for cx, wine, col, lab, sub in ((COLX[0], G.PALE, (200, 236, 170), "LEAN & AROMATIC", "PALE LEMON-GREEN"), (COLX[1], G.GOLD, (246, 208, 120), "RICH & CREAMY", "MEDIUM GOLD")):
        hook_panel(f, cx, wine, a, sweep)
        T(f, lab, "condb", 36, col, cx, 1290, align="center", tracking=3, alpha=a)
        T(f, sub, "med", 30, WHITE, cx, 1336, align="center", alpha=a)


_hp = {}
PW, PH_ = 410, 600
PY_TOP = 668


def hook_panel(f, cx, wine, a, sweep, lift=0):
    if wine not in _hp:
        im = cv2.resize(G.render(wine), (PW, PH_), interpolation=cv2.INTER_AREA)
        yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
        r = 30.0
        dx = np.maximum(np.maximum(r - xx, xx - (PW - 1 - r)), 0)
        dy = np.maximum(np.maximum(r - yy, yy - (PH_ - 1 - r)), 0)
        m = np.clip(r + 0.5 - np.sqrt(dx * dx + dy * dy), 0, 1)[..., None]
        _hp[wine] = (im, m)
    im, m = _hp[wine]
    x0, y0 = int(cx - PW / 2), PY_TOP + int(round(lift))
    sw = im * (1.0 + 0.04 * sweep)
    reg = f[y0:y0 + PH_, x0:x0 + PW]
    reg[:] = reg * (1 - m * a) + sw * m * a


def cover_layers(f, t):
    """The cover with movement: after the wipe the title words slide up and the gold rule draws, the headline slides in from both sides, the glasses rise in and then float gently, and the labels pop; the wine light sweep runs throughout."""
    u = t - (OUT0 + 0.15)
    sweep = 0.5 + 0.5 * math.sin(2 * math.pi * (t % 2.0) / 2.0)
    size = 90
    w1 = text_width("WHITE WINEMAKING ", "serif_x", size)
    w2 = text_width("101", "serif_x", size)
    x0 = 540 - (w1 + w2) / 2
    a1 = out_cubic(prog(u, 0.0, 0.5))
    text(f, "WHITE WINEMAKING ", "serif_x", size, WHITE, x0, 232 + 50 * (1 - a1), alpha=a1)
    b = out_back(prog(u, 0.25, 0.85))
    a2 = clamp(prog(u, 0.25, 0.55))
    text(f, "101", "serif_x", size, GOLD, x0 + w1, 232 + 70 * (1 - b), alpha=a2)
    rl = out_cubic(prog(u, 0.45, 1.05))
    cv2.line(f, (int(x0), 262), (int(x0 + (w1 + w2) * rl), 262), GOLD, 5, cv2.LINE_AA)
    h1 = out_cubic(prog(u, 0.7, 1.3))
    T(f, "SAME GRAPE.", "serif_x", 124, GOLD, 540 - 420 * (1 - h1), 440, align="center", alpha=h1)
    h2 = out_cubic(prog(u, 0.9, 1.5))
    T(f, "DIFFERENT WINE.", "serif_x", 124, WHITE, 540 + 420 * (1 - h2), 560, align="center", alpha=h2)
    h3 = clamp(prog(u, 1.4, 1.9))
    T(f, "FIVE CHOICES DECIDE THE STYLE", "med", 44, WHITE, 540, 632 + 14 * (1 - h3), align="center", alpha=h3)
    for i, (cx, wine, col, lab, sub) in enumerate(((COLX[0], G.PALE, (200, 236, 170), "LEAN & AROMATIC", "PALE LEMON-GREEN"), (COLX[1], G.GOLD, (246, 208, 120), "RICH & CREAMY", "MEDIUM GOLD"))):
        p0 = 1.2 + 0.2 * i
        r = out_back(prog(u, p0, p0 + 0.8))
        a = clamp(prog(u, p0, p0 + 0.4))
        fl = 9 * math.sin(2 * math.pi * (t / 4.0 + 0.5 * i)) * clamp(prog(u, p0 + 0.8, p0 + 1.4))
        hook_panel(f, cx, wine, a, sweep, lift=320 * (1 - r) + fl)
        if r >= 0.98:
            for k in range(7):
                q_ = (t * 0.35 + k * 0.143 + 0.3 * i) % 1.0
                bx = cx + (((k * 0.618) % 1.0) - 0.5) * 120 + math.sin(t * 2 + k) * 3
                D.ellipse(f, bx, 1034 + fl - q_ * 72, 3 + (k % 2), 3 + (k % 2), (255, 255, 245), 0.5 * a * math.sin(math.pi * q_) ** 0.6)
        la = clamp(prog(u, p0 + 0.6, p0 + 1.0))
        pop = 1.0 - 0.0 * la
        T(f, lab, "condb", 36, col, cx, 1290 + 16 * (1 - la), align="center", tracking=3, alpha=la)
        T(f, sub, "med", 30, WHITE, cx, 1336 + 16 * (1 - la), align="center", alpha=la)


glass = D.glass


def hook_base():
    f = np.zeros((H, W, 3), np.float32)
    f[:] = GROUND
    f += vgrad(0, 1100, 0.0, 1.0) * 0.0
    g = vgrad(0, 1500, 1.0, 0.0) * 26.0
    f += g * np.array([1.0, 0.82, 0.55], np.float32)
    return f


INTRO = ("intro_gazin.jpg", "wm_steel_wood.jpg", "intro_botti.jpg")
OUT0, BD = 2.2, 0.5                                   # the barrel photos with the logo hold until OUT0, then a staggered left-to-right wipe reveals the cover
INTRO_CRED = "Photos: Antoine Bertier, Lyn Gateley, Rob & Lisa Meehan (CC BY 2.0)"
_logo_cache = {}


_band_cache = {}


def _band(k, name):
    if k not in _band_cache:
        bh = H // 3
        y0, y1 = k * bh, (k + 1) * bh if k < 2 else H
        _band_cache[k] = (y0, y1, ph(name, 1.35, (W, y1 - y0)).view(1.14, 0.5, 0.5) * 0.52)     # still: no animation once the photo is in place
    return _band_cache[k]


def intro_frame(t):
    """Opening: the logo sits still on the dark ground from frame 0; the three barrel photos wipe in behind it (bands from alternating sides, one after another), then everything holds.
    t = 0 (logo alone) is also the closing frame, so the loop is seamless."""
    f = hook_base()
    cover = np.zeros((H, 1, 1), np.float32)
    for k, name in enumerate(INTRO):
        y0, y1, img = _band(k, name)
        w = int(W * in_out_cubic(prog(t, 0.2 + 0.14 * k, 0.2 + 0.14 * k + 0.6)))
        if w <= 0:
            continue
        if k % 2 == 0:
            f[y0:y1, :w] = img[:, :w]
        else:
            f[y0:y1, W - w:] = img[:, W - w:]
        cover[y0:y1] = 1.0
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    f *= 1.0 - 0.45 * np.exp(-(((yy - 960.0) / 230.0) ** 2)) * cover                 # soft dark band behind the logo, only over the photos
    logo(f, 1.0, S=1.36, cx=540.0, cy=960.0)
    ca = clamp(prog(t, 0.6, 1.0))
    if ca > 0:
        credit(f, INTRO_CRED, a=0.9 * ca)
    return f


def scene0(t):
    if t < OUT0:
        return intro_frame(t)
    f = hook_base()
    cover_layers(f, t)
    if t < OUT0 + 0.24 + BD:
        I = intro_frame(t)
        bh = H // 3
        for k in range(3):
            xl = int(W * in_out_cubic(prog(t, OUT0 + 0.12 * k, OUT0 + 0.12 * k + BD)))
            y0, y1 = k * bh, (k + 1) * bh if k < 2 else H
            if xl < W:
                f[y0:y1, xl:] = I[y0:y1, xl:]
                if xl > 0:
                    cv2.line(f, (xl, y0), (xl, y1), GOLD, 4, cv2.LINE_AA)
    return f


# ------------------------------------------------------------------------------------------ recap
R0 = SCENES[6][0]
ROWS = [("PRESS", "Crushed fruit", "Whole-bunch option"), ("VESSEL", "Cool steel, 12–16°C", "Barrel, 17–25°C"), ("MLF", "No MLF", "MLF, full or partial"),
        ("LEES", "Lees, 2–3 months", "Lees ageing + stirring"), ("OAK", "No oak", "French oak barrels")]


ICON_TANK = [(0, D.WINE_PALE), (1, D.JUICE)]


def mini_icon(f, kind, x, y, a):
    """A 50 px picture for a recap row, drawn with the real art scaled down."""
    if kind == "bunch":
        for dx, dy in ((-10, -9), (10, -9), (0, 8), (-20, 8), (20, 8)):
            D.berry(f, x + dx * 0.9, y + dy * 0.9, 9, a)
        return
    if kind == "crush":
        for dx, dy in ((-14, 10), (6, 12), (18, 4)):
            D.berry(f, x + dx, y + dy, 8, a, sy=0.7)
        D.ellipse(f, x - 2, y - 14, 5, 8, D.JUICE, a)
        D.ellipse(f, x + 10, y - 4, 4, 6, D.JUICE, a * 0.9)
        return
    if kind in ("tri", "dots"):
        for k, (dx, dy) in enumerate(((-14, 8), (4, -10), (16, 10), (-4, 12))):
            if kind == "tri":
                D.fill_poly(f, D.poly_morph(x + dx, y + dy, 11, 0.0, 0.4 + k), (196, 224, 72), a)
            else:
                D.ellipse(f, x + dx, y + dy, 9, 9, (250, 234, 196), a)
        return
    with D.zoom(0, 778, 0.17, x, y):
        if kind.startswith("tank"):
            D.tank(f, 0, 650, 905, 190, 0.80, ICON_TANK, 0.0, a, bubbles=False, jacket=False, sediment=0.22 if kind == "tank_s" else 0.0)
    if kind.startswith("barrel"):
        oak = D.OAK_NEW if kind == "barrel_new" else D.OAK
        with D.zoom(0, 790, 0.2, x, y):
            D.barrel(f, 0, 790, 200, 232, [(0, (240, 206, 112)), (1, (206, 152, 62))], oak, a, level=0.80, t=0.0, sediment=0.16 if kind == "barrel_s" else 0.0)


ROW_ICONS = [("bunch", "crush"), ("tank", "barrel"), ("tri", "dots"), ("tank_s", "barrel_s"), ("tank", "barrel_new")]


def scene6(t):
    f = hook_base()
    fade_table = 1.0 - clamp(prog(t, FOLLOW_AT - 0.3, FOLLOW_AT - 0.05))
    hook_a = clamp(prog(t, R0 + 9.55, R0 + 9.95))
    dark = 0.55
    darken(f, np.full((H, 1, 1), dark, np.float32), SHADE)
    a0 = clamp(prog(t, R0, R0 + 0.35)) * fade_table
    if a0 > 0:
        chip(f, "THE CHOICES, STACKED", 9.0, 99.0)
        for cx, col, lv, ttl, sub_, tc in ((COLX[0], (214, 232, 150), 0.6, "LEAN & AROMATIC", "MARLBOROUGH SAUV BLANC", FRESH),
                                           (COLX[1], (238, 188, 80), 0.6, "RICH & CREAMY", "PREMIUM CHARDONNAY", RICH)):
            glass(f, cx, 600, 310, col, lv, t, a0)
            T(f, ttl, "cond", 50, tc, cx, 670, align="center", tracking=1, alpha=a0)
            T(f, sub_, "condb", 30, MUTED, cx, 714, align="center", tracking=2, alpha=a0)
        for i, (lab, lt, rt) in enumerate(ROWS):
            y = 760 + i * 112
            t0 = R0 + 0.9 + i * 0.75
            q = out_cubic(prog(t, t0, t0 + 0.5))
            if q <= 0:
                continue
            aa = q * fade_table
            text(f, f"{i + 1} · {lab}", "condb", 34, GOLD, 540, y + 28, align="center", tracking=3, alpha=aa)
            for side, (cx, txt, col) in enumerate(((COLX[0], lt, FRESH), (COLX[1], rt, RICH))):
                x0 = cx - 235 + (-1 if cx < 540 else 1) * (1 - q) * 80
                round_rect(f, x0, y + 40, x0 + 470, y + 102, 30, (10, 12, 11), 0.70 * aa)
                round_rect(f, x0, y + 40, x0 + 10, y + 102, 5, col, aa)
                mini_icon(f, ROW_ICONS[i][side], x0 + 52, y + 71, aa)
                s_ = fit(txt, "med", 40, 340, floor=30)
                text(f, txt, "med", s_, WHITE, x0 + 268, y + 71 + s_ * 0.36, align="center", alpha=aa)
        qa = out_back(prog(t, wt("r2", "skin", lead=-0.2), wt("r2", "skin", lead=0.3)))
        if qa > 0:
            lab = "+ SKIN CONTACT  + YEAST  + SOLIDS"
            wd = text_width(lab, "condb", 38, 2) + 64
            round_rect(f, 540 - wd / 2 * qa, 1358 - 36 * qa, 540 + wd / 2 * qa, 1358 + 36 * qa, 36, GOLD, min(1, qa) * fade_table)
            text(f, lab, "condb", 38, INK, 540, 1372, align="center", tracking=2, alpha=min(1, qa) * fade_table, scale=qa)
    fa = clamp(prog(t, FOLLOW_AT - 0.1, FOLLOW_AT + 0.3)) * (1.0 - clamp(prog(t, R0 + 9.2, R0 + 9.55)))
    if fa > 0:
        q = out_back(prog(t, FOLLOW_AT - 0.1, FOLLOW_AT + 0.4))
        round_rect(f, 540 - 250 * q, 880 - 78 * q, 540 + 250 * q, 880 + 78 * q, 78, GOLD, fa)
        text(f, "FOLLOW", "cond", 110, INK, 540, 918, align="center", tracking=4, alpha=fa * min(1, q * 1.2), scale=q)
        T(f, "for More!  Cheers!", "med", 56, WHITE, 540, 1030, align="center", alpha=fa)
    if hook_a > 0:
        if 'end' not in _logo_cache:
            _logo_cache['end'] = intro_frame(0.0)
        f[:] = f * (1 - hook_a) + _logo_cache['end'] * hook_a
    return f


# ------------------------------------------------------------------------------------------ captions: the full script, in a block of its own
CAP_SIZE, CAP_W, CAP_LEAD, CAP_CY = 54, 920, 64, 1535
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
    if not _caps:
        _caps.extend(build_captions())
    for t0, t1, c in _caps:
        if t0 <= t < t1:
            a = 0.35 + 0.65 * clamp(prog(t, t0, t0 + 0.08))
            lines = _wrap(c)
            n = len(lines)
            base = CAP_CY - (n - 1) * CAP_LEAD / 2 + 14
            wd = max(text_width(ln, "med", CAP_SIZE) for ln in lines) + 72
            top, bot = base - CAP_SIZE - 20, base + (n - 1) * CAP_LEAD + 22
            round_rect(f, 540 - wd / 2, top, 540 + wd / 2, bot, 30, (4, 8, 6), 0.62 * a)
            for i, ln in enumerate(lines):
                T(f, ln, "med", CAP_SIZE, WHITE, 540, base - 8 + i * CAP_LEAD, align="center", alpha=a)
            return


# ------------------------------------------------------------------------------------------ driver
FUNCS = [scene0, scene1, scene2, scene3, scene4, scene5, scene6]


def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if t < b - 1e-9:
            return i
    return len(SCENES) - 1


TW = 0.55                                                # the gold wipe into the next scene ends exactly on the cut


def frame_at(fi):
    t = fi / FPS
    i = scene_of(t)
    f = FUNCS[i](t)
    b = SCENES[i][1]
    if i < len(FUNCS) - 1 and t > b - TW:
        g = FUNCS[i + 1](t)
        bh = H // 3
        for k in range(3):
            xl = int(W * in_out_cubic(prog(t, b - TW + 0.10 * k, b - TW + 0.10 * k + 0.35)))
            y0, y1 = k * bh, (k + 1) * bh if k < 2 else H
            if xl > 0:
                f[y0:y1, :xl] = g[y0:y1, :xl]
                if xl < W:
                    cv2.line(f, (xl, y0), (xl, y1), GOLD, 4, cv2.LINE_AA)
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
        outdir = sys.argv[3] if len(sys.argv) > 3 else "/home/claude/wm/prev"
        os.makedirs(outdir, exist_ok=True)
        for s in sys.argv[2].split(","):
            tt = float(s)
            t0 = time.time()
            im = frame_at(int(round(tt * FPS)))
            Image.fromarray(im).save(f"{outdir}/t{tt:06.2f}.png")
            print(f"t={tt:6.2f}  {time.time() - t0:.2f}s")
    elif sys.argv[1] == "--render":
        render(sys.argv[2], int(sys.argv[3]))
