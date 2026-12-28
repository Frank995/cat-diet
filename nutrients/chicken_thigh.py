"""Nutritional values of raw boneless skinless chicken thigh (dark meat, broilers or fryers) from:

- https://www.nutritionvalue.org/Chicken%2C_raw%2C_meat_only%2C_thigh%2C_dark_meat%2C_broilers_or_fryers_nutritional_value.html
- USDA SR Legacy NDB 05096 ("Chicken, broilers or fryers, dark meat, thigh, meat only, raw").
- Norwegian Food Composition Table (Matvaretabellen, "Kylling, overlår") & USDA/FDA/ODS Iodine
  Database for poultry dark meat iodine.
- Spitze, A. R., Wong, D. L., Rogers, Q. R., & Fascetti, A. J. (2003). "Taurine concentrations
  in animal feed ingredients; cooking influences taurine content." Journal of Animal Physiology
  and Animal Nutrition 87(7-8): 251-262 (Table 1, raw chicken dark meat: 1,690 mg/kg wet weight).
- Poultry lipid & desaturase literature for C17:1 n-8 (delta-9-desaturation of C17:0),
  C20:1 n-9 gondoic acid, C22:1 n-9 erucic acid, C22:4 n-6 adrenic acid, and feed-derived
  trans-16:1 / trans-18:1 isomers in monogastric broilers.

Basis: 100 g raw boneless skinless chicken thigh (dark meat, broilers or fryers), wet weight,
normalized from the source's 113.0 g (4.0 oz) serving (factor 0.884956).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value (0.260 g/113 g)
      was converted using 1 g cystine = 1.0084 g cysteine. After conversion, individual amino
      acids sum to 19.7019 g/100 g vs. reported total protein 19.6637 g/100 g (+0.038 g);
      proteins['others'] is clamped to 0.0.
    - USDA's undifferentiated C16:1, C18:1, C18:2, C18:3, C20:3, and C22:1 parent rows are
      replaced by their explicit isomer sub-rows, and total trans summary rows (0.023 g/113 g)
      are not double-counted.
    - C16:1 trans (0.002 g/113 g) is palmitelaidic_acid (trans-9 C16:1 n-7); C16:1 cis is
      palmitoleic_acid (cis-9 C16:1 n-7).
    - C17:1 (0.003 g/113 g) is assigned to heptadecenoic_acid_C17_1_n8 (cis-9 C17:1 n-8,
      endogenously formed via delta-9-desaturase acting on C17:0 in broilers).
    - Trans-octadecenoic acid (0.014 g/113 g) is stored as octadecenoic_acid_C18_1_trans
      (feed-derived mixture of elaidic t9 and trans-vaccenic t11 isomers in broilers).
    - C20:1 is assigned to gondoic_acid (C20:1 n-9), cis-C22:1 (0.001 g/113 g) to erucic_acid
      (C22:1 n-9, plant-oil feed origin in broilers rather than marine copepod cetoleic n-11),
      cis-C24:1 to nervonic_acid (C24:1 n-9), C20:4 to arachidonic_acid (C20:4 n-6), and
      C22:4 to adrenic_acid (C22:4 n-6).
    - Docosapentaenoic n-3 acid (C22:5 n-3, DPA) is stored under its IUPAC trivial name
      clupanodonic_acid (distinct from n-6 osbond_acid).
    - Iodine (0.003 mg/100 g = 3.0 ug/100 g) is sourced from Matvaretabellen ("Kylling, overlår",
      3 ug/100 g; consistent with USDA/FDA/ODS chicken dark meat ~2.3-3.8 ug/100 g) and
      reconciled inside total ash (946.903 mg/100 g).
    - Note: Elder et al. (2006) also report substantial menaquinone-4 (vitamin K2, ~6-22 ug/100 g)
      in broiler dark meat, though USDA NDB 05096 tabulates phylloquinone (vitamin K1) only.
"""

