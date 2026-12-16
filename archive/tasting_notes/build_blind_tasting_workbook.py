"""WSET L4 blind-tasting workbook, no macros: one Excel Table of wine records (entered by in-cell
drop-downs or Excel's built-in Data Form), plus the stacked-dashboard Summary, Lexicon and How To."""
import sys, re
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, Protection
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.formatting.rule import FormulaRule
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.page import PageMargins

OUT = sys.argv[1]
TEST = len(sys.argv) > 2
NREC = 650                 # records the Summary reads / sorts
VALROWS = 1200             # rows that carry drop-downs and entry checks
FONT = "Arial"
WINE, TINT, TINT2, GREY, RULE = "6D1A36", "E6D5DA", "F5EEF0", "808080", "BFBFBF"
thin = Side(style="thin", color=RULE); hair = Side(style="hair", color=RULE)

def F(**k):
    k.setdefault("name", FONT)
    return Font(**k)

def tc(text):
    out = re.sub(r"(^|[\s\-/(])([a-zà-ÿ])", lambda m: m.group(1) + m.group(2).upper(), text)
    return out.replace("E.G.", "e.g.").replace("E.g.", "e.g.")

# ---- option lists (WSET L4 SAT, Title Case) ----------------------------------------
LISTS = {
    "Clarity": ["Clear", "Hazy (Faulty?)"],
    "AppInt": ["Pale", "Medium", "Deep"],
    "Type": ["White", "Rosé", "Red"],
    "NoseInt": ["Light", "Medium(-)", "Medium", "Medium(+)", "Pronounced"],
    "Dev": ["Youthful", "Developing", "Fully Developed"],
    "Sweet": ["Dry", "Off-Dry", "Medium-Dry", "Medium-Sweet", "Sweet", "Luscious"],
    "Five": ["Low", "Medium(-)", "Medium", "Medium(+)", "High"],
    "Alc": ["Low", "Medium", "High"],
    "Body": ["Light", "Medium(-)", "Medium", "Medium(+)", "Full"],
    "Finish": ["Short", "Medium(-)", "Medium", "Medium(+)", "Long"],
    "Quality": ["Faulty", "Poor", "Acceptable", "Good", "Very Good", "Outstanding"],
    "Aging": ["Suitable", "Not Suitable"],
    "ColorWhite": ["Lemon-Green", "Lemon", "Gold", "Amber", "Brown"],
    "ColorRose": ["Pink", "Pink-Orange", "Orange"],
    "ColorRed": ["Purple", "Ruby", "Garnet", "Tawny", "Brown"],
    "ColorCombo": ["Lemon-Green", "Lemon", "Gold", "Amber", "Brown", "Pink", "Pink-Orange", "Orange",
                   "Purple", "Ruby", "Garnet", "Tawny", "Brown"],
    "ColorComboType": ["White"] * 5 + ["Rosé"] * 3 + ["Red"] * 5,
    "ColorAll": ["Lemon-Green", "Lemon", "Gold", "Amber", "Pink", "Pink-Orange", "Orange",
                 "Purple", "Ruby", "Garnet", "Tawny", "Brown"],
}
def NM(key):
    return key if key in ("ColorWhite", "ColorRose", "ColorRed", "ColorAll") else f"L_{key}"

# ---- record fields: (section, header, kind, list key / None, width) ------------------
FIELDS = [
    ("", "Date", "date", None, 9),
    ("", "Wine #", "num", None, 7),
    ("APPEARANCE", "Appearance Intensity", "list", "AppInt", 11),
    ("APPEARANCE", "Wine Type", "list", "Type", 9),
    ("APPEARANCE", "Color", "color", "ColorAll", 12),
    ("APPEARANCE", "Appearance Notes", "text", None, 18),
    ("NOSE", "Nose Intensity", "list", "NoseInt", 12),
    ("NOSE", "Development", "list", "Dev", 14),
    ("NOSE", "Aromas", "text", None, 34),
    ("PALATE", "Sweetness", "list", "Sweet", 13),
    ("PALATE", "Acidity", "list", "Five", 11),
    ("PALATE", "Tannin", "list", "Five", 11),
    ("PALATE", "Tannin Nature", "text", None, 16),
    ("PALATE", "Alcohol", "list", "Alc", 9),
    ("PALATE", "Body", "list", "Body", 11),
    ("PALATE", "Flavor Intensity", "list", "NoseInt", 12),
    ("PALATE", "Flavors", "text", None, 34),
    ("PALATE", "Palate Notes", "text", None, 18),
    ("PALATE", "Finish", "list", "Finish", 11),
    ("QUALITY & READINESS", "Quality", "list", "Quality", 12),
    ("QUALITY & READINESS", "Why (BLIC)", "text", None, 18),
    ("QUALITY & READINESS", "Quality Reasoning (BLIC)", "text", None, 28),
    ("QUALITY & READINESS", "Bottle Aging", "list", "Aging", 12),
    ("QUALITY & READINESS", "Aging Reasoning", "text", None, 22),
    ("MY GUESS", "Guess: Grape", "text", None, 16),
    ("MY GUESS", "Guess: Country", "text", None, 14),
    ("MY GUESS", "Guess: Region", "text", None, 16),
    ("MY GUESS", "Guess: Vintage", "vintage", None, 9),
    ("REVEAL — ACTUAL", "Producer / Wine Name", "text", None, 22),
    ("REVEAL — ACTUAL", "Actual: Grape", "text", None, 16),
    ("REVEAL — ACTUAL", "Actual: Country", "text", None, 14),
    ("REVEAL — ACTUAL", "Actual: Region", "text", None, 16),
    ("REVEAL — ACTUAL", "Actual: Vintage", "vintage", None, 9),
]
FC = {f[1]: i + 1 for i, f in enumerate(FIELDS)}     # header -> column index
NF = len(FIELDS)
HROW = 4                     # table header row
R0 = HROW + 1                # first record row

wb = Workbook()
hw = wb.active; hw.title = "How To Use"
en = wb.create_sheet("Entry")
sm = wb.create_sheet("Summary")
db = wb.create_sheet("Tasting Log")
lx = wb.create_sheet("Lexicon")
ls_ = wb.create_sheet("Lists")
so = wb.create_sheet("Sort")

# ---- Lists sheet + named ranges --------------------------------------------------
for ci, (key, vals) in enumerate(LISTS.items()):
    ls_.cell(1, ci + 1, key).font = F(bold=True)
    for j, v in enumerate(vals):
        ls_.cell(2 + j, ci + 1, v)
    wb.defined_names[NM(key)] = DefinedName(NM(key), attr_text=f"Lists!${L(ci + 1)}$2:${L(ci + 1)}${1 + len(vals)}")

# ---- Tasting Log: the record table ------------------------------------------------
db["A1"] = "Blind Tasting Notes — Tasting Log"
db["A1"].font = F(size=16, bold=True, color=WINE)
db["A2"] = ("The database: one row per wine, filled by the Save Wine button on the Entry tab. You can also edit here "
            "directly (drop-downs included); cells turn pink if an entry isn't a valid SAT choice.")
db["A2"].font = F(size=9, italic=True, color=GREY)
db.row_dimensions[1].height = 24
# section band (row 3)
c = 1
while c <= NF:
    sec = FIELDS[c - 1][0]
    e = c
    while e + 1 <= NF and FIELDS[e][0] == sec:
        e += 1
    x = db.cell(3, c, sec)
    x.font = F(size=9, bold=True, color="FFFFFF")
    x.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    for cc in range(c, e + 1):
        db.cell(3, cc).fill = PatternFill("solid", fgColor=WINE)
        db.cell(3, cc).border = Border(left=Side(style="medium", color="FFFFFF") if cc == c else None)
    if e > c:
        db.merge_cells(start_row=3, start_column=c, end_row=3, end_column=e)
    c = e + 1
db.row_dimensions[3].height = 18
for i, (sec, h, kind, key, w) in enumerate(FIELDS):
    col = i + 1
    db.column_dimensions[L(col)].width = w
    x = db.cell(HROW, col, h)
    x.font = F(size=9, bold=True, color=WINE)
    x.fill = PatternFill("solid", fgColor=TINT)
    x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
db.row_dimensions[HROW].height = 32
# entry rows: formatting + validation over VALROWS rows (the table grows into them)
for r in range(R0, R0 + VALROWS):
    for i, (sec, h, kind, key, w) in enumerate(FIELDS):
        x = db.cell(r, i + 1)
        if r < R0 + NREC:
            x.font = F(size=9)
            x.alignment = Alignment(vertical="top", wrap_text=(kind == "text"),
                                    horizontal="center" if kind in ("list", "color", "vintage", "date", "num") else None)
            if kind == "date":
                x.number_format = "m/d/yy"
for i, (sec, h, kind, key, w) in enumerate(FIELDS):
    col = L(i + 1)
    rng = f"{col}{R0}:{col}{R0 + VALROWS - 1}"
    if kind == "list":
        dv = DataValidation(type="list", formula1=NM(key), allow_blank=True, showErrorMessage=True,
                            errorStyle="warning", errorTitle=h,
                            error=f"Pick one of the WSET choices for {h} from the list.")
        dv.add(rng); db.add_data_validation(dv)
        db.conditional_formatting.add(rng, FormulaRule(
            formula=[f'AND({col}{R0}<>"",COUNTIF({NM(key)},{col}{R0})=0)'],
            fill=PatternFill("solid", fgColor="F8CBD4", bgColor="F8CBD4")))
    elif kind == "color":
        t = f"${L(FC['Wine Type'])}{R0}"
        dv = DataValidation(type="list", allow_blank=True, showErrorMessage=True, errorStyle="warning",
                            errorTitle="Color", error="Pick a color from the list.",
                            formula1=f'IF({t}="Red",ColorRed,IF({t}="Rosé",ColorRose,IF({t}="White",ColorWhite,ColorAll)))')
        dv.add(rng); db.add_data_validation(dv)
        db.conditional_formatting.add(rng, FormulaRule(
            formula=[f'AND({col}{R0}<>"",COUNTIF(ColorAll,{col}{R0})=0)'],
            fill=PatternFill("solid", fgColor="F8CBD4", bgColor="F8CBD4")))
    elif kind == "date":
        dv = DataValidation(type="date", operator="between", formula1="36526", formula2="73051", allow_blank=True,
                            showErrorMessage=True, errorTitle="Date", error="Enter the tasting date, e.g. 11/3/26.")
        dv.add(rng); db.add_data_validation(dv)
        for r in range(R0, R0 + VALROWS):
            db.cell(r, i + 1).number_format = "m/d/yy"
    elif kind == "num":
        dv = DataValidation(type="whole", operator="between", formula1="1", formula2="999", allow_blank=True,
                            showErrorMessage=True, errorTitle="Wine #", error="Enter the wine number for the night (1, 2, 3 ...).")
        dv.add(rng); db.add_data_validation(dv)
    elif kind == "vintage":
        ref = f"{col}{R0}"
        dv = DataValidation(type="custom", allow_blank=True, showErrorMessage=True, errorTitle="Vintage",
                            error="Enter a 4-digit year (e.g. 2019) or NV.",
                            formula1=f'OR(UPPER({ref})="NV",AND(ISNUMBER({ref}),{ref}>=1900,{ref}<=2100))')
        dv.add(rng); db.add_data_validation(dv)
