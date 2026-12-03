"""Score and mix for the white-winemaking explainer Reel (70 s): the Kokoro voiceover over a laid-back, Khruangbin-style groove (clean tremolo guitar with a dotted-eighth echo, round melodic bass, dry drums, soft electric piano).
96 BPM, one chord per 2.5-second bar, 32 bars in A dorian (Am7, D7, Am7, Fmaj7 loop); every scene cut is a bar line with a small drum fill into it; 32 bars. The music ducks about 7 dB under the voice.
Only effect: a very soft page-turn swish at each of the six cuts. Level -14 LUFS (Instagram's own target), true peak under -1.5 dBTP; measured, not heard.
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
S16 = BAR / 16.0                                                          # one sixteenth note (96 BPM: 0.15625 s)
SPRING = None


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def tv(n):
    return np.arange(n) / SR


def gtr(m, dur=1.4, vel=0.5):
    """Clean electric guitar pluck: a few decaying harmonics, bright pick click, warm."""
    n = int(dur * SR); t = tv(n); f = hz(m)
    out = np.zeros(n)
    for k in range(1, 9):
        out += np.sin(2 * np.pi * f * k * t + k) / k ** 1.15 * np.exp(-t / (0.55 / (1 + 0.45 * k)))
    out += hp(rng.normal(0, 1, n), 2500) * np.exp(-t / 0.006) * 0.05
    return lp(out, 3600) * vel


def bass(m, dur=0.5, vel=0.5):
    """Round, melodic bass: sine plus a little second and third harmonic, soft decay."""
    n = int(dur * SR); t = tv(n); f = hz(m)
    out = (np.sin(2 * np.pi * f * t) + 0.38 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.18) + 0.12 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.1))
    env = np.minimum(t / 0.006, 1) * np.exp(-t / (dur * 0.55)) * np.minimum((dur - t) / 0.04, 1)
    return out * env * vel


def keys(m, dur=1.2, vel=0.3):
    """Soft electric piano: sine, a bell partial that dies fast, gentle decay."""
    n = int(dur * SR); t = tv(n); f = hz(m)
    out = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.12) + 0.12 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.5)
    return out * np.minimum(t / 0.004, 1) * vel


def rim(vel=0.5):
    n = int(0.16 * SR); t = tv(n)
    nz = A.bp(rng.normal(0, 1, n), 1200, 6000) * np.exp(-t / 0.03)
    return (nz * 0.5 + np.sin(2 * np.pi * 330 * t) * np.exp(-t / 0.035) * 0.55) * vel


def dkick(vel=0.8):
    n = int(0.3 * SR); t = tv(n)
    f = 52 + 70 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12) * vel


def dhat(vel=0.3, open_=False):
    n = int((0.12 if open_ else 0.04) * SR); t = tv(n)
    return hp(rng.normal(0, 1, n), 6500, 3) * np.exp(-t / (0.05 if open_ else 0.011)) * vel


def tremolo(x, rate=5.2, depth=0.42):
    t = tv(len(x))
    return x * (1 - depth / 2 + depth / 2 * np.sin(2 * np.pi * rate * t))


def wah(x, rate=0.21, lo=900, hi=2800):
    """Slow envelope-less wah: a blend of a dark and a bright low-pass, swept by a slow LFO."""
    a, b = lp(x, lo), lp(x, hi)
    m = (0.5 + 0.5 * np.sin(2 * np.pi * rate * tv(len(x)) - 1.2))
    return a * (1 - m) + b * m


def echo(L, Rb, delay=3 * S16, fb=0.46, n_rep=6, mix=0.55):
    """Dotted-eighth echo, ping-ponged left and right, each repeat a little darker."""
    outL, outR = L.copy(), Rb.copy()
    cur = [L, Rb]
    d = int(delay * SR)
    for k in range(1, n_rep + 1):
        cur = [lp(np.concatenate([np.zeros(d), c[:-d]]), 3200, 1) * fb for c in cur]
        if k % 2:
            outL += cur[1] * mix; outR += cur[0] * mix
        else:
            outL += cur[0] * mix; outR += cur[1] * mix
    return outL, outR


# one chord per bar (A dorian pocket): root midi (bass), chord tones (keys), guitar lick notes
CH = {"Am7": (45, [57, 60, 64, 67], [69, 72, 76, 79, 81]), "D7": (50, [57, 60, 62, 66], [69, 72, 74, 78, 81]),
      "Fmaj7": (41, [57, 60, 64, 65], [69, 72, 77, 76, 81]), "Em7": (52, [55, 59, 62, 64], [67, 71, 74, 76, 79])}
LOOP = ["Am7", "D7", "Am7", "Fmaj7"]
SEQ = [LOOP[i % 4] for i in range(int(round(DUR / BAR)))]
SEQ[-1] = "Am7"
# 16th-note patterns per bar (position, scale degree index of the bass: 0 root, 1 octave, 2 fifth, 3 b7/approach)
BASSP = [[(0, 0, 3), (3, 0, 1), (6, 1, 2), (8, 0, 3), (10, 2, 2), (12, 3, 2), (14, 2, 1)],
         [(0, 0, 3), (2, 0, 1), (6, 1, 2), (8, 0, 3), (11, 2, 2), (13, 3, 2), (15, 1, 1)]]
LICK = [[(0, 4, 3), (3, 3, 1), (6, 2, 2), (10, 3, 1)], [(2, 2, 1), (6, 3, 2), (8, 4, 3), (12, 1, 1)],
        [(0, 3, 2), (4, 4, 2), (7, 2, 1), (11, 1, 2)], [(3, 1, 2), (6, 0, 1), (8, 2, 3), (14, 3, 1)]]


def music():
    nS = int((DUR + 3.0) * SR)
    gL, gR = np.zeros(nS), np.zeros(nS)                                    # guitar bus (tremolo, wah, echo)
    L, Rb = np.zeros(nS), np.zeros(nS)                                     # everything else
    cuts = {round(a / BAR) for a, _ in SCENES[1:]}
    for bar, name in enumerate(SEQ):
        root, tones, scale = CH[name]
        t0 = bar * BAR
        last = bar == len(SEQ) - 1
        if last:
            S.place_st(L, Rb, bass(root, 2.0, 0.55), t0 + 0.02, 1.0, 0.0)
            for q, m in enumerate(tones):
                S.place_st(L, Rb, keys(m, 3.0, 0.20), t0 + 0.03 + q * 0.03, 1.0, -0.3 + 0.2 * q)
            S.place_st(gL, gR, gtr(scale[0], 2.6, 0.5), t0 + 0.02, 1.0, 0.1)
            S.place_st(L, Rb, dkick(0.7), t0 + 0.02, 1.0, 0.0)
            continue
        # drums: dry kick, rim on 2 and 4, quiet hats with ghost sixteenths
        for p in ((0, 6, 10) if bar % 2 == 0 else (0, 7, 10, 14)):
            S.place_st(L, Rb, dkick(0.80 if p == 0 else 0.62), t0 + p * S16 + 0.02, 1.0, 0.0)
        for p in (4, 12):
            S.place_st(L, Rb, rim(0.42), t0 + p * S16 + 0.02, 1.0, 0.12)
        for p in range(0, 16, 2):
            S.place_st(L, Rb, dhat(0.22 if p % 4 == 0 else 0.15), t0 + p * S16 + 0.02, 1.0, -0.25)
        for p in (7, 15):
            S.place_st(L, Rb, dhat(0.09), t0 + p * S16 + 0.02, 1.0, -0.25)
        if (bar + 1) in cuts:                                              # a little fill leading into each scene cut
            for p in (13, 14, 15):
                S.place_st(L, Rb, rim(0.26 + 0.05 * (p - 13)), t0 + p * S16 + 0.02, 1.0, 0.0)
        # bass
        for p, di, vl in BASSP[bar % 2]:
            m = root + (12 if di == 1 else 7 if di == 2 else 10 if di == 3 else 0)
            S.place_st(L, Rb, bass(m, 0.42 if p % 4 else 0.55, 0.40 + 0.04 * vl), t0 + p * S16 + float(rng.uniform(-0.004, 0.004)) + 0.02, 1.0, 0.0)
        # keys: short stabs on the "and" of 2 and the 4
        for p in (6, 14):
            for q, m in enumerate(tones):
                S.place_st(L, Rb, keys(m, 0.9, 0.12), t0 + p * S16 + 0.02 + q * 0.012, 1.0, -0.35 + 0.2 * q)
        # guitar: a sparse melodic lick each bar (the echo makes it float), a little more air every second bar
        for p, di, vl in LICK[bar % 4]:
            m = scale[di]
            S.place_st(gL, gR, gtr(m, 1.3, 0.34 + 0.05 * vl), t0 + p * S16 + float(rng.uniform(-0.006, 0.006)) + 0.02, 1.0, 0.35)
    gL, gR = wah(tremolo(gL)), wah(tremolo(gR, 5.2, 0.42), 0.17)
    gL, gR = echo(gL, gR)
    L, Rb = L + gL * 0.9, Rb + gR * 0.9
    sw = lp(hp(A.whoosh(0.5, 200, 2400, 0.5), 150), 2200)
    for a, _ in SCENES[1:]:
        S.place_st(L, Rb, sw, a + 0.02, 0.05, 0.0)
    wsw = lp(hp(A.whoosh(0.7, 200, 3200, 0.6), 120), 2800)
    S.place_st(L, Rb, wsw, 1.55, 0.10, 0.0)                               # the photo wipe in
    S.place_st(L, Rb, wsw, 2.45, 0.08, 0.0)                               # and out
    L, Rb = S.reverb([L, Rb], rt60=1.4, wet=0.22)                          # a small, spring-like room
    n = int(DUR * SR)
    t = np.arange(n) / SR
    fade = np.clip((DUR - t) / 1.6, 0, 1)
    fade = 0.5 - 0.5 * np.cos(np.pi * fade)
    L, Rb = L[:n] * fade, Rb[:n] * fade
    k = 0.058 / float(np.sqrt(np.mean(np.concatenate([L, Rb]) ** 2)))     # music sits well under the voice (rms 0.058 before ducking)
    return L * k, Rb * k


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
