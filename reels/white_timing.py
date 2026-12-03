"""Picture and voice timing for the white-winemaking explainer Reel (77.5 s, 96 BPM: one bar = 2.5 s, 31 bars).
The scene table is fixed here; the voice lines (text, start, duration, pauses) come from white_vo_plan.json, written by white_vo.py."""
import json
import os

DUR = 77.5
BAR = 2.5
# hook, 1 press, 2 vessel, 3 malolactic, 4 lees, 5 oak, recap (all on bar lines)
SCENES = [(0.0, 5.0), (5.0, 17.5), (17.5, 30.0), (30.0, 45.0), (45.0, 55.0), (55.0, 67.5), (67.5, 77.5)]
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