# the Excel Table (starts with one empty row; it grows as you add wines)
band = PatternFill("solid", fgColor="F7F1F3")
for r in range(R0, R0 + NREC):
    if (r - R0) % 2:
        for cc in range(1, NF + 1):
            db.cell(r, cc).fill = band
for cc in range(1, NF + 1):
    db.cell(HROW, cc).border = Border(bottom=Side(style="medium", color=WINE))
db.freeze_panes = f"B{R0}"
db.sheet_view.zoomScale = 110
db.sheet_view.showGridLines = False
db.page_setup.orientation = "landscape"
db.print_title_rows = f"3:{HROW}"

import os as _os
PRELOAD = _os.environ.get("PRELOAD")
if PRELOAD:
    from openpyxl import load_workbook as _lw
    _src = _lw(PRELOAD, data_only=True)["Tasting Log"]
    _sh = [c.value for c in _src[4]]
    _fixes = {"Pineaple": "Pineapple", "Strucutre": "Structure", "Sauvingon": "Sauvignon", "Belle Gloss": "Belle Glos"}
    _out = R0
    for _r in range(5, _src.max_row + 1):
        _vals = {h: _src.cell(_r, k + 1).value for k, h in enumerate(_sh) if h}
        if not any(v not in (None, "") for v in _vals.values()):
            continue
        for h, v in _vals.items():
            if h in FC and v not in (None, ""):
                if isinstance(v, str):
                    for a, b in _fixes.items():
                        v = v.replace(a, b)
                    v = re.sub(r"\s+", " ", v).strip().rstrip(",").strip()
                db.cell(_out, FC[h], v)
        _extra = __import__("json").loads(_os.environ.get("PRELOAD_EXTRA", "[]"))
        if _out - R0 < len(_extra):
            for h, v in _extra[_out - R0].items():
                if db.cell(_out, FC[h]).value in (None, ""):
                    db.cell(_out, FC[h], v)
        _out += 1
if TEST:  # sample records for QA only
    import random
    random.seed(4)
    sample = [("Syrah", "Northern Rhône", 2015, "Red", "Ruby"), ("Riesling", "Mosel", 2016, "White", "Lemon"),
              ("Chardonnay", "Burgundy", 2017, "White", "Gold"), ("Nebbiolo", "Piedmont", 2018, "Red", "Garnet"),
              ("Grenache", "Priorat", 2019, "Red", "Ruby")]
    for i, (gr, rg, vt, ty, co) in enumerate(sample):
        r = R0 + i
        for sec, h, kind, key, w in FIELDS:
            col = FC[h]
            if kind == "list":
                v = random.choice(LISTS[key])
            elif h == "Wine Type": v = ty
            else:
                v = {"Color": co, "Guess: Grape": gr, "Guess: Region": rg, "Guess: Vintage": vt,
                     "Actual: Grape": gr, "Actual: Region": rg if i != 2 else "Chablis", "Actual: Vintage": vt,
                     "Wine #": i + 1, "Producer / Wine Name": f"Producer {i + 1}",
                     "Why (BLIC)": "Balance, Length", "Date": __import__("datetime").date(2026, 11, 3 if i < 3 else 10)}.get(h, f"{h.lower()} {i + 1}")
            if h == "Wine Type": v = ty
            db.cell(r, col, v)
    db.cell(R0 + 1, FC["Acidity"], "medium(+)")   # lower-case entry, as the Data Form allows

# ---- helpers for formulas -------------------------------------------------------
RLAST = R0 + NREC - 1
def drng(h):
    c = L(FC[h]); return f"'Tasting Log'!${c}${R0}:${c}${RLAST}"
def esc(s):
    return s.replace('"', '""')

# ---- Sort helper sheet (hidden) ---------------------------------------------------
def rec(h, r):                      # record value for Sort row r (record index r-1)
    return f"'Tasting Log'!${L(FC[h])}{R0 + r - 2}"
def k_list(h, key):
    return lambda r: f'IFERROR(MATCH({rec(h, r)},{NM(key)},0),"")'
def k_text(h):
    return lambda r: f'IF({rec(h, r)}="","",LOWER(TRIM({rec(h, r)}&"")))'
def k_color(r):
    t = f'IFERROR(MATCH({rec("Wine Type", r)},L_Type,0),0)'
    c = f'IFERROR(MATCH({rec("Color", r)},ColorAll,0),0)'
    return f'IF({t}+{c}=0,"",{t}*100+{c})'
SORT_OPTS = [
    ("Date & Wine #", lambda r: f'IF(NOT(ISNUMBER({rec("Date", r)})),"",{rec("Date", r)}*1000+N({rec("Wine #", r)}))'),
    ("Color", k_color),
    ("Grape (my guess)", k_text("Guess: Grape")), ("Grape (actual)", k_text("Actual: Grape")),
    ("Country (my guess)", k_text("Guess: Country")), ("Country (actual)", k_text("Actual: Country")),
    ("Region (my guess)", k_text("Guess: Region")), ("Region (actual)", k_text("Actual: Region")),
    ("Producer / Wine", k_text("Producer / Wine Name")),
    ("Appearance intensity", k_list("Appearance Intensity", "AppInt")),
    ("Nose intensity", k_list("Nose Intensity", "NoseInt")), ("Development", k_list("Development", "Dev")),
    ("Sweetness", k_list("Sweetness", "Sweet")), ("Acidity", k_list("Acidity", "Five")),
    ("Tannin", k_list("Tannin", "Five")), ("Alcohol", k_list("Alcohol", "Alc")),
    ("Body", k_list("Body", "Body")), ("Flavor intensity", k_list("Flavor Intensity", "NoseInt")),
    ("Finish", k_list("Finish", "Finish")), ("Quality", k_list("Quality", "Quality")),
]
NK = len(SORT_OPTS)
oc = len(LISTS) + 2
ls_.cell(1, oc, "Sort options").font = F(bold=True)
for j, (lab, _) in enumerate(SORT_OPTS):
    ls_.cell(2 + j, oc, lab)
wb.defined_names["SortOptions"] = DefinedName("SortOptions", attr_text=f"Lists!${L(oc)}$2:${L(oc)}${1 + NK}")
ls_.cell(1, oc + 1, "Order").font = F(bold=True)
ls_.cell(2, oc + 1, "Ascending"); ls_.cell(3, oc + 1, "Descending")
wb.defined_names["SortOrder"] = DefinedName("SortOrder", attr_text=f"Lists!${L(oc + 1)}$2:${L(oc + 1)}$3")

FILTERS = [
    ("(no filter)", None),
    ("Grape (actual)", lambda r: f'{rec("Actual: Grape", r)}&""'),
    ("Grape (my guess)", lambda r: f'{rec("Guess: Grape", r)}&""'),
    ("Country (actual)", lambda r: f'{rec("Actual: Country", r)}&""'),
    ("Country (my guess)", lambda r: f'{rec("Guess: Country", r)}&""'),
    ("Region (actual)", lambda r: f'{rec("Actual: Region", r)}&""'),
    ("Region (my guess)", lambda r: f'{rec("Guess: Region", r)}&""'),
    ("Producer / Wine", lambda r: f'{rec("Producer / Wine Name", r)}&""'),
    ("Color", lambda r: f'{rec("Color", r)}&""'),
    ("Wine type", lambda r: f'{rec("Wine Type", r)}&""'),
    ("Quality", lambda r: f'{rec("Quality", r)}&""'),
    ("Date", lambda r: f'IF(ISNUMBER({rec("Date", r)}),TEXT({rec("Date", r)},"m/d/yy"),"")'),
    ("Vintage (actual)", lambda r: f'{rec("Actual: Vintage", r)}&""'),
    ("Sweetness", lambda r: f'{rec("Sweetness", r)}&""'),
    ("Acidity", lambda r: f'{rec("Acidity", r)}&""'),
    ("Tannin", lambda r: f'{rec("Tannin", r)}&""'),
    ("Alcohol", lambda r: f'{rec("Alcohol", r)}&""'),
    ("Body", lambda r: f'{rec("Body", r)}&""'),
]
fc = oc + 2
ls_.cell(1, fc, "Filter fields").font = F(bold=True)
for j, (lab, _) in enumerate(FILTERS):
    ls_.cell(2 + j, fc, lab)
wb.defined_names["FilterFields"] = DefinedName("FilterFields", attr_text=f"Lists!${L(fc)}$2:${L(fc)}${1 + len(FILTERS)}")
SORTBY, ORDER = "Summary!$O$1", "Summary!$Q$1"
FFIELD, FTEXT = "Summary!$J$1", "Summary!$L$1"
SCALE_FIELDS = [("Sweetness", "L_Sweet"), ("Acidity", "L_Five"), ("Tannin", "L_Five"), ("Alcohol", "L_Alc"),
                ("Body", "L_Body"), ("Quality", "L_Quality"), ("Color", "ColorAll"), ("Wine type", "L_Type")]
SCALEK = "MATCH(" + FFIELD + ",{" + ",".join(f'"{a}"' for a, _ in SCALE_FIELDS) + "},0)"
SCALELISTS = ",".join(b for _, b in SCALE_FIELDS)
TEXTFLD = "OR(" + ",".join(f'{FFIELD}="{t}"' for t in ("Grape (actual)", "Grape (my guess)", "Region (actual)",
                                                          "Country (actual)", "Country (my guess)",
                                                          "Region (my guess)", "Producer / Wine")) + ")"
so.cell(1, 1, "Record"); so.cell(1, 2, "Show")
for j, (lab, _) in enumerate(SORT_OPTS):
    so.cell(1, 3 + j, lab)
KC, KR, CC, RC, UC, FV, PS, AV, FF, SK, LST = (3 + NK + k for k in range(11))
for col_, t_ in ((KC, "Key"), (KR, "KeyRank"), (CC, "Composite"), (RC, "Rank"), (UC, "Has data"),
                 (FV, "Filter text"), (PS, "Passes filter"), (AV, "Value (has data)"), (FF, "First of value"),
                 (SK, "List key"), (LST, "Filter pick-list")):
    so.cell(1, col_, t_)
