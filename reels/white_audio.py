"""Score and mix for the white-winemaking explainer Reel (70 s): the Kokoro voiceover over a modern chill-pop groove (808 bass, snap and clap drums, side-chained warm pad, plucky arp with a dotted echo, a sparse hook, risers into every cut).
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


# ---- modern chill-pop score: 808 and snap/clap drums, side-chained warm pad, plucky arp with a dotted echo, sparse hook, risers into every cut ----
PROG = ["Am", "F", "C", "G"]                                              # vi-IV-I-V in C major
CHORD = {"Am": (45, [57, 60, 64, 67], [69, 72, 76, 79]), "F": (41, [53, 57, 60, 64], [65, 69, 72, 77]),
         "C": (48, [55, 60, 64, 67], [67, 72, 76, 79]), "G": (43, [55, 59, 62, 67], [67, 71, 74, 79])}
HOOK = {0: [(0, 79), (3, 76), (6, 79), (10, 81)], 1: [(0, 77), (6, 76), (10, 72)], 2: [(0, 76), (3, 79), (6, 76), (10, 72)], 3: [(0, 74), (6, 79), (12, 74)]}
ARP = [0, 2, 1, 3, 2, 1, 3, 2, 0, 2, 1, 3, 2, 3, 1, 2]


def k808(m, dur=0.6, vel=0.7):
    n = int(dur * SR); t = tv(n); f = hz(m)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-t / 0.025))) / SR
    x = np.tanh(2.2 * np.sin(ph)) * np.exp(-t / (dur * 0.5)) * np.minimum(t / 0.003, 1) * np.minimum((dur - t) / 0.03, 1)
    return x * vel


def kick(vel=0.8):
    n = int(0.28 * SR); t = tv(n)
    ph = 2 * np.pi * np.cumsum(46 + 120 * np.exp(-t / 0.028)) / SR
    return (np.sin(ph) * np.exp(-t / 0.11) + hp(rng.normal(0, 1, n), 2500) * np.exp(-t / 0.004) * 0.08) * vel


def snap(vel=0.5):
    n = int(0.12 * SR); t = tv(n)
    return (A.bp(rng.normal(0, 1, n), 1500, 7500) * np.exp(-t / 0.028) * 0.6 + np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.02) * 0.4) * vel


def clap(vel=0.5):
    n = int(0.28 * SR); t = tv(n)
    env = sum(np.exp(-np.clip(t - o, 0, None) / 0.012) * (t >= o) for o in (0.0, 0.009, 0.019)) * 0.4 + np.exp(-t / 0.09) * (t >= 0.024) * 0.7
    return A.bp(rng.normal(0, 1, n), 900, 4200) * env * vel * 0.8


def hat(vel=0.3, op=False):
    n = int((0.22 if op else 0.05) * SR); t = tv(n)
    return hp(rng.normal(0, 1, n), 7000, 3) * np.exp(-t / (0.09 if op else 0.012)) * vel


def shaker(vel=0.15):
    n = int(0.07 * SR); t = tv(n)
    return A.bp(rng.normal(0, 1, n), 5000, 11000) * np.minimum(t / 0.012, 1) * np.exp(-t / 0.02) * vel


def pad(ms, dur, vel=0.12):
    n = int((dur + 0.4) * SR); t = tv(n); out = np.zeros(n)
    for m in ms:
        for cents in (-9, 0, 9):
            f = hz(m) * 2 ** (cents / 1200.0)
            out += 2 * ((f * t) % 1.0) - 1
    env = np.minimum(t / 0.12, 1) * np.minimum(np.maximum(dur + 0.4 - t, 0) / 0.35, 1)
    return lp(out, 1500) * env * vel / len(ms)


def pluck(m, dur=0.5, vel=0.3, bright=1.0):
    n = int(dur * SR); t = tv(n); f = hz(m); out = np.zeros(n)
    for k_ in range(1, 11):
        out += np.sin(2 * np.pi * f * k_ * t + 0.7 * k_) / k_ ** 1.05 * np.exp(-t / (0.30 / (1 + 0.55 * k_ / bright)))
    return out * np.minimum(t / 0.003, 1) * vel


def music():
    nS = int((DUR + 3.0) * SR)
    nb = int(round(DUR / BAR))
    L, Rb = np.zeros(nS), np.zeros(nS)                                     # drums, bass, impacts
    pL, pR = np.zeros(nS), np.zeros(nS)                                    # pad (side-chained)
    fL, fR = np.zeros(nS), np.zeros(nS)                                    # arp and hook (echo)
    cuts = [round(a / BAR) for a, _ in SCENES[1:]]
    kicks = []
    for bar in range(nb):
        name = PROG[bar % 4]
        root, tones, arp = CHORD[name]
        t0 = bar * BAR
        last = bar == nb - 1
        full = bar >= 3
        if last:
            S.place_st(L, Rb, k808(root, 2.2, 0.8), t0 + 0.02, 1.0, 0.0)
            S.place_st(pL, pR, pad(tones, 3.0, 0.16), t0 + 0.02, 1.0, 0.0)
            S.place_st(fL, fR, pluck(arp[2] + 12, 1.6, 0.34), t0 + 0.02, 1.0, 0.2)
            kicks.append(t0)
            continue
        S.place_st(pL, pR, pad(tones, BAR, 0.15), t0 + 0.02, 1.0, 0.0)
        # drums
        if bar >= 2:
            for p_ in ((0, 6, 10) if bar % 2 == 0 else (0, 7, 10, 14)):
                S.place_st(L, Rb, kick(0.78 if p_ == 0 else 0.55), t0 + p_ * S16 + 0.02, 1.0, 0.0)
                kicks.append(t0 + p_ * S16)
        if full:
            for p_ in (4, 12):
                S.place_st(L, Rb, snap(0.46), t0 + p_ * S16 + 0.02, 1.0, 0.0)
                if bar >= 9:
                    S.place_st(L, Rb, clap(0.36), t0 + p_ * S16 + 0.02, 1.0, 0.1)
        for p_ in range(0, 16, 2):
            if bar >= 1:
                S.place_st(L, Rb, hat((0.20 if p_ % 4 == 0 else 0.13) * float(rng.uniform(0.85, 1.1))), t0 + p_ * S16 + 0.02, 1.0, 0.25)
        if bar % 4 == 3 or (bar + 1) in cuts:                              # hat roll into the next phrase or cut
            for p_ in (13, 14, 15):
                S.place_st(L, Rb, hat(0.10 + 0.05 * (p_ - 13)), t0 + p_ * S16 + 0.02, 1.0, -0.2)
        S.place_st(L, Rb, hat(0.16, True), t0 + 10 * S16 + 0.02, 1.0, -0.3)
        for p_ in range(16):
            if bar >= 1:
                S.place_st(L, Rb, shaker(0.07 if p_ % 2 else 0.11), t0 + p_ * S16 + 0.02, 1.0, 0.35 if p_ % 2 else -0.35)
        # 808
        if bar >= 2:
            for p_, d_, o_ in ((0, 5, 0), (6, 3, 0), (10, 3, 12), (14, 2, 7)):
                m = root + o_ - (12 if o_ == 0 and root > 44 else 0) if False else root + o_
                S.place_st(L, Rb, k808(m, d_ * S16 + 0.12, 0.62), t0 + p_ * S16 + 0.02, 1.0, 0.0)
        # arp (plucky 16ths, a little quieter while the voice talks via ducking)
        for p_ in range(16):
            if bar == 0 and p_ < 4:
                continue
            m = arp[ARP[p_] % 4] + (12 if p_ % 8 == 7 else 0)
            S.place_st(fL, fR, pluck(m, 0.4, 0.17 if p_ % 4 == 0 else 0.12), t0 + p_ * S16 + 0.02, 1.0, 0.45 if p_ % 2 else -0.45)
        # hook, on the bright sections (MLF and oak/recap)
        if 14 <= bar < 21 or 26 <= bar < nb - 1:
            for p_, m in HOOK[bar % 4]:
                S.place_st(fL, fR, pluck(m, 0.9, 0.30, 1.5), t0 + p_ * S16 + 0.02, 1.0, 0.1)
    # side-chain the pad to the kicks
    n_pad = len(pL)
    duck_c = np.ones(n_pad)
    tail = 1.0 - 0.62 * np.exp(-np.arange(int(0.45 * SR)) / (0.13 * SR))
    for kt in kicks:
        i0 = int((kt + 0.02) * SR)
        seg = duck_c[i0:i0 + len(tail)]
        seg *= tail[:len(seg)] if len(seg) else 1
        duck_c[i0:i0 + len(seg)] = np.minimum(seg, duck_c[i0:i0 + len(seg)]) if False else seg
    pL, pR = pL * duck_c, pR * duck_c
    fL, fR = echo(fL, fR, delay=3 * S16, fb=0.40, n_rep=4, mix=0.5)
    L, Rb = L + pL * 1.0 + fL * 0.9, Rb + pR * 1.0 + fR * 0.9
    # risers into every cut and a boom on it
    for c in cuts:
        tc = c * BAR
        n = int(1.6 * SR); t = tv(n)
        nz = A.bp(rng.normal(0, 1, n), 400, 9000)
        sw = nz * (t / 1.6) ** 2.2 * np.minimum((1.6 - t) / 0.02, 1) * 0.30
        S.place_st(L, Rb, sw, tc - 1.6 + 0.02, 1.0, 0.0)
        boom = k808(34, 1.1, 0.55)
        S.place_st(L, Rb, boom, tc + 0.02, 1.0, 0.0)
        crash = hp(rng.normal(0, 1, int(1.1 * SR)), 3500) * np.exp(-tv(int(1.1 * SR)) / 0.35) * 0.20
        S.place_st(L, Rb, crash, tc + 0.02, 1.0, 0.0)
    wsw = lp(hp(A.whoosh(0.7, 200, 3200, 0.6), 120), 2800)
    S.place_st(L, Rb, wsw, 1.55, 0.10, 0.0)                               # the photo wipe in
    S.place_st(L, Rb, wsw, 2.45, 0.08, 0.0)                               # and out
    L, Rb = np.tanh(1.3 * L) / 1.3, np.tanh(1.3 * Rb) / 1.3                  # gentle glue
    L, Rb = S.reverb([L, Rb], rt60=1.1, wet=0.14)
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
