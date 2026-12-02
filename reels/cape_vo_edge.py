"""South African English narration for the Cape explainer Reel, using Microsoft's free neural voices en-ZA-LukeNeural (male) and en-ZA-LeahNeural (female)
through the edge-tts package (pip install edge-tts): no account and no API key, but it needs normal internet access, which the cloud workspace does not have.
Run it on your own computer, then give the folder of WAV files to the Reel's audio step (cape_explainer_audio.py reads <id>.wav from it), or send the folder back.
It reads the same lines and start times as cape_vo.py (cape_vo_plan.json) and re-writes the plan with the new durations.
Usage: python3 cape_vo_edge.py OUTDIR [en-ZA-LukeNeural|en-ZA-LeahNeural] [rate, e.g. +0%]
"""
import asyncio
import json
import os
import subprocess
import sys

import cape_vo as V

HERE = os.path.dirname(os.path.abspath(__file__))


async def one(text, voice, rate, mp3):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(mp3)


def main(outdir, voice="en-ZA-LukeNeural", rate="+0%"):
    import numpy as np
    import soundfile as sf
    os.makedirs(outdir, exist_ok=True)
    plan, prev_end = {}, 0.0
    for lid, text, at, end in V.LINES:
        at = prev_end + V.GAP if at is None else at
        mp3, wav = f"{outdir}/{lid}.mp3", f"{outdir}/{lid}.wav"
        asyncio.run(one(text, voice, rate, mp3))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "48000", "-ac", "1", wav], check=True)
        x, sr = sf.read(wav)
        x = V.trim(np.asarray(x, np.float64), sr)
        sf.write(wav, x.astype(np.float32), sr)
        dur = len(x) / sr
        plan[lid] = dict(text=text, at=round(at, 3), dur=round(dur, 3), speed=1.0, pauses=V.pauses(x, sr))
        prev_end = at + dur
        print(f"{lid:4s} at {at:6.2f} dur {dur:5.2f} end {prev_end:6.2f}/{end:5.2f}" + ("  *** OVER: raise the rate, e.g. +8% ***" if prev_end > end else ""))
    json.dump(plan, open(os.path.join(HERE, "cape_vo_plan.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(*sys.argv[1:4])
