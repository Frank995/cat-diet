"""Nutritional values of wheat germ oil (Triticum aestivum / T. vulgare) from:

- https://www.nutritionvalue.org/Oil%2C_wheat_germ_nutritional_value.html
- USDA SR Legacy NDB 04038 ("Oil, wheat germ").
- Cereal seed oil lipid literature for Triticum fatty acid isomers (C16:1 n-7 palmitoleic,
  C18:1 n-9 oleic with trace cis-vaccenic C18:1 n-7, C18:2 n-6 linoleic, C18:3 n-3 ALA).
- Norwegian Food Composition Table (Matvaretabellen, "Hvetekimolje") for pure vegetable oil iodine.

Basis: 100 g wheat germ oil, normalized from the source's 224.0 g (1 cup) serving
(factor 0.446429).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Fatty acid isomer resolution: C16:1 is assigned to palmitoleic_acid (cis-9 C16:1 n-7),
      C18:1 to oleic_acid (cis-9 C18:1 n-9; GC analyses of wheat germ oil also detect minor
      cis-vaccenic acid C18:1 n-7 <0.5% included within USDA's undifferentiated 18:1),
      C18:2 to linoleic_acid (cis,cis-9,12 C18:2 n-6), and C18:3 to alpha_linolenic_acid
      (all-cis-9,12,15 C18:3 n-3).
    - saturated['others'] (1.60 g/100 g) captures minor long-chain SFAs (C20:0 arachidic,
      C22:0 behenic, C24:0 lignoceric) omitted as individual rows in USDA NDB 04038; note also
      that GC literature often detects ~0.8-1.4% gondoic acid (C20:1 n-9), which USDA NDB 04038
      lists as 0.000 g.
    - fats['others'] (4.40 g/100 g) represents the triglyceride glycerol backbone (~4.4% of mass)
      and minor unsaponifiable lipids (phytosterols, policosanols, tocopherols), reconciling to
      exact 100.0 g total fat.
    - Vitamin E: USDA NDB 04038 quantifies alpha-tocopherol only (149.402 mg/100 g = 222.6 IU/100 g
      natural d-alpha-tocopherol); cold-pressed wheat germ oil additionally contains ~30-60 mg/100 g
      beta-tocopherol not tabulated here.
    - Iodine is 0.0 (pure plant triglyceride oil; negligible/below detection).
"""

TABLE = {
    "proteins": {
        "others": 0.000000,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.100000,
            "palmitic_acid": 16.6000,
            "stearic_acid": 0.500000,
            "others": 1.60000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.500000,
            "oleic_acid": 14.6000,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 54.8000,
            "alpha_linolenic_acid": 6.90000,
            "others": 0.000000,
        },
        "others": 4.40000,
    },
    "ashes": {
        "iodine": 0.000000,
        "others": 0.000000,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_e_alpha_tocopherol": 149.402,
        "vitamin_k1": 0.0246875,
    },
    "others": {
        "choline": 20.0000,
    },
    "water": 0.000000,
}