SLAST = 1 + NREC
for i in range(NREC):
    r = 2 + i
    so.cell(r, 1, i + 1)
    so.cell(r, UC, f"=COUNTA('Tasting Log'!$A{R0 + i}:${L(NF)}{R0 + i})>0")
    fv_parts = ",".join(fn(r) for lab, fn in FILTERS[1:])
    so.cell(r, FV, f'=IFERROR(CHOOSE(MATCH({FFIELD},FilterFields,0)-1,{fv_parts}),"")')
    so.cell(r, PS, f'=OR({FFIELD}="(no filter)",{FFIELD}="",TRIM({FTEXT})="",TRIM({FTEXT})="(all)",'
                   f'LOWER(TRIM({L(FV)}{r}))=LOWER(TRIM({FTEXT})),'
                   f'AND({TEXTFLD},ISNUMBER(SEARCH(TRIM({FTEXT}),{L(FV)}{r}))))')
    # distinct, sorted pick-list of the chosen field's values (classic formulas, no dynamic arrays)
    av, ff, sk = L(AV), L(FF), L(SK)
    so.cell(r, AV, f'=IF({L(UC)}{r},TRIM({L(FV)}{r}),"")')
    so.cell(r, FF, f'=IF({av}{r}="","",IF(COUNTIF({av}$2:{av}{r},{av}{r})=1,1,""))')
    so.cell(r, SK, f'=IF({ff}{r}=1,IF({FFIELD}="Date",N(\'Tasting Log\'!$A{R0 + i}),'
                   f'IF(ISNUMBER({SCALEK}),IFERROR(MATCH({av}{r},CHOOSE({SCALEK},{SCALELISTS}),0),99),'
                   f'COUNTIF({av}$2:{av}${1 + NREC},"<"&{av}{r})))*1000+$A{r},"")')
    so.cell(r + 1, LST, f'=IFERROR(INDEX({av}$2:{av}${1 + NREC},MATCH(SMALL({sk}$2:{sk}${1 + NREC},{i + 1}),'
                        f'{sk}$2:{sk}${1 + NREC},0)),"")')
    so.cell(r, 2, f"=AND({L(UC)}{r},{L(PS)}{r})")
    for j, (lab, fn) in enumerate(SORT_OPTS):
        so.cell(r, 3 + j, "=" + fn(r))
    so.cell(r, KC, f'=IF(NOT($B{r}),"",IFERROR(INDEX($C{r}:${L(2 + NK)}{r},MATCH({SORTBY},SortOptions,0)),$A{r}))')
    so.cell(r, KR, f'=IF({L(KC)}{r}="","",COUNTIF(${L(KC)}$2:${L(KC)}${SLAST},"<"&{L(KC)}{r})+1)')
    so.cell(r, CC, f'=IF(NOT($B{r}),200000000+$A{r},IF({L(KR)}{r}="",100000000+$A{r},'
                   f'IF({ORDER}="Descending",(5000-{L(KR)}{r})*10000+$A{r},{L(KR)}{r}*10000+$A{r})))')
    so.cell(r, RC, f'=COUNTIF(${L(CC)}$2:${L(CC)}${SLAST},"<"&{L(CC)}{r})+1')

so.cell(2, LST, "(all)")
wb.defined_names["FilterValues"] = DefinedName("FilterValues", attr_text=(
    f"Sort!${L(LST)}$2:INDEX(Sort!${L(LST)}$2:${L(LST)}${NREC + 2},COUNT(Sort!${L(SK)}$2:${L(SK)}${1 + NREC})+1)"))

# ---- Summary: stacked Wine Learner dashboard per wine --------------------------------
def hexc(rgb):
    return "".join(f"{v:02X}" for v in rgb)
def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
def _legible(c, bg, ratio=4.5):
    while (max(_lum(c), _lum(bg)) + 0.05) / (min(_lum(c), _lum(bg)) + 0.05) < ratio:
        c = tuple(int(v * 0.99) for v in c)
    return c
PAPER_RGB = (251, 249, 244)
PAPERH, INKH, MUTEDH, LINEH, SIGH = "FBF9F4", "262126", "6E6068", "E7DECF", WINE
GOLDH = hexc(_legible((168, 130, 60), PAPER_RGB))
RULEH, SERIF = "CDBFAA", "Georgia"
paper_fill = PatternFill("solid", fgColor=PAPERH)
track_fill = PatternFill("solid", fgColor=LINEH)
lrule = Side(style="thin", color=LINEH); wrule = Side(style="medium", color=RULEH)

COLS = [("num", 4.5), ("a_lab", 11.5), ("a_val", 10), ("a_chip", 2.6), ("gut1", 1.6),
        ("d_lab", 12.5), ("d_val", 10.5), ("gut2", 1.6), ("n_lab", 10.5), ("notes", 24), ("gut3", 1.6),
        ("q_lab", 10.5), ("q_val", 21), ("gut4", 1.6), ("g_lab", 6.5), ("g_guess", 12.5), ("g_act", 12.5)]
CI = {n: i + 1 for i, (n, w) in enumerate(COLS)}
CEND = len(COLS)
WNC = CEND + 1                                  # hidden helper column: record index for the block
for n, w in COLS:
    sm.column_dimensions[L(CI[n])].width = w
sm.column_dimensions[L(WNC)].hidden = True

def WN(top):
    return f"${L(WNC)}${top}"
def val(h, top):
    return f'IF({WN(top)}="","",INDEX({drng(h)},{WN(top)}))'
def canon(h, key, top):           # chosen value, normalized to the list's Title Case spelling
    v = val(h, top)
    return f'IF({v}="","",IFERROR(INDEX({NM(key)},MATCH({v},{NM(key)},0)),PROPER({v})))'
def frac(h, key, top):
    return f'IFERROR(MATCH({val(h, top)},{NM(key)},0)/ROWS({NM(key)}),"")'
def txt(h, top, label="", proper=False):
    v = val(h, top)
    body = f"PROPER(TRIM({v}))" if proper else f'TRIM({v}&"")'
    return f'IF(TRIM({v}&"")="","","{label}"&{body})'

APPN = [("Intensity", "Appearance Intensity", "AppInt"),
        ("Color", "Color", "ColorAll"), ("Nose Intensity", "Nose Intensity", "NoseInt"),
        ("Development", "Development", "Dev")]
DASH = [("Sweetness", "Sweetness", "Sweet"), ("Acidity", "Acidity", "Five"), ("Tannin", "Tannin", "Five"),
        ("Alcohol", "Alcohol", "Alc"), ("Body", "Body", "Body"), ("Flavor Intensity", "Flavor Intensity", "NoseInt"),
        ("Finish", "Finish", "Finish")]
QUAL = [("Quality", "Quality", "Quality"), ("Bottle Aging", "Bottle Aging", "Aging")]
NSLOT = 7
GUESS = [("Grape", "Guess: Grape", "Actual: Grape"), ("Country", "Guess: Country", "Actual: Country"),
         ("Region", "Guess: Region", "Actual: Region"),
         ("Vintage", "Guess: Vintage", "Actual: Vintage")]

PAD_T, TXT_H, BAR_H, PAD_B = 6, 18, 5, 8
BLOCK, HDR, PER_PAGE = 2 + 2 * NSLOT, 3, 3
FIRST_S = HDR + 1
LASTROW = HDR + BLOCK * NREC

sm.sheet_view.showGridLines = False
sm.sheet_properties.tabColor = SIGH
for r in range(1, LASTROW + 1):
    for c in range(1, CEND + 1):
        sm.cell(r, c).fill = paper_fill

sm["A1"] = "Blind Tasting Notes — Summary"
sm["A1"].font = Font(name=SERIF, size=12.5, bold=True, italic=True, color=SIGH)
sm["A1"].alignment = Alignment(vertical="center")
sm.merge_cells(start_row=1, start_column=1, end_row=1, end_column=CI["d_val"])
x = sm.cell(1, CI["n_lab"], "FILTER"); x.font = F(size=7.5, bold=True, color=SIGH)
x.alignment = Alignment(horizontal="right", vertical="center")
FFIELD_CELL, FTEXT_CELL = "J1", "L1"
assert L(CI["notes"]) == "J" and L(CI["q_lab"]) == "L" and L(CI["g_lab"]) == "O" and L(CI["g_act"]) == "Q"
sm[FFIELD_CELL] = "(no filter)"
sm[FTEXT_CELL] = "(all)"
x = sm.cell(1, CI["q_val"], "SORT BY"); x.font = F(size=7.5, bold=True, color=SIGH)
x.alignment = Alignment(horizontal="right", vertical="center")
SORT_CELL, ORDER_CELL = "O1", "Q1"
sm[SORT_CELL] = "Date & Wine #"; sm[ORDER_CELL] = "Ascending"
box = Side(style="thin", color=GOLDH)
for ref, rng in ((SORT_CELL, "O1:P1"), (ORDER_CELL, "Q1:Q1"), (FFIELD_CELL, "J1:J1"), (FTEXT_CELL, "L1:L1")):
    sm[ref].font = F(size=9, bold=True, color=GOLDH)
    sm[ref].alignment = Alignment(horizontal="center", vertical="center")
    if rng not in ("Q1:Q1", "J1:J1", "L1:L1"):
        sm.merge_cells(rng)
    for row in sm[rng]:
        for y in row:
            y.fill = PatternFill("solid", fgColor="FFFFFF")
            y.border = Border(left=box, right=box, top=box, bottom=box)
            y.protection = Protection(locked=False)
dvs = DataValidation(type="list", formula1="SortOptions", allow_blank=False, showErrorMessage=True,
                     errorTitle="Sort by", error="Pick a sort option from the list.")
dvs.add(SORT_CELL); sm.add_data_validation(dvs)
dvo = DataValidation(type="list", formula1="SortOrder", allow_blank=False, showErrorMessage=True)
dvo.add(ORDER_CELL); sm.add_data_validation(dvo)
dvf = DataValidation(type="list", formula1="FilterFields", allow_blank=False, showErrorMessage=True,
                     errorTitle="Filter", error="Pick a field to filter on from the list.")
dvf.add(FFIELD_CELL); sm.add_data_validation(dvf)
dvt = DataValidation(type="list", formula1="FilterValues", allow_blank=True, showErrorMessage=False,
                     showInputMessage=True, promptTitle="Filter",
                     prompt="Pick a value from the list (only values in your Tasting Log appear). Pick (all) to show every wine.")
dvt.add(FTEXT_CELL); sm.add_data_validation(dvt)
sm.row_dimensions[1].height = 26

for a_, b_, t in [("num", "num", "#"), ("a_lab", "a_chip", "APPEARANCE & NOSE"), ("d_lab", "d_val", "STRUCTURE"),
                  ("q_lab", "q_val", "QUALITY AND AGING"), ("n_lab", "notes", "AROMAS & FLAVORS"),
                  ("g_lab", "g_act", "GUESS → ACTUAL")]:
    ca, cb = CI[a_], CI[b_]
    x = sm.cell(2, ca, t)
    x.font = F(size=8, bold=True, color=SIGH)
    x.alignment = Alignment(horizontal="center" if t == "#" else "left", vertical="bottom")
    for cc in range(ca, cb + 1):
        sm.cell(2, cc).border = Border(bottom=Side(style="medium", color=SIGH))
    if cb > ca:
        sm.merge_cells(start_row=2, start_column=ca, end_row=2, end_column=cb)
sm.row_dimensions[2].height = 18
for col, t in (("g_guess", "My Guess"), ("g_act", "Actual")):
    x = sm.cell(3, CI[col], t)
    x.font = Font(name=SERIF, size=7.5, bold=True, italic=True, color=INKH)
    x.alignment = Alignment(horizontal="center", vertical="center")
sm.row_dimensions[3].height = 13

lab_font = Font(name=SERIF, size=7.5, bold=True, italic=True, color=INKH)
val_font = F(size=7.5, bold=True, color=GOLDH)
bar_cells, chip_cells, guess_cells = [], [], []
def slot_rows(top, k):
    t = top + 1 + 2 * k
    return t, t + 1

