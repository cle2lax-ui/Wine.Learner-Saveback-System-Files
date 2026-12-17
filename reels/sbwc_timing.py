"""Picture and voice timing for "Santa Barbara Wine Country Explained" (92.5 s, 96 BPM: one bar = 2.5 s, 37 bars).
Scene table is fixed here; the voice lines (text, start, duration, pauses) come from sbwc_vo_plan.json, written by sbwc_vo.py after synthesis."""
import json
import os

DUR = 92.5
BAR = 2.5
# hook, intro (climate + Transverse Ranges), Santa Maria Valley / Bien Nacido, Sta. Rita Hills / Sanford, Ballard Canyon / Stolpman, Santa Ynez Valley / Brave & Maiden, Happy Canyon / Star Lane, recap
SCENES = [(0.0, 5.0), (5.0, 22.5), (22.5, 35.0), (35.0, 47.5), (47.5, 60.0), (60.0, 70.0), (70.0, 85.0), (85.0, 92.5)]
PLAN_PATH = os.environ.get("SBWC_VO_PLAN", os.path.join(os.path.dirname(os.path.abspath(__file__)), "sbwc_vo_plan.json"))
try:
    _P = json.load(open(PLAN_PATH))
except FileNotFoundError:
    _P = {}
VO_AT = {k: v["at"] for k, v in _P.items()}
VO_DUR = {k: v["dur"] for k, v in _P.items()}
VO_TEXT = {k: v["text"] for k, v in _P.items()}
VO_PAUSES = {k: v.get("pauses", []) for k, v in _P.items()}
VO_ORDER = list(_P.keys())
