"""Nutritional values of raw grass-fed beef strip steak (lean only) from:

- https://www.nutritionvalue.org/Beef%2C_raw%2C_lean_only%2C_strip_steaks%2C_grass-fed_nutritional_value.html
- USDA SR Legacy ("Beef, grass-fed, strip steaks, lean only, raw").
- Aldai, N., Dugan, M. E. R., Kramer, J. K. G., et al. (2011). "Length of concentrate
  finishing affects the fatty acid composition of grass-fed and genetically lean beef:
  an emphasis on trans-18:1 and conjugated linoleic acid profiles." Animal 5(10):
  1643-1652.
- Vahmani, P., Rolland, D. C., Gzyl, K. E., & Dugan, M. E. R. (2016). "Non-conjugated
  cis/trans 18:2 in beef fat are mainly delta-9 desaturation products of trans-18:1
  isomers." Lipids 51(12): 1427-1433.

Basis: 100 g raw grass-fed beef strip steak (lean only), wet weight, normalized from the source's
113 g (4.0 oz) serving (factor 0.884956).

Units:
    proteins, fats, carbs, water : g / 100 g
    ashes, vitamins, others      : mg / 100 g

Notes:
    - No amino acid breakdown is reported in the source; total protein is placed in
      proteins['others'].
    - USDA's undifferentiated C18:1, C18:2, and C18:3 parent rows are replaced by
      their explicit isomer sub-rows (which sum exactly to the parent rows), and total
      trans summary rows (0.113274 g/100 g) are not double-counted.
    - Trans-octadecenoic acid (0.0911504 g/100 g) is assigned to trans_vaccenic_acid
      (C18:1 t11, n-7), which accounts for ~60-85% of total trans-18:1 in
      pasture-finished/grass-fed beef (Aldai et al., 2011), distinct from industrial
      elaidic acid (t9) and cis-vaccenic acid (c11).
    - Octadecadienoic CLAs (0.0168142 g/100 g) is stored as
      conjugated_linoleic_acid_C18_2; in grass-fed beef, ~80-90% of CLA is rumenic
      acid (cis-9, trans-11 C18:2).
    - Trans-octadecadienoic acid (0.0221239 g/100 g) is stored as linoleic_acid_trans;
      in forage-fed beef this comprises non-conjugated cis/trans-18:2
      biohydrogenation/desaturation intermediates such as t11,c15-18:2 (Vahmani et
      al., 2016).
    - C14:1 is assigned to myristoleic_acid (C14:1 n-5), C16:1 to palmitoleic_acid
      (C16:1 n-7), C20:1 to gondoic_acid (C20:1 n-9), and C20:4 to arachidonic_acid
      (C20:4 n-6).
    - Docosapentaenoic n-3 acid (C22:5 n-3, DPA) is stored under its IUPAC trivial
      name clupanodonic_acid (distinct from the n-6 isomer osbond_acid, C22:5 n-6).
    - Iodine (0.0015 mg/100 g = 1.5 ug/100 g) is the midpoint of ANSES CIQUAL raw lean beef
      steak (0.9-1.0 ug/100 g) and German BLS raw beef (2.0 ug/100 g), reconciled inside ash.
    - Taurine (31.3 mg/100 g wet weight = 313 mg/kg) is sourced from Spitze et al. (2003),
      Journal of Animal Physiology and Animal Nutrition 87: 251-262 (Table 1, raw lean beef).
"""

TABLE = {
    "proteins": {
        "others": 23.0708,
    },
    "fats": {
        "saturated": {
            "capric_acid": 0.000884956,
            "lauric_acid": 0.000884956,
            "myristic_acid": 0.0610619,
            "pentadecanoic_acid_C15_0": 0.0106195,
            "palmitic_acid": 0.575221,
            "margaric_acid": 0.0256637,
            "stearic_acid": 0.353982,
            "arachidic_acid": 0.00265487,
            "others": 0.000884956,
        },
        "monounsaturated": {
            "myristoleic_acid": 0.0123894,
            "palmitoleic_acid": 0.0699115,
            "oleic_acid": 0.818584,
            "trans_vaccenic_acid": 0.0911504,
            "gondoic_acid": 0.00265487,
            "others": 0.000000,
        },
        "polyunsaturated": {
            "linoleic_acid": 0.040708,
            "conjugated_linoleic_acid_C18_2": 0.0168142,
            "linoleic_acid_trans": 0.0221239,
            "alpha_linolenic_acid": 0.0150442,
            "arachidonic_acid": 0.00619469,
            "timnodonic_acid": 0.00176991,
            "clupanodonic_acid": 0.00442478,
            "others": 0.000884956,
        },
        "others": 0.555752,
    },
    "ashes": {
        "calcium": 8.84956,
        "copper": 0.0707965,
        "iodine": 0.001500,
        "iron": 1.84956,
        "magnesium": 23.0088,
        "manganese": 0.00884956,
        "phosphorus": 212.389,
        "potassium": 341.593,
        "selenium": 0.0210973,
        "sodium": 54.8673,
        "zinc": 3.61062,
        "others": 1043.9985,
    },
    "carbs": {
        "fibers": {
            "others": 0.000000,
        },
        "others": 0.000000,
    },
    "vitamins": {
        "vitamin_b1": 0.0522124,
        "vitamin_b2": 0.123894,
        "vitamin_b3": 6.70265,
        "vitamin_b5": 0.677876,
        "vitamin_b6": 0.651327,
        "vitamin_b9": 0.0132743,
        "vitamin_b12": 0.00127434,
        "vitamin_e_alpha_tocopherol": 0.221239,
        "vitamin_k1": 0.000884956,
    },
    "others": {
        "betaine": 7.61062,
        "choline": 65.1327,
        "cholesterol": 54.8673,
        "taurine": 31.3000,
    },
    "water": 73.4159,
}