for i in range(NREC):
    top = FIRST_S + BLOCK * i
    bot = top + BLOCK - 1
    sm.row_dimensions[top].height = PAD_T
    for k in range(NSLOT):
        t, b = slot_rows(top, k)
        sm.row_dimensions[t].height = TXT_H
        sm.row_dimensions[b].height = BAR_H
    sm.row_dimensions[bot].height = PAD_B
    pos_ = f"MATCH({i + 1},Sort!${L(RC)}$2:${L(RC)}${SLAST},0)"
    sm.cell(top, WNC, f'=IFERROR(IF(INDEX(Sort!$B$2:$B${SLAST},{pos_}),INDEX(Sort!$A$2:$A${SLAST},{pos_}),""),"")')
    dte, wl = val("Date", top), val("Wine #", top)
    a = sm.cell(top, 1, f'=IF({WN(top)}="","",IF(ISNUMBER({dte}),TEXT({dte},"m/d/yy")&", ","")&"Wine #"&IF({wl}="","?",{wl}))')
    a.font = Font(name=SERIF, size=10, bold=True, italic=True, color=SIGH)
    a.alignment = Alignment(horizontal="center", vertical="center", text_rotation=90)
    sm.merge_cells(start_row=top, start_column=1, end_row=bot, end_column=1)

    def pair(k, labcol, valcol, label, formula, merge_to=None):
        t, b = slot_rows(top, k)
        x = sm.cell(t, CI[labcol], f'=IF(${L(WNC)}${top}="","","{label}")'); x.font = lab_font
        x.alignment = Alignment(horizontal="left", vertical="center")
        sm.merge_cells(start_row=t, start_column=CI[labcol], end_row=b, end_column=CI[labcol])
        y = sm.cell(t, CI[valcol], "=" + formula); y.font = val_font
        y.alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)
        sm.merge_cells(start_row=t, start_column=CI[valcol], end_row=b, end_column=CI[merge_to or valcol])
        return t, b

    for k, (lab, h, key) in enumerate(APPN):
        if h == "Color":
            t, b = pair(k, "a_lab", "a_val", lab, canon(h, key, top))
            ch = sm.cell(t, CI["a_chip"], "=" + canon(h, key, top)); ch.number_format = ";;;"
            sm.merge_cells(start_row=t, start_column=CI["a_chip"], end_row=b, end_column=CI["a_chip"])
            chip_cells.append(f"{L(CI['a_chip'])}{t}")
        else:
            pair(k, "a_lab", "a_val", lab, canon(h, key, top), merge_to="a_chip")
    for k, (lab, h, key) in enumerate(DASH):
        t, b = slot_rows(top, k)
        x = sm.cell(t, CI["d_lab"], f'=IF(${L(WNC)}${top}="","","{lab}")'); x.font = lab_font
        x.alignment = Alignment(horizontal="left", vertical="bottom")
        y = sm.cell(t, CI["d_val"], "=" + canon(h, key, top)); y.font = val_font
        y.alignment = Alignment(horizontal="right", vertical="bottom")
        sm.cell(b, CI["d_lab"], "=" + frac(h, key, top))
        sm.merge_cells(start_row=b, start_column=CI["d_lab"], end_row=b, end_column=CI["d_val"])
        pass
        bar_cells.append(f"{L(CI['d_lab'])}{b}")
    for k, (lab, h, key) in enumerate(QUAL):
        pair(k, "q_lab", "q_val", lab, canon(h, key, top))
    def note(colL, colV, lab, h, r0, r1, prop=False):
        y = sm.cell(r0, CI[colV], "=" + txt(h, top, "", prop))
        y.font = F(size=7.5, color=GOLDH)
        y.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        sm.merge_cells(start_row=r0, start_column=CI[colV], end_row=r1, end_column=CI[colV])
        x = sm.cell(r0, CI[colL], f'=IF({L(CI[colV])}{r0}="","","{lab}")'); x.font = lab_font
        x.alignment = Alignment(horizontal="left", vertical="top")
        sm.merge_cells(start_row=r0, start_column=CI[colL], end_row=r1, end_column=CI[colL])
    S = lambda k: slot_rows(top, k)            # (text row, bar row) of slot k
    note("q_lab", "q_val", "Why", "Why (BLIC)", S(2)[0], S(2)[1])
    note("q_lab", "q_val", "Reasoning", "Quality Reasoning (BLIC)", S(3)[0], S(4)[1])
    note("q_lab", "q_val", "Aging", "Aging Reasoning", S(5)[0], S(6)[1])
    note("n_lab", "notes", "Appearance", "Appearance Notes", S(0)[0], S(0)[1])
    note("n_lab", "notes", "Aromas", "Aromas", S(1)[0], S(2)[1], True)
    note("n_lab", "notes", "Flavors", "Flavors", S(3)[0], S(4)[1], True)
    note("n_lab", "notes", "Tannin", "Tannin Nature", S(5)[0], S(5)[0], True)
    note("n_lab", "notes", "Palate", "Palate Notes", S(5)[1], S(6)[1])
    for k, (lab, hg, ha) in enumerate(GUESS):
        t, b = slot_rows(top, k)
        x = sm.cell(t, CI["g_lab"], f'=IF(${L(WNC)}${top}="","","{lab}")'); x.font = lab_font
        x.alignment = Alignment(horizontal="left", vertical="center")
        y = sm.cell(t, CI["g_guess"], "=" + txt(hg, top)); y.font = F(size=7, bold=True, color=INKH)
        z = sm.cell(t, CI["g_act"], "=" + txt(ha, top)); z.font = F(size=7, bold=True, italic=True, color=SIGH)
        for cc in ("g_lab", "g_guess", "g_act"):
            if cc != "g_lab":
                sm.cell(t, CI[cc]).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            sm.merge_cells(start_row=t, start_column=CI[cc], end_row=b, end_column=CI[cc])
        guess_cells.append(f"{L(CI['g_guess'])}{t}")
    NG = len(GUESS)
    t, b = slot_rows(top, NG)
    gcol, acol = L(CI["g_guess"]), L(CI["g_act"])
    rows3 = [slot_rows(top, k)[0] for k in range(NG)]
    hits = "+".join(f'AND({acol}{r}<>"",LOWER(TRIM({gcol}{r}&""))=LOWER(TRIM({acol}{r}&"")))*1' for r in rows3)
    anyact = "+".join(f'({acol}{r}<>"")*1' for r in rows3)
    x = sm.cell(t, CI["g_lab"], f'=IF(${L(WNC)}${top}="","","Score")'); x.font = lab_font
    x.alignment = Alignment(horizontal="left", vertical="center")
    sm.merge_cells(start_row=t, start_column=CI["g_lab"], end_row=b, end_column=CI["g_lab"])
    y = sm.cell(t, CI["g_guess"], f'=IF({anyact}=0,"",({hits})&" / {NG}")')
    y.font = F(size=9, bold=True, color=GOLDH); y.alignment = Alignment(horizontal="center", vertical="center")
    sm.merge_cells(start_row=t, start_column=CI["g_guess"], end_row=b, end_column=CI["g_act"])
    t, _ = slot_rows(top, NG + 1); _, b = slot_rows(top, NSLOT - 1)
    x = sm.cell(t, CI["g_lab"], f'=IF(${L(WNC)}${top}="","","Wine")'); x.font = lab_font
    x.alignment = Alignment(horizontal="left", vertical="center")
    sm.merge_cells(start_row=t, start_column=CI["g_lab"], end_row=b, end_column=CI["g_lab"])
    y = sm.cell(t, CI["g_guess"], "=" + txt("Producer / Wine Name", top))
    y.font = F(size=7.5, bold=True, italic=True, color=SIGH)
    y.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sm.merge_cells(start_row=t, start_column=CI["g_guess"], end_row=b, end_column=CI["g_act"])

    for c in range(1, CEND + 1):
        sm.cell(bot, c).border = Border(bottom=wrule)
    for gname in ("gut1", "gut2", "gut3", "gut4"):
        for r in range(top + 1, bot):
            sm.cell(r, CI[gname]).border = Border(left=lrule)
    if (i + 1) % PER_PAGE == 0 and i + 1 < NREC:
        sm.row_breaks.append(Break(id=bot))

green = PatternFill("solid", fgColor="DCEBD5", bgColor="DCEBD5"); red = PatternFill("solid", fgColor="F4D3D3", bgColor="F4D3D3")
g0 = guess_cells[0]; a0 = L(CI["g_act"]) + g0[len(L(CI["g_guess"])):]
sq = f"{g0}:{L(CI['g_guess'])}{LASTROW}"
sm.conditional_formatting.add(sq, FormulaRule(
    formula=[f'AND({a0}<>"",LOWER(TRIM({g0}&""))=LOWER(TRIM({a0}&"")))'], fill=green))
sm.conditional_formatting.add(sq, FormulaRule(
    formula=[f'AND({a0}<>"",{g0}<>"",LOWER(TRIM({g0}&""))<>LOWER(TRIM({a0}&"")))'], fill=red))
SWATCH = {"Lemon-Green": "D6DC7A", "Lemon": "F1E27E", "Gold": "E2B64A", "Amber": "C98A2E",
          "Pink": "F2B3C1", "Pink-Orange": "F0A27F", "Orange": "E5843C", "Purple": "4E1A45",
          "Ruby": "8C1C33", "Garnet": "772331", "Tawny": "9C5530", "Brown": "6E4325"}
sq = f"{chip_cells[0]}:{L(CI['a_chip'])}{LASTROW}"
for name, hx in SWATCH.items():
    sm.conditional_formatting.add(sq, FormulaRule(formula=[f'{chip_cells[0]}="{name}"'],
                                                  fill=PatternFill("solid", fgColor=hx, bgColor=hx)))
DATABAR_SQREF = f"{bar_cells[0]}:{L(CI['d_lab'])}{LASTROW}"
sm.conditional_formatting.add(f"{bar_cells[0]}:{L(CI['d_val'])}{LASTROW}", FormulaRule(
    formula=[f"ISNUMBER(${bar_cells[0].rstrip('0123456789')}{bar_cells[0][len(bar_cells[0].rstrip('0123456789')):]})"],
    fill=PatternFill("solid", fgColor=LINEH, bgColor=LINEH)))

sm.page_setup.paperSize = sm.PAPERSIZE_LETTER
sm.page_setup.orientation = "landscape"
sm.page_margins = PageMargins(left=0.3, right=0.3, top=0.55, bottom=0.45, header=0.22, footer=0.2)
sm.oddHeader.center.text = "Blind Tasting Notes \u2014 Summary"
sm.oddHeader.center.font = "Georgia,Bold Italic"
sm.oddHeader.center.size = 12
sm.oddHeader.center.color = SIGH
sm.print_options.horizontalCentered = True
sm.print_title_rows = "2:3"
_nrec = max(1, sum(1 for rr in range(R0, R0 + NREC) if db.cell(rr, 1).value not in (None, "")))
sm.print_area = f"A2:{L(CEND)}{HDR + BLOCK * _nrec}"   # row 1 (title, filter, sort) never prints
tot_px = sum(int(w * 7 + 5) for _, w in COLS)
_blk = PAD_T + NSLOT * (TXT_H + BAR_H) + PAD_B
sm.page_setup.scale = min(100, int((11 - 0.6) * 96 / tot_px * 100 * 0.9),
                          int((8.5 - 1.0 - 0.15) * 72 / (31 + PER_PAGE * _blk + 4) * 100))
