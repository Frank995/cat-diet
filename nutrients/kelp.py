"""Nutritional values of raw kelp (brown macroalgae, Laminaria / Saccharina spp.) from:

- https://www.nutritionvalue.org/Seaweed%2C_raw%2C_kelp_nutritional_value.html
- USDA SR Legacy NDB 11445 / FDC 168457 ("Seaweed, kelp, raw").
- Teas, J., Pino, S., Critchley, A., & Braverman, L. E. (2004). "Variability of iodine
  content in common commercially available edible seaweeds." Thyroid 14(10): 836-841.
- ANSES CIQUAL (France) for dried Laminaria japonica (236,000 ug/100 g DW) and
  Saccharina latissima (341,000 ug/100 g DW), converted to USDA raw wet basis (18.4% DM).
- Brown macroalgae (Phaeophyceae) lipid literature confirming endogenous C20:4 n-6
  arachidonic acid synthesis in Laminaria / Saccharina spp.

Basis: 100 g raw fresh kelp, wet weight (81.6% water, 18.4% dry matter), normalized from
the source's 10.0 g (2.0 tbsp) serving (factor 10.0).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value (0.010 g/10 g)
      was converted using 1 g cystine = 1.0084 g cysteine.
    - Fatty acid isomer analysis: Unlike terrestrial plants, brown macroalgae (Phaeophyceae)
      possess delta-5 and delta-6 desaturases and endogenously synthesize arachidonic_acid
      (C20:4 n-6, 0.01 g/100 g here) as well as C18:4 n-3 stearidonic acid and C20:5 n-3 EPA
      (which rounded below 0.001 g in the 10 g source serving and sit in polyunsaturated['others']).
      fats['others'] (0.16 g/100 g) represents polar glycolipid/sulfolipid headgroups and glycerol.
    - CRITICAL IODINE WARNING: Iodine in brown seaweeds spans >1 order of magnitude across
      species, season, and harvest region! The value here (50.0 mg/100 g = 50,000 ug/100 g raw
      wet weight, ~272 mg/100 g DM) is a representative midpoint for fresh Laminaria/Saccharina
      (CIQUAL kombu 236-341 mg/100 g DW x 0.184 DM = 43.4-62.7 mg/100 g FW). If you instead feed
      commercial DRIED pet kelp powder (usually Ascophyllum nodosum, ~90% DM, standardized at
      40-80 mg/100 g dry powder = 400-800 ug/g), DO NOT use this raw kelp table blindly: create
      a product entry or replace iodine and water with your exact jar's batch certificate to
      prevent feline hyperthyroidism!
    - sugars is stored as a scalar float (0.60 g/100 g) matching eggs.py, spirulina.py, and
      yeast.py for combine_nutrition compatibility.
"""

TABLE = {
    "proteins": {
        "alanine": 0.120000,
        "arginine": 0.070000,
        "aspartic_acid": 0.130000,
        "cysteine": 0.100840,
        "glutamic_acid": 0.270000,
        "glycine": 0.100000,
        "histidine": 0.020000,
        "isoleucine": 0.080000,
        "leucine": 0.080000,
        "lysine": 0.080000,
        "methionine": 0.030000,
        "phenylalanine": 0.040000,
        "proline": 0.070000,
        "serine": 0.100000,
        "threonine": 0.060000,
        "tryptophan": 0.050000,
        "tyrosine": 0.030000,
        "valine": 0.070000,
        "others": 0.199160,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.030000,
            "palmitic_acid": 0.110000,
            "stearic_acid": 0.090000,
            "others": 0.020000,
        },
        "monounsaturated": {
            "oleic_acid": 0.090000,
            "others": 0.010000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.020000,
            "arachidonic_acid": 0.010000,
            "others": 0.020000,
        },
        "others": 0.160000,
    },
    "ashes": {
        "calcium": 170.000,
        "copper": 0.100000,
        "iodine": 50.0000,
        "iron": 2.80000,
        "magnesium": 120.000,
        "manganese": 0.200000,
        "phosphorus": 40.0000,
        "potassium": 90.0000,
        "selenium": 0.000700,
        "sodium": 230.000,
        "zinc": 1.20000,
        "others": 5895.70,
    },
    "carbs": {
        "sugars": 0.600000,
        "fibers": {
            "others": 1.30000,
        },
        "others": 7.70000,
    },
    "vitamins": {
        "vitamin_a_beta_carotene": 0.070000,
        "vitamin_b1": 0.050000,
        "vitamin_b2": 0.150000,
        "vitamin_b3": 0.470000,
        "vitamin_b5": 0.640000,
        "vitamin_b9": 0.180000,
        "vitamin_c": 3.00000,
        "vitamin_e_alpha_tocopherol": 0.900000,
        "vitamin_k1": 0.066000,
    },
    "others": {
        "choline": 13.0000,
    },
    "water": 81.6000,
}
