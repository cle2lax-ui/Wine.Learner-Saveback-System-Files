"""Rendered, photo-style studio shot of one tulip wine glass with a given wine in it (numpy; no photo involved).
Two calls with different wine colors give identical glasses, so only the wine differs.
render(wine_rgb) -> float32 array (HO, WO, 3), 0-255. Drawn at 2x and reduced for clean edges."""
import cv2
import numpy as np

WO, HO = 470, 690
S = 2
W2, H2 = WO * S, HO * S
CX = W2 // 2
Y_RIM, Y_BOWL_END, Y_LEVEL = 230, 880, 660
Y_STEM_END, Y_TABLE = 1195, 1215
HW_MAX = 262.0
WALL = 7.0


def _hw(y):
    s = np.clip((y - Y_RIM) / (Y_BOWL_END - Y_RIM), 0, 1)
    return HW_MAX * np.clip(np.sin(np.pi * (0.20 + 0.80 * s)), 0, 1) ** 0.35 * (y >= Y_RIM) * (y <= Y_BOWL_END)


def _gauss(x, m, s):
    return np.exp(-0.5 * ((x - m) / s) ** 2)


def _background(rng):
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    base = np.array([20, 17, 14], np.float32)
    top = np.array([44, 38, 32], np.float32)
    g = np.clip(yy / Y_TABLE, 0, 1)[..., None]
    bg = top * (1 - g) + base * g
    # warm light pool behind the glass (this is what the wine is lit by)
    pool = np.exp(-(((xx - CX) / 420.0) ** 2 + ((yy - 560) / 520.0) ** 2))[..., None]
    bg = bg + pool * np.array([205, 190, 160], np.float32) * 0.80
    # soft bokeh discs
    layer = np.zeros((H2, W2), np.float32)
    for _ in range(26):
        cx, cy, r = rng.uniform(0, W2), rng.uniform(40, 900), rng.uniform(26, 70)
        cv2.circle(layer, (int(cx), int(cy)), int(r), float(rng.uniform(0.05, 0.16)), -1, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 7)
    bg = bg + layer[..., None] * np.array([255, 224, 170], np.float32) * 0.55
    bg = cv2.GaussianBlur(bg, (0, 0), 3)
    # table: darker, a little glossy, falling away to the bottom
    tb = yy >= Y_TABLE
    tcol = np.array([34, 26, 20], np.float32) * (1 - 0.5 * np.clip((yy - Y_TABLE) / 160.0, 0, 1))[..., None]
    tcol = tcol + np.exp(-(((xx - CX) / 330.0) ** 2))[..., None] * np.array([40, 32, 24], np.float32) * np.exp(-(yy - Y_TABLE) / 90.0)[..., None]
    bg = np.where(tb[..., None], tcol, bg)
    return bg