sm.oddFooter.left.text = "Blind Tasting Notes — WSET Level 4 SAT"; sm.oddFooter.left.size = 7
sm.oddFooter.right.text = "Page &P of &N"; sm.oddFooter.right.size = 7
sm.freeze_panes = f"B{FIRST_S}"
for shp in (sm, so, ls_):
    shp.protection.sheet = True
    shp.protection.selectLockedCells = False
    shp.protection.selectUnlockedCells = False
ls_.sheet_state = "hidden"
so.sheet_state = "hidden"

# ---- Lexicon --------------------------------------------------------------------
WINE_ = WINE
exec(open("/home/claude/xl/lex_part.py").read().replace("color=WINE", "color=WINE_"))

# ---- How To Use -------------------------------------------------------------------
hw.column_dimensions["A"].width = 3; hw.column_dimensions["B"].width = 100
hw["B2"] = "Blind Tasting Notes — How To Use"; hw["B2"].font = F(size=16, bold=True, color=WINE)
tips = [
    ("Turn on macros", "This workbook uses a small macro for its buttons. When Excel opens it, click Enable Macros "
     "(Mac) or Enable Content (Windows). If Excel blocks it as a downloaded file: right-click the file, Get Info "
     "(Mac) or Properties (Windows), and tick Unblock / allow."),
    ("Entry tab", "Type the tasting Date (e.g. 11/3/26) and the Wine # for the night. Click one radio button per "
     "structural line, tick any BLIC reasons, pick the Color from its drop-down (it lists only the colors for the "
     "Wine Type you picked), and type your notes, guesses and the reveal."),
    ("Save Wine", "Adds the card to the Tasting Log as one row, clears the card and moves to the next Wine #. "
     "If that Date + Wine # is already saved, it asks before replacing it."),
    ("Load Wine / New Wine", "Load Wine pulls a saved Date + Wine # back onto the card so you can edit it, then "
     "Save Wine again. New Wine clears the card and fills in the next free Wine # for the date."),
    ("Tasting Log", "The database: one row per wine. You can edit it directly (it has drop-downs too); cells turn "
     "pink if an entry isn't a valid SAT choice."),
    ("Summary", "One block per wine labeled like 11/3/26, Wine #1: appearance and nose, the Wine Learner structure "
     "dashboard, finish and quality, your notes, and your guess (grape, country, region, vintage) beside the actual answer with a score out of 4. "
     "Prints on US Letter landscape, 3 wines per page (the filter/sort row doesn't print). FILTER: pick a field (e.g. Grape (actual)), then pick a "
     "value from the second drop-down (e.g. Pinot Noir), which lists only values in your Tasting Log; only matching wines show. SORT BY / ORDER reorders what is shown. Holds up to 650 wines."),
    ("Lexicon", "The WSET Level 4 Wine-Lexicon descriptors for aromas and flavors."),
]
r = 4
for k, v in tips:
    hw.cell(r, 2, k).font = F(size=11, bold=True, color=WINE)
    hw.cell(r + 1, 2, v).font = F(size=10)
    hw.cell(r + 1, 2).alignment = Alignment(wrap_text=True, vertical="top")
    hw.row_dimensions[r + 1].height = 44
    r += 3
hw.cell(r, 2, "Adapted from the WSET Level 4 SAT and Wine-Lexicon (Issue 1.2, 2023) © Wine & Spirit "
              "Education Trust. For personal study use.").font = F(size=8, italic=True, color=GREY)
hw.sheet_view.showGridLines = False

# ---- Entry tab: one-screen entry card in the Summary's style -----------------------------
# Radio buttons / tick boxes are Excel form controls (VML) linked to hidden cells; the VBA module
# reads those cells on Save Wine and writes one row to the Tasting Log table.
GRID_PX = 25
GRID_W = (GRID_PX - 5) / 7
NCOL = 54
LINKC = 58                                   # hidden link cells live in columns BD.. (56+)
for c in range(1, NCOL + 1):
    en.column_dimensions[L(c)].width = GRID_W
for c in range(LINKC, LINKC + 6):
    en.column_dimensions[L(c)].hidden = True
en.sheet_view.showGridLines = False
en.sheet_view.zoomScale = 90
en.sheet_properties.tabColor = SIGH

LP = (2, 6, 7, 26)        # left panel: label cols 2-6, options cols 7-25
RP = (29, 33, 34, 53)     # right panel
ROW_PT = 16.5
row_h = {}
def setrow(r, pt):
    row_h[r] = pt
    en.row_dimensions[r].height = pt
def rpx(r):
    return int(round(row_h.get(r, 15) * 4 / 3))

ENTRY_ROWS = 32
for r in range(1, ENTRY_ROWS + 1):
    for c in range(1, NCOL + 1):
        en.cell(r, c).fill = paper_fill
in_fill = PatternFill("solid", fgColor="FFFFFF")
in_side = Side(style="thin", color="CDBFAA")
lab_font_e = Font(name=SERIF, size=8.5, bold=True, italic=True, color=INKH)

def label(r, panel, text, rows=1):
    a, b = panel[0], panel[1]
    x = en.cell(r, a, text); x.font = lab_font_e
    x.alignment = Alignment(horizontal="left", vertical="center" if rows == 1 else "top", wrap_text=True)
    en.merge_cells(start_row=r, start_column=a, end_row=r + rows - 1, end_column=b)

def input_box(r, c0, c1, rows=1, fmt=None, align="left"):
    for rr in range(r, r + rows):
        for cc in range(c0, c1 + 1):
            x = en.cell(rr, cc)
            x.fill = in_fill
            x.border = Border(left=in_side if cc == c0 else None, right=in_side if cc == c1 else None,
                              top=in_side if rr == r else None, bottom=in_side if rr == r + rows - 1 else None)
    x = en.cell(r, c0)
    x.font = F(size=9, color=INKH)
    x.alignment = Alignment(horizontal=align, vertical="top" if rows > 1 else "center", wrap_text=True)
    if fmt:
        x.number_format = fmt
    if rows > 1 or c1 > c0:
        en.merge_cells(start_row=r, start_column=c0, end_row=r + rows - 1, end_column=c1)
    return f"{L(c0)}{r}"

def rule_under(r, panel):
    for cc in range(panel[0], panel[3] + 1):
        x = en.cell(r, cc)
        x.border = Border(bottom=Side(style="thin", color=LINEH))

def section(r, panel, text):
    x = en.cell(r, panel[0], text)
    x.font = F(size=8.5, bold=True, color=SIGH)
    x.alignment = Alignment(horizontal="left", vertical="bottom")
    for cc in range(panel[0], panel[3] + 1):
        en.cell(r, cc).border = Border(bottom=Side(style="medium", color=SIGH))
    en.merge_cells(start_row=r, start_column=panel[0], end_row=r, end_column=panel[3])

radio_specs, text_specs, controls = [], [], []      # controls: (kind, row, x0px, wpx, caption, link, first)
gboxes = []
link_row = [3]
def next_link():
    link_row[0] += 1
    return f"${L(LINKC)}${link_row[0]}"

from PIL import ImageFont as _IF
_cap_font = _IF.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 200)
def cap_px(t):                          # caption width at 8pt, in pixels (Arial metrics)
    return _cap_font.getlength(t) / 200 * 8 * 96 / 72

def place(panel, opts):
    """x positions and widths: grid-aligned when every caption fits a grid slot, otherwise packed."""
    x0 = (panel[2] - 1) * GRID_PX + 2
    area = (panel[3] - panel[2] + 1) * GRID_PX - 4
    need = [int(cap_px(o) * 1.12) + 26 for o in opts]
    slot = area / (6 if len(opts) == 6 else 5)
    if max(need) <= slot - 4:
        return [(int(x0 + k * slot), int(slot) - 4) for k in range(len(opts))], x0, int(len(opts) * slot)
    gap = (area - sum(need)) / max(len(opts) - 1, 1)
    gap = max(2, min(gap, 18))
    out, x = [], x0
    for w in need:
        out.append((int(x), w)); x += w + gap
    assert x - gap <= x0 + area + 1, (opts, x - gap, x0 + area)
    return out, x0, int(x - gap - x0)

def radio_row(r, panel, lab, key, header):
    label(r, panel, lab)
    rule_under(r, panel)
    opts = LISTS[key]
    link = next_link()
    pos, x0, span = place(panel, opts)
    for k, (o, (x, w)) in enumerate(zip(opts, pos)):
        controls.append(("Radio", r, x, w, o, link, k == 0))
    gboxes.append((r, r, x0 - 1, span + 2))
    radio_specs.append((link.replace("$", ""), NM(key), FC[header]))

def color_rows(r, panel):
    """One radio group over three rows (White / Rosé / Red shades) -> sets both Wine Type and Color."""
    link = next_link()
    first = True
    x0 = (panel[2] - 1) * GRID_PX + 2
    area = (panel[3] - panel[2] + 1) * GRID_PX - 4
    for k, (lab, key) in enumerate((("Color \u00b7 White", "ColorWhite"), ("Color \u00b7 Ros\u00e9", "ColorRose"),
                                    ("Color \u00b7 Red", "ColorRed"))):
        label(r + k, panel, lab)
        rule_under(r + k, panel)
        slot = area / 5                       # same 5-column grid on all three color rows
        pos = [(int(x0 + q * slot), int(slot) - 2) for q in range(len(LISTS[key]))]
        for o, (x, w) in zip(LISTS[key], pos):
            controls.append(("Radio", r + k, x, w, o, link, first))
            first = False
    gboxes.append((r, r + 2, x0 - 1, area + 2))
    return link.replace("$", "")

def check_row(r, panel, lab, opts, header):
    label(r, panel, lab)
    rule_under(r, panel)
    pos, x0, span = place(panel, opts + [""])
    links = []
    link_row[0] += 1
    for k, (o, (x, w)) in enumerate(zip(opts, pos)):
        lk = f"${L(LINKC + k)}${link_row[0]}"
        links.append(lk.replace("$", ""))
        controls.append(("Checkbox", r, x, w, o, lk, False))
    return links

def text_row(r, panel, lab, header, rows=1, c1=None, fmt=None, align="left"):
    label(r, panel, lab, rows)
    addr = input_box(r, panel[2], c1 or panel[3], rows, fmt, align)
    text_specs.append((addr, FC[header]))
    return addr

# title + date / wine # + status
setrow(1, 30)
x = en.cell(1, 2, "Blind Tasting Notes — Entry")
x.font = Font(name=SERIF, size=16, bold=True, italic=True, color=SIGH)
x.alignment = Alignment(vertical="center")
en.merge_cells(start_row=1, start_column=2, end_row=1, end_column=20)
setrow(2, 20)
x = en.cell(2, 2, "Date"); x.font = lab_font_e; x.alignment = Alignment(vertical="center")
en.merge_cells("B2:C2")
DATE_ADDR = input_box(2, 4, 7, fmt="m/d/yy", align="center")
x = en.cell(2, 9, "Wine #"); x.font = lab_font_e; x.alignment = Alignment(vertical="center")
en.merge_cells("I2:K2")
NUM_ADDR = input_box(2, 12, 13, align="center")
x = en.cell(2, 15, "Fill in the card, then click Save Wine.")
x.font = F(size=8.5, italic=True, color=MUTEDH); x.alignment = Alignment(vertical="center")
en.merge_cells("O2:AF2")
STATUS_ADDR = "O2"
dvd = DataValidation(type="date", operator="between", formula1="36526", formula2="73051", allow_blank=True,
                     showErrorMessage=True, errorTitle="Date", error="Enter the tasting date, e.g. 11/3/26.")
