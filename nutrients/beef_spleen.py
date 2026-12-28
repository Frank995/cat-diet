"""Nutritional values of raw beef spleen (variety meats and by-products) from:

- https://www.nutritionvalue.org/Beef%2C_raw%2C_spleen%2C_variety_meats_and_by-products_nutritional_value.html
- USDA SR Legacy ("Beef, variety meats and by-products, spleen, raw").
- Ruminant offal fatty acid isomer literature (C16:1 n-7 palmitoleic, C18:1 n-9 oleic
  with minor ruminant trans-vaccenic C18:1 t11, C18:2 n-6 linoleic).

Basis: 100 g raw beef spleen (variety meats and by-products), wet weight, normalized from the source's
28.35 g (1.0 oz) serving (factor 3.527337).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value was
      converted using 1 g cystine = 1.0084 g cysteine.
    - C16:1 is assigned to palmitoleic_acid (C16:1 n-7), C18:1 to oleic_acid (C18:1
      n-9; USDA's undifferentiated 18:1 also includes minor ruminant cis-vaccenic and
      trans-vaccenic C18:1 t11 isomers), and C18:2 to linoleic_acid (C18:2 n-6).
    - Individual MUFA leaves (0.034 + 0.193 = 0.227 g/28.35 g) exceed USDA's rounded
      MUFA total (0.221 g) by 0.006 g per 1 oz serving; monounsaturated['others'] is
      clamped to 0.0 and fats['others'] is reconciled against total fat.
    - Iodine (0.002 mg/100 g = 2.0 ug/100 g) is a low-confidence mammalian offal estimate
      aligned with Matvaretabellen raw beef heart (2 ug) and raw beef liver (3 ug), as
      USDA/CIQUAL/Frida/BLS do not index standalone beef spleen iodine; reconciled inside ash.
"""

TABLE = {
    "proteins": {
        "alanine": 1.41799,
        "arginine": 1.06173,
        "aspartic_acid": 1.29101,
        "cysteine": 0.533545,
        "glutamic_acid": 1.67196,
        "glycine": 1.10758,
        "histidine": 0.656085,
        "isoleucine": 0.705467,
        "leucine": 1.61552,
        "lysine": 1.32275,
        "methionine": 0.338624,
        "phenylalanine": 0.733686,
        "proline": 1.10758,
        "serine": 0.631393,
        "threonine": 0.719577,
        "tryptophan": 0.190476,
        "tyrosine": 0.522046,
        "valine": 1.10053,
        "others": 1.57933,
    },
    "fats": {
        "saturated": {
            "lauric_acid": 0.010582,
            "myristic_acid": 0.0705467,
            "palmitic_acid": 0.529101,
            "stearic_acid": 0.380952,
            "others": 0.010582,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.119929,
            "oleic_acid": 0.680776,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.218695,
            "others": 0.000000,
        },
        "others": 0.9806,
    },
    "ashes": {
        "calcium": 10.582,
        "copper": 0.176367,
        "iodine": 0.002000,
        "iron": 44.5503,
        "magnesium": 21.164,
        "manganese": 0.0740741,
        "phosphorus": 296.296,
        "potassium": 430.335,
        "selenium": 0.0621869,
        "sodium": 84.6561,
        "zinc": 2.1164,
        "others": 485.647,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_b1": 0.0493827,
        "vitamin_b2": 0.37037,
        "vitamin_b3": 8.39859,
        "vitamin_b5": 1.07937,
        "vitamin_b6": 0.0705467,
        "vitamin_b9": 0.00352734,
        "vitamin_b12": 0.00567901,
        "vitamin_c": 45.5026,
    },
    "others": {
        "cholesterol": 264.55,
    },
    "water": 77.2134,
}
