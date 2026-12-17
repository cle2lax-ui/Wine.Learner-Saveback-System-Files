"""Picture and voice timing for "Santa Barbara Wine Country Explained" (90 s, 96 BPM).
Scene table is fixed here; the voice lines (text, start, duration, pauses) come from sbwc_vo_plan.json, written by sbwc_vo.py after synthesis."""
import json
import os

DUR = 90.0
BAR = 2.5
# hook, intro (climate + Transverse Ranges), Santa Maria Valley / Bien Nacido, Sta. Rita Hills / Sanford, Ballard Canyon / Stolpman, Santa Ynez Valley / Brave & Maiden, Happy Canyon / Star Lane, recap
SCENES = [(0.0, 2.5), (2.5, 20.0), (20.0, 32.5), (32.5, 45.0), (45.0, 57.5), (57.5, 67.5), (67.5, 82.5), (82.5, 90.0)]
OFF = 2.5   # scene functions keep their original (5.0-based) clocks: scene time = global time + OFF for every scene after the hook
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
