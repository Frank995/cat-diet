"""Nutritional values of canned jack mackerel (Trachurus spp., drained solids) from:

- https://www.nutritionvalue.org/Fish%2C_canned%2C_mackerel_nutritional_value.html
- USDA SR Legacy NDB 15048 ("Fish, mackerel, jack, canned, drained solids"), the
  underlying dataset for NutritionValue.org's "Fish, canned, mackerel".
- Fatty acid isomer resolution consulted marine pelagic lipid literature for Trachurus
  spp. (jack mackerel), including calanoid-copepod trophic marker profiles (C20:1 n-9
  vs C20:1 n-11, C22:1 n-11 cetoleic acid, C20:4 n-6 vs n-3).

Basis: 100 g canned jack mackerel (Trachurus spp., drained solids), wet weight, normalized from the source's
135 g (1 cup) serving (factor 0.740741).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - No amino acid breakdown is reported in the source; total protein is placed in
      proteins['others'].
    - Total ash is omitted in the NutritionValue.org CSV; USDA SR Legacy NDB 15048 reports
      1.73 g/100 g (1,730 mg/100 g) total ash (largely chloride from canning salt), so
      ashes['others'] is reconciled to 574.873 mg/100 g (bringing total weight to 100.39 g).
    - Iodine (0.030 mg/100 g = 30 ug/100 g) is the midpoint of European seafood survey data
      for jack/horse mackerel (Trachurus spp.: 15-45 ug/100 g wet weight; pelagic mackerel
      carries substantially less iodine than demersal gadoids like cod).
    - Vitamin D (9.9 mcg / 135 g) is listed without D2/D3 split; in marine fish it is
      cholecalciferol (vitamin_d3).
    - C16:1 (hexadecenoic) is assigned to palmitoleic_acid (C16:1 n-7) and C18:1
      (octadecenoic) to oleic_acid (C18:1 n-9, with minor cis-vaccenic C18:1 n-7).
    - C20:1 (eicosenoic) is assigned to gondoic_acid (C20:1 n-9), which is the
      predominant C20:1 isomer reported in Pacific/Chilean jack mackerel (Trachurus
      symmetricus / T. murphyi), though minor co-eluting C20:1 n-11 (gadoleic acid)
      can occur depending on copepod prey.
    - C22:1 (docosenoic) is assigned to cetoleic_acid (C22:1 n-11), the hallmark
      zooplankton-derived long-chain MUFA in pelagic marine fish (not erucic acid
      C22:1 n-9).
    - C18:2 is assigned to linoleic_acid (C18:2 n-6), C18:3 to alpha_linolenic_acid
      (C18:3 n-3), and C20:4 to arachidonic_acid (C20:4 n-6, predominant C20:4 isomer
      in jack mackerel; minor C20:4 n-3 ETA may be included in USDA's undifferentiated
      20:4).
    - Docosapentaenoic n-3 acid (C22:5 n-3, DPA) is stored under its IUPAC trivial
      name clupanodonic_acid (distinct from the n-6 isomer osbond_acid, C22:5 n-6).
"""

TABLE = {
    "proteins": {
        "others": 23.1926,
    },
    "fats": {
        "saturated": {
            "lauric_acid": 0.00666667,
            "myristic_acid": 0.288889,
            "palmitic_acid": 1.18519,
            "stearic_acid": 0.376296,
            "others": 0.000000,
        },
        "monounsaturated": {
            "palmitoleic_acid": 0.4,
            "oleic_acid": 1.13185,
            "gondoic_acid": 0.277778,
            "cetoleic_acid": 0.414074,
            "others": 0.00148148,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.0992593,
            "alpha_linolenic_acid": 0.042963,
            "stearidonic_acid": 0.105926,
            "arachidonic_acid": 0.0688889,
            "timnodonic_acid": 0.434074,
            "clupanodonic_acid": 0.103704,
            "cervonic_acid": 0.796296,
            "others": 0.000000,
        },
        "others": 0.566667,
    },
    "ashes": {
        "calcium": 240.741,
        "copper": 0.148148,
        "iodine": 0.030000,
        "iron": 2.03704,
        "magnesium": 37.037,
        "phosphorus": 300.741,
        "potassium": 194.074,
        "selenium": 0.0377037,
        "sodium": 379.259,
        "zinc": 1.02222,
        "others": 574.873,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.13037,
        "vitamin_b1": 0.04,
        "vitamin_b2": 0.211852,
        "vitamin_b3": 6.18,
        "vitamin_b6": 0.20963,
        "vitamin_b9": 0.00518519,
        "vitamin_b12": 0.00694074,
        "vitamin_c": 0.888889,
        "vitamin_d3": 0.00733333,
        "vitamin_e_alpha_tocopherol": 1.02963,
        "vitamin_k1": 0.0000740741,
    },
    "others": {
        "choline": 85.037,
        "cholesterol": 79.2593,
    },
    "water": 69.1704,
}
