"""Voiceover for the Cape explainer Reel, synthesized locally with Kokoro-82M (Apache 2.0, free, no API, no account).
Model files (from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0): kokoro-v1.0.onnx, voices-v1.0.bin.
Each line is synthesized on its own and placed at a fixed start inside its scene; a line that would run past its window is re-synthesized slightly faster.
Place names are given as phonemes (the default reads Benguela as 'Benla' and Agulhas as 'Agoolhaz'; the Afrikaans names are spelled out in IPA).
Default: American English (af_heart, lang en-us). There is no South African English voice in Kokoro; British English (bf_emma, lang en-gb) is the nearest.
For a true South African voice use cape_vo_edge.py (Microsoft's free en-ZA neural voices through the edge-tts package; it needs internet access that the cloud workspace lacks).
Usage: python3 cape_vo.py OUTDIR [voice=af_heart] [lang=en-us]     writes OUTDIR/<id>.wav (48 kHz) and cape_vo_plan.json next to this file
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
    ("v0", "South Africa's wine country. Three forces shape its many climates.", 0.20, 4.85),
    ("v1a", "First, the cold Benguela Current flows north from Antarctica, and meets the warm Agulhas.", 5.10, 10.70),
    ("v1b", "Warm, moist air over cold water brings morning fog, and a strong south-easterly wind: the Cape Doctor.", 10.75, 17.40),
    ("v2a", "Second, False Bay.", 17.75, 19.25),
    ("v2b", "Constantia sits just ten kilometers from the bay, and its cooling winds reach Stellenbosch too.", 19.30, 27.30),
    ("v3a", "Third, the mountains that follow the coast.", 27.75, 30.15),
    ("v3b", "They shelter the north from the sea. Constantia gets a thousand millimeters of rain. Swartland, four hundred.", 30.20, 37.30),
    ("wa1", "Now Walker Bay, right on the coast, near Hermanus.", 37.70, 41.45),
    ("wa2", "Cooling ocean breezes slow ripening and preserve acidity, so Pinot Noir and Chardonnay thrive in Hemel-en-Aarde.", 40.95, 48.30),
    ("wb0", "So the styles differ.", 48.55, 50.20),
    ("wb1", "Stellenbosch is warm: Cabernet, and blends.", None, 54.0),
    ("wb2", "Constantia is windy and humid: Sauvignon Blanc, but no Pinot Noir.", None, 58.4),
    ("wb3", "Walker Bay's ocean air gives fresher, brighter Pinot Noir and Chardonnay.", None, 62.3),
    ("v4a", "A cold current, a cool bay, mountain walls: one coast, many styles.", 62.70, 67.35),
    ("v4b", "Follow for the full Field Guide.", 67.70, 69.70),
]
GAP = 0.28
IPA = {"Benguela": "bɛŋɡwˈɛlə", "Agulhas": "əɡˈʌləs", "Constantia": "kənstˈænʃə", "Stellenbosch": "stˈɛlənbɒs", "Swartland": "swˈɑːtlænd",
       "Hermanus": "həmˈɑːnəs", "Hemel-en-Aarde": "hˈiəməl ɛn ˈɑːdə"}
IPA_US = dict(IPA, Stellenbosch="stˈɛlənbɑs", Swartland="swˈɔɹtlænd", Hermanus="hɝmˈɑnəs", **{"Hemel-en-Aarde": "hˈiməl ɛn ˈɑɹdə"})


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
        ph = phon(k, text, lang)
        for speed in (1.0, 1.04, 1.08, 1.12, 1.16, 1.20):
            s, sr = k.create(ph, voice=voice, speed=speed, lang=lang, is_phonemes=True)
            s = trim(np.asarray(s, np.float64), sr)
            if at + len(s) / sr <= end:
                break
        s48 = resample_poly(s, 2, 1)
        sf.write(f"{outdir}/{lid}.wav", s48.astype(np.float32), 48000)
        dur = len(s48) / 48000
        plan[lid] = dict(text=text, at=round(at, 3), dur=round(dur, 3), speed=speed, phonemes=ph, pauses=pauses(s48, 48000))
        prev_end = at + dur
        flag = "" if prev_end <= end else "  *** OVER WINDOW ***"
        print(f"{lid:4s} at {at:6.2f}  dur {dur:5.2f}  end {prev_end:6.2f}/{end:5.2f}  speed {speed}{flag}")
    json.dump(plan, open(os.path.join(HERE, "cape_vo_plan.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:4]))
