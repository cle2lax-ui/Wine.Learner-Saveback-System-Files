# ---- Lexicon sheet --------------------------------------------------------------
LEX = [
    ("Primary Aromas and Flavors", "The aromas and flavors of the grape and alcoholic fermentation", [
        ("Floral", "blossom, elderflower, honeysuckle, jasmine, rose, violet"),
        ("Green fruit", "apple, pear, gooseberry, grape"),
        ("Citrus fruit", "grapefruit, lemon, lime, orange"),
        ("Stone fruit", "peach, apricot, nectarine"),
        ("Tropical fruit", "banana, lychee, mango, melon, passion fruit, pineapple"),
        ("Red fruit", "redcurrant, cranberry, raspberry, strawberry, red cherry, red plum"),
        ("Black fruit", "blackcurrant, blackberry, blueberry, black cherry, black plum"),
        ("Herbaceous", "green bell pepper (capsicum), grass, tomato leaf, asparagus"),
        ("Herbal", "eucalyptus, mint, fennel, dill, dried herbs (e.g. thyme, oregano)"),
        ("Spice", "black/white pepper, licorice, cinnamon"),
        ("Fruit ripeness", "unripe fruit, ripe fruit, dried fruit, cooked fruit"),
        ("Other", "e.g. simple, wet stones, candy"),
    ]),
    ("Secondary Aromas and Flavors", "The aromas and flavors of post-fermentation winemaking", [
        ("Yeast (lees, autolysis, flor)", "biscuit/graham cracker, bread, toasted bread, pastry, brioche, "
                                          "bread dough, cheese, yogurt, acetaldehyde"),
        ("Malolactic conversion", "butter, cheese, cream"),
        ("Oak", "vanilla, cloves, coconut, cedar, charred wood, smoke, chocolate, coffee"),
    ]),
    ("Tertiary Aromas and Flavors", "The aromas and flavors of maturation", [
        ("Red wine", "dried fruit (e.g. prune, raisin, fig), cooked fruit (e.g. cooked plum, cooked cherry), "
                     "leather, earth, mushroom, meat, tobacco, wet leaves, forest floor, caramel"),
        ("White wine", "dried fruit (e.g. dried apricot, raisin), orange marmalade, petrol (gasoline), "
                       "cinnamon, ginger, nutmeg, almond, hazelnut, honey, caramel"),
        ("Deliberately oxidized wines", "almond, hazelnut, walnut, chocolate, coffee, caramel"),
    ]),
]
lx["A1"] = "Wine-Lexicon"; lx["A1"].font = F(size=16, bold=True, color=WINE)
lx["A2"] = "Supporting the WSET Level 4 Systematic Approach to Tasting Wine"
lx["A2"].font = F(size=9, italic=True, color=GREY)
lx.column_dimensions["A"].width = 30; lx.column_dimensions["B"].width = 95
r = 4
for head, desc, items in LEX:
    lx.cell(r, 1, head).font = F(size=11, bold=True, color=WINE)
    lx.cell(r, 2, desc).font = F(size=9, italic=True, color=GREY)
    for c in (1, 2):
        lx.cell(r, c).fill = PatternFill("solid", fgColor=TINT)
        lx.cell(r, c).alignment = Alignment(vertical="center")
    lx.row_dimensions[r].height = 20
    r += 1
    for k, v in items:
        lx.cell(r, 1, k).font = F(size=10, bold=True)
        lx.cell(r, 2, tc(v)).font = F(size=10)
        for c in (1, 2):
            lx.cell(r, c).border = Border(bottom=hair)
            lx.cell(r, c).alignment = Alignment(vertical="top", wrap_text=True)
        r += 1
    r += 1
lx.sheet_view.showGridLines = False
