"""Voiceover for the white-winemaking explainer Reel, synthesized locally with Kokoro-82M (Apache 2.0, free, no API, no account).
Model files (from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0): kokoro-v1.0.onnx, voices-v1.0.bin.
Each line is synthesized on its own and placed at a fixed start inside its scene; a line that would run past its window is re-synthesized slightly faster.
Wine words (Sauvignon Blanc, bâtonnage, malolactic, malo, Chardonnay, Riesling) are given as phonemes.
Default: American English (af_heart, lang en-us).
Usage: python3 white_vo.py OUTDIR [voice=af_heart] [lang=en-us]     writes OUTDIR/<id>.wav (48 kHz) and white_vo_plan.json next to this file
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
    ("v0", "Same grape, different wine. | Five winemaker choices make the difference.", 0.20, 4.85),
    ("p1", "First, | the press. | Whole bunches, or destem and crush?", 5.10, 9.00),
    ("p2", "Whole bunches press gently: low tannin, little oxygen.", 9.25, 13.30),
    ("p3", "Crushed: free-run juice, then press juice, with more body and tannin.", 13.50, 17.30),
    ("f1", "Second, | the vessel. | Cool steel, or barrel?", 17.75, 21.35),
    ("f2", "Cool steel, about fifteen degrees Celsius, keeps Sauvignon Blanc's fresh fruit.", 21.55, 25.95),
    ("f3", "Barrels add body and texture, and weave the oak in.", 26.20, 29.90),
    ("m1", "Third, | malolactic conversion. | Yes, or no?", 30.20, 33.65),
    ("m2", "Malo softens acidity, turning malic acid into creamy lactic.", 33.80, 37.40),
    ("m3", "Riesling: no. Chardonnay: often yes.", 37.50, 39.90),
    ("l1", "Fourth, | the lees: spent yeast. | Keep them, or not?", 40.20, 43.65),
    ("l2", "Lees add body and a bready note. Stirring, bâtonnage, adds more.", 43.85, 47.35),
    ("l3", "Skip them for crisp, clean fruit.", 47.50, 49.90),
    ("o1", "Fifth, | oak. | New, old, or none?", 50.20, 53.05),
    ("o2", "New oak adds vanilla and clove. Old barrels add texture.", 53.15, 57.10),
    ("o3", "Staves and chips are the budget shortcut.", 57.30, 59.90),
    ("r1", "One way: lean, fresh, aromatic. | The other: rich, creamy, textured.", 60.20, 64.70),
    ("r2", "Plus skin contact, yeast, and solids.", 64.90, 67.55),
    ("r3", "Follow for The Field Guide.", 67.80, 69.80),
]
GAP = 0.28
PAUSE = 0.30                                   # a breath after each number and each headline ("|" in the text)
IPA = {"Sauvignon Blanc": "sˌoʊvɪnjˈɔn blˈɑŋk", "bâtonnage": "bɑtənˈɑʒ", "malolactic": "mˌæloʊlˈæktɪk", "Malo": "mˈɑloʊ",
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


def main(outdir, voice="af_heart", lang="en-us"):
    from kokoro_onnx import Kokoro
    os.makedirs(outdir, exist_ok=True)
    k = Kokoro(f"{MODELS}/kokoro-v1.0.onnx", f"{MODELS}/voices-v1.0.bin")
    plan, prev_end = {}, 0.0
    for lid, text, at, end in LINES:
        at = prev_end + GAP if at is None else at
        clean = " ".join(x.strip() for x in text.split("|"))
        phs = [phon(k, seg.strip(), lang) for seg in text.split("|")]
        ph = " | ".join(phs)
        for speed in (1.0, 1.04, 1.08, 1.12, 1.16, 1.20):
            parts = []
            for q in phs:
                s, sr = k.create(q, voice=voice, speed=speed, lang=lang, is_phonemes=True)
                parts += [trim(np.asarray(s, np.float64), sr), np.zeros(int(PAUSE * sr))]
            s = np.concatenate(parts[:-1])
            if at + len(s) / sr <= end:
                break
        s48 = resample_poly(s, 2, 1)
        sf.write(f"{outdir}/{lid}.wav", s48.astype(np.float32), 48000)
        dur = len(s48) / 48000
        plan[lid] = dict(text=clean, at=round(at, 3), dur=round(dur, 3), speed=speed, phonemes=ph, pauses=pauses(s48, 48000))
        prev_end = at + dur
        flag = "" if prev_end <= end else "  *** OVER WINDOW ***"
        print(f"{lid:4s} at {at:6.2f}  dur {dur:5.2f}  end {prev_end:6.2f}/{end:5.2f}  speed {speed}{flag}")
    json.dump(plan, open(os.path.join(HERE, "white_vo_plan.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:4]))
