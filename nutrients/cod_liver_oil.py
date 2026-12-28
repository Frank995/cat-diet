"""Nutritional values of cod liver oil from:

- https://www.nutritionvalue.org/Fish_oil%2C_cod_liver_nutritional_value.html
- USDA SR Legacy NDB 04589 ("Fish oil, cod liver").
- Ackman marine lipid GLC literature for authentic Gadus morhua cod liver oil C20:1
  isomer ratio (20:1 n-9 gondoic predominates 4:1-10:1 over 20:1 n-11 gadoleic) and
  C22:5 n-3 DPA (clupanodonic acid).
- Norwegian Food Composition Table (Matvaretabellen, "Tran": 0 ug iodine/100 g).

Basis: 100 g oil, normalized from the source's 4.5 g serving.

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Fatty acid isomer corrections:
      * C22:5 reassigned from osbond_acid (C22:5 n-6) to clupanodonic_acid (C22:5 n-3, DPA),
        matching USDA NDB 04589 (22:5 n-3 = 0.936 g/100 g).
      * C20:1 reassigned from gadoleic_acid (C20:1 n-11) to gondoic_acid (C20:1 n-9), which
        predominates 4:1-10:1 over minor co-eluting gadoleic acid (C20:1 n-11) in authentic
        Gadus morhua cod liver oil (Ackman GLC analyses).
    - Iodine is 0.0 (verified via Matvaretabellen "Tran": iodine is water-soluble and remains
      in lean fish/liver tissue rather than extracted triglyceride oil).
"""

TABLE = {
    "proteins": {
        "others": 0.000000,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 3.57778,
            "palmitic_acid": 10.6222,
            "stearic_acid": 2.80000,
            "others": 5.60000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 8.31111,
            "oleic_acid": 20.6444,
            "gondoic_acid": 10.4222,
            "cetoleic_acid": 7.33333,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.933333,
            "alpha_linolenic_acid": 0.933333,
            "stearidonic_acid": 0.933333,
            "arachidonic_acid": 0.933333,
            "timnodonic_acid": 6.88889,
            "clupanodonic_acid": 0.933333,
            "cervonic_acid": 10.9778,
            "others": 0.000000,
        },
        "others": 8.15556,
    },
    "ashes": {
        "iodine": 0.000000,
        "others": 0.00000,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 30.0000,
        "vitamin_d3": 0.250000,
    },
    "others": {
        "cholesterol": 570.000,
    },
    "water": 0.000000,
}
