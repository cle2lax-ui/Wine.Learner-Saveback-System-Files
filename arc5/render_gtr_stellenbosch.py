"""GUESS THE WINE REGION -- Stellenbosch. Arc 5 (South Africa), entry 2 (alt. to the planned Robertson GTR; Steve asked for Stellenbosch).

Two pages per GTR_STYLE_GUIDE.md. It follows The Field Guide: South Africa (slides 9-10 carry Stellenbosch) and the Walker Bay FFFA.

CLUES (escalating: the hardest first, the release valve last)
  A  "The oldest wine area in its country after Constantia."  D3 p.513: Stellenbosch is "after Constantia, the oldest of South Africa's wine regions".
  B  "Its university teaches the country's only oenology degree." D3 p.513 ("the only degree in oenology in the country"); WOSA: "the only South African university offering a degree in
     viticulture and oenology". D3's wording kept; the university is not named.
  C  "Three mountains stand east of it; the tallest peaks at 1,390 m."  D3 p.514: Simonsberg (peak 1,390 m) to the north-east, Stellenboschberg south of it, Helderberg south again.
     "Three" is D3's count of the named mountains; the Simonsberg is not named.
  D  "False Bay winds cool its Cabernet-led reds."  D3 p.514-515: low-lying and Bottelary Hills areas "influenced by cooling winds from False Bay"; reputation "based on ... premium-priced
     Cabernet Sauvignon and related blends".
REVEAL: "town of oaks" (WOSA); "more than 200 wine estates and producers" (WOSA); vineyards from about 100 m to 500 m on mountain slopes of granite- or shale-derived soils (D3 p.514);
  Simonsberg-Stellenbosch ward, Kanonkop and Rustenberg (D3 p.515).

NOT USED: ward counts (WOSA lists eight pockets, the CSW guide four, D3 gives none); the 1679 founding date (not in D3); Pinotage (bred at the university; the CSW guide says so, D3 does not here).
PHOTOS (free-to-use Unsplash License, place tags on the Unsplash pages; not Wikimedia Commons)
  cover  Stellenbosch vineyard with the mountains behind, agapanthus in front (Gunther Bauer; vertical crop)
  reveal aerial of vineyard rows climbing a Stellenbosch peak (Nenad Gataric)
FLAG: the reveal needed a South African flag, so formats/guess_the_region.py gained "za" (red over blue, green Y fringed white, black wedge fringed gold; 3:2). Existing decks are unchanged.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "formats"))
from tokens import DEFAULT_PALETTE   # noqa: E402
import core                           # noqa: E402
from guess_the_region import gtr_cover, gtr_reveal   # noqa: E402

OUT = "/home/claude/out_gtr_stellenbosch"
os.makedirs(OUT, exist_ok=True)

PAL = dict(DEFAULT_PALETTE)
PAL["ACCENT"] = (196, 158, 84)      # series gold, fixed across GTR decks
PAL["SIGNATURE"] = (114, 47, 55)    # region-name burgundy

SLOT_COVER = dict(
    photo="gtr_stell_blade.jpg",
    swipe_label="READ MORE",
    clues=[
        "The oldest wine area in its country after Constantia.",
        "Its university is the only one in this famous wine-growing nation to offer oenology degrees.",
        "Mountains to the east peak at 1,390 m.",
        "False Bay winds cool its Cabernet-led reds.",
    ],
    photo_credit="Gunther Bauer / Unsplash",
)

SLOT_REVEAL = dict(
    photo="gtr_stell_reveal.jpg",
    region="Stellenbosch",
    photo_h=int(2700 * 0.60),
    blurb_size=96,
    flag="za",
    blurb="The town of oaks anchors Cape wine, with more than 200 estates around it. Vineyards climb granite and shale "
          "slopes from 100 to 500 m, cooled by False Bay winds, and Cabernet blends built its name.",
    caption="Vineyards on a Stellenbosch peak",
    photo_credit="Nenad Gataric / Unsplash",
)


def build():
    for stale in glob.glob(f"{OUT}/*.png"):
        os.remove(stale)
    paths = []
    for i, fn, slot in ((1, gtr_cover, SLOT_COVER), (2, gtr_reveal, SLOT_REVEAL)):
        img = fn(slot, i, 2, PAL)
        p = f"{OUT}/{i:02d}_{'cover' if i == 1 else 'reveal'}.png"
        img.save(p); paths.append(p); print(f"  {i:02d}")
    pdf = f"{OUT}/GTR_Stellenbosch_review.pdf"
    core.assemble_pdf(paths, pdf)
    print("PDF:", pdf)


if __name__ == "__main__":
    build()
