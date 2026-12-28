"""Nutritional values of raw chicken heart (all classes) from:

- https://www.nutritionvalue.org/Chicken%2C_raw%2C_all_classes%2C_heart_nutritional_value.html
- USDA SR Legacy ("Chicken, heart, all classes, raw").
- Poultry cardiac lipid literature (C16:1 n-7 palmitoleic, C18:1 n-9 oleic, C18:2 n-6
  linoleic, C18:3 n-3 ALA, C20:4 n-6 arachidonic).

Basis: 100 g raw chicken heart (all classes), wet weight, normalized from the source's
6.1 g (1.0 heart) serving (factor 16.393443).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value was
      converted using 1 g cystine = 1.0084 g cysteine.
    - Because the source serving is small (6.1 g = 1 heart), rounding of total protein
      (0.95 g) and individual amino acids (sum 0.9521 g after cystine conversion)
      causes the amino acid sum to exceed reported protein by 0.0021 g per serving
      (0.0346 g/100 g); proteins['others'] is clamped to 0.0.
    - C16:1 is assigned to palmitoleic_acid (C16:1 n-7), C18:1 to oleic_acid (C18:1
      n-9, with minor cis-vaccenic C18:1 n-7), C18:2 to linoleic_acid (C18:2 n-6),
      C18:3 to alpha_linolenic_acid (C18:3 n-3; trace GLA may be included in USDA's
      undifferentiated 18:3), and C20:4 to arachidonic_acid (C20:4 n-6).
    - Iodine (0.002 mg/100 g = 2.0 ug/100 g) is a low-confidence poultry offal estimate
      aligned with Matvaretabellen raw chicken liver and mammalian heart (2 ug/100 g),
      as USDA/CIQUAL/Frida/BLS do not index standalone chicken heart iodine; reconciled
      inside total ash.
    - Taurine (117.9 mg/100 g wet weight = 1,179 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (raw chicken heart).
"""

TABLE = {
    "proteins": {
        "alanine": 0.983607,
        "arginine": 1.0,
        "aspartic_acid": 1.5082,
        "cysteine": 0.214905,
        "glutamic_acid": 2.31148,
        "glycine": 0.868852,
        "histidine": 0.409836,
        "isoleucine": 0.836066,
        "leucine": 1.36066,
        "lysine": 1.29508,
        "methionine": 0.377049,
        "phenylalanine": 0.688525,
        "proline": 0.786885,
        "serine": 0.622951,
        "threonine": 0.704918,
        "tryptophan": 0.196721,
        "tyrosine": 0.557377,
        "valine": 0.885246,
        "others": 0.000000,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0655738,
            "palmitic_acid": 1.44262,
            "stearic_acid": 0.786885,
            "others": 0.360656,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.393443,
            "oleic_acid": 1.98361,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 1.91803,
            "alpha_linolenic_acid": 0.0655738,
            "arachidonic_acid": 0.721311,
            "others": 0.000000,
        },
        "others": 1.59016,
    },
    "ashes": {
        "calcium": 16.3934,
        "copper": 0.327869,
        "iodine": 0.002000,
        "iron": 5.90164,
        "magnesium": 16.3934,
        "manganese": 0.0819672,
        "phosphorus": 180.328,
        "potassium": 180.328,
        "selenium": 0.0042623,
        "sodium": 81.9672,
        "zinc": 6.55738,
        "others": 331.387,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.655738,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.0163934,
        "vitamin_b1": 0.147541,
        "vitamin_b2": 0.721311,
        "vitamin_b3": 4.88525,
        "vitamin_b5": 2.55738,
        "vitamin_b6": 0.360656,
        "vitamin_b9": 0.0655738,
        "vitamin_b12": 0.00721311,
        "vitamin_c": 3.27869,
    },
    "others": {
        "cholesterol": 131.148,
        "taurine": 117.900,
    },
    "water": 73.6066,
}
