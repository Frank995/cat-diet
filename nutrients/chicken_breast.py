"""Nutritional values of raw boneless skinless chicken breast (broilers or fryers, meat only) from:

- https://www.nutritionvalue.org/Chicken%2C_raw%2C_meat_only%2C_boneless%2C_skinless%2C_breast%2C_broiler_or_fryers_nutritional_value.html
- USDA SR Legacy NDB 05062 ("Chicken, broiler or fryers, breast, skinless, boneless,
  meat only, raw").
- Elder, S. J., Haytowitz, D. B., Howe, J., Peterson, J. W., & Booth, S. L. (2006).
  "Vitamin K contents of meat, dairy, and fast food in the U.S. diet." Journal of
  Agricultural and Food Chemistry 54(2): 463-467 (menaquinone-4 / vitamin K2 in
  chicken breast).
- Poultry lipid & desaturase literature for C17:1 n-8 (delta-9-desaturation of C17:0),
  C20:1 n-9 gondoic acid, C22:4 n-6 adrenic acid, and feed-derived trans-18:1 isomers
  in monogastric broilers.

Basis: 100 g raw boneless skinless chicken breast (broilers or fryers, meat only), wet weight, normalized from the source's
113 g (4.0 oz) serving (factor 0.884956).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - NutritionValue reports cystine rather than cysteine. The cystine value was
      converted using 1 g cystine = 1.0084 g cysteine.
    - USDA's undifferentiated C16:1, C18:1, C18:2, C18:3, and C20:3 parent rows are
      replaced by their explicit isomer sub-rows, and total trans summary rows
      (0.00707965 g/100 g) are not double-counted.
    - C17:1 (heptadecenoic acid, 0.00176991 g/100 g) is assigned to
      heptadecenoic_acid_C17_1_n8 (cis-9-heptadecenoic acid / margaroleic acid,
      endogenously formed via delta-9-desaturase acting on C17:0; older FAME tables
      sometimes mislabeled this peak as cis-10 C17:1 n-7).
    - Trans-octadecenoic acid (0.00619469 g/100 g) is kept as
      octadecenoic_acid_C18_1_trans because trace trans-18:1 in monogastric broilers
      is feed-derived and represents a diet-dependent mixture of elaidic (t9) and
      trans-vaccenic (t11) isomers rather than a single confirmed isomer.
    - C14:1 is assigned to myristoleic_acid (C14:1 n-5), C20:1 to gondoic_acid (C20:1
      n-9), C20:4 to arachidonic_acid (C20:4 n-6), and C22:4 to adrenic_acid (C22:4
      n-6, elongation product of arachidonic acid in poultry phospholipids).
    - Docosapentaenoic n-3 acid (C22:5 n-3, DPA) is stored under its IUPAC trivial
      name clupanodonic_acid (distinct from the n-6 isomer osbond_acid, C22:5 n-6).
    - Vitamin K2 (0.00840708 mg/100 g) represents menaquinone-4 (MK-4), the sole
      menaquinone form quantified in chicken meat by Elder et al. (2006) for USDA SR.
    - Individual PUFA leaves (0.480 g/113 g) exceed USDA's rounded PUFA total (0.479
      g) by 0.001 g; polyunsaturated['others'] is clamped to 0.0 and fats['others'] is
      reconciled against total fat.
    - Iodine (0.001 mg/100 g = 1.0 ug/100 g) is a conservative consensus for raw chicken
      breast (USDA/FDA/ODS 1.2 ug/100 g roasted, German BLS 0.7 ug/100 g, Matvaretabellen
      0-1 ug/100 g), reconciled inside total ash.
    - Taurine (15.9 mg/100 g wet weight = 159 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (Table 1, raw boneless
      skinless chicken breast).
"""

TABLE = {
    "proteins": {
        "alanine": 1.31327,
        "arginine": 1.52124,
        "aspartic_acid": 2.11593,
        "cysteine": 0.238268,
        "glutamic_acid": 3.33274,
        "glycine": 0.995575,
        "histidine": 0.838938,
        "isoleucine": 1.10442,
        "leucine": 1.86106,
        "lysine": 2.16283,
        "methionine": 0.584956,
        "phenylalanine": 0.907965,
        "proline": 0.715044,
        "serine": 0.858407,
        "threonine": 1.00885,
        "tryptophan": 0.283186,
        "tyrosine": 0.809735,
        "valine": 1.1646,
        "others": 0.687396,
    },
    "fats": {
        "saturated": {
            "capric_acid": 0.0168142,
            "lauric_acid": 0.00442478,
            "myristic_acid": 0.0106195,
            "pentadecanoic_acid_C15_0": 0.00265487,
            "palmitic_acid": 0.39292,
            "margaric_acid": 0.00265487,
            "stearic_acid": 0.129204,
            "arachidic_acid": 0.000884956,
            "behenic_acid": 0.00265487,
            "others": 0.000000,
        },
        "monounsaturated": {
            "myristoleic_acid": 0.00265487,
            "palmitoleic_acid": 0.0831858,
            "heptadecenoic_acid_C17_1_n8": 0.00176991,
            "oleic_acid": 0.583186,
            "octadecenoic_acid_C18_1_trans": 0.00619469,
            "gondoic_acid": 0.00973451,
            "others": 0.00265487,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.316814,
            "conjugated_linoleic_acid_C18_2": 0.000884956,
            "linoleic_acid_trans": 0.000884956,
            "alpha_linolenic_acid": 0.0132743,
            "eicosadienoic_acid_C20_2_n6": 0.00619469,
            "dihomo_gamma_linolenic_acid": 0.0123894,
            "arachidonic_acid": 0.0477876,
            "timnodonic_acid": 0.00265487,
            "adrenic_acid": 0.0132743,
            "clupanodonic_acid": 0.00619469,
            "cervonic_acid": 0.00442478,
            "others": 0.000000,
        },
        "others": 0.943363,
    },
    "ashes": {
        "calcium": 5.30973,
        "copper": 0.0353982,
        "iodine": 0.001000,
        "iron": 0.371681,
        "magnesium": 28.3186,
        "manganese": 0.0106195,
        "phosphorus": 213.274,
        "potassium": 333.628,
        "selenium": 0.0227965,
        "sodium": 45.1327,
        "zinc": 0.681416,
        "others": 505.957,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.00884956,
        "vitamin_b1": 0.0938053,
        "vitamin_b2": 0.176991,
        "vitamin_b3": 9.6,
        "vitamin_b5": 1.49469,
        "vitamin_b6": 0.810619,
        "vitamin_b9": 0.00884956,
        "vitamin_b12": 0.000212389,
        "vitamin_e_alpha_tocopherol": 0.557522,
        "vitamin_e_gamma_tocopherol": 0.0884956,
        "vitamin_k2": 0.00840708,
    },
    "others": {
        "betaine": 6.99115,
        "choline": 82.1239,
        "cholesterol": 72.5664,
        "taurine": 15.9000,
    },
    "water": 73.9027,
}
