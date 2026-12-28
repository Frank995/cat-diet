"""Nutritional values of ghee (clarified butter, anhydrous milk fat) from:

- https://www.nutritionvalue.org/Ghee%2C_clarified_butter_nutritional_value.html
- USDA SR Legacy ("Butter oil, anhydrous" / NutritionValue "Ghee, clarified butter").
- Ruminant milk-fat lipid literature (butyric C4:0, caproic C6:0, ruminant biohydrogenation
  isomers: trans-vaccenic acid C18:1 t11 and rumenic acid CLA cis-9, trans-11 C18:2).
- Danish Food Composition Database (Frida) & USDA/FDA/ODS Iodine Database for dairy fat iodine.

Basis: 100 g clarified butter (ghee), normalized from the source's 224.0 g (1 cup) serving
(factor 0.446429).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - No amino acid breakdown is reported for the trace residual protein (0.28125 g/100 g);
      it is placed in proteins['others'].
    - Saturated fatty acids include milk-fat characteristic short-chain SFAs butyric_acid
      (C4:0, 3.23 g/100 g) and caproic_acid (C6:0, 1.91 g/100 g). saturated['others']
      (2.16 g/100 g) captures odd-chain (C15:0, C17:0), branched-chain (iso/anteiso), and
      minor long-chain (C20:0) ruminant milk SFAs omitted in USDA's simplified butter-oil rows.
    - Monounsaturated fatty acid isomer caveat: USDA's undifferentiated C18:1 (25.03 g/100 g)
      is assigned to oleic_acid (C18:1 n-9), but in ruminant milk fat it includes ~1.5-2.5 g/100 g
      natural ruminant trans-vaccenic acid (C18:1 t11) and minor cis-vaccenic acid (C18:1 c11);
      these are already inside the 18:1 sum and not double-counted. monounsaturated['others']
      (1.48 g/100 g) captures dairy myristoleic (C14:1 n-5) and cis-9 heptadecenoic (C17:1 n-8).
    - Polyunsaturated fatty acid isomer caveat: USDA's undifferentiated C18:2 (2.25 g/100 g)
      is assigned to linoleic_acid (C18:2 n-6), but in pasture/dairy milk fat it includes
      ~0.5-1.2 g/100 g conjugated linoleic acid (predominantly rumenic acid, cis-9, trans-11
      C18:2); not double-counted.
    - fats['others'] (5.13 g/100 g) represents the triglyceride glycerol backbone (~4.7%) and
      minor unitemized milk lipids reconciling to total fat (99.48 g/100 g).
    - Iodine (0.001 mg/100 g = 1.0 ug/100 g) is a conservative anhydrous-butterfat estimate:
      milk iodine is water-soluble iodide retained mostly in the skim/buttermilk phase during
      clarification (Frida butter = 1.5 ug/100 g; USDA salted butter with ~16% water = 4.6 ug/100 g).
    - Note: Schurgers & Vermeer (2000) and Elder et al. (2006) also report ~15-20 ug/100 g
      menaquinone-4 (vitamin K2, MK-4) in butterfat; USDA tabulates phylloquinone (vitamin K1) only.
"""

TABLE = {
    "proteins": {
        "others": 0.28125,
    },
    "fats": {
        "saturated": {
            "butyric_acid": 3.22589,
            "caproic_acid": 1.90982,
            "caprylic_acid": 1.11205,
            "capric_acid": 2.49509,
            "lauric_acid": 2.79286,
            "myristic_acid": 10.0049,
            "palmitic_acid": 26.1661,
            "stearic_acid": 12.0558,
            "others": 2.1616,
        },
        "monounsaturated": {
            "palmitoleic_acid": 2.22812,
            "oleic_acid": 25.0259,
            "others": 1.47812,
        },
        "polyunsaturated": {
            "linoleic_acid": 2.24688,
            "alpha_linolenic_acid": 1.44688,
            "others": 0.000436429,
        },
        "others": 5.12946,
    },
    "ashes": {
        "calcium": 4.01786,
        "iodine": 0.001000,
        "phosphorus": 3.125,
        "potassium": 4.91071,
        "sodium": 1.78571,
        "zinc": 0.00892857,
        "others": 0.000000,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.824107,
        "vitamin_a_beta_carotene": 0.192857,
        "vitamin_b1": 0.000892857,
        "vitamin_b2": 0.00491071,
        "vitamin_b3": 0.003125,
        "vitamin_b6": 0.000892857,
        "vitamin_b12": 0.00000892857,
        "vitamin_e_alpha_tocopherol": 2.79911,
        "vitamin_k1": 0.00861607,
    },
    "others": {
        "choline": 22.3214,
        "cholesterol": 255.804,
    },
    "water": 0.241071,
}
