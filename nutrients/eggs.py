"""Nutritional values of organic eggs averaged from:

- Filipiak-Florkiewicz, Agnieszka, et al. "The quality of eggs (organic and nutraceutical vs.
  conventional) and their technological properties." Poultry Science 96.7 (2017): 2480-2490.
- Çakmak, Meltem, Fikret Karatas, and Dursun Özer. "Investigation of amino acids content of
  different poultry eggs types." MW Journal of Science 1.2 (2024): 10-20.
- Medina-Cruz, María F., et al. "Nutritional aspects, production and viability in the market
  of organic chicken eggs." Food Chemistry Advances 4 (2024): 100595.
- Caffa, Irene, et al. "Nutritional aspects of eggs for a healthy and sustainable consumption:
  a narrative review." Food Science & Nutrition 13.9 (2025): e70285.
- https://www.nutritionvalue.org / USDA SR Legacy NDB 01123 / FDC 171287 ("Egg, whole, raw, fresh").
- USDA/FDA/ODS Database for the Iodine Content of Common Foods (49 ug/100 g), Norwegian
  Matvaretabellen (60 ug/100 g), Danish Frida (25-30 ug/100 g) for whole-egg iodine.
- Staggs, C. G., Sealey, W. M., McCabe, B. J., Teague, A. M., & Mock, D. M. (2004).
  "Determination of the biotin content of select foods using accurate and sensitive
  HPLC/avidin binding." Journal of Food Composition and Analysis 17(6): 767-776 (whole egg:
  21.4 ug/100 g).

Basis: 100 g whole egg (yolk + white recombined), wet weight.

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - Minerals corrected to USDA SR Legacy NDB 01123 / Medina-Cruz (2024) / Caffa (2025)
      whole-egg basis: Filipiak-Florkiewicz et al. (2017) reported yolk minerals with an
      apparent 10x mg/kg vs mg/100 g unit error (e.g., 134.7 mg K/kg yolk = 13.5 mg/100 g
      instead of ~135 mg/100 g), which previously depressed whole-egg Ca, K, Na, Mg, Fe, Zn,
      and Cu by 3-5x while leaving 1,050.5 mg in ashes['others']. Reconciled against total ash.
    - Fatty acid isomer corrections:
      * C17:1 reassigned from heptadecenoic_acid_C17_1_n7 to heptadecenoic_acid_C17_1_n8
        (endogenous cis-9 C17:1 n-8 via delta-9-desaturase on C17:0 in poultry, matching
        chicken_breast.py and chicken_thigh.py).
      * C20:1 reassigned from paullinic_acid (C20:1 n-7) to gondoic_acid (cis-11 C20:1 n-9,
        the predominant poultry yolk C20:1 isomer formed by elongation of oleic acid).
      * C22:5 reassigned from osbond_acid (C22:5 n-6) to clupanodonic_acid (C22:5 n-3, DPA),
        matching USDA FDC 171287 (which specifically tabulates 22:5 n-3 at 0.01 g/100 g).
    - Iodine (0.045 mg/100 g = 45 ug/100 g) is a conservative multi-database consensus
      (USDA-FDA-ODS 49 ug, Matvaretabellen 60 ug, Frida 25-30 ug, organic egg range 20-50 ug).
    - Vitamin B8 / biotin (0.0214 mg/100 g = 21.4 ug/100 g) is sourced from Staggs et al. (2004);
      cooking denatures egg-white avidin so egg biotin is bioavailable in cooked omelettes.
"""

TABLE = {
    "proteins": {
        "alanine": 0.651726,
        "arginine": 0.571495,
        "aspartic_acid": 1.31356,
        "cysteine": 0.316411,
        "glutamic_acid": 1.72276,
        "glycine": 0.437913,
        "histidine": 0.255911,
        "isoleucine": 0.662486,
        "leucine": 1.10688,
        "lysine": 0.791628,
        "methionine": 0.439078,
        "phenylalanine": 0.670008,
        "proline": 0.427798,
        "serine": 0.688578,
        "threonine": 0.416534,
        "tryptophan": 0.225826,
        "tyrosine": 0.411270,
        "valine": 0.765207,
        "others": 1.43530,
    },
    "fats": {
        "saturated": {
            "caprylic_acid": 0.00392157,
            "capric_acid": 0.000980392,
            "lauric_acid": 0.00167039,
            "myristic_acid": 0.0350435,
            "pentadecanoic_acid_C15_0": 0.00581039,
            "palmitic_acid": 2.35798,
            "margaric_acid": 0.0168318,
            "stearic_acid": 0.641001,
            "arachidic_acid": 0.00452098,
            "behenic_acid": 0.0117647,
            "lignoceric_acid": 0.00392157,
            "others": 0.000000,
        },
        "monounsaturated": {
            "myristoleic_acid": 0.00736000,
            "palmitoleic_acid": 0.321041,
            "hexadecenoic_acid_C16_1_n9": 0.0866300,
            "heptadecenoic_acid_C17_1_n8": 0.0119600,
            "oleic_acid": 3.74419,
            "vaccenic_acid": 0.303535,
            "gondoic_acid": 0.0204629,
            "erucic_acid": 0.00392157,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 1.23586,
            "conjugated_linoleic_acid_C18_2": 0.00542837,
            "gamma_linolenic_acid": 0.00788670,
            "alpha_linolenic_acid": 0.0504098,
            "eicosadienoic_acid_C20_2_n6": 0.0101200,
            "dihomo_gamma_linolenic_acid": 0.00736000,
            "arachidonic_acid": 0.0956145,
            "timnodonic_acid": 0.00167039,
            "adrenic_acid": 0.00920000,
            "clupanodonic_acid": 0.00759000,
            "cervonic_acid": 0.0313937,
            "others": 0.000000,
        },
        "others": 0.102328,
    },
    "ashes": {
        "calcium": 56.0000,
        "copper": 0.072000,
        "iodine": 0.045000,
        "iron": 1.75000,
        "magnesium": 12.0000,
        "manganese": 0.028000,
        "phosphorus": 198.000,
        "potassium": 138.000,
        "selenium": 0.0320000,
        "sodium": 142.000,
        "zinc": 1.29000,
        "others": 749.002,
    },
    "carbs": {
        "sugars": 0.5811055,
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.864127,
    },
    "vitamins": {
        "vitamin_a_retinol": 0.123667,
        "vitamin_a_alpha_carotene": 0.0126667,
        "vitamin_a_beta_carotene": 0.0293333,
        "vitamin_a_beta_cryptoxanthin": 0.0110000,
        "vitamin_b1": 0.0608437,
        "vitamin_b2": 0.469400,
        "vitamin_b3": 0.0785502,
        "vitamin_b5": 1.12335,
        "vitamin_b6": 0.119727,
        "vitamin_b8": 0.0214000,
        "vitamin_b9": 0.0513333,
        "vitamin_b12": 0.000707665,
        "vitamin_d3": 0.00180392,
        "vitamin_e_alpha_tocopherol": 0.862745,
        "vitamin_e_beta_tocopherol": 0.0196078,
        "vitamin_e_gamma_tocopherol": 0.450980,
        "vitamin_e_delta_tocopherol": 0.0196078,
        "vitamin_e_alpha_tocotrienol": 0.0196078,
        "vitamin_k1": 0.000196078,
    },
    "others": {
        "lutein_zeaxanthin": 0.364667,
        "choline": 274.141,
        "cholesterol": 361.667,
        "betaine": 0.594177,
    },
    "water": 74.0538,
}
