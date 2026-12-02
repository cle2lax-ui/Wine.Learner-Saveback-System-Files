"""Picture and voice timing for the Cape explainer Reel (70 s, 96 BPM: one bar = 2.5 s, 28 bars).
The scene table is fixed here. The voice lines (text, start, duration, pauses) come from cape_vo_plan.json, written by cape_vo.py after it
synthesizes the narration, so the picture, the captions and the audio mix all key to the real length of each line."""
import json
import os

DUR = 70.0
BAR = 2.5
# scene starts/ends, all on bar lines: hook, currents, bay, mountains, Walker Bay, recap
SCENES = [(0.0, 5.0), (5.0, 17.5), (17.5, 27.5), (27.5, 37.5), (37.5, 62.5), (62.5, 70.0)]
PLAN_PATH = os.environ.get("CAPE_VO_PLAN", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cape_vo_plan.json"))

try:
    _P = json.load(open(PLAN_PATH))
except FileNotFoundError:                      # the plan is written by cape_vo.py; the picture can still be previewed without it
    _P = {}
VO_AT = {k: v["at"] for k, v in _P.items()}
VO_DUR = {k: v["dur"] for k, v in _P.items()}
VO_TEXT = {k: v["text"] for k, v in _P.items()}
VO_PAUSES = {k: v.get("pauses", []) for k, v in _P.items()}
VO_ORDER = list(_P.keys())
