"""Voiceover for the white-winemaking explainer Reel, synthesized locally with Kokoro-82M (Apache 2.0, free, no API, no account).
Model files (from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0): kokoro-v1.0.onnx, voices-v1.0.bin.
Each line is synthesized on its own and placed at a fixed start inside its scene; a line that would run past its window is re-synthesized slightly faster.
Wine words (Sauvignon Blanc, bâtonnage, malolactic, malo, Chardonnay, Riesling) are given as phonemes.
Default: American English (af_heart, lang en-us).
Usage: python3 white_vo.py OUTDIR [voice=am_michael] [lang=en-us]     writes OUTDIR/<id>.wav (48 kHz) and white_vo_plan.json next to this file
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
    ("v0", "Same grape, different wine. | Five winemaker choices make the difference.", 3.20, 7.40),
    ("p1", "First, | the press. | Whole bunches, or destem and crush?", 7.60, 11.50),
    ("p2", "Whole bunches press gently: low tannin, little oxygen.", 11.75, 15.80),
    ("p3", "Crushed: free-run juice, then press juice, with more body and tannin.", 16.00, 19.80),
    ("f1", "Second, | the vessel. | Cool steel, or barrel?", 20.25, 23.85),
    ("f2", "Cool steel, about fifteen degrees Celsius, keeps Sauvignon Blanc's fresh fruit.", 24.05, 28.45),
    ("f3", "Barrels add body and texture, and weave the oak in.", 28.70, 32.40),
    ("m1", "Third, | malolactic fermentation: | MLF. Yes, or no?", 32.70, 37.20),
    ("m2", "Bacteria turn sharp malic acid into soft lactic acid.", 37.40, 41.50),
    ("m3", "To encourage it: warmth, and added bacteria.", 41.50, 44.50),
    ("m4", "To block it: sulfur dioxide, cold, filtering.", 44.50, 47.45),
    ("l1", "Fourth, | the lees: spent yeast. | Keep them, or not?", 47.70, 51.15),
    ("l2", "Lees add body and a bready note. Stirring, bâtonnage, adds more.", 51.35, 54.85),
    ("l3", "Skip them for crisp, clean fruit.", 55.00, 57.40),
    ("o1", "Fifth, | oak. | New, || old, || or none?", 57.70, 62.25),
    ("o2", "New oak adds vanilla and clove. Old barrels add texture.", 62.40, 66.25),
    ("o3", "Staves and chips are the budget shortcut.", 66.45, 69.90),
    ("r1", "One way: lean, fresh, aromatic. | The other: rich, creamy, textured.", 70.20, 74.70),
    ("r2", "Plus skin contact, yeast, and solids.", 74.90, 77.55),
    ("r3", "Follow for more! | Cheers!", 77.80, 79.90),
]
GAP = 0.28
PAUSE = 0.30                                   # a breath after each number and each headline ("|" in the text)
IPA = {"Sauvignon Blanc": "sˌoʊvɪnjˈɔn blˈɑŋk", "bâtonnage": "bɑtənˈɑʒ", "malolactic": "mˌæloʊlˈæktɪk", "MLF": "ˌɛm ˌɛl ˈɛf", "M L F": "ˌɛm ˌɛl ˈɛf",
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


def main(outdir, voice="am_michael", lang="en-us"):
    from kokoro_onnx import Kokoro
    os.makedirs(outdir, exist_ok=True)
    k = Kokoro(f"{MODELS}/kokoro-v1.0.onnx", f"{MODELS}/voices-v1.0.bin")
    plan, prev_end = {}, 0.0
    for lid, text, at, end in LINES:
        at = prev_end + GAP if at is None else max(at, prev_end + 0.15)
        raw = text.split("|")
        clean = " ".join(x.strip() for x in raw if x.strip())
        phs = [phon(k, seg.strip(), lang) if seg.strip() else "" for seg in raw]
        ph = " | ".join(phs)
        for speed in (1.0, 1.04, 1.08, 1.12, 1.16, 1.20):
            parts, segs, pos = [], [], 0.0
            for q, seg in zip(phs, raw):
                if q:
                    s, sr = k.create(q, voice=voice, speed=speed, lang=lang, is_phonemes=True)
                    x = trim(np.asarray(s, np.float64), sr)
                    segs.append(dict(text=seg.strip(), start=round(pos, 3), dur=round(len(x) / sr, 3)))
                    parts.append(x)
                    pos += len(x) / sr
                parts.append(np.zeros(int(PAUSE * sr)))                   # every "|" is one more breath, so "||" is a longer one
                pos += PAUSE
            s = np.concatenate(parts[:-1])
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
