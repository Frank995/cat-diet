"""Nutritional values of commercial dried pork & apple omelette crumble/topper.

Source:
    Manufacturer proximate label ("Proteina Grezza 22%, Grassi Grezzi 31%,
    Fibra Grezza 4%, Ceneri Grezze 4.5%, Umidità 5.3%").

Basis: 100 g dried product as sold.

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - No amino-acid, fatty-acid, mineral, or vitamin breakdown is provided on
      the label, so all proximate fractions are stored conservatively under
      each section's `others` residual (0 credited toward essential amino acids,
      essential fatty acids, minerals, or vitamins).
    - NFE (carbs['others'] = 33.2 g/100 g, primarily from dried apple) is
      computed by difference: 100 - (22.0 + 31.0 + 4.0 + 4.5 + 5.3) = 33.2 g.
"""

TABLE = {
    "proteins": {
        "others": 22.0,
    },
    "fats": {
        "others": 31.0,
    },
    "ashes": {
        "others": 4500.0,
    },
    "carbs": {
        "fibers": {
            "others": 4.0,
        },
        "others": 33.2,
    },
    "vitamins": {},
    "others": {},
    "water": 5.3,
}
