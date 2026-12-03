"""Score and mix for the white-winemaking explainer Reel (70 s): the Kokoro voiceover over a quiet synthesized acoustic piano (the trailer's piano, so the Arc 5 Reels sound alike).
96 BPM, one chord per 2.5-second bar, 28 bars in G major; every scene cut is a bar line and lands on a new chord. The piano ducks about 7 dB under the voice.
Only effect: a very soft page-turn swish at each of the six cuts (about 25 dB under the piano's peaks). Level -14 LUFS (Instagram's own target), true peak under -1.5 dBTP; measured, not heard.
Usage: python3 white_audio.py VO_DIR OUT.wav
"""
import os
import sys

import numpy as np
import soundfile as sf
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel_audio as A                                                    # noqa: E402
from reel_audio import SR, lp, hp                                         # noqa: E402
import sa_trailer_audio as S                                              # noqa: E402
from white_timing import DUR, BAR, SCENES, VO_AT                           # noqa: E402

rng = np.random.default_rng(45)
EIGHTH = BAR / 8.0
B = S.BARS
SEQ = [0, 1, 2, 3, 0, 5, 6, 7, 8, 9, 5, 0, 6, 3, 9,                      # 15 bars to 37.5 s (same chord plan as the Cape Reel, so the Arc 5 Reels sound alike): G, D/F#, Em7, Cmaj7, G, D, Em, Cadd9, G/B, Am7, D, G, Em, Cmaj7, Am7
       3, 9, 6, 7, 8, 9, 5, 0, 6, 3,                                      # 10 bars of Walker Bay (37.5-62.5 s)
       9, 5, 14]                                                          # recap: Am7, D, G (rings)


def music():
    nS = int((DUR + 3.0) * SR)
    L, Rb = np.zeros(nS), np.zeros(nS)
    for bar, bi in enumerate(SEQ):
        arp, mel = B[bi]
        t0 = bar * BAR
        last = bar == len(SEQ) - 1
        j = lambda: float(rng.uniform(-0.007, 0.007))
        S.place_st(L, Rb, S.piano(arp[0] - 12, 6.0 if last else 3.0, 0.38), max(t0 + 0.02, 0.02), 0.9, -0.30)
        for e in range(8):
            if last and e > 2:
                break
            vel = (0.27 if e == 0 else 0.21 if e % 2 == 0 else 0.185) * float(rng.uniform(0.93, 1.07))
            m = arp[S.FIGURE[e]]
            S.place_st(L, Rb, S.piano(m, 1.7, vel), max(t0 + e * EIGHTH + (j() if e else 0.0) + 0.02, 0.02), 1.0, -0.2 + 0.5 * (m - 48) / 24.0)
        for off, m, d in mel:
            S.place_st(L, Rb, S.piano(m, d + 1.6, 0.44), max(t0 + off * 1.25 + j() + 0.02, 0.02), 1.0, 0.25)
    sw = lp(hp(A.whoosh(0.5, 200, 2400, 0.5), 150), 2200)
    for a, _ in SCENES[1:]:
        S.place_st(L, Rb, sw, a + 0.02, 0.06, 0.0)
    L, Rb = S.reverb([L, Rb])
    n = int(DUR * SR)
    t = np.arange(n) / SR
    fade = np.clip((DUR - t) / 1.6, 0, 1)
    fade = 0.5 - 0.5 * np.cos(np.pi * fade)
    return L[:n] * fade, Rb[:n] * fade


def voice(vo_dir):
    n = int(DUR * SR)
    v = np.zeros(n)
    for k, at in VO_AT.items():
        x, sr = sf.read(f"{vo_dir}/{k}.wav")
        assert sr == SR
        x = x if x.ndim == 1 else x.mean(1)
        x = sosfilt(butter(2, 85, "high", fs=SR, output="sos"), x)
        x = x / max(np.max(np.abs(x)), 1e-9) * 0.80
        i = int(at * SR)
        v[i:i + len(x)] += x[: n - i]
    return v


def duck(v):
    """Music gain from the voice: fast attack, slow release, about -7 dB while the voice speaks."""
    env = np.abs(v)
    a, r = np.exp(-1 / (0.040 * SR)), np.exp(-1 / (0.450 * SR))
    out = np.zeros_like(env)
    c = 0.0
    for i, x in enumerate(env):
        c = x + a * (c - x) if x > c else x + r * (c - x)
        out[i] = c
    out = np.clip(out / 0.35, 0, 1)
    return 1.0 - 0.55 * out


def main(vo_dir, out):
    L, Rb = music()
    v = voice(vo_dir)
    g = duck(v[::24])
    g = np.interp(np.arange(len(v)) / 24, np.arange(len(g)), g)
    mus = np.stack([L * g, Rb * g], 1)
    mix = mus * 0.85 + np.stack([v, v], 1) * 0.95
    wavfile.write(out, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    print("mix written", out, "peak", float(np.max(np.abs(mix))))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
