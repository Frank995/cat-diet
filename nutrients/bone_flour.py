"""Nutritional values of GRAU Bonemeal (naturreines Knochenmehl, 100% ground bone meal) from:

- https://www.grau-generationpet.de/00001073/bonemeal-naturreines-knochenmehl-175-g

Basis: 100 g bonemeal powder as sold (official manufacturer analytical constituents:
Rohprotein 0.7%, Fettgehalt 0.3%, Rohfaser 0.0%, Rohasche 72.6%, Feuchtigkeit 2.3%,
Calcium 23.8%, Phosphor 17.6%, Natrium 0.02%).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Composition is 100% ground bones (de-gelatinized / steamed bone meal, Ca:P mass
      ratio 1.35:1, molar ratio ~1.04:1, consistent with hydrated calcium phosphate /
      carbonated hydroxyapatite).
    - No amino acid or fatty acid breakdown is provided by the manufacturer; total
      crude protein (0.7 g) and crude fat (0.3 g) are placed in their respective
      'others' residuals.
    - Declared minerals (Ca 23800 mg, P 17600 mg, Na 20 mg) sum to 41420 mg / 100 g;
      the remaining 31180 mg / 100 g of crude ash (72600 mg total) is placed in
      ashes['others'] (primarily phosphate oxygen, magnesium, and trace bone minerals).
    - Proximate sections sum to 75.9 g / 100 g rather than ~100 g / 100 g because
      Feuchtigkeit (2.3%) captures free surface moisture at 103 C while Rohasche
      (72.6%) is measured after ignition at 550 C, which drives off ~24.1 g / 100 g
      of chemically bound water of crystallization and carbonate/hydroxyl groups from
      the bone mineral matrix. This unaccounted mass is intentionally NOT placed in
      carbs['others'] (which would falsely inflate NFE/calories) or ashes['others']
      (which would exceed declared crude ash). In run_optimizer.py, configure with
      mass_from_table=False (as done for eggshells).
    - Iodine is 0.0 (steamed de-gelatinized bone mineral matrix contains negligible/unreported iodine).
"""

TABLE = {
    "proteins": {
        "others": 0.700000,
    },
    "fats": {
        "saturated": {
            "others": 0.000000,
        },
        "monounsaturated": {
            "others": 0.000000,
        },
        "polyunsaturated": {
            "others": 0.000000,
        },
        "others": 0.300000,
    },
    "ashes": {
        "calcium": 23800.0,
        "iodine": 0.000000,
        "phosphorus": 17600.0,
        "sodium": 20.0000,
        "others": 31180.0,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {},
    "others": {},
    "water": 2.30000,
}