dvd.add(DATE_ADDR); en.add_data_validation(dvd)
dvn = DataValidation(type="whole", operator="between", formula1="1", formula2="999", allow_blank=True,
                     showErrorMessage=True, errorTitle="Wine #", error="Enter the wine number for the night (1, 2, 3 ...).")
dvn.add(NUM_ADDR); en.add_data_validation(dvn)
setrow(3, 8)

for r in range(4, 31):
    setrow(r, 17)
# left: appearance, nose, structure and palate
section(4, LP, "APPEARANCE")
radio_row(5, LP, "Intensity", "AppInt", "Appearance Intensity")
COLOR_LINK = color_rows(6, LP)
text_row(9, LP, "Appearance Notes", "Appearance Notes")
section(11, LP, "NOSE")
radio_row(12, LP, "Intensity", "NoseInt", "Nose Intensity")
radio_row(13, LP, "Development", "Dev", "Development")
text_row(14, LP, "Aromas", "Aromas", rows=3)
section(18, LP, "STRUCTURE AND PALATE")
radio_row(19, LP, "Sweetness", "Sweet", "Sweetness")
radio_row(20, LP, "Acidity", "Five", "Acidity")
radio_row(21, LP, "Tannin", "Five", "Tannin")
text_row(22, LP, "Tannin Nature", "Tannin Nature")
radio_row(23, LP, "Alcohol", "Alc", "Alcohol")
radio_row(24, LP, "Body", "Body", "Body")
radio_row(25, LP, "Flavor Intensity", "NoseInt", "Flavor Intensity")
radio_row(26, LP, "Finish", "Finish", "Finish")
text_row(27, LP, "Flavors", "Flavors", rows=3)
text_row(30, LP, "Palate Notes", "Palate Notes")
# right: quality & aging, guess, reveal
section(4, RP, "QUALITY AND AGING")
radio_row(5, RP, "Quality", "Quality", "Quality")
BLIC_NAMES = ["Balance", "Length", "Intensity", "Complexity"]
BLIC_LINKS = check_row(6, RP, "Why (BLIC)", BLIC_NAMES, "Why (BLIC)")
text_row(7, RP, "Quality Reasoning", "Quality Reasoning (BLIC)", rows=2)
radio_row(9, RP, "Bottle Aging", "Aging", "Bottle Aging")
text_row(10, RP, "Aging Reasoning", "Aging Reasoning", rows=2)
section(13, RP, "MY GUESS")
text_row(14, RP, "Grape", "Guess: Grape")
text_row(15, RP, "Country", "Guess: Country")
text_row(16, RP, "Region", "Guess: Region")
text_row(17, RP, "Vintage", "Guess: Vintage", c1=RP[2] + 3, align="center")
section(19, RP, "REVEAL \u2014 ACTUAL")
text_row(20, RP, "Producer / Wine", "Producer / Wine Name")
text_row(21, RP, "Grape", "Actual: Grape")
text_row(22, RP, "Country", "Actual: Country")
text_row(23, RP, "Region", "Actual: Region")
text_row(24, RP, "Vintage", "Actual: Vintage", c1=RP[2] + 3, align="center")
setrow(31, 10)
x = en.cell(32, 2, "Save Wine adds the card to the Tasting Log (or replaces the same Date + Wine #).  "
                   "Load Wine pulls a saved wine back in for editing.  New Wine clears the card.")
x.font = F(size=7.5, italic=True, color=MUTEDH)
en.merge_cells(start_row=32, start_column=2, end_row=32, end_column=53)

# ---- VML for the Entry controls ----
COLPX = GRID_PX
def ytop(r):
    return sum(rpx(rr) for rr in range(1, r))
def px_to_col(x):
    return x // COLPX, x % COLPX       # 0-based col, offset
vshapes = []
sid = [1024]
def vshape(objtype, r, x, w, h, dy, caption=None, link=None, first=False, r2=None, dy2=None):
    sid[0] += 1
    r2 = r if r2 is None else r2
    dy2 = dy + h if dy2 is None else dy2
    c0, o0 = px_to_col(x); c1, o1 = px_to_col(x + w)
    left, top = x * 0.75, (ytop(r) + dy) * 0.75
    tb = ""
    if caption is not None:
        tb = ("<v:textbox style='mso-direction-alt:auto' o:singleclick='f'><div style='text-align:left'>"
              f"<font face=\"Arial\" size=\"160\" color=\"#{INKH}\">{caption}</font></div></v:textbox>")
    extra = (f"<x:FmlaLink>{link}</x:FmlaLink>" if link else "") + ("<x:FirstButton/>" if first else "")
    vshapes.append(
        f'<v:shape id="_x0000_s{sid[0]}" type="#_x0000_t201" style="position:absolute;margin-left:{left:.2f}pt;'
        f'margin-top:{top:.2f}pt;width:{w * 0.75:.2f}pt;height:{h * 0.75:.2f}pt;z-index:{sid[0] - 1024}" '
        f'filled="f" fillcolor="window [65]" stroked="f" strokecolor="windowText [64]" o:insetmode="auto">'
        f'<v:path shadowok="t" strokeok="t" fillok="t"/><o:lock v:ext="edit" rotation="t"/>{tb}'
        f'<x:ClientData ObjectType="{objtype}"><x:Anchor>{c0}, {o0}, {r - 1}, {dy}, {c1}, {o1}, {r2 - 1}, {dy2}</x:Anchor>'
        f'<x:AutoFill>False</x:AutoFill><x:AutoLine>False</x:AutoLine>'
        + ("<x:TextVAlign>Center</x:TextVAlign>" if objtype != "GBox" else "")
        + extra + "<x:NoThreeD/></x:ClientData></v:shape>")
for (r, r2, x0, w) in gboxes:                 # group boxes first (they sit behind their buttons)
    h = ytop(r2) + rpx(r2) - 1 - (ytop(r) + 1)
    vshape("GBox", r, x0, w, h, 1, r2=r2, dy2=rpx(r2) - 1)
for kind, r, x, w, cap, link, first in controls:
    h = 18
    vshape(kind, r, x, w, h, (rpx(r) - h) // 2, caption=cap, link=link, first=first)
ENTRY_VML = ('<xml xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
             'xmlns:x="urn:schemas-microsoft-com:office:excel">'
             '<o:shapelayout v:ext="edit"><o:idmap v:ext="edit" data="1"/></o:shapelayout>'
             '<v:shapetype id="_x0000_t201" coordsize="21600,21600" o:spt="201" path="m,l,21600r21600,l21600,xe">'
             '<v:stroke joinstyle="miter"/><v:path shadowok="f" o:extrusionok="f" strokeok="f" fillok="f" '
             'o:connecttype="rect"/><o:lock v:ext="edit" shapetype="t"/></v:shapetype>'
             + "".join(vshapes) + "</xml>")

# ---- DrawingML buttons (macro-assigned rounded rectangles) ----
EMU = 9525
def btn(idn, name, caption, macro, c0, c1, fill, ink, outline):
    y0, y1 = 6, ytop(3) - 4
    ln = (f'<a:ln w="12700"><a:solidFill><a:srgbClr val="{outline}"/></a:solidFill></a:ln>'
          if outline else '<a:ln><a:noFill/></a:ln>')
    return (f'<xdr:twoCellAnchor editAs="absolute"><xdr:from><xdr:col>{c0}</xdr:col><xdr:colOff>0</xdr:colOff>'
            f'<xdr:row>0</xdr:row><xdr:rowOff>{y0 * EMU}</xdr:rowOff></xdr:from><xdr:to><xdr:col>{c1}</xdr:col>'
            f'<xdr:colOff>0</xdr:colOff><xdr:row>1</xdr:row><xdr:rowOff>{(y1 - rpx(1)) * EMU}</xdr:rowOff></xdr:to>'
            f'<xdr:sp macro="[0]!{macro}" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{idn}" name="{name}"/>'
            f'<xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm>'
            f'<a:prstGeom prst="roundRect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
            f'{ln}</xdr:spPr><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" wrap="square" '
            f'lIns="0" rIns="0" rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="ctr"/><a:r>'
            f'<a:rPr lang="en-US" sz="1050" b="1"><a:solidFill><a:srgbClr val="{ink}"/></a:solidFill>'
            f'<a:latin typeface="Arial"/></a:rPr><a:t>{caption}</a:t></a:r></a:p></xdr:txBody></xdr:sp>'
            f'<xdr:clientData/></xdr:twoCellAnchor>')
ENTRY_DRAWING = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
                 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                 + btn(2, "Save Wine", "Save Wine", "SaveWine", 37, 42, SIGH, "FFFFFF", None)
                 + btn(3, "Load Wine", "Load Wine", "LoadWine", 43, 48, "FFFFFF", SIGH, SIGH)
                 + btn(4, "New Wine", "New Wine", "NewWine", 49, 53, "FFFFFF", SIGH, SIGH)
                 + "</xdr:wsDr>")

