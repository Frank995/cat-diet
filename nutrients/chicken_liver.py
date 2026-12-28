"""Nutritional values of raw chicken liver (all classes) from:

- https://www.nutritionvalue.org/Chicken%2C_raw%2C_all_classes%2C_liver_nutritional_value.html
- USDA SR Legacy ("Chicken, liver, all classes, raw").
- Poultry hepatic lipid literature (C16:1 n-7 palmitoleic, C18:1 n-9 oleic, C20:1 n-9
  gondoic, C20:4 n-6 arachidonic, plus unitemized C22 LC-PUFAs in avian liver
  phospholipids).

Basis: 100 g raw chicken liver (all classes), wet weight, normalized from the source's
113 g (4.0 oz) serving (factor 0.884956).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value was
      converted using 1 g cystine = 1.0084 g cysteine.
    - C16:1 is assigned to palmitoleic_acid (C16:1 n-7), C20:1 to gondoic_acid (C20:1
      n-9), and C20:4 to arachidonic_acid (C20:4 n-6). Undifferentiated C18:2 and
      C18:3 parent rows are replaced by their explicit LA, ALA, and GLA sub-rows.
    - C18:1 is assigned to oleic_acid (C18:1 n-9). The source also reports 0.0646018
      g/100 g (0.073 g/113 g) 'Fatty acids, total trans' without cis/trans sub-rows;
      in USDA SR Legacy these feed-derived trans isomers are already included inside
      undifferentiated 18:1 / MUFA and are not added separately.
    - polyunsaturated['others'] is substantial (0.487611 g/100 g; 0.551 g/113 g)
      because USDA SR lists total PUFA as 1.476 g/113 g while individual listed PUFAs
      sum to 0.925 g/113 g (omitting hepatic phospholipid LC-PUFAs such as DGLA,
      adrenic acid, DPA, and DHA).
    - Individual SFA and MUFA leaves each exceed USDA's rounded subclass totals by
      0.001 g per 113 g serving; subclass 'others' are clamped to 0.0 and
      fats['others'] is reconciled against total fat.
    - Carbohydrates (0.725664 g/100 g, 0 g fiber, 0 g sugars) represent hepatic
      glycogen and are placed in carbs['others'].
    - Lycopene (0.039823 mg/100 g) is a non-provitamin-A carotenoid and is placed in
      others (matching lutein_zeaxanthin in eggs.py).
    - Iodine (0.002 mg/100 g = 2.0 ug/100 g) is sourced from Norwegian Matvaretabellen
      ("Lever, kylling, rå": 2 ug/100 g), reconciled inside total ash.
    - Taurine (110.0 mg/100 g wet weight = 1,100 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (raw chicken liver).
    - Vitamin B8 / biotin (0.150 mg/100 g = 150 ug/100 g raw wet weight) is conservatively
      moisture-adjusted (x 0.80) from Staggs et al. (2004), Journal of Food Composition and
      Analysis 17: 767-776 (microwaved chicken liver: 187.2 ug/100 g via HPLC/avidin binding).
"""

TABLE = {
    "proteins": {
        "alanine": 0.99292,
        "arginine": 1.09292,
        "aspartic_acid": 1.59292,
        "cysteine": 0.273964,
        "glutamic_acid": 2.09292,
        "glycine": 0.848673,
        "histidine": 0.50708,
        "hydroxyproline": 0.0433628,
        "isoleucine": 0.813274,
        "leucine": 1.51239,
        "lysine": 1.33186,
        "methionine": 0.431858,
        "phenylalanine": 0.823894,
        "proline": 0.725664,
        "serine": 0.735398,
        "threonine": 0.724779,
        "tryptophan": 0.176106,
        "tyrosine": 0.653097,
        "valine": 0.99823,
        "others": 0.549045,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0123894,
            "palmitic_acid": 0.883186,
            "margaric_acid": 0.00176991,
            "stearic_acid": 0.659292,
            "behenic_acid": 0.00707965,
            "others": 0.000000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.106195,
            "oleic_acid": 1.12743,
            "gondoic_acid": 0.0159292,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.475221,
            "alpha_linolenic_acid": 0.00619469,
            "gamma_linolenic_acid": 0.00619469,
            "eicosadienoic_acid_C20_2_n6": 0.00530973,
            "arachidonic_acid": 0.325664,
            "others": 0.487611,
        },
        "others": 0.710619,
    },
    "ashes": {
        "calcium": 7.9646,
        "copper": 0.495575,
        "iodine": 0.002000,
        "iron": 8.99115,
        "magnesium": 18.5841,
        "manganese": 0.254867,
        "phosphorus": 297.345,
        "potassium": 230.088,
        "selenium": 0.0546018,
        "sodium": 70.7965,
        "zinc": 2.67257,
        "others": 424.697,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.725664,
    },
    "vitamins": {
        "vitamin_a_retinol": 3.29027,
        "vitamin_a_alpha_carotene": 0.0106195,
        "vitamin_a_beta_carotene": 0.0557522,
        "vitamin_a_beta_cryptoxanthin": 0.0106195,
        "vitamin_b1": 0.30531,
        "vitamin_b2": 1.77788,
        "vitamin_b3": 9.72832,
        "vitamin_b5": 6.23274,
        "vitamin_b6": 0.853097,
        "vitamin_b8": 0.150000,
        "vitamin_b9": 0.587611,
        "vitamin_b12": 0.0165841,
        "vitamin_c": 17.8761,
        "vitamin_e_alpha_tocopherol": 0.699115,
        "vitamin_e_gamma_tocopherol": 0.309735,
    },
    "others": {
        "betaine": 16.9027,
        "choline": 194.425,
        "cholesterol": 345.133,
        "lycopene": 0.039823,
        "taurine": 110.000,
    },
    "water": 76.4602,
}
