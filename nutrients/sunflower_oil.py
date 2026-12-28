"""Nutritional values of high-oleic sunflower oil (Helianthus annuus) from:

- https://www.nutritionvalue.org/Oil%2C_high_oleic_%2870%25_and_over%29%2C_sunflower_nutritional_value.html
- USDA SR Legacy NDB 04584 / FDC 172338 ("Oil, sunflower, high oleic (70% and over)").
- Norwegian Food Composition Table (Matvaretabellen, "Solsikkeolje") for pure vegetable oil iodine.

Source serving: 14 g (1.0 tbsp) high-oleic sunflower oil.
Basis: 100 g oil, scaled from the source's 14 g serving (factor 7.142857).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Fatty acid isomer resolution: C20:1 resolved from undifferentiated eicosenoic_acid_C20_1
      to gondoic_acid (cis-11 C20:1 n-9, formed by elongation of oleic acid in Helianthus seed
      oils; USDA/MyFoodData's generic label "gadoleic" is a known misnomer for plant oils).
    - Legacy USDA caveat: pentadecanoic_acid_C15_0 (0.80 g/100 g) is retained verbatim from
      USDA NDB 04584, though analytical GC of genuine Helianthus high-oleic sunflower oil
      typically shows negligible C15:0 and ~0.3% C20:0 arachidic + ~0.2-0.3% C24:0 lignoceric
      (omitted in NDB 04584).
    - fats['others'] (2.66429 g/100 g) reconciles the individual fatty acid sum (97.3357 g) to
      USDA's 100.0 g total fat (representing the triglyceride glycerol backbone and minor
      unsaponifiables; previously left at 0.0, causing a 97.34 g weight shortfall).
    - Iodine is 0.0 (pure refined plant triglyceride oil; negligible/below detection).
"""

TABLE = {
    "proteins": {
        "others": 0.000000,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0571429,
            "pentadecanoic_acid_C15_0": 0.800000,
            "palmitic_acid": 3.67857,
            "stearic_acid": 4.32143,
            "behenic_acid": 1.000000,
            "others": 0.000000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.0928571,
            "oleic_acid": 82.6286,
            "gondoic_acid": 0.964286,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 3.60714,
            "alpha_linolenic_acid": 0.192857,
            "others": 0.000000,
        },
        "others": 2.66429,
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
        "vitamin_e_alpha_tocopherol": 41.0714,
        "vitamin_k1": 0.00571429,
    },
    "others": {},
    "water": 0.000000,
}
