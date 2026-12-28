"""Nutritional values of raw beef heart (variety meats and by-products) from:

- https://www.nutritionvalue.org/Beef%2C_raw%2C_heart%2C_variety_meats_and_by-products_nutritional_value.html
- USDA SR Legacy ("Beef, variety meats and by-products, heart, raw").
- Ruminant cardiac lipid isomer literature (C14:1 n-5 myristoleic, C16:1 n-7
  palmitoleic, C18:1 n-9 oleic + ruminant trans-vaccenic C18:1 t11, C20:1 n-9 gondoic,
  C20:4 n-6 arachidonic).

Basis: 100 g raw beef heart (variety meats and by-products), wet weight, normalized from the source's
28.35 g (1.0 oz) serving (factor 3.527337).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - No amino acid breakdown is reported in the source; total protein is placed in
      proteins['others'].
    - C14:1 is assigned to myristoleic_acid (C14:1 n-5), C16:1 to palmitoleic_acid
      (C16:1 n-7), C20:1 to gondoic_acid (C20:1 n-9), and C20:4 to arachidonic_acid
      (C20:4 n-6).
    - C18:1 is assigned to oleic_acid (C18:1 n-9). The source also reports 0.179894
      g/100 g (0.051 g/28.35 g) 'Fatty acids, total trans' without cis/trans sub-rows;
      in USDA SR Legacy these ruminant trans isomers (predominantly trans-vaccenic
      acid, C18:1 t11) are already included within undifferentiated 18:1 / MUFA and
      are not added separately.
    - Undifferentiated C18:3 (0.005 g/28.35 g) is replaced by its explicit ALA (0.003
      g) and GLA (0.001 g) sub-rows; the remaining 0.001 g/28.35 g is captured in
      polyunsaturated['others'].
    - Individual MUFA leaves (0.323 g/28.35 g) exceed USDA's rounded MUFA total (0.322
      g) by 0.001 g; monounsaturated['others'] is clamped to 0.0 and fats['others'] is
      reconciled against total fat.
    - Lycopene (0.0176367 mg/100 g) is a non-provitamin-A carotenoid and is placed in
      others (matching lutein_zeaxanthin in eggs.py).
    - Iodine (0.002 mg/100 g = 2.0 ug/100 g) is sourced from Norwegian Matvaretabellen
      ("Hjerte, rå": 2 ug/100 g), reconciled inside total ash.
    - Taurine (65.2 mg/100 g wet weight = 652 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (Table 1, raw beef heart).
"""

TABLE = {
    "proteins": {
        "others": 17.7072,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0670194,
            "pentadecanoic_acid_C15_0": 0.0176367,
            "palmitic_acid": 0.620811,
            "margaric_acid": 0.0493827,
            "stearic_acid": 0.624339,
            "arachidic_acid": 0.00352734,
            "others": 0.000000,
        },
        "monounsaturated": {
            "myristoleic_acid": 0.00705467,
            "palmitoleic_acid": 0.0599647,
            "oleic_acid": 1.06173,
            "gondoic_acid": 0.010582,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.395062,
            "alpha_linolenic_acid": 0.010582,
            "gamma_linolenic_acid": 0.00352734,
            "eicosadienoic_acid_C20_2_n6": 0.00705467,
            "arachidonic_acid": 0.126984,
            "others": 0.00352734,
        },
        "others": 0.871252,
    },
    "ashes": {
        "calcium": 7.05467,
        "copper": 0.388007,
        "iodine": 0.002000,
        "iron": 4.30335,
        "magnesium": 21.164,
        "manganese": 0.0352734,
        "phosphorus": 211.64,
        "potassium": 285.714,
        "selenium": 0.0217989,
        "sodium": 98.7654,
        "zinc": 1.69312,
        "others": 462.692,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.141093,
    },
    "vitamins": {
        "vitamin_b1": 0.236332,
        "vitamin_b2": 0.906526,
        "vitamin_b3": 7.53086,
        "vitamin_b5": 1.78836,
        "vitamin_b6": 0.27866,
        "vitamin_b9": 0.00352734,
        "vitamin_b12": 0.00853616,
        "vitamin_c": 2.1164,
        "vitamin_e_alpha_tocopherol": 0.21164,
        "vitamin_e_gamma_tocopherol": 0.0352734,
    },
    "others": {
        "cholesterol": 123.457,
        "lycopene": 0.0176367,
        "taurine": 65.2000,
    },
    "water": 77.1076,
}
