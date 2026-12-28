"""Nutritional values of wild Atlantic cod (Gadus morhua) based on:

- Jensen, I.-J., et al. "Nutritional content and bioactive properties of wild and
  farmed cod (Gadus morhua L.) subjected to food preparation."
  Journal of Food Composition and Analysis 31.2 (2013): 212-216.
- https://www.nutritionvalue.org/Fish%2C_raw%2C_Atlantic%2C_cod_nutritional_value.html
  (USDA SR Legacy NDB 15015).
- Nerhus, I., et al. (2018) "Iodine content of six fish species, Norwegian dairy products
  and hen's egg" & Norwegian Matvaretabellen (216 ug/100 g), Danish Frida (~200-250 ug/100 g),
  ANSES CIQUAL (~120 ug/100 g), and USDA-FDA-ODS (131 ug/100 g Pacific cod) for cod iodine.
- Ackman marine lipid GLC literature for Gadus morhua C20:1 (20:1 n-9 gondoic predominating
  4:1-10:1 over 20:1 n-11 gadoleic) and C22:5 n-3 DPA (clupanodonic acid).

Basis: 100 g raw Atlantic cod, wet weight.

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value
      was converted using 1 g cystine = 1.0084 g cysteine before averaging.
    - Fatty acid isomer corrections:
      * C22:5 reassigned from osbond_acid (C22:5 n-6) to clupanodonic_acid (C22:5 n-3, DPA),
        matching USDA NDB 15015 and Jensen et al. (2013).
      * C20:1 reassigned from gadoleic_acid (C20:1 n-11) to gondoic_acid (C20:1 n-9), which
        predominates 4:1-10:1 over minor co-eluting gadoleic acid (C20:1 n-11) in North Atlantic
        Gadus morhua lipids (Ackman GLC analyses).
    - Iodine (0.180 mg/100 g = 180 ug/100 g) is a conservative European consensus for wild
      Atlantic cod (Matvaretabellen 216 ug, Frida ~220 ug, CIQUAL ~120 ug; note high natural
      catch-ground variability documented by Nerhus et al. 2018), reconciled inside total ash.
"""

TABLE = {
    "proteins": {
        "alanine": 1.038235294,
        "arginine": 1.097941176,
        "aspartic_acid": 1.531764706,
        "cysteine": 0.151094588,
        "glutamic_acid": 2.723823529,
        "glycine": 0.797647059,
        "histidine": 0.416764706,
        "isoleucine": 0.740588235,
        "leucine": 1.423529412,
        "lysine": 1.617647059,
        "methionine": 0.533529412,
        "phenylalanine": 0.672647059,
        "proline": 0.604705882,
        "serine": 0.742941176,
        "threonine": 0.760588235,
        "tryptophan": 0.198823529,
        "tyrosine": 0.610588235,
        "valine": 0.833235294,
        "others": 0.188235294,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.009411765,
            "palmitic_acid": 0.090588235,
            "stearic_acid": 0.029411765,
            "others": 0.001176471,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.016470588,
            "oleic_acid": 0.061176471,
            "gondoic_acid": 0.015294118,
            "cetoleic_acid": 0.003529412,
            "others": 0.000000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.004705882,
            "alpha_linolenic_acid": 0.001176471,
            "stearidonic_acid": 0.001176471,
            "arachidonic_acid": 0.022352941,
            "timnodonic_acid": 0.063529412,
            "clupanodonic_acid": 0.010588235,
            "cervonic_acid": 0.120000000,
            "others": 0.008235294,
        },
        "others": 0.215294118,
    },
    "ashes": {
        "calcium": 16.0000,
        "copper": 0.0235294,
        "iodine": 0.180000,
        "iron": 0.376471,
        "magnesium": 32.0000,
        "manganese": 0.0152941,
        "phosphorus": 203.000,
        "potassium": 413.000,
        "selenium": 0.0331059,
        "sodium": 54.0000,
        "zinc": 0.447059,
        "others": 513.277482,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.0120000,
        "vitamin_b1": 0.0764706,
        "vitamin_b2": 0.0647059,
        "vitamin_b3": 2.06353,
        "vitamin_b5": 0.152941,
        "vitamin_b6": 0.244706,
        "vitamin_b9": 0.00700000,
        "vitamin_b12": 0.000905882,
        "vitamin_c": 0.941176,
        "vitamin_d3": 0.000905882,
        "vitamin_e_alpha_tocopherol": 0.635294,
        "vitamin_k1": 0.000117647,
    },
    "others": {
        "choline": 65.1765,
        "cholesterol": 43.0000,
        "taurine": 110.000,
        "beta_alanine": 30.000,
        "1_methylhistidine": 100.000,
    },
    "water": 81.061765,
}