TABLE = {
    "proteins": {
        "alanine": 1.17699,
        "arginine": 1.37168,
        "aspartic_acid": 1.93274,
        "cysteine": 0.232021,
        "glutamic_acid": 3.22124,
        "glycine": 0.90177,
        "histidine": 0.586726,
        "isoleucine": 0.938938,
        "leucine": 1.67522,
        "lysine": 1.85487,
        "methionine": 0.561947,
        "phenylalanine": 0.784956,
        "proline": 0.79292,
        "serine": 0.823009,
        "threonine": 0.930088,
        "tryptophan": 0.222124,
        "tyrosine": 0.738938,
        "valine": 0.955752,
        "others": 0.000000,
    },
    "fats": {
        "saturated": {
            "butyric_acid": 0.000884956,
            "caprylic_acid": 0.000884956,
            "capric_acid": 0.00176991,
            "lauric_acid": 0.00265487,
            "myristic_acid": 0.020354,
            "pentadecanoic_acid_C15_0": 0.00265487,
            "palmitic_acid": 0.79823,
            "margaric_acid": 0.00442478,
            "stearic_acid": 0.252212,
            "arachidic_acid": 0.00265487,
            "behenic_acid": 0.0079646,
            "lignoceric_acid": 0.00176991,
            "others": 0.000885411,
        },
        "monounsaturated": {
            "myristoleic_acid": 0.00707965,
            "palmitoleic_acid": 0.209735,
            "palmitelaidic_acid": 0.00176991,
            "heptadecenoic_acid_C17_1_n8": 0.00265487,
            "oleic_acid": 1.24513,
            "octadecenoic_acid_C18_1_trans": 0.0123894,
            "gondoic_acid": 0.0168142,
            "erucic_acid": 0.000884956,
            "nervonic_acid": 0.000884956,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.736283,
            "conjugated_linoleic_acid_C18_2": 0.00619469,
            "linoleic_acid_trans": 0.00619469,
            "alpha_linolenic_acid": 0.0300885,
            "gamma_linolenic_acid": 0.00619469,
            "stearidonic_acid": 0.000884956,
            "eicosadienoic_acid_C20_2_n6": 0.0079646,
            "dihomo_gamma_linolenic_acid": 0.0176991,
            "arachidonic_acid": 0.0902655,
            "timnodonic_acid": 0.00176991,
            "adrenic_acid": 0.0212389,
            "clupanodonic_acid": 0.0079646,
            "cervonic_acid": 0.00707965,
            "others": 0.000000,
        },
        "others": 0.585841,
    },
    "ashes": {
        "calcium": 7.07965,
        "copper": 0.0619469,
        "iodine": 0.003000,
        "iron": 0.814159,
        "magnesium": 23.0088,
        "manganese": 0.0132743,
        "phosphorus": 184.956,
        "potassium": 241.593,
        "selenium": 0.0229027,
        "sodium": 94.6903,
        "zinc": 1.58407,
        "others": 393.076,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.00707965,
        "vitamin_b1": 0.0876106,
        "vitamin_b2": 0.195575,
        "vitamin_b3": 5.55664,
        "vitamin_b6": 0.451327,
        "vitamin_b9": 0.00442478,
        "vitamin_b12": 0.000610619,
        "vitamin_e_alpha_tocopherol": 0.176991,
        "vitamin_e_gamma_tocopherol": 0.0707965,
        "vitamin_e_alpha_tocotrienol": 0.00884956,
        "vitamin_e_beta_tocotrienol": 0.0265487,
        "vitamin_e_gamma_tocotrienol": 0.0265487,
        "vitamin_k1": 0.00292035,
    },
    "others": {
        "betaine": 10.531,
        "choline": 53.6283,
        "cholesterol": 93.8053,
        "lutein_zeaxanthin": 0.109735,
        "taurine": 169.000,
    },
    "water": 76.2212,
}
