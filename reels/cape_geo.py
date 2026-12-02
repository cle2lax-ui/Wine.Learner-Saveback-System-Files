"""Geometry for the Cape explainer Reel (Benguela / False Bay / coast mountains).
Land and ocean-depth contours: Natural Earth 10 m (public domain), nvkelso/natural-earth-vector on GitHub.
Wine of Origin districts and wards: data/geo/za_wo_winelands.geojson (Wine and Spirit Board / SAWIS, VinPro layer, via Tolar-dio/wine-world; no stated licence, credited on screen).
Everything is clipped to the window lon 5..40, lat -48..-12 and cached as plain numpy rings (so a frame draws with cv2.fillPoly only).
"""
import json
import math
import os
import pickle

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = f"{HERE}/../data/geo"
SRC = os.environ.get("CAPE_SRC", "/home/claude/reel45/src")
CACHE = os.environ.get("CAPE_CACHE", "/home/claude/reel45/geo_cache.pkl")


def merc(lat):
    """Mercator y in degrees-equivalent (so that px = ppd * (merc(lat0) - merc(lat)) matches px per degree of longitude)."""
    lat = np.clip(np.asarray(lat, np.float64), -85, 85)
    return np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))


def _rings_of(geom, simplify):
    from shapely.geometry import Polygon
    out = []
    polys = [geom] if geom.geom_type == "Polygon" else [g for g in getattr(geom, "geoms", []) if g.geom_type == "Polygon"]
    for p in polys:
        if p.is_empty:
            continue
        p = p.simplify(simplify, preserve_topology=True) if simplify else p
        if p.is_empty:
            continue
        rs = [np.asarray(p.exterior.coords, np.float64)] + [np.asarray(r.coords, np.float64) for r in p.interiors]
        out.append(rs)
    return out


def build():
    from shapely.geometry import shape, box
    win = box(5, -48, 40, -12)
    data = {}
    for key, fn, simp in (("land", "ne_10m_land", 0.0), ("b200", "ne_10m_bathymetry_K_200", 0.01), ("b1000", "ne_10m_bathymetry_J_1000", 0.02)):
        g = json.load(open(f"{SRC}/{fn}.geojson"))
        polys = []
        for f in g["features"]:
            s = shape(f["geometry"]).buffer(0)
            c = s.intersection(win)
            if not c.is_empty:
                polys += _rings_of(c, simp)
        data[key] = polys
    w = json.load(open(f"{GEO}/za_wo_winelands.geojson"))
    wards = {}
    for f in w["features"]:
        polys = []
        for poly in f["polys"]:
            polys.append([np.asarray(r, np.float64) for r in poly])
        wards[f["name"]] = dict(level=f["level"], parent=f["parent"], region=f["region"], polys=polys)
    data["wards"] = wards
    pickle.dump(data, open(CACHE, "wb"))
    return data


_D = None


def load():
    global _D
    if _D is None:
        _D = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else build()
    return _D


def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0088
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dl = np.radians(np.asarray(lon2) - lon1)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


if __name__ == "__main__":
    d = load()
    print({k: len(v) for k, v in d.items() if k != "wards"}, "wards", len(d["wards"]))
    # Constantia to False Bay: nearest shoreline vertex on the bay's northern/western shore
    land = [r for poly in d["land"] for r in poly[:1]]
    pts = np.vstack([r for r in land])
    fb = pts[(pts[:, 0] > 18.38) & (pts[:, 0] < 18.9) & (pts[:, 1] < -33.98) & (pts[:, 1] > -34.4)]
    print("False Bay shore vertices", len(fb))
    con = np.vstack(d["wards"]["Constantia"]["polys"][0])
    cen = con.mean(0)
    dm = [haversine_km(cx, cy, fb[:, 0], fb[:, 1]).min() for cx, cy in con]
    print("Constantia centroid", cen, "centroid->False Bay shore km", float(haversine_km(cen[0], cen[1], fb[:, 0], fb[:, 1]).min()), "ward nearest edge km", float(min(dm)), "ward farthest vertex km", float(max(dm)))
