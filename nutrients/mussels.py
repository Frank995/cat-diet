"""Nutritional values of raw blue mussels (Mytilus edulis) from:

- https://www.nutritionvalue.org/Mollusks%2C_raw%2C_blue%2C_mussel_nutritional_value.html
- USDA SR Legacy NDB 15164 ("Mollusks, mussel, blue, raw").
- Norwegian Food Composition Table (Matvaretabellen, "Blåskjell, rå": 150 ug iodine/100 g) &
  ANSES CIQUAL (France, raw mussel: 138 ug iodine/100 g).
- Spitze, A. R., Wong, D. L., Rogers, Q. R., & Fascetti, A. J. (2003). "Taurine concentrations
  in animal feed ingredients; cooking influences taurine content." Journal of Animal Physiology
  and Animal Nutrition 87(7-8): 251-262 (Table 1, raw blue mussels: 6,550 mg/kg wet weight).
- Marine bivalve lipid literature for Mytilus edulis C20:1 (gondoic n-9 with minor n-11/n-7)
  and C22:5 n-3 DPA (clupanodonic acid).

Basis: 100 g raw blue mussel, wet weight, normalized from the source's
150 g serving (factor 0.666667).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Fatty acid isomer corrections:
      * C20:1 resolved from undifferentiated eicosenoic_acid_C20_1 to gondoic_acid (C20:1 n-9),
        the predominant C20:1 isomer in Mytilus edulis (minor cold-water trophic C20:1 n-11
        gadoleic and C20:1 n-7 isomers co-elute in USDA's undifferentiated 20:1 row).
      * C22:5 reassigned from osbond_acid (C22:5 n-6) to clupanodonic_acid (C22:5 n-3, DPA),
        matching USDA NDB 15164 (22:5 n-3 DPA).
    - Iodine (0.144 mg/100 g = 144 ug/100 g) is the mean of Matvaretabellen (150 ug/100 g) and
      ANSES CIQUAL (138 ug/100 g) for raw blue mussels, reconciled inside total ash.
    - Taurine (655.0 mg/100 g wet weight) is sourced from Spitze et al. (2003), Table 1.
"""

TABLE = {
    "proteins": {
        "alanine": 0.720000,
        "arginine": 0.868000,
        "aspartic_acid": 1.14800,
        "cysteine": 0.156000,
        "glutamic_acid": 1.61800,
        "glycine": 0.744000,
        "histidine": 0.228000,
        "isoleucine": 0.518000,
        "leucine": 0.838000,
        "lysine": 0.888667,
        "methionine": 0.268000,
        "phenylalanine": 0.426000,
        "proline": 0.486000,
        "serine": 0.532667,
        "threonine": 0.512000,
        "tryptophan": 0.133333,
        "tyrosine": 0.381333,
        "valine": 0.520000,
        "others": 0.914000,
    },
    "fats": {
        "saturated": {
            "myristic_acid": 0.0586667,
            "palmitic_acid": 0.294000,
            "stearic_acid": 0.068000,
            "others": 0.004000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.138000,
            "oleic_acid": 0.204667,
            "gondoic_acid": 0.138000,
            "cetoleic_acid": 0.026000,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.018000,
            "alpha_linolenic_acid": 0.020000,
            "stearidonic_acid": 0.0353333,
            "arachidonic_acid": 0.0700000,
            "timnodonic_acid": 0.188000,
            "clupanodonic_acid": 0.0220000,
            "cervonic_acid": 0.253333,
            "others": 0.000000,
        },
        "others": 0.702667,
    },
    "ashes": {
        "calcium": 26.0000,
        "copper": 0.0933333,
        "iodine": 0.144000,
        "iron": 3.94667,
        "magnesium": 34.0000,
        "manganese": 3.40000,
        "phosphorus": 197.000,
        "potassium": 320.000,
        "selenium": 0.0448000,
        "sodium": 286.000,
        "zinc": 1.60000,
        "others": 714.441,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 3.69333,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.0480000,
        "vitamin_b1": 0.160000,
        "vitamin_b2": 0.210000,
        "vitamin_b3": 1.60000,
        "vitamin_b5": 0.500000,
        "vitamin_b6": 0.0500000,
        "vitamin_b9": 0.0420000,
        "vitamin_b12": 0.0120000,
        "vitamin_c": 8.00000,
        "vitamin_e_alpha_tocopherol": 0.546667,
        "vitamin_e_gamma_tocopherol": 0.0200000,
        "vitamin_k1": 0.0000666667,
    },
    "others": {
        "choline": 65.0000,
        "cholesterol": 28.0000,
        "taurine": 655.000,
    },
    "water": 80.5800,
}