# ---- VBA ----
LINK_RANGE = f"{L(LINKC)}4:{L(LINKC + 5)}{link_row[0] + 1}"
RADIO_SPEC = ";".join(f"{a}|{n}|{c}" for a, n, c in radio_specs)
TEXT_SPEC = ";".join(f"{a}|{c}" for a, c in text_specs)
assert len(RADIO_SPEC) < 900 and len(TEXT_SPEC) < 900
VBA_MODULE = r'''Option Explicit
' Blind Tasting Notes -- entry card macros (no add-ins, no external references).

Private Const FORM_SHEET As String = "Entry"
Private Const DB_SHEET As String = "Tasting Log"
Private Const SUM_SHEET As String = "Summary"
Private mStep As String
Private Const DB_FIRST As Long = %R0%
Private Const DB_COLS As Long = %NF%
Private Const DATE_CELL As String = "%DATE%"
Private Const NUM_CELL As String = "%NUM%"
Private Const STATUS_CELL As String = "%STATUS%"
Private Const LINK_RANGE As String = "%LINKS%"
Private Const RADIO_SPEC As String = "%RADIO%"
Private Const TEXT_SPEC As String = "%TEXT%"
Private Const BLIC_LINKS As String = "%BLICL%"
Private Const BLIC_NAMES As String = "%BLICN%"
Private Const BLIC_COL As Long = %BLICC%
Private Const COLOR_LINK As String = "%CLINK%"
Private Const COLOR_COL As Long = %CCOL%
Private Const TYPE_COL As Long = %TCOL%
Private Const SUM_LAST_COL As String = "%SUMCOL%"
Private Const SUM_HDR As Long = %SUMHDR%
Private Const SUM_BLOCK As Long = %SUMBLOCK%
Private Const SUM_MAX As Long = %SUMMAX%
Private Const SUM_PER As Long = %SUMPER%

Private Function FormWs() As Worksheet
    Set FormWs = ThisWorkbook.Worksheets(FORM_SHEET)
End Function

Private Function DbWs() As Worksheet
    Set DbWs = ThisWorkbook.Worksheets(DB_SHEET)
End Function

Private Function LastRow() As Long
    ' last row holding a Date or Wine # (scans the first 2,000 record rows in memory)
    Dim v As Variant, i As Long
    v = DbWs.Range(DbWs.Cells(DB_FIRST, 1), DbWs.Cells(DB_FIRST + 1999, 2)).Value
    LastRow = DB_FIRST - 1
    For i = UBound(v, 1) To 1 Step -1
        If Len(CStr(v(i, 1))) > 0 Or Len(CStr(v(i, 2))) > 0 Then
            LastRow = DB_FIRST + i - 1
            Exit Function
        End If
    Next i
End Function

Private Function RecordRange(ByVal r As Long) As Range
    Set RecordRange = DbWs.Range(DbWs.Cells(r, 1), DbWs.Cells(r, DB_COLS))
End Function

Private Sub Screen(ByVal onOff As Boolean)
    On Error Resume Next
    Application.ScreenUpdating = onOff
End Sub

Private Sub ShowStatus(ByVal msg As String)
    FormWs.Range(STATUS_CELL).Value = msg
End Sub

Private Function ListItem(ByVal listName As String, ByVal idx As Long) As String
    Dim r As Range
    Set r = ThisWorkbook.Names(listName).RefersToRange
    If idx >= 1 And idx <= r.Rows.Count Then
        ListItem = CStr(r.Cells(idx, 1).Value)
    Else
        ListItem = ""
    End If
End Function

Private Function ListIndex(ByVal listName As String, ByVal v As String) As Long
    Dim r As Range, i As Long
    Set r = ThisWorkbook.Names(listName).RefersToRange
    ListIndex = 0
    For i = 1 To r.Rows.Count
        If StrComp(CStr(r.Cells(i, 1).Value), Trim$(v), vbTextCompare) = 0 Then
            ListIndex = i
            Exit Function
        End If
    Next i
End Function

Private Function IsTicked(ByVal v As Variant) As Boolean
    IsTicked = False
    If VarType(v) = vbBoolean Then
        IsTicked = v
    ElseIf IsNumeric(v) And Not IsEmpty(v) Then
        IsTicked = (CDbl(v) <> 0)
    End If
End Function

Private Function DaySerial(ByVal v As Variant) As Long
    ' Date in a cell -> whole-day serial number; -1 if it isn't a date.
    DaySerial = -1
    If IsEmpty(v) Then Exit Function
    If VarType(v) = vbDate Then
        DaySerial = CLng(Int(CDbl(v)))
    ElseIf IsNumeric(v) Then
        If CDbl(v) > 20000 And CDbl(v) < 100000 Then DaySerial = CLng(Int(CDbl(v)))
    ElseIf IsDate(v) Then
        DaySerial = CLng(Int(CDbl(CDate(v))))
    End If
End Function

Private Function ColorIndex(ByVal colorName As String, ByVal wineType As String) As Long
    Dim c As Range, t As Range, i As Long
    Set c = ThisWorkbook.Names("L_ColorCombo").RefersToRange
    Set t = ThisWorkbook.Names("L_ColorComboType").RefersToRange
    ColorIndex = 0
    If Len(Trim$(colorName)) = 0 Then Exit Function
    For i = 1 To c.Rows.Count
        If StrComp(CStr(c.Cells(i, 1).Value), Trim$(colorName), vbTextCompare) = 0 Then
            If Len(Trim$(wineType)) = 0 Or StrComp(CStr(t.Cells(i, 1).Value), Trim$(wineType), vbTextCompare) = 0 Then
                ColorIndex = i
                Exit Function
            End If
        End If
    Next i
End Function

Private Function SameWine(ByVal dv As Variant, ByVal nv As Variant, ByVal d As Date, ByVal n As Long) As Boolean
    SameWine = False
    If IsEmpty(nv) Then Exit Function
    If Not IsNumeric(nv) Then Exit Function
    If DaySerial(dv) = CLng(Int(CDbl(d))) And CLng(nv) = n Then SameWine = True
End Function

Private Function FindRow(ByVal d As Date, ByVal n As Long) As Long
    Dim ws As Worksheet, i As Long
    Set ws = DbWs
    FindRow = 0
    For i = DB_FIRST To LastRow()
        mStep = "same " & i
        If SameWine(ws.Cells(i, 1).Value, ws.Cells(i, 2).Value, d, n) Then
            FindRow = i
            Exit Function
        End If
    Next i
End Function


Private Function NextNumber(ByVal d As Date) As Long
    Dim ws As Worksheet, i As Long, m As Long, nv As Variant
    Set ws = DbWs
    m = 0
    For i = DB_FIRST To LastRow()
        nv = ws.Cells(i, 2).Value
        If Not IsEmpty(nv) And IsNumeric(nv) Then
            If SameWine(ws.Cells(i, 1).Value, nv, d, CLng(nv)) Then
                If CLng(nv) > m Then m = CLng(nv)
            End If
        End If
    Next i
    NextNumber = m + 1
End Function

Private Function ReadKeys(ByRef d As Date, ByRef n As Long) As Boolean
    Dim v As Variant
    ReadKeys = False
    v = FormWs.Range(DATE_CELL).Value
    If DaySerial(v) < 0 Then
        MsgBox "Enter the tasting date first (for example 11/3/26).", vbExclamation, "Blind Tasting"
        Exit Function
    End If
    d = CDate(DaySerial(v))
    v = FormWs.Range(NUM_CELL).Value
    If IsEmpty(v) Or Not IsNumeric(v) Then
        MsgBox "Enter the wine number for the night (1, 2, 3 ...).", vbExclamation, "Blind Tasting"
        Exit Function
    End If
    n = CLng(v)
    ReadKeys = True
End Function

Public Sub SaveWine()
    Dim d As Date, n As Long, r As Long
    On Error GoTo Fail
    If Not ReadKeys(d, n) Then Exit Sub
    mStep = "find"
    r = FindRow(d, n)
    If r > 0 Then
        If MsgBox(Format$(d, "m/d/yy") & ", Wine #" & n & " is already saved." & vbCrLf & _
                  "Replace it with what's on the card?", vbYesNo + vbQuestion, "Blind Tasting") = vbNo Then Exit Sub
    Else
        r = LastRow() + 1
    End If
    Screen False
    mStep = "write row " & r
    WriteRecord RecordRange(r), d, n
    mStep = "clear"
    ClearCard
    FormWs.Range(NUM_CELL).Value = n + 1
    mStep = "print area"
    UpdatePrintArea
    Screen True
    ShowStatus "Saved " & Format$(d, "m/d/yy") & ", Wine #" & n & ".  Ready for Wine #" & (n + 1) & "."
    Exit Sub
Fail:
    Screen True
    ShowStatus "Problem (" & mStep & "): " & Err.Description
    MsgBox "Something went wrong: " & Err.Description, vbExclamation, "Blind Tasting"
End Sub

Private Sub WriteRecord(ByVal rw As Range, ByVal d As Date, ByVal n As Long)
    Dim ws As Worksheet, spec As Variant, parts As Variant, nm As Variant, i As Long, idx As Variant, s As String
    Set ws = FormWs
    rw.Cells(1, 1).Value = d
    rw.Cells(1, 1).NumberFormat = "m/d/yy"
    rw.Cells(1, 2).Value = n
    mStep = "radio"
    For Each spec In Split(RADIO_SPEC, ";")
        parts = Split(spec, "|")
        idx = ws.Range(parts(0)).Value
        s = ""
        If Not IsEmpty(idx) Then
            If IsNumeric(idx) Then s = ListItem(CStr(parts(1)), CLng(idx))
        End If
        rw.Cells(1, CLng(parts(2))).Value = s
    Next spec
    mStep = "color"
    idx = ws.Range(COLOR_LINK).Value
    s = ""
    rw.Cells(1, TYPE_COL).Value = ""
    If Not IsEmpty(idx) Then
        If IsNumeric(idx) Then
            If CLng(idx) >= 1 Then
                s = ListItem("L_ColorCombo", CLng(idx))
                rw.Cells(1, TYPE_COL).Value = ListItem("L_ColorComboType", CLng(idx))
            End If
        End If
    End If
    rw.Cells(1, COLOR_COL).Value = s
    mStep = "text"
    For Each spec In Split(TEXT_SPEC, ";")
        parts = Split(spec, "|")
        rw.Cells(1, CLng(parts(1))).Value = ws.Range(parts(0)).Value
    Next spec
    mStep = "blic"
    parts = Split(BLIC_LINKS, ",")
    nm = Split(BLIC_NAMES, ",")
    s = ""
    For i = 0 To UBound(parts)
        If IsTicked(ws.Range(parts(i)).Value) Then
            If Len(s) > 0 Then s = s & ", "
            s = s & nm(i)
        End If
    Next i
    rw.Cells(1, BLIC_COL).Value = s
End Sub

Public Sub LoadWine()
    Dim d As Date, n As Long, r As Long, rw As Range, ws As Worksheet
    Dim spec As Variant, parts As Variant, nm As Variant, i As Long, v As String
    On Error GoTo Fail
    If Not ReadKeys(d, n) Then Exit Sub
    r = FindRow(d, n)
    If r = 0 Then
        MsgBox "No saved wine for " & Format$(d, "m/d/yy") & ", Wine #" & n & ".", vbInformation, "Blind Tasting"
        Exit Sub
    End If
    Set rw = RecordRange(r)
    Set ws = FormWs
    Screen False
    ClearCard
    For Each spec In Split(RADIO_SPEC, ";")
        parts = Split(spec, "|")
        i = ListIndex(CStr(parts(1)), CStr(rw.Cells(1, CLng(parts(2))).Value))
        If i > 0 Then ws.Range(parts(0)).Value = i
    Next spec
    i = ColorIndex(CStr(rw.Cells(1, COLOR_COL).Value), CStr(rw.Cells(1, TYPE_COL).Value))
    If i > 0 Then ws.Range(COLOR_LINK).Value = i
    For Each spec In Split(TEXT_SPEC, ";")
        parts = Split(spec, "|")
        ws.Range(parts(0)).Value = rw.Cells(1, CLng(parts(1))).Value
    Next spec
    parts = Split(BLIC_LINKS, ",")
    nm = Split(BLIC_NAMES, ",")
    v = CStr(rw.Cells(1, BLIC_COL).Value)
    For i = 0 To UBound(parts)
        ws.Range(parts(i)).Value = (InStr(1, v, CStr(nm(i)), vbTextCompare) > 0)
    Next i
    Screen True
    ShowStatus "Loaded " & Format$(d, "m/d/yy") & ", Wine #" & n & ".  Edit it, then click Save Wine to update."
    Exit Sub
Fail:
    Screen True
    ShowStatus "Problem (" & mStep & "): " & Err.Description
    MsgBox "Something went wrong: " & Err.Description, vbExclamation, "Blind Tasting"
End Sub

Public Sub NewWine()
    Dim v As Variant
    On Error GoTo Fail
    ClearCard
    v = FormWs.Range(DATE_CELL).Value
    If DaySerial(v) >= 0 Then
        FormWs.Range(NUM_CELL).Value = NextNumber(CDate(DaySerial(v)))
    Else
        FormWs.Range(NUM_CELL).ClearContents
    End If
    ShowStatus "Card cleared.  Fill it in, then click Save Wine."
    Exit Sub
Fail:
    Screen True
    ShowStatus "Problem (" & mStep & "): " & Err.Description
    MsgBox "Something went wrong: " & Err.Description, vbExclamation, "Blind Tasting"
End Sub

Private Sub ClearCard()
    Dim ws As Worksheet, spec As Variant, parts As Variant
    Set ws = FormWs
    ResetControls
    ws.Range(LINK_RANGE).ClearContents
    For Each spec In Split(TEXT_SPEC, ";")
        parts = Split(spec, "|")
        ws.Range(parts(0)).MergeArea.ClearContents
    Next spec
End Sub

Public Sub ResetControls()
    Dim shp As Shape
    On Error Resume Next
    For Each shp In FormWs.Shapes
        If shp.Type = 8 Then
            Select Case shp.FormControlType
                Case xlOptionButton, xlCheckBox
                    shp.ControlFormat.Value = xlOff
                Case xlGroupBox
                    shp.Visible = False
            End Select
        End If
    Next shp
    On Error GoTo 0
End Sub

Public Sub UpdatePrintArea()
    Dim n As Long, ws As Worksheet
    On Error Resume Next
    ThisWorkbook.Worksheets("Sort").Calculate
    n = Application.WorksheetFunction.CountIf(ThisWorkbook.Worksheets("Sort").Range("B2:B%SLAST%"), True)
    If n < 1 Then n = 1
    If n > SUM_MAX Then n = SUM_MAX
    Set ws = ThisWorkbook.Worksheets(SUM_SHEET)
    ws.PageSetup.PrintArea = "$A$2:$" & SUM_LAST_COL & "$" & (SUM_HDR + SUM_BLOCK * n)
    Dim w As Double, h As Double, aw As Double, ah As Double, z As Double
    w = ws.Range("A1:" & SUM_LAST_COL & "1").Width
    h = ws.Range(ws.Rows(2), ws.Rows(SUM_HDR)).Height + _
        ws.Range(ws.Rows(SUM_HDR + 1), ws.Rows(SUM_HDR + SUM_BLOCK * SUM_PER)).Height
    With ws.PageSetup
        aw = Application.InchesToPoints(11) - .LeftMargin - .RightMargin
        ah = Application.InchesToPoints(8.5) - .TopMargin - .BottomMargin
        z = 100 * aw / w
        If 100 * ah / h < z Then z = 100 * ah / h
        z = Int(z) - 1
        If z > 100 Then z = 100
        If z < 10 Then z = 10
        .Zoom = z
    End With
    On Error GoTo 0
End Sub
'''
for k, v in {"%DATE%": DATE_ADDR, "%NUM%": NUM_ADDR, "%STATUS%": STATUS_ADDR, "%LINKS%": LINK_RANGE,
             "%RADIO%": RADIO_SPEC, "%TEXT%": TEXT_SPEC, "%BLICL%": ",".join(BLIC_LINKS),
             "%BLICN%": ",".join(BLIC_NAMES), "%BLICC%": str(FC["Why (BLIC)"]), "%SUMCOL%": L(CEND),
             "%SUMHDR%": str(HDR), "%SUMBLOCK%": str(BLOCK), "%SUMMAX%": str(NREC), "%SUMPER%": str(PER_PAGE), "%R0%": str(R0), "%SLAST%": str(SLAST), "%NF%": str(NF),
             "%CLINK%": COLOR_LINK, "%CCOL%": str(FC["Color"]), "%TCOL%": str(FC["Wine Type"])}.items():
    VBA_MODULE = VBA_MODULE.replace(k, v)
