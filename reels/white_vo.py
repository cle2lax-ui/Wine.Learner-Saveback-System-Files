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
    ("p1", "First, | the press. | Whole bunches, or destem and crush?", 7.70, 22.40),
    ("p2", "Whole bunches press gently: fewer phenols, little oxygen.", None, 22.40),
    ("p3", "Crushing adds skin contact: more phenols, more aromatic intensity.", None, 22.40),
    ("f1", "Second, | the vessel. | Cool steel, or barrel?", 22.70, 34.90),
    ("f2", "Cool steel, about fifteen degrees Celsius, keeps fresh fruit.", None, 34.90),
    ("f3", "Barrels add body and texture, and weave the oak in.", None, 34.90),
    ("m1", "Third, | malolactic fermentation, MLF. | Yes, or no?", 35.20, 52.40),
    ("m2", "Bacteria turn sharp malic acid into soft lactic acid.", None, 52.40),
    ("m3", "Encourage it with warmth and bacteria.", None, 52.40),
    ("m4", "Block it with sulfur dioxide, cold, and filtering.", None, 52.40),
    ("l1", "Fourth, | the lees: spent yeast. | Keep them, or not?", 52.70, 64.90),
    ("l2", "Lees add body and a bready note. Stirring, bâtonnage, adds more.", None, 64.90),
    ("l3", "Skip them for crisp, clean fruit.", None, 64.90),
    ("o1", "Fifth, | oak. | New, || old, || or none?", 65.20, 77.40),
    ("o2", "New oak adds vanilla and clove. Old barrels add texture.", None, 77.40),
    ("o3", "Staves and chips are the budget shortcut.", None, 77.40),
    ("r1", "One way: lean, fresh, aromatic. | The other: rich, creamy, textured.", 77.55, 87.40),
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
        # breath after each "|": (character fraction where it falls, target silence in s); an extra "|" lengthens it to 0.4 s
        pieces, extra = [], 0
        for seg in raw:
            if seg.strip():
                pieces.append([seg.strip(), 0])
            elif pieces:
                pieces[-1][1] += 1
        weights = [len(phon(k, p[0], lang)) for p in pieces]
        marks, acc = [], 0
        for p, w in zip(pieces[:-1], weights[:-1]):
            acc += w
            marks.append((acc / float(sum(weights)), PAUSE + p[1] * PAUSE / 3.0))
        for speed in (0.95, 1.0, 1.03, 1.06, 1.10):
            s, sr = k.create(ph, voice=voice, speed=speed, lang=lang, is_phonemes=True)
            x = trim(np.asarray(s, np.float64), sr)
            sil = pauses(x, sr, min_len=0.05)
            used, ins = set(), []
            for frac, target in marks:
                cand = [(abs(c / (len(x) / sr) - frac), i) for i, (c, l) in enumerate(sil) if i not in used]
                cand = [c for c in cand if c[0] < 0.14]
                if cand:
                    _, i = min(cand)
                    used.add(i)
                    c, l = sil[i]
                    ins.append((int(c * sr), max(0.0, target - l)))
                else:                                                      # no silence there: cut at the quietest spot near the mark
                    c0 = int(frac * len(x)); w0 = int(0.08 * sr)
                    seg_ = np.abs(x[c0 - w0:c0 + w0]); c1 = c0 - w0 + int(np.argmin(np.convolve(seg_, np.ones(240) / 240, "same")))
                    ins.append((c1, target))
            ins.sort()
            parts, last, segs, t_prev = [], 0, [], 0.0
            out_len = 0.0
            for (i0, add) in ins:
                parts.append(x[last:i0]); parts.append(np.zeros(int(add * sr)))
                seg_dur = (i0 - last) / sr
                segs.append((t_prev, seg_dur))
                out_len += seg_dur + add
                t_prev = out_len
                last = i0
            parts.append(x[last:])
            segs.append((t_prev, (len(x) - last) / sr))
            s = np.concatenate(parts)
            segs = [dict(text=p[0], start=round(st, 3), dur=round(du, 3)) for p, (st, du) in zip(pieces, segs)]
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
