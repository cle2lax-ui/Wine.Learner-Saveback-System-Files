"""Geometry for the Santa Barbara explainer, from open data only (nothing freehand):
  Appellation boundaries: UC Davis AVA Project (CC0), data/geo/santa_barbara_wine.json
  Coastline, Channel Islands, county outline: Natural Earth 10 m (public domain)
Rings are numpy arrays of (lon, lat). Mercator helpers match the Cape explainer's camera."""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "..", "data", "geo", "santa_barbara_wine.json")
_D = None


def merc(lat):
    lat = np.asarray(lat, np.float64)
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def miles(a, b):
    R = 3958.8
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dp, dl = la2 - la1, math.radians(b[0] - a[0])
    h = math.sin(dp / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def load():
    global _D
    if _D is None:
        raw = json.load(open(PATH))
        conv = lambda polys: [[np.array(r, np.float64) for r in p] for p in polys]
        _D = dict(land=conv(raw["land"]), county=conv(raw["county"]),
                  avas={k: dict(polys=conv(v["polys"]), created=v.get("created")) for k, v in raw["avas"].items()})
        for v in _D["avas"].values():
            allp = np.concatenate([p[0] for p in v["polys"]])
            v["bbox"] = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())
            v["centroid"] = tuple(allp.mean(0))
    return _D


# Towns (public record coordinates, for dots only)
TOWNS = {"Santa Maria": (-120.4357, 34.9530), "Lompoc": (-120.4579, 34.6391), "Buellton": (-120.1926, 34.6142), "Los Olivos": (-120.1140, 34.6683),
         "Santa Barbara": (-119.6982, 34.4208)}
