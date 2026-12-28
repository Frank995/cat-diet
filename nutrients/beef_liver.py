"""Nutritional values of raw beef liver (variety meats and by-products) from:

- https://www.nutritionvalue.org/Beef%2C_raw%2C_liver%2C_variety_meats_and_by-products_nutritional_value.html
- USDA SR Legacy NDB 13325 ("Beef, variety meats and by-products, liver, raw").
- Alves, S. P., Marcelino, C., Portugal, P. V., & Bessa, R. J. B. (2006). "Short
  communication: The nature of heptadecenoic acid in ruminant fats." Journal of Dairy
  Science 89(1): 170-173.

Basis: 100 g raw beef liver (variety meats and by-products), wet weight, normalized from the source's
113 g (4.0 oz) serving (factor 0.884956).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value was
      converted using 1 g cystine = 1.0084 g cysteine.
    - C17:1 (heptadecenoic acid) is assigned to heptadecenoic_acid_C17_1_n8
      (cis-9-heptadecenoic acid / margaroleic acid). Alves et al. (2006) showed by
      CI-MS/MS that cis-9 C17:1 (n-8, via delta-9-desaturation of C17:0) is
      overwhelmingly the isomer present in ruminant tissues, while cis-10 C17:1 (n-7)
      is virtually absent.
    - C16:1 is assigned to palmitoleic_acid (C16:1 n-7; minor ruminant trans-16:1
      isomers are included in USDA undifferentiated 16:1) and C20:1 to gondoic_acid
      (C20:1 n-9, formed by elongation of oleic acid).
    - C18:1 is assigned to oleic_acid (C18:1 n-9). The source also reports 0.169912
      g/100 g (0.192 g/113 g) 'Fatty acids, total trans' without cis/trans sub-rows;
      in USDA SR Legacy, trans fatty acids (predominantly ruminant trans-vaccenic
      acid, C18:1 t11) are already included inside undifferentiated 18:1 / MUFA and
      are therefore not added separately to avoid double-counting.
    - C20:4 is assigned to arachidonic_acid (C20:4 n-6), the dominant C20:4 isomer in
      mammalian liver phospholipids. Undifferentiated C18:2 and C18:3 parent rows are
      replaced by their explicit LA, ALA, and GLA sub-rows.
    - Individual SFA, MUFA, and PUFA leaves exceed USDA's rounded subclass totals by
      0.003, 0.001, and 0.001 g per 113 g serving respectively; subclass 'others' are
      clamped to 0.0 and fats['others'] absorbs the difference so total fat reconciles
      exactly to the source.
    - Carbohydrates (3.89381 g/100 g, 0 g fiber, 0 g sugars) represent hepatic
      glycogen and are placed in carbs['others'].
    - Iodine (0.003 mg/100 g = 3.0 ug/100 g) is sourced from Norwegian Matvaretabellen
      ("Lever, storfe, rå": 3 ug/100 g; consistent with BLS/Fineli raw beef liver 1-3 ug/100 g;
      note USDA-FDA-ODS pan-cooked beef liver is higher at 16 ug/100 g partly from moisture loss
      and cooking medium), reconciled inside total ash.
    - Taurine (68.8 mg/100 g wet weight = 688 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (Table 1, raw liver).
    - Vitamin B8 / biotin (0.0333 mg/100 g = 33.3 ug/100 g raw wet weight) is conservatively
      moisture-adjusted (x 0.80) from Staggs et al. (2004), Journal of Food Composition and
      Analysis 17: 767-776 (microwaved beef liver: 41.6 ug/100 g).
"""

TABLE = {
    "proteins": {
        "alanine": 1.16372,
        "arginine": 1.24071,
        "aspartic_acid": 1.92743,
        "cysteine": 0.379265,
        "glutamic_acid": 2.61239,
        "glycine": 1.16372,
        "histidine": 0.629204,
        "hydroxyproline": 0.0460177,
        "isoleucine": 0.967257,
        "leucine": 1.90973,
        "lysine": 1.60708,
        "methionine": 0.543363,
        "phenylalanine": 1.08407,
        "proline": 0.961062,
        "serine": 0.90531,
        "threonine": 0.869027,
        "tryptophan": 0.262832,
        "tyrosine": 0.80708,
        "valine": 1.26018,
        "others": 0.0233894,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0150442,
            "pentadecanoic_acid_C15_0": 0.00707965,
            "palmitic_acid": 0.312389,
            "margaric_acid": 0.0300885,
            "stearic_acid": 0.861947,
            "behenic_acid": 0.00884956,
            "others": 0.000000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.0362832,
            "heptadecenoic_acid_C17_1_n8": 0.0132743,
            "oleic_acid": 0.423009,
            "gondoic_acid": 0.00707965,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.299115,
            "alpha_linolenic_acid": 0.00707965,
            "gamma_linolenic_acid": 0.00884956,
            "eicosadienoic_acid_C20_2_n6": 0.00973451,
            "arachidonic_acid": 0.140708,
            "others": 0.000000,
        },
        "others": 1.44956,
    },
    "ashes": {
        "calcium": 5.30973,
        "copper": 9.75221,
        "iodine": 0.003000,
        "iron": 4.90265,
        "magnesium": 17.6991,
        "manganese": 0.309735,
        "phosphorus": 386.726,
        "potassium": 313.274,
        "selenium": 0.0396991,
        "sodium": 69.0265,
        "zinc": 4.0,
        "others": 498.692,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 3.89381,
    },
    "vitamins": {
        "vitamin_a_retinol": 4.94779,
        "vitamin_a_alpha_carotene": 0.0106195,
        "vitamin_a_beta_carotene": 0.231858,
        "vitamin_a_beta_cryptoxanthin": 0.0132743,
        "vitamin_b1": 0.189381,
        "vitamin_b2": 2.75487,
        "vitamin_b3": 13.1752,
        "vitamin_b5": 7.17257,
        "vitamin_b6": 1.08319,
        "vitamin_b8": 0.033300,
        "vitamin_b9": 0.290265,
        "vitamin_b12": 0.0593009,
        "vitamin_c": 1.32743,
        "vitamin_d3": 0.00123894,
        "vitamin_e_alpha_tocopherol": 0.380531,
        "vitamin_e_gamma_tocopherol": 0.0707965,
        "vitamin_k1": 0.00309735,
    },
    "others": {
        "betaine": 4.42478,
        "choline": 333.274,
        "cholesterol": 275.221,
        "taurine": 68.8000,
    },
    "water": 70.8142,
}
