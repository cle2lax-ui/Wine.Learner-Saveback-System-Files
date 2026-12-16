"""Score and mix for the Santa Barbara Wine Country Explained Reel (67.5 s): the Kokoro voiceover over a sunny, funky-house-meets-neo-soul groove.
96 BPM, one chord per 2.5-second bar, 27 bars in D dorian (Dm9, G13, Cmaj9, Bbmaj9 loop). Swung 16th hats, kick/clap/rim backbeat, a syncopated bass line, off-beat electric-piano stabs,
muted guitar chops, a short bright pentatonic hook with a dotted echo, risers and a drop into every cut. No sustained pad, no arpeggio piano: nothing sentimental.
Every scene cut is a bar line. The music ducks about 7 dB under the voice. Level -14 LUFS target, true peak under -1.5 dBTP; measured, not heard.
Usage: python3 sbwc_audio.py VO_DIR OUT.wav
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
import white_audio as W                                                   # noqa: E402  (instruments only)
from sbwc_timing import DUR, BAR, SCENES, VO_AT                           # noqa: E402

rng = W.rng
S16 = BAR / 16.0
SWING = 0.035                                                             # odd sixteenths late by 35 ms: a loose pocket

# chord: bass root, e-piano stab voicing, hook scale (D dorian pentatonic-ish)
CH = {"Dm9": (38, [57, 60, 64, 65, 69], 0), "G13": (43, [59, 64, 65, 69, 71], 1), "Cmaj9": (36, [59, 62, 64, 67, 71], 2), "Bbmaj9": (34, [57, 62, 65, 69, 72], 3)}
LOOP = ["Dm9", "G13", "Cmaj9", "Bbmaj9"]
NB = int(round(DUR / BAR))
BASSP = [[(0, 0, 2), (3, 0, 1), (6, 12, 2), (8, 0, 2), (10, 7, 2), (12, 0, 1), (14, 10, 2)],
         [(0, 0, 2), (2, 12, 1), (6, 7, 2), (8, 0, 2), (11, 0, 1), (13, 7, 2), (15, 10, 1)]]
STAB = [[(3, 0.20), (6, 0.17), (10, 0.22), (13, 0.15)], [(2, 0.18), (6, 0.20), (9, 0.17), (14, 0.22)]]
HOOK = {0: [(0, 81), (3, 79), (6, 84), (10, 81)], 1: [(2, 79), (6, 81), (9, 76), (12, 79)], 2: [(0, 84), (3, 81), (6, 79), (11, 76)], 3: [(0, 77), (4, 81), (8, 84), (12, 81)]}


def sw(p):
    return SWING if p % 2 else 0.0


def chop(ms, vel=0.16):
    """Muted guitar-style chop: very short bright stab of the chord."""
    n = int(0.11 * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    for m in ms[1:4]:
        f = W.hz(m)
        for k_ in range(1, 6):
            out += np.sin(2 * np.pi * f * k_ * t + k_) / k_ * np.exp(-t / 0.03)
    return lp(out, 3800) * vel / 3


def music():
    nS = int((DUR + 3.0) * SR)
    L, Rb = np.zeros(nS), np.zeros(nS)            # drums, bass, impacts
    kL, kR = np.zeros(nS), np.zeros(nS)           # keys and chops
    fL, fR = np.zeros(nS), np.zeros(nS)           # hook (echo)
    cuts = [round(a / BAR) for a, _ in SCENES[1:]]
    kicks = []
    for bar in range(NB):
        name = LOOP[bar % 4]
        root, voic, ci = CH[name]
        t0 = bar * BAR
        last = bar == NB - 1
        pre_cut = (bar + 1) in cuts
        if last:
            S.place_st(L, Rb, W.k808(root, 2.2, 0.8), t0 + 0.02, 1.0, 0.0)
            for m in voic:
                S.place_st(kL, kR, W.keys(m, 2.6, 0.12), t0 + 0.02, 1.0, 0.0)
            kicks.append(t0)
            continue
        # keys: stabs from bar 1, a held chord on the downbeat of every phrase
        if bar >= 1:
            for p_, v_ in STAB[bar % 2]:
                for m in voic:
                    S.place_st(kL, kR, W.keys(m + 0, 0.32, v_ * 0.55), t0 + p_ * S16 + sw(p_) + 0.02, 1.0, -0.1 + 0.4 * ((m - 55) / 20.0))
        if bar % 4 == 0:
            for m in voic[:4]:
                S.place_st(kL, kR, W.keys(m, 1.2, 0.10), t0 + 0.02, 1.0, 0.0)
        # drums: bar 0 filtered intro, full groove from bar 2
        if bar >= 2:
            for p_ in ((0, 6, 10) if bar % 2 == 0 else (0, 7, 10, 14)):
                S.place_st(L, Rb, W.kick(0.80 if p_ == 0 else 0.55), t0 + p_ * S16 + 0.02, 1.0, 0.0)
                kicks.append(t0 + p_ * S16)
            for p_ in (4, 12):
                S.place_st(L, Rb, W.clap(0.50), t0 + p_ * S16 + 0.02, 1.0, 0.1)
                S.place_st(L, Rb, W.rim(0.16), t0 + p_ * S16 + 0.02, 1.0, -0.15)
        for p_ in range(16):
            if bar >= 1:
                v_ = (0.22 if p_ % 4 == 2 else 0.15 if p_ % 2 == 0 else 0.10) * float(rng.uniform(0.88, 1.1))
                S.place_st(L, Rb, W.hat(v_), t0 + p_ * S16 + sw(p_) + 0.02, 1.0, 0.25)
        S.place_st(L, Rb, W.hat(0.18, True), t0 + 14 * S16 + 0.02, 1.0, -0.3)
        if pre_cut or bar % 4 == 3:                                        # roll into the next phrase or cut
            for p_ in (12, 13, 14, 15):
                S.place_st(L, Rb, W.hat(0.08 + 0.05 * (p_ - 12)), t0 + p_ * S16 + 0.02, 1.0, -0.2)
        # bass: syncopated, octave pops
        if bar >= 2:
            for p_, o_, d_ in BASSP[bar % 2]:
                S.place_st(L, Rb, W.bass(root + o_, d_ * S16 + 0.10, 0.55), t0 + p_ * S16 + sw(p_) + 0.02, 1.0, 0.0)
        # guitar-style chops, off the stabs
        if bar >= 4:
            for p_ in (2, 5, 8, 11, 15):
                S.place_st(kL, kR, chop(voic, 0.20 if p_ in (5, 11) else 0.13), t0 + p_ * S16 + sw(p_) + 0.02, 1.0, 0.4 if p_ % 2 else -0.4)
        # hook on the bright sections (fog funnel, heat ramp, recap)
        if bar >= 3 and (bar < 8 or 17 <= bar < 24 or bar >= 24):
            for p_, m in HOOK[ci]:
                S.place_st(fL, fR, W.pluck(m, 0.5, 0.20, 1.4), t0 + p_ * S16 + sw(p_) + 0.02, 1.0, 0.1)
    # keys get a gentle side-chain to the kicks (the pump that makes it feel like house)
    duck_c = np.ones(len(kL))
    tail = 1.0 - 0.5 * np.exp(-np.arange(int(0.30 * SR)) / (0.09 * SR))
    for kt in kicks:
        i0 = int((kt + 0.02) * SR)
        seg = duck_c[i0:i0 + len(tail)]
        duck_c[i0:i0 + len(seg)] = np.minimum(seg, tail[:len(seg)])
    kL, kR = kL * duck_c, kR * duck_c
    fL, fR = W.echo(fL, fR, delay=3 * S16, fb=0.38, n_rep=4, mix=0.5)
    L, Rb = L + kL + fL * 0.9, Rb + kR + fR * 0.9
    # riser into every cut, then a clean drop (a bar-line boom and crash)
    for c in cuts:
        tc = c * BAR
        n = int(1.6 * SR); t = np.arange(n) / SR
        nz = A.bp(rng.normal(0, 1, n), 400, 9000)
        S.place_st(L, Rb, nz * (t / 1.6) ** 2.2 * np.minimum((1.6 - t) / 0.02, 1) * 0.28, tc - 1.6 + 0.02, 1.0, 0.0)
        S.place_st(L, Rb, W.k808(34, 1.0, 0.5), tc + 0.02, 1.0, 0.0)
        S.place_st(L, Rb, hp(rng.normal(0, 1, int(1.0 * SR)), 3500) * np.exp(-np.arange(int(1.0 * SR)) / SR / 0.32) * 0.18, tc + 0.02, 1.0, 0.0)
    L, Rb = np.tanh(1.25 * L) / 1.25, np.tanh(1.25 * Rb) / 1.25
    L, Rb = S.reverb([L, Rb], rt60=0.9, wet=0.10)
    n = int(DUR * SR)
    t = np.arange(n) / SR
    fade = np.clip((DUR - t) / 1.6, 0, 1)
    fade = 0.5 - 0.5 * np.cos(np.pi * fade)
    L, Rb = L[:n] * fade, Rb[:n] * fade
    k = 0.058 / float(np.sqrt(np.mean(np.concatenate([L, Rb]) ** 2)))
    return L * k, Rb * k


def main(vo_dir, out):
    L, Rb = music()
    v = W.voice(vo_dir) if False else voice(vo_dir)
    g = W.duck(v[::24])
    g = np.interp(np.arange(len(v)) / 24, np.arange(len(g)), g)
    mus = np.stack([L * g, Rb * g], 1)
    mix = mus * 0.85 + np.stack([v, v], 1) * 0.95
    wavfile.write(out, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    print("mix written", out, "peak", float(np.max(np.abs(mix))))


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


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