def render(wine):
    rng = np.random.default_rng(7)
    bg = _background(rng)
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    dx = xx - CX
    hw = _hw(yy)
    inside = (np.abs(dx) < hw) & (hw > 0)
    img = bg.copy()
    wine = np.array(wine, np.float32)
    light = np.array([252, 247, 236], np.float32)     # light behind the glass
    ratio = np.clip(wine / light, 0.02, 0.995)

    hwi = np.maximum(hw - WALL, 1.0)
    nx = np.clip(dx / np.maximum(hw, 1.0), -1, 1)
    nzo = np.sqrt(np.clip(1 - nx ** 2, 0, 1))
    nxi = np.clip(dx / hwi, -1, 1)
    nzi = np.sqrt(np.clip(1 - nxi ** 2, 0, 1))

    # liquid boundary: front arc of the meniscus ellipse
    rx = float(_hw(np.float32(Y_LEVEL))) - WALL
    ry = 24.0
    arc = ry * np.sqrt(np.clip(1 - (dx / rx) ** 2, 0, 1))
    liquid = inside & (np.abs(dx) < hwi) & (yy > Y_LEVEL + arc)
    surface = inside & (np.abs(dx) < rx) & (yy >= Y_LEVEL - arc) & (yy <= Y_LEVEL + arc)

    # glass above the wine: bg slightly refracted, a touch brighter and tinted
    refr = cv2.remap(bg, (CX + dx * 0.93).astype(np.float32), yy.astype(np.float32), cv2.INTER_LINEAR)
    empty = inside & ~liquid & ~surface
    img[empty] = refr[empty] * 0.96 + np.array([4, 6, 6], np.float32)

    # wine: Beer-Lambert through the thickness of the bowl at that point
    depth = np.clip((yy - Y_LEVEL) / (Y_BOWL_END - Y_LEVEL), 0, 1)
    L = 2 * hwi * nzi / (2 * (rx)) * (0.85 + 0.9 * depth ** 1.6)
    T = ratio[None, None, :] ** L[..., None]
    wine_px = refr * (T / np.maximum(light / 255.0, 1e-3)) * (light / light.max()) * 0.0 + light[None, None, :] * T
    # darker, richer towards the sides (light bends away) and the foot of the bowl
    wine_px *= (0.72 + 0.34 * nzi ** 0.6)[..., None] * (1.0 - 0.20 * depth ** 1.3)[..., None]
    img[liquid] = wine_px[liquid]

    # surface seen from slightly above
    sp = light[None, None, :] * (ratio[None, None, :] ** 0.55) * (0.92 + 0.25 * np.clip((yy - (Y_LEVEL - ry)) / (2 * ry), 0, 1))[..., None]
    img[surface] = sp[surface]
    # meniscus: bright line along the front arc, soft dark line just under it
    front = np.abs(yy - (Y_LEVEL + arc))
    inm = inside & (np.abs(dx) < rx + 4)
    img += (inm * _gauss(front, 0, 2.2))[..., None] * np.array([210, 205, 190], np.float32) * 0.55
    img -= (inm * _gauss(front, 7, 4.0) * (yy > Y_LEVEL + arc))[..., None] * 30
    # far arc of the surface
    back = np.abs(yy - (Y_LEVEL - arc))
    img += (inm * _gauss(back, 0, 1.8))[..., None] * np.array([190, 190, 180], np.float32) * 0.22
    # condensation-free clean glass: edge brightening (the wall catches the light), specular streaks
    edge = inside * (np.clip((np.abs(nx) - 0.90) / 0.10, 0, 1) ** 2)
    img += edge[..., None] * 90
    win = _gauss(nx, -0.60, 0.075) * 0.62 + _gauss(nx, -0.47, 0.025) * 0.35 + _gauss(nx, 0.66, 0.045) * 0.26 + _gauss(nx, 0.80, 0.02) * 0.30
    fade_y = (np.clip((yy - (Y_RIM + 30)) / 120.0, 0, 1) * np.clip((Y_BOWL_END - 40 - yy) / 160.0, 0, 1))
    k = np.where(liquid, 0.80, 1.0)
    img += (inside * win * fade_y * k)[..., None] * np.array([255, 252, 244], np.float32) * 0.80
    # a small window reflection patch near the top-left of the bowl
    patch = _gauss(dx, -hw * 0.45, 26) * _gauss(yy, 420, 62) * inside
    img += patch[..., None] * np.array([255, 250, 240], np.float32) * 0.18

    # rim of the glass: thin bright ellipse (front arc stronger)
    rrx = float(_hw(np.float32(Y_RIM + 1)))
    rim_dist = np.abs(np.sqrt((dx / rrx) ** 2 + ((yy - Y_RIM) / 17.0) ** 2) - 1.0) * 17.0
    front_half = (yy >= Y_RIM)
    img += (_gauss(rim_dist, 0, 1.7) * np.where(front_half, 1.0, 0.45))[..., None] * np.array([240, 236, 228], np.float32) * 0.42
    # stem
    sy = (yy > Y_BOWL_END - 4) & (yy < Y_STEM_END)
    shw = 11.5 + 8.0 * np.clip((yy - (Y_STEM_END - 70)) / 70.0, 0, 1) ** 2 + 8.0 * np.clip((Y_BOWL_END + 40 - yy) / 44.0, 0, 1)
    stem = sy & (np.abs(dx) < shw)
    snx = np.clip(dx / shw, -1, 1)
    scol = refr * 0.80 + 22
    scol = scol + (_gauss(snx, -0.45, 0.16) * 0.8)[..., None] * 255 * 0.55 + (_gauss(snx, 0.7, 0.10) * 0.25)[..., None] * 255
    scol = scol * (1 - 0.30 * (np.abs(snx) ** 4))[..., None]
    img[stem] = scol[stem]
    # a little wine tint where the bowl narrows into the stem
    # foot: flat ellipse with a bright rim
    fcy, frx, fry = Y_STEM_END + 6, 205.0, 34.0
    fd = np.sqrt((dx / frx) ** 2 + ((yy - fcy) / fry) ** 2)
    foot = fd < 1.0
    fcol = refr * 0.7 + np.array([26, 24, 22], np.float32) + (np.clip(1 - fd, 0, 1) ** 0.5)[..., None] * 10
    img[foot] = fcol[foot]
    img += (_gauss((fd - 1.0) * fry, 0, 1.8) * np.where(yy > fcy, 1.0, 0.45))[..., None] * np.array([235, 230, 220], np.float32) * 0.55
    fshine = foot * _gauss(dx, -frx * 0.45, 40) * _gauss(yy, fcy + 4, 8)
    img += fshine[..., None] * 140
    # contact shadow on the table
    sh = np.exp(-(((dx) / (frx * 1.05)) ** 2 + ((yy - (fcy + 22)) / 22.0) ** 2)) * (yy > fcy - 6)
    img *= (1 - 0.55 * sh)[..., None]
    # mirror reflection of the glass on the table, faded
    refl = img[::-1][H2 - 2 * (Y_TABLE + 8) if H2 - 2 * (Y_TABLE + 8) >= 0 else 0:]
    mirror = np.zeros_like(img)
    rows = np.arange(Y_TABLE + 8, H2)
    src = np.clip(2 * (Y_TABLE + 8) - rows, 0, H2 - 1)
    mirror[Y_TABLE + 8:] = cv2.GaussianBlur(img[src], (0, 0), 4)
    fadeT = np.exp(-(yy - Y_TABLE) / 80.0) * (yy > Y_TABLE + 8)
    img = img * (1 - 0.28 * fadeT[..., None]) + mirror * 0.28 * fadeT[..., None]
    img = np.clip(img, 0, 255)
    img = cv2.resize(img, (WO, HO), interpolation=cv2.INTER_AREA)
    return np.clip(img, 0, 255).astype(np.float32)


PALE = (228, 238, 142)       # pale lemon-green
GOLD = (228, 182, 74)        # medium gold

if __name__ == "__main__":
    import sys
    from PIL import Image
    a, b = render(PALE), render(GOLD)
    Image.fromarray(np.hstack([a, b]).astype(np.uint8)).save(sys.argv[1] if len(sys.argv) > 1 else "glass_test.png")