assert "%" not in VBA_MODULE.replace("% ", "")
VBA_THISWORKBOOK = '''Option Explicit

Private Sub Workbook_Open()
    On Error Resume Next
    TastingForm.ResetControls
    TastingForm.UpdatePrintArea
    Me.Worksheets("Entry").Activate
End Sub
'''
SHEET_CODENAMES = {"How To Use": "Sheet1", "Entry": "Sheet2", "Summary": "Sheet3", "Tasting Log": "Sheet4",
                   "Lexicon": "Sheet5", "Lists": "Sheet6", "Sort": "Sheet7"}
for ws_ in wb.worksheets:
    ws_.sheet_properties.codeName = SHEET_CODENAMES[ws_.title]
wb.code_name = "ThisWorkbook"

wb.active = 1  # Entry
wb.calculation.fullCalcOnLoad = True
TMP = OUT + ".base.xlsx"
wb.save(TMP)

# ---- package as .xlsm: data bars, Entry controls + buttons, VBA project ----------------
import zipfile, importlib.util, os
spec_ = importlib.util.spec_from_file_location("vba_bin", "/home/claude/xl/vba_bin.py")
vba_bin = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(vba_bin)
modules = [("ThisWorkbook", "workbook", VBA_THISWORKBOOK)]
for ws_ in wb.worksheets:
    body_ = "Option Explicit\n"
    if ws_.title == "Summary":
        body_ += ("\nPrivate Sub Worksheet_Change(ByVal Target As Range)\n"
                  "    If Not Intersect(Target, Me.Range(\"J1,L1,O1:Q1\")) Is Nothing Then TastingForm.UpdatePrintArea\n"
                  "End Sub\n")
    modules.append((SHEET_CODENAMES[ws_.title], "sheet", body_))
modules.append(("TastingForm", "std", VBA_MODULE))
VBA_BIN = vba_bin.build_vba_project(modules)
open(OUT + ".vba.bas", "w").write(VBA_MODULE)

zin = zipfile.ZipFile(TMP)
wbxml = zin.read("xl/workbook.xml").decode()
rels = zin.read("xl/_rels/workbook.xml.rels").decode()
def part_for(title):
    rid = re.search(rf'<sheet[^>]*name="{re.escape(title)}"[^>]*r:id="(rId\d+)"', wbxml).group(1)
    tgt = re.search(rf'<Relationship[^>]*Id="{rid}"[^>]*Target="([^"]+)"', rels) or \
          re.search(rf'<Relationship[^>]*Target="([^"]+)"[^>]*Id="{rid}"', rels)
    return "xl/" + tgt.group(1).lstrip("/").replace("xl/", "")
summary_part = part_for("Summary")
entry_part = part_for("Entry")
entry_rels = entry_part.replace("worksheets/", "worksheets/_rels/") + ".rels"
DB_ID = "{6D1A3654-0000-4000-8000-000000000001}"
X14 = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
cf = (f'<conditionalFormatting sqref="{DATABAR_SQREF}"><cfRule type="dataBar" priority="900">'
      f'<dataBar minLength="0" maxLength="100" showValue="0"><cfvo type="num" val="0"/><cfvo type="num" val="1"/>'
      f'<color rgb="FF{SIGH}"/></dataBar><extLst><ext uri="{{B025F937-C7B1-47D3-B67F-A62EFF666E3E}}" '
      f'xmlns:x14="{X14}"><x14:id>{DB_ID}</x14:id></ext></extLst></cfRule></conditionalFormatting>')
ext = (f'<extLst><ext uri="{{78C0D931-6437-407d-A8EE-F0AAD7539E65}}" xmlns:x14="{X14}">'
       f'<x14:conditionalFormattings><x14:conditionalFormatting '
       f'xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main">'
       f'<x14:cfRule type="dataBar" id="{DB_ID}"><x14:dataBar minLength="0" maxLength="100" gradient="0" '
       f'axisPosition="none"><x14:cfvo type="num"><xm:f>0</xm:f></x14:cfvo>'
       f'<x14:cfvo type="num"><xm:f>1</xm:f></x14:cfvo><x14:negativeFillColor rgb="FFFF0000"/>'
       f'<x14:axisColor rgb="FF000000"/></x14:dataBar></x14:cfRule><xm:sqref>{DATABAR_SQREF}</xm:sqref>'
       f'</x14:conditionalFormatting></x14:conditionalFormattings></ext></extLst>')
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
entry_rel_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rIdEDr" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawingE1.xml"/>'
                 '<Relationship Id="rIdEVml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/vmlDrawing" Target="../drawings/vmlDrawingE1.vml"/>'
                 '</Relationships>')
names = zin.namelist()
assert entry_rels not in names
zout = zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED)
for nm in names:
    data = zin.read(nm)
    if nm == summary_part:
        s = data.decode()
        assert "<extLst" not in s
        m = re.search(r"<conditionalFormatting|<dataValidations|<hyperlinks|<printOptions|<pageMargins", s)
        s = s[:m.start()] + cf + s[m.start():]
        s = s.replace("</worksheet>", ext + "</worksheet>")
        data = s.encode()
    elif nm == entry_part:
        s = data.decode()
        if 'xmlns:r=' not in s[:600]:
            s = s.replace("<worksheet ", f'<worksheet xmlns:r="{REL_NS}" ', 1)
        tag = '<drawing r:id="rIdEDr"/><legacyDrawing r:id="rIdEVml"/>'
        if os.environ.get('NOCTRL'): tag = '<drawing r:id="rIdEDr"/>'
        m = re.search(r"<(tableParts|extLst)", s)
        s = s[:m.start()] + tag + s[m.start():] if m else s.replace("</worksheet>", tag + "</worksheet>")
        data = s.encode()
    elif nm == "xl/workbook.xml":
        s = data.decode()
        if "codeName=" not in s:
            s = re.sub(r"<workbookPr", '<workbookPr codeName="ThisWorkbook"', s, 1) if "<workbookPr" in s else \
                s.replace("<bookViews>", '<workbookPr codeName="ThisWorkbook"/><bookViews>', 1)
        data = s.encode()
    elif nm == "xl/_rels/workbook.xml.rels":
        s = data.decode().replace("</Relationships>",
            '<Relationship Id="rIdVBA1" Type="http://schemas.microsoft.com/office/2006/relationships/vbaProject" '
            'Target="vbaProject.bin"/></Relationships>')
        data = s.encode()
    elif nm == "[Content_Types].xml":
        s = data.decode()
        s = s.replace("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
                      "application/vnd.ms-excel.sheet.macroEnabled.main+xml")
        adds = ""
        if 'Extension="vml"' not in s:
            adds += '<Default Extension="vml" ContentType="application/vnd.openxmlformats-officedocument.vmlDrawing"/>'
        if 'Extension="bin"' not in s:
            adds += '<Default Extension="bin" ContentType="application/vnd.ms-office.vbaProject"/>'
        s = s.replace("<Default ", adds + "<Default ", 1)
        s = s.replace("</Types>", '<Override PartName="/xl/drawings/drawingE1.xml" '
                      'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/></Types>')
        data = s.encode()
    zout.writestr(nm, data)
zout.writestr(entry_rels, entry_rel_xml)
zout.writestr("xl/drawings/vmlDrawingE1.vml", ENTRY_VML)
zout.writestr("xl/drawings/drawingE1.xml", ENTRY_DRAWING)
zout.writestr("xl/vbaProject.bin", VBA_BIN)
zout.close()
print("summary scale:", sm.page_setup.scale, "fields:", NF, "controls:", len(controls), "groups:", len(gboxes),
      "vba bytes:", len(VBA_BIN))
