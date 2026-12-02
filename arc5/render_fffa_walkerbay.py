"""FFFA -- Five Fascinating Facts About Walker Bay. Arc 5 (South Africa), entry 2. Fixed 6-page format (cover + five facts, fifth with closing=True).

SOURCE: WSET D3 ch.30 (South Africa), pp. 520-521, Walker Bay district and the Hemel-en-Aarde wards. D3 wins over the WOSA course and the CSW guide
(the CSW guide calls a ward "Stanford Hills"; D3 and the official list say Stanford Foothills; neither name is printed on a slide).

FACTS (D3 p.521 unless marked; the copy keeps D3's own hedges)
  1  The ocean cools the vines.  "Cooling ocean breezes lower temperatures, slow down ripening and preserve acidity in the grapes." Mesoclimate "cool maritime,
     Mediterranean, with warm summers".
  2  One Burgundy lover began it, in 1975.  "This area first came to prominence from 1975 when Burgundy-loving Tim Hamilton-Russell planted Chardonnay and Pinot Noir
     in the Hemel-en-Aarde Valley ... Other producers followed Hamilton-Russell's lead from 1989."
  3  Clay reaches 55%.  "Clay can reach up to 55 per cent in the soil in parts of Hemel-en-Aarde which improves the water-holding capacity of the soil. Cover crops are
     often used to reduce water evaporation." The copy keeps "parts of".
  4  Rain falls all year, and the mountains trap clouds.  "Annual rainfall is around 800 mm, falling throughout the year." (district); "The nearby Babylonstoren Mountains
     act as a cloud trap, collecting moisture and providing regular shade." (Hemel-en-Aarde wards) -- the copy says "nearby mountains" and does not give 800 mm to the valley.
  5  Three wards, three climates.  Hemel-en-Aarde Valley: lowest, closest to the Atlantic, the original planting area. Upper: slightly higher. Ridge: smallest, coldest,
     highest, vineyards approaching 400 m, facing south and east. The valley wards mostly face north and west "to ensure full ripening".

LEFT OUT: the other four wards (Bot River, Sunday's Glen, Springfontein Rim, Stanford Foothills), the 14% abv Pinot Noir, producers beyond one mention in the caption.

PHOTOS (Wikimedia Commons; no place is claimed beyond what each file shows)
  cover  Hemel-en-Aarde Valley aerial, Amada44 (PD): portrait crop (photos/wb_hemel_cover.jpg), graded floor in build step if needed.
  1  Woman holding a glass of red by the stem in dappled sun (Pierre Herman, Unsplash; free under the Unsplash License)
  2  Ripe dark grapes (Ian Schneider / Unsplash, CC0)
  3  Hemel-en-Aarde Valley aerial, zoomed on the vineyard blocks (Amada44, PD)
  4  A walker on the Hermanus cliff path, mountains under cloud (Kevin Stroup, CC BY 3.0)
  5  Hermanus and Walker Bay from the hill above (Amada44, PD)
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "formats"))
os.environ.setdefault("AMERICAN_ENGLISH", "1")

import core                                    # noqa: E402
from core import legible                       # noqa: E402
from fff_facts import fff_cover, fff_fact      # noqa: E402
from tokens import FFFA_ACCENT, INK            # noqa: E402

NUMERAL_BLUE = legible(FFFA_ACCENT, INK, 3.3)
OUT = "/home/claude/out_fffa_walkerbay"
os.makedirs(OUT, exist_ok=True)
TOTAL = 6

CRED_AMADA = "Amada44 / Wikimedia Commons (CC0)"
CRED_LUMO = "lumoplank / Wikimedia Commons (CC0)"
CRED_STROUP = "Kevin Stroup / Wikimedia Commons (CC BY 3.0)"
CRED_FARUK = "Pierre Herman / Unsplash"
CRED_SPIN = "Pavel Špindler / Wikimedia Commons (CC BY 3.0)"
CRED_SCHN = "Ian Schneider / Unsplash via Wikimedia Commons (CC0)"

COVER = dict(photo=os.environ.get("FFFA_WB_COVER", "wb_hemel_cover"), photo_anchor=0.5, subject="Walker Bay", photo_credit=CRED_AMADA)

FACTS = [
    dict(number=1, photo="wb_wine_woman", photo_anchor=0.5,
         headline="The Ocean Cools the Vines",
         body="Breezes off the Atlantic lower temperatures, slow ripening and keep acidity in the grapes.",
         photo_credit=CRED_FARUK),
    dict(number=2, photo="fffa_climate_grapes", photo_anchor=0.5,
         headline="One Burgundy Lover Began It in 1975",
         body="Tim Hamilton-Russell planted Chardonnay and Pinot Noir in Hemel-en-Aarde. Others followed from 1989.",
         photo_credit=CRED_SCHN),
    dict(number=3, photo="wb_hemel_valley", photo_anchor=1.0, photo_zoom=1.7,
         headline="Clay Reaches 55% in Parts of the Valley",
         body="That clay holds water in the soil, and growers use cover crops to cut evaporation.",
         photo_credit=CRED_AMADA),
    dict(number=4, photo="wb_cliff_path", photo_anchor=0.35,
         headline="Rain Falls All Year, and Mountains Trap Clouds",
         body="Walker Bay gets about 800 mm a year, and nearby mountains collect moisture and cast regular shade.",
         photo_credit=CRED_STROUP),
    dict(number=5, photo="wb_hermanus_pano1", photo_anchor=0.5,
         headline="Three Wards, Three Climates",
         body="The valley is lowest and nearest the ocean. The Ridge is highest, coldest and smallest.",
         photo_credit=CRED_AMADA),
]


def build():
    for stale in glob.glob(f"{OUT}/*.png"):
        os.remove(stale)
    paths = []
    img = fff_cover(COVER, total=TOTAL)
    p = f"{OUT}/01_cover.png"; img.save(p); paths.append(p); print("  01  cover")
    for i, slot in enumerate(FACTS, start=2):
        img = fff_fact(slot, i, total=TOTAL, closing=(i == TOTAL), diagram=slot.get("diagram"),
                       accent_text_color=NUMERAL_BLUE, credit_chip=True)
        p = f"{OUT}/{i:02d}_fact{slot['number']}.png"; img.save(p); paths.append(p); print(f"  {i:02d}  fact {slot['number']}")
    pdf = f"{OUT}/FFFA_WalkerBay_review.pdf"
    core.assemble_pdf(paths, pdf)
    print("PDF:", pdf)
    return paths


if __name__ == "__main__":
    build()
