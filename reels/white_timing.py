"""Picture and voice timing for the white-winemaking explainer Reel (87.5 s, 96 BPM: one bar = 2.5 s, 35 bars).
The scene table is fixed here; the voice lines (text, start, duration, pauses) come from white_vo_plan.json, written by white_vo.py."""
import json
import os

DUR = 87.5
BAR = 2.5
# logo + wipe + cover, 1 press, 2 vessel, 3 malolactic, 4 lees, 5 oak, recap (all on bar lines)
SCENES = [(0.0, 7.5), (7.5, 22.5), (22.5, 35.0), (35.0, 52.5), (52.5, 65.0), (65.0, 77.5), (77.5, 87.5)]
PLAN_PATH = os.environ.get("WHITE_VO_PLAN", os.path.join(os.path.dirname(os.path.abspath(__file__)), "white_vo_plan.json"))
try:
    _P = json.load(open(PLAN_PATH))
except FileNotFoundError:
    _P = {}
VO_AT = {k: v["at"] for k, v in _P.items()}
VO_DUR = {k: v["dur"] for k, v in _P.items()}
VO_TEXT = {k: v["text"] for k, v in _P.items()}
VO_PAUSES = {k: v.get("pauses", []) for k, v in _P.items()}
VO_ORDER = list(_P.keys())
VO_SEGS = {k: v.get("segs", []) for k, v in _P.items()}
