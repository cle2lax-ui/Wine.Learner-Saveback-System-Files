"""Voiceover for the "Santa Barbara Wine Country Explained" Reel, synthesized locally with Kokoro-82M (Apache 2.0, free, no API, no account).
Model files (github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0): kokoro-v1.0.onnx, voices-v1.0.bin.
Each line has a caption text (what the viewer reads) and a spoken text ("Sta." is said "Santa"; names given as phonemes). Lines are placed at fixed starts
inside their scene and re-synthesized slightly faster if they would run past their window.
Usage: python3 sbwc_vo.py OUTDIR [voice=af_jessica:0.7+af_bella:0.3] [lang=en-us]    writes OUTDIR/<id>.wav (48 kHz) and sbwc_vo_plan.json next to this file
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

# id, caption text, spoken text (None = same), fixed start (s) or None = right after the previous line, latest end (s)
LINES = [
    ("v0", "Santa Barbara Wine Country, explained.", None, 0.12, 2.80),
    ("a1", "Santa Barbara's climate is unusual. Here, the mountains and the coast run east to west, not north to south.", None, 2.70, 9.65),
    ("a2", "That gives the region incredible diversity in soils and temperatures. It's all thanks to the Transverse Ranges, which funnel Pacific fog and wind inland.", None, 9.80, 19.95),
    ("b1", "In the Santa Maria Valley, the fog pours in and lingers on the benchlands. That creates perfect conditions at Bien Nacido for Pinot Noir and Chardonnay, famous for their bright, classic acidity.", None, 20.50, 32.60),
    ("c1", "Head south to the Sta. Rita Hills, where it's cooler, with diatomaceous soils from ancient sea beds, and an east-west aspect open to the ocean. Great for Pinot Noir, at producers like Sanford.",
     "Head south to the Santa Rita Hills, where it's cooler, with diatomaceous soils from ancient sea beds, and an east-west aspect open to the ocean. Great for Pinot Noir, at producers like Sanford.", 32.90, 45.30),
    ("d1", "Over in Ballard Canyon, the soils are limestone and clay, and it's sheltered from the cool breezes, so it's warmer. That's why Stolpman can make world-class Syrah.", None, 45.50, 57.00),
    ("e1", "Further east, in the Santa Ynez Valley, warm, sunny days help Brave and Maiden make beautiful Cabernet Sauvignon.", None, 58.00, 67.00),
    ("f1", "And finally, way out on the eastern edge, in Happy Canyon, warm days, high altitude, and cool nights. That's how Star Lane makes exquisite Bordeaux-style wines.", None, 68.00, 78.70),
    ("f2", "From foggy Pinot to Cabernet, in just twenty-seven miles.", None, 78.90, 82.45),
    ("g1", "Over seventy grape varieties, in one corner of California. Follow for more wine, explained.", None, 82.90, 89.80),
]
GAP = 0.28
IPA = {"Purisima": "pʊɹˈisəmə", "Bien Nacido": "biˈɛn nəsˈidoʊ", "Stolpman": "stˈoʊlpmən", "Sanford": "sˈænfɚd",
       "Transverse": "tɹænzvˈɜɹs", "Cabernet": "kˌæbɚnˈeɪ", "Syrah": "sɪɹˈɑ", "Chardonnay": "ʃˌɑɹdənˈeɪ", "Ynez": "ɪnˈɛz", "Rita": "ɹˈitə", "Maria": "məɹˈiə",
       "Ballard": "bˈælɚd", "Canyon": "kˈænjən", "Santa": "sˈæntə", "diatomaceous": "dˌaɪətoʊmˈeɪʃəs", "beautiful": "bjˈuːɾəfəl".replace("ɾ","t")}


def phon(k, text, lang):
    parts = re.split(r"\b(" + "|".join(IPA) + r")\b", text)
    out = []
    for p in parts:
        if not p:
            continue
        out.append(IPA[p] if p in IPA else k.tokenizer.phonemize(p, lang).strip())
    return " ".join(out).replace(" ,", ",").replace(" .", ".").replace(" :", ":")


def trim(x, sr, thr=0.012, keep_head=0.03, keep_tail=0.12):
    a = np.abs(x)
    idx = np.where(a > thr)[0]
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(keep_head * sr)):min(len(x), idx[-1] + int(keep_tail * sr))]


def clean_tail(x, sr, frac=0.06, keep=0.09):
    """Cut trailing artifacts (a stray schwa or hiss after the last word): end at the last 10 ms frame above frac x peak rms."""
    h = int(0.01 * sr)
    r = np.array([np.sqrt(np.mean(x[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    idx = np.where(r >= frac * r.max())[0]
    return x[:min(len(x), (idx[-1] + 1) * h + int(keep * sr))]


def pauses(x, sr, min_len=0.09):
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


def main(outdir, voice="af_heart:0.55+af_bella:0.45", lang="en-us"):
    from kokoro_onnx import Kokoro
    os.makedirs(outdir, exist_ok=True)
    k = Kokoro(f"{MODELS}/kokoro-v1.0.onnx", f"{MODELS}/voices-v1.0.bin")
    if "+" in voice:
        voice = sum(float(w) * k.get_voice_style(n) for n, w in (p.split(":") for p in voice.split("+")))
    plan, prev_end = {}, 0.0
    for lid, cap, say, at, end in LINES:
        at = prev_end + GAP if at is None else max(at, prev_end + 0.15)
        ph = phon(k, say or cap, lang)
        miss = sorted({ch for ch in ph if ch != " " and ch not in k.tokenizer.vocab})
        if miss:
            print("!!! phoneme symbols missing from the model vocabulary (would be dropped):", miss, "in", lid)
        for speed in (0.97, 1.0, 1.03, 1.06, 1.09, 1.12, 1.16):
            s, sr = k.create(ph, voice=voice, speed=speed, lang=lang, is_phonemes=True)
            x = clean_tail(trim(np.asarray(s, np.float64), sr), sr).copy()
            f_n = int(0.006 * sr)
            x[:f_n] *= np.linspace(0, 1, f_n)
            f_o = int(0.09 * sr)
            x[-f_o:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, f_o)))
            if at + len(x) / sr <= end:
                break
        s48 = resample_poly(x, 2, 1)
        sf.write(f"{outdir}/{lid}.wav", s48.astype(np.float32), 48000)
        dur = len(s48) / 48000
        plan[lid] = dict(text=cap, at=round(at, 3), dur=round(dur, 3), speed=speed, phonemes=ph, pauses=pauses(s48, 48000))
        prev_end = at + dur
        flag = "" if prev_end <= end else "  *** OVER WINDOW ***"
        print(f"{lid:4s} at {at:6.2f}  dur {dur:5.2f}  end {prev_end:6.2f}/{end:5.2f}  speed {speed}{flag}", flush=True)
    json.dump(plan, open(os.path.join(HERE, "sbwc_vo_plan.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:4]))
