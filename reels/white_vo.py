"""Voiceover for the white-winemaking explainer Reel, synthesized locally with Kokoro-82M (Apache 2.0, free, no API, no account).
Model files (from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0): kokoro-v1.0.onnx, voices-v1.0.bin.
Each line is synthesized on its own and placed at a fixed start inside its scene; a line that would run past its window is re-synthesized slightly faster.
Wine words (Sauvignon Blanc, bâtonnage, malolactic, malo, Chardonnay, Riesling) are given as phonemes.
Default: American English (af_heart, lang en-us).
Usage: python3 white_vo.py OUTDIR [voice=af_nova+af_heart] [lang=en-us]     writes OUTDIR/<id>.wav (48 kHz) and white_vo_plan.json next to this file
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

MODELS = os.environ.get("KOKORO_DIR", "/home/claude/reel45/models")
HERE = os.path.dirname(os.path.abspath(__file__))

# id, text, fixed start (s) or None = right after the previous line, latest end (s)
LINES = [
    ("v0", "Same grape, different wine. | Five choices make the difference.", 3.20, 7.40),
    ("p1", "First, the press. | Whole bunches, or destem and crush?", 7.70, 22.40),
    ("p2", "Whole bunches press gently: fewer phenols, little oxygen.", None, 22.40),
    ("p3", "Crushing adds skin contact: more phenols, more aromatic intensity.", None, 22.40),
    ("f1", "Second, the vessel. | Cool steel, or barrel?", 22.70, 34.90),
    ("f2", "Cool steel, about fifteen degrees Celsius, keeps fresh fruit.", None, 34.90),
    ("f3", "Barrels add body and texture, and weave the oak in.", None, 34.90),
    ("m1", "Third, malolactic fermentation, MLF. | Yes, or no?", 35.20, 52.40),
    ("m2", "Bacteria turn sharp malic acid into soft lactic acid.", None, 52.40),
    ("m3", "Encourage it with warmth and bacteria.", None, 52.40),
    ("m4", "Block it with sulfur dioxide, cold, and filtering.", None, 52.40),
    ("l1", "Fourth, the lees: | spent yeast. | Keep them, or not?", 52.70, 64.90),
    ("l2", "Lees add body and a bready note. Stirring, bâtonnage, adds more.", None, 64.90),
    ("l3", "Skip them for crisp, clean fruit.", None, 64.90),
    ("o1", "Fifth, oak. | New, || old, || or none?", 65.20, 77.40),
    ("o2", "New oak adds vanilla and clove. Old barrels add texture.", None, 77.40),
    ("o3", "Staves and chips are the budget shortcut.", None, 77.40),
    ("r1", "One way: lean, fresh, aromatic. The other: rich, creamy, textured.", 77.55, 87.40),
    ("r2", "Plus skin contact, yeast, solids.", None, 87.40),
    ("r3", "Follow for more! | Cheers!", None, 87.40),
]
GAP = 0.40
PAUSE = 0.30                                   # a breath after each number and each headline ("|" in the text)
IPA = {"lees": "lˈiːz", "Lees": "lˈiːz", "phenols": "fˈinɑlz", "Sauvignon Blanc": "sˌoʊvɪnjˈɔn blˈɑŋk", "bâtonnage": "bɑtənˈɑʒ", "malolactic": "mˌæloʊlˈæktɪk", "MLF": "ˌɛm ˌɛl ˈɛf", "M L F": "ˌɛm ˌɛl ˈɛf",
       "Chardonnay": "ʃˌɑɹdənˈeɪ", "Riesling": "ɹˈiːslɪŋ", "Celsius": "sˈɛlsiəs"}
IPA_US = IPA


def phon(k, text, lang):
    ipa = IPA_US if lang == "en-us" else IPA
    parts = re.split(r"(" + "|".join(ipa) + r")", text)
    out = []
    for p in parts:
        if not p:
            continue
        out.append(ipa[p] if p in ipa else k.tokenizer.phonemize(p, lang).strip())
    return " ".join(out).replace(" ,", ",").replace(" .", ".").replace(" :", ":")


def trim(x, sr, thr=0.012, keep_head=0.03, keep_tail=0.12):
    a = np.abs(x)
    idx = np.where(a > thr)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(keep_head * sr)):min(len(x), idx[-1] + int(keep_tail * sr))]


def clean_tail(x, sr, frac=0.10, keep=0.03):
    """Cut trailing artifacts (a stray schwa or hiss after the last word): end at the last 10 ms frame above frac x peak rms."""
    h = int(0.01 * sr)
    r = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    idx = np.where(r >= frac * r.max())[0]
    return x[:min(len(x), (idx[-1] + 1) * h + int(keep * sr))]


TAIL_CLEAN = {"o1": 0.25, "r3": "dip"}


def cut_at_dip(x, sr, frac=0.15, keep=0.012):
    """End the clip at the first dip below frac x peak rms after the loudest point (before a stray schwa)."""
    h = int(0.01 * sr)
    r = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    p = int(np.argmax(r))
    j = p + int(np.argmax(r[p:] < frac * r.max()))
    return x[:(j + 1) * h + int(keep * sr)]


def pauses(x, sr, min_len=0.09):
    """Silent gaps inside the clip (centre, length) in seconds: the captions snap their breaks to these."""
    env = np.convolve(np.abs(x), np.ones(int(0.02 * sr)) / int(0.02 * sr), "same")
    quiet = env < 0.035 * env.max()
    out, i, n = [], 0, len(x)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) / sr >= min_len and i > 0.15 * sr and j < n - 0.15 * sr:
                out.append((round((i + j) / 2 / sr, 3), round((j - i) / sr, 3)))
            i = j
        else:
            i += 1
    return out


def main(outdir, voice="af_nova+af_heart", lang="en-us"):
    from kokoro_onnx import Kokoro
    os.makedirs(outdir, exist_ok=True)
    k = Kokoro(f"{MODELS}/kokoro-v1.0.onnx", f"{MODELS}/voices-v1.0.bin")
    if "+" in voice:                                                    # an equal blend of two voices: alto warmth from the first, friendliness and lift from the second
        va, vb = voice.split("+")
        voice = 0.5 * k.get_voice_style(va) + 0.5 * k.get_voice_style(vb)
    plan, prev_end = {}, 0.0
    for lid, text, at, end in LINES:
        at = prev_end + GAP if at is None else max(at, prev_end + 0.15)
        raw = text.split("|")
        clean = " ".join(x.strip() for x in raw if x.strip())
        # whole phrase in one pass so the intonation runs naturally across "First, the press." etc.
        ph = phon(k, clean, lang)
        # Segments (split at "|") are spoken separately and joined with a breath: 0.3 s per "|", 0.1 s more for each extra "|".
        # Number + headline ("Second, the vessel.") stay in one segment, so the intonation runs on naturally; segments start and end on a faded edge.
        pieces = []
        for seg in raw:
            if seg.strip():
                pieces.append([seg.strip(), 0])
            elif pieces:
                pieces[-1][1] += 1
        phs = [phon(k, p[0], lang) for p in pieces]
        ph = " | ".join(phs)
        fade = 0.006
        for speed in (0.95, 1.0, 1.03, 1.06, 1.10):
            parts, segs, pos = [], [], 0.0
            for n_i, (p, q) in enumerate(zip(pieces, phs)):
                s, sr = k.create(q, voice=voice, speed=speed, lang=lang, is_phonemes=True)
                x = trim(np.asarray(s, np.float64), sr).copy()
                if lid in TAIL_CLEAN and n_i == len(pieces) - 1:
                    x = (cut_at_dip(x, sr) if TAIL_CLEAN[lid] == "dip" else clean_tail(x, sr, TAIL_CLEAN[lid])).copy()
                f_n = int(fade * sr)
                x[:f_n] *= np.linspace(0, 1, f_n)
                x[-f_n:] *= np.linspace(1, 0, f_n)
                segs.append(dict(text=p[0], start=round(pos, 3), dur=round(len(x) / sr, 3)))
                parts.append(x)
                pos += len(x) / sr
                if n_i < len(pieces) - 1:
                    gap = PAUSE + p[1] * PAUSE / 3.0
                    parts.append(np.zeros(int(gap * sr)))
                    pos += gap
            s = np.concatenate(parts)
            if at + len(s) / sr <= end:
                break
        s48 = resample_poly(s, 2, 1)
        sf.write(f"{outdir}/{lid}.wav", s48.astype(np.float32), 48000)
        dur = len(s48) / 48000
        plan[lid] = dict(text=clean, at=round(at, 3), dur=round(dur, 3), speed=speed, phonemes=ph, pauses=pauses(s48, 48000), segs=segs)
        prev_end = at + dur
        flag = "" if prev_end <= end else "  *** OVER WINDOW ***"
        print(f"{lid:4s} at {at:6.2f}  dur {dur:5.2f}  end {prev_end:6.2f}/{end:5.2f}  speed {speed}{flag}")
    json.dump(plan, open(os.path.join(HERE, "white_vo_plan.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:4]))
