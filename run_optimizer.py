"""Weekly diet optimiser for one cat: rotational whole-food + omelette, FEDIAF-2025 compliant.

Builds ONE weekly menu partitioned across three (Round 1) or four (Round 2) meal types:
  - Fish days         (1-2 days/week): canned mackerel + cod (palatable ratio <= 2.5:1),
                                       plus optional capped mussels, cod roe, cod liver oil & kelp
  - Egg+insect days   (3-4 days/week): cooked omelette of whole eggs + insect flours (<= 15 g/day)
                                       + nutritional yeast (>= 2 g) + ghee (>= 1 g) + omelette-only salt
                                       (mussels excluded from egg days)
  - Flesh meat days   (1-2 days/week): Round 1 = raw chicken breast &/or thigh + optional eco-friendly
                                       whole chicken liver (44 g) & whole chicken heart (6.1 g)
                                       (Round 2 ready: optional beef & beef organs + bone flour)
  - Any-day / daily   : mandatory daily culinary oil/fat (sunflower oil + wheat germ oil + ghee >= 1 g),
                        per-meal eggshells, optional algal oil, daily spirulina, daily taurine,
                        and minimal purified vitamin E (aiming for 0 mg via wheat germ oil).

Solved as an exact Lexicographic Mixed-Integer Convex Quadratic Program (MIQP) via SCIP
(`pyscipopt`), with an independent HiGHS (`highspy`) MILP lower-bound cross-check and a
post-hoc raw-table constraint audit. See OPTIMIZER_SPEC.md for full math and solver evaluation.

Authority: FEDIAF Nutritional Guidelines, September 2025, Table III-4b (adult cat,
per 1000 kcal ME) for minima, Table III-4a for EU legal maxima (dry-matter basis),
and the vet sheet (Sirio, 25/02/2026) for the fatty-acid / macro target echo.

Edit section 1 only. Everything else is documented in place.
"""

from __future__ import annotations

import math
import time
import warnings
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import highspy
import pyscipopt as scip

import nutrients as NT
from utils import (
    apply_cooking_degradation,
    combine_nutrition,
    energy_kcal,
    scale_to_grams,
    summary,
    validate_table,
)

# =============================================================================
# 1.  USER SETTINGS -- the only numbers you normally touch
# =============================================================================
CAT_BW_KG = 4.22  # ideal body weight (vet sheet: 45.20 g prot / 10.70 = 4.224)

# Energy per day, in FEDIAF-cat ME (4 / 8.5 / 4 on NFE).
KCAL_PER_DAY = 270.0

# Physical shape of one daily portion (as served: food + water + powders).
SERVED_G_PER_DAY = 233.4
DRY_MATTER_G_PER_DAY = 59.2

# Lifestyle (sanity check against FEDIAF Table VII-9; changes no constraint).
CAT_LIFESTYLE = "active"  # "indoor_neutered" | "active"

# Weekly day-count bounds (must sum to DAYS = 7).
DAYS = 7
FISH_DAYS_RANGE = (1, 2)
EGG_DAYS_RANGE = (3, 4)
MEAT_DAYS_RANGE = (1, 2)

# Round 1 vs Round 2 ingredient switches.
#   Round 1: skip all beef flesh, beef organs, and bone flour; meat days are chicken only.
#   Optional fallback: set ENABLE_BEEF_ORGANS_ON_CHICKEN = True to permit beef liver/heart/spleen
#   on chicken days if you ever want to trade down fish mussels or purified Vit E further.
ENABLE_BEEF = False
ENABLE_BEEF_ORGANS_ON_CHICKEN = False
ENABLE_BONE_FLOUR = False

# Individual Round 1 ingredient toggles.
FISH_SPECIES_ENABLED = {
    "cod": True,  # served raw (paired with mackerel; capped <= 2.5 x mackerel)
    "canned_mackerel": True,  # already cooked/canned (mandatory tasty base on fish days)
}
CHICKEN_CUTS_ENABLED = {
    "chicken_breast": True,  # served raw (lean white poultry meat)
    "chicken_thigh": True,  # served raw (dark meat: richer in taurine, Zn, Fe, Cu, AA)
}
CHICKEN_ORGANS_ENABLED = {
    "chicken_liver": True,  # served raw, chicken days only (0 or 1 whole liver)
    "chicken_heart": True,  # served raw, chicken days only (0 or 1 whole heart)
}
CULINARY_OILS_ENABLED = {
    "sunflower_oil": True,  # high-oleic sunflower oil (raw drizzle)
    "wheat_germ_oil": True,  # cold-pressed wheat germ oil (raw drizzle; natural Vitamin E)
    "ghee": True,  # clarified butterfat (heat-stable omelette cooking fat & palatability)
}
ENABLE_COD_ROE = True  # served raw, fish days only (optional & capped low for cost)
ENABLE_COD_LIVER_OIL = True  # fish days only
ENABLE_KELP = True  # raw kelp iodine safety fallback on fish days (heavily penalized in Tier 2)
ENABLE_MUSSELS = True  # boiled; optional & capped low on fish days, excluded from egg days
ALLOW_MUSSELS_ON_CHICKEN = False  # set True if you want mussels optional on chicken days

# Kitchen, palatability & eco-friendly rules.
MAX_INSECT_FLOUR_G_PER_DAY = 10.0  # egg+insect omelette day insect flour cap (g/day)
MIN_INSECT_FLOUR_G_PER_EGG_DAY = 1.0  # egg+insect omelette day includes insect flour
EGG_G = 50.0  # edible weight of one whole egg
EGGS_PER_OMELETTE_RANGE = (1, 2)  # integer whole eggs per egg+insect day
MIN_OMELETTE_YEAST_G = 2.0  # tasty nutritional yeast minimum in omelette to mask insect flours
MIN_OMELETTE_GHEE_G = 1.0  # heat-stable butterfat for frying omelette & palatability
OMELETTE_TOPPER_G = 5.0  # dried pork & apple crumble mixed into raw omelette (0 to disable)
MIN_DAILY_CULINARY_OIL_G = 1.0  # mandatory culinary oil/fat sum (sunflower + wheat_germ + ghee) every day
MIN_DAILY_TAURINE_PREMIX_MG = 250.0  # vet-recommended daily taurine supplement (0 for optimizer minimum)

# Chicken shopping ratio: 1 full breast (2 fillets ~350 g) : 2 thighs (~220 g) -> thigh/breast ~ 0.64.
# Upper bound avoids needing more than 2 thighs per full breast; lower bound ensures both thighs get used.
MAX_CHICKEN_THIGH_TO_BREAST_RATIO: float | None = 0.64
MIN_CHICKEN_THIGH_TO_BREAST_RATIO: float | None = 0.50

# Fish palatability & cost rules:
#   User already feeds 200 g cod + 85 g mackerel (2.35:1) happily; cod alone is bland,
#   heavy mussels are disliked, and 30 g cod roe is expensive.
MIN_MACKEREL_FISH_G = 50.0  # mandatory tasty mackerel base on fish days
MAX_COD_TO_MACKEREL_RATIO = 2.5  # enforces cod <= 2.5 * canned_mackerel on fish days
MAX_MUSSELS_FISH_G = 40.0  # optional & capped low on fish days (0 or 10..40 g)
MAX_COD_ROE_FISH_G = 10.0  # optional & capped low on fish days (0 or 5..10 g)
MAX_KELP_FISH_G = 0.5  # optional raw kelp iodine fallback on fish days (0 or 0.05..0.5 g)

# Eco-friendly whole chicken organ weights (USDA SR Legacy): max 1 heart and/or 1 whole liver/day.
CHICKEN_HEART_UNIT_G = 6.1  # exact 1.0 raw broiler heart (see nutrients/chicken_heart.py)
CHICKEN_LIVER_UNIT_G = 44.0  # USDA SR Legacy 1.0 whole raw broiler liver (NDB 05027)
MAX_BEEF_ORGAN_ON_CHICKEN_G = 30.0  # per beef organ cap if ENABLE_BEEF_ORGANS_ON_CHICKEN=True

# Cooking water loss rates (omelette = eggs + insect flours + yeast; mussels = boiled).
OMELETTE_WATER_LOSS = 0.15
MUSSELS_WATER_LOSS = 0.30

# Verification switches.
CROSS_CHECK_HIGHS = True  # run independent HiGHS MILP lower-bound check on Tier 1 L1
VERIFY_RAW_TABLES = True  # re-verify all constraints directly from raw nutrient tables

# =============================================================================
# 2.  ADVANCED -- FEDIAF basis, tolerances, portion bounds, weights, solver
# =============================================================================
DIET_FORM = "wet"  # moisture > 60 % -> FEDIAF "wet" taurine & selenium columns
DENSITY_BASIS = "auto"  # "conservative" (75-col) | "auto" (Sirio actual MER=103 -> 100-col)
MIN_SAFETY = 1.00  # extra multiplier on every FEDIAF minimum (maxima never scaled)

# FEDIAF §3.2.1: +10 % essential AA margin when protein digestibility >= 80 %
# cannot be guaranteed (insect chitin).
AA_DIGESTIBILITY_MARGIN = 1.10

# Energy and physical shape tolerances.
KCAL_TOL = 0.04  # hard band on weekly average kcal (+/- 4 %)
SERVED_TOL = 0.12  # hard band on served weight per meal type (+/- 12 %)
DRY_TOL = 0.15  # hard band on weekly average dry matter (+/- 15 %)
MOISTURE_SLACK = 0.06  # +/- around implied moisture, clamped to [60 %, 86 %]
PER_MEAL_KCAL_SOFT = 0.15
PER_MEAL_KCAL_HARD = 0.40

# Meal structural minimums & organ proportion guards.
MIN_FISH_FLESH_G = 60.0  # cod + canned_mackerel minimum on fish day
MIN_CHICKEN_MEAT_G = 60.0  # chicken_breast + chicken_thigh minimum on chicken day
MIN_BEEF_MEAT_G = 60.0  # beef_strip_steak minimum on beef day (Round 2)
MAX_ORGAN_TO_MEAT_RATIO = 1.0  # organs <= flesh meat on meat days

# Nutritional ratios & dynamic Vitamin E rules.
CA_P = (1.0, 2.0)  # FEDIAF III-4b adult Ca:P window
CA_P_SWEET = 1.25  # soft target inside window
CA_P_MEAL = (0.95, 2.10)  # per-meal-type Ca:P window
N6_N3 = (2.5, 12.0)  # vet plan sits at 5.5 : 1

VIT_E_IU_PER_G_MARINE_OIL = 7.5  # FEDIAF §3.3.2 (Hendriks 2002): 5-10 IU / g marine oil
VIT_E_IU_PER_G_PUFA = 1.0  # feed-science antioxidant rule
VIT_E_IU_PER_G_MUFA = 0.15

# Prudent ceilings that FEDIAF does NOT provide for adult cats.
#   Note: neither FEDIAF 2025 nor NRC 2006 sets a dietary cholesterol limit for cats;
#   cholesterol is tracked softly in Tier 2 against the vet sheet instead of as a Tier 1 wall.
CALCIUM_MAX_G_PER_1000KCAL = 5.00
PHOSPHORUS_MAX_G_PER_1000KCAL = 4.00
MAGNESIUM_MAX_G_PER_1000KCAL = 0.40
NATURAL_SELENIUM_MAX_UG_PER_100G_DM = 250.0  # prudent natural-food Se ceiling (NRC safe >= 500)

# Tier 1 (FEDIAF compliance) weights -- normalized dimensionless violations v >= 0.
# Objective: sum(w * (v + LAMBDA_TIER1_QUAD * v^2)).
W_FEDIAF_MIN = 1.0
W_FEDIAF_MAX = 1.5
W_LEGAL_MAX = 3.0
W_CA_P = 3.0
W_VIT_E = 2.0
W_ARG = 1.0
LAMBDA_TIER1_QUAD = 1.0  # strictly convex spread if any genuine Tier 1 shortfall occurs

# Tier 2 (purified Vit E minimization + vet profile + balance + advisory + simplicity).
W_VIT_E_PREMIX = 100.0  # "vitamin E purified everyday but as little as possible"
W_KCAL_DEV = 30.0
W_MEAL_KCAL = 8.0
W_CA_P_SWEET = 3.0
W_MEAL_CA_P_SWEET = 1.0
W_VET = 1.0
W_VET_FAT = 1.5
LAMBDA_VET_QUAD = 1.5
W_VIT_K_ADVISORY = 0.8  # gentle AAFCO >25% fish advisory (K1 + K2)
W_PREMIX_OTHER = 0.25  # gentle cost on salt & taurine premix
W_MUSSELS_ACTIVE = 0.50  # add mussels only if they genuinely help
W_MUSSELS_PER_G = 0.008  # gentle cost on weekly-avg mussel grams
W_COD_ROE_PER_G = 0.08  # gentle cost preference against expensive cod roe
W_KELP_ACTIVE = 1.0  # safety/parsimony penalty: use kelp ONLY if natural iodine falls short
W_KELP_PER_G = 5.0  # prevent kelp over-dosing for advisory Vit K1 (wild iodine varies >10x)
W_OPTIONAL_ITEM = 0.05  # tiny parsimony cost per optional whole-food binary
GRAM_COST = 0.004  # tiny tie-breaker on weekly food grams

# SCIP solver parameters ("speed doesn't matter" -> prove exact 0.00 % global gap).
SCIP_GAP = 0.0
SCIP_ABSGAP = 1e-8
SCIP_FEASTOL = 1e-7
SCIP_TIME_LIMIT = 120.0
TIER1_LOCK_ABS = 1e-6
TIER1_LOCK_REL = 1e-4

# ---- derived constants (do not edit) ----------------------------------------
VET_KCAL_SHEET = 354.0
VET_KCAL_FEDIAF = 337.4
VET_SCALE = KCAL_PER_DAY / VET_KCAL_FEDIAF
ACTUAL_MER = KCAL_PER_DAY / CAT_BW_KG**0.67


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


MER = 75.0 if DENSITY_BASIS == "conservative" else _clamp(ACTUAL_MER, 75.0, 100.0)
_IMPLIED_MOISTURE = 1.0 - DRY_MATTER_G_PER_DAY / SERVED_G_PER_DAY
MOISTURE = (
    max(0.60, _IMPLIED_MOISTURE - MOISTURE_SLACK),
    min(0.86, _IMPLIED_MOISTURE + MOISTURE_SLACK),
)
SERVED = (SERVED_G_PER_DAY * (1 - SERVED_TOL), SERVED_G_PER_DAY * (1 + SERVED_TOL))
DRY = (DRY_MATTER_G_PER_DAY * (1 - DRY_TOL), DRY_MATTER_G_PER_DAY * (1 + DRY_TOL))
LIFESTYLE_MER = {"indoor_neutered": (52.0, 75.0), "active": (85.0, 115.0)}

# =============================================================================
# 3.  UNITS AND THE ENERGY MODEL
# =============================================================================
IU_A_MG = 0.0003  # 1 IU vitamin A = 0.3 ug retinol
IU_D_MG = 0.000025  # 1 IU vitamin D = 0.025 ug cholecalciferol
TOCOPHEROL_IU_PER_MG = {
    "vitamin_e_alpha_tocopherol": 1.49,
    "vitamin_e_beta_tocopherol": 0.33,
    "vitamin_e_gamma_tocopherol": 0.01,
    "vitamin_e_delta_tocopherol": 0.25,
    "vitamin_e_alpha_tocotrienol": 0.0,
    "vitamin_e_beta_tocotrienol": 0.0,
    "vitamin_e_gamma_tocotrienol": 0.0,
    "vitamin_e_delta_tocotrienol": 0.0,
}

_MG = {"g": 1000.0, "mg": 1.0, "ug": 1e-3}
_UNIT_LABEL = {
    "g": "g",
    "mg": "mg",
    "ug": "ug",
    "IU_A": "IU",
    "IU_D": "IU",
    "IU_E": "IU",
}


def unit_factor(funit: str, internal: str) -> float:
    if funit == internal:
        return 1.0
    if funit == "IU_A" and internal == "mg":
        return IU_A_MG
    if funit == "IU_D" and internal == "mg":
        return IU_D_MG
    if funit in _MG and internal in _MG:
        return _MG[funit] / _MG[internal]
    raise ValueError(f"no conversion {funit} -> {internal}")


FEDIAF_CAT_ME = (4.0, 8.5, 4.0)  # FEDIAF §7.2.2.2 b) fresh/natural homemade diet


def nrc_me_kcal(
    prot_g: float,
    fat_g: float,
    nfe_g: float,
    fibre_g: float,
    dm_g: float,
    served_g: float,
) -> float:
    """FEDIAF §7.2.2.2 a) 4-step NRC fiber-adjusted estimate (post-hoc cross-check)."""
    if served_g <= 0 or dm_g <= 0:
        return 0.0
    cp, cf = 100 * prot_g / served_g, 100 * fat_g / served_g
    nfe, fib = 100 * nfe_g / served_g, 100 * fibre_g / served_g
    ge = 5.7 * cp + 9.4 * cf + 4.1 * (nfe + fib)
    dig = 87.9 - 0.88 * (100 * fibre_g / dm_g)
    return (ge * dig / 100 - 0.77 * cp) * served_g / 100


# =============================================================================
# 4.  ACCESSORS (all None-safe)
# =============================================================================
def _deep_sum(node) -> float:
    if isinstance(node, Mapping):
        return sum(_deep_sum(v) for v in node.values())
    return 0.0 if node is None else float(node)


def _section(profile: Mapping, name: str) -> Mapping:
    v = profile.get(name, {})
    return v if isinstance(v, Mapping) else {}


def _get(d: Mapping, key: str) -> float:
    v = d.get(key, 0.0)
    return 0.0 if v is None else float(v)


def macro(section: str) -> Callable[[Mapping], float]:
    return lambda p: _deep_sum(_section(p, section))


def mineral(name: str) -> Callable[[Mapping], float]:
    return lambda p: _get(_section(p, "ashes"), name)


def amino(*names: str) -> Callable[[Mapping], float]:  # tables g -> model mg
    return lambda p: 1000.0 * sum(_get(_section(p, "proteins"), n) for n in names)


def vitamin(*names: str) -> Callable[[Mapping], float]:
    return lambda p: sum(_get(_section(p, "vitamins"), n) for n in names)


def fat_class(cls: str) -> Callable[[Mapping], float]:
    return lambda p: _deep_sum(_section(p, "fats").get(cls, {}))


def fatty_acid(*names, cls: str = "polyunsaturated") -> Callable[[Mapping], float]:
    return lambda p: sum(_get(_section(p, "fats").get(cls, {}), n) for n in names)


def other(name: str) -> Callable[[Mapping], float]:
    return lambda p: _get(_section(p, "others"), name)


def fibre(p: Mapping) -> float:
    return _deep_sum(_section(p, "carbs").get("fibers", {}))


def vitamin_e_iu(p: Mapping) -> float:
    vits = _section(p, "vitamins")
    return sum(_get(vits, k) * f for k, f in TOCOPHEROL_IU_PER_MG.items())


VITAMIN_A_GETTER = vitamin("vitamin_a_retinol")  # cats cannot cleave carotenoids
EPA_KEY, DHA_KEY = "timnodonic_acid", "cervonic_acid"


# =============================================================================
# 5.  THE SINGLE TABLE OF TRUTH (FEDIAF 2025, adult cat)
# =============================================================================
@dataclass(frozen=True)
class Nutrient:
    key: str
    label: str
    getter: Callable[[Mapping], float]
    group: str
    internal: str = "mg"
    funit: str = "mg"
    fmin: tuple[float, float] | None = None
    fmax_kcal: float | None = None
    fmax_kcal_src: str = ""
    fmax_dm: float | None = None
    fmax_dm_src: str = ""
    fmax_dm_additive_only: bool = False  # True -> EU L applies only when an additive adds it
    advisory_only: bool = False  # True -> tracked in Tier 2 & reported, not a Tier 1 FEDIAF wall
    aa_margin: bool = False
    vet: float | None = None
    w_short: float = 0.0
    w_over: float = 1.0
    over_factor: float = 2.0

    @property
    def f2i(self) -> float:
        return unit_factor(self.funit, self.internal)

    @property
    def unit_label(self) -> str:
        return _UNIT_LABEL[self.funit]

    def fediaf_min(self) -> float | None:
        if self.fmin is None:
            return None
        m75, m100 = self.fmin
        v = _clamp(m75 * 75.0 / MER, min(m75, m100), max(m75, m100)) * MIN_SAFETY
        return v * AA_DIGESTIBILITY_MARGIN if self.aa_margin else v

    def min_internal(self) -> float | None:
        v = self.fediaf_min()
        return None if v is None else v * self.f2i

    def max_kcal_internal(self) -> float | None:
        return None if self.fmax_kcal is None else self.fmax_kcal * self.f2i

    def max_dm_internal(self) -> float | None:
        return None if self.fmax_dm is None else self.fmax_dm * self.f2i

    def vet_target(self) -> float | None:
        return None if self.vet in (None, 0) else self.vet * VET_SCALE


_TAURINE = (0.67, 0.50) if DIET_FORM == "wet" else (0.33, 0.25)
_SELENIUM = (87.50, 65.00) if DIET_FORM == "wet" else (70.00, 52.50)

L = "EU legal limit (L), FEDIAF III-4a"
N = "FEDIAF nutritional maximum (N)"
P = "prudent - FEDIAF gives no maximum for cats"

NUTRIENTS: list[Nutrient] = [
    # ------------------------------------------------------------- macros
    Nutrient(
        "protein",
        "protein",
        macro("proteins"),
        "macros",
        "g",
        "g",
        fmin=(83.30, 62.50),
        vet=45.20,
        w_short=2.0,
        over_factor=2.0,
    ),
    Nutrient(
        "fat",
        "fat",
        macro("fats"),
        "macros",
        "g",
        "g",
        fmin=(22.50, 22.50),
        vet=17.73,
        w_short=2.0,
        over_factor=1.6,
        w_over=3.0,
    ),
    Nutrient(
        "carbs",
        "carbohydrate",
        macro("carbs"),
        "macros",
        "g",
        "g",
        vet=3.28,
        over_factor=3.0,
        w_over=2.0,
    ),
    Nutrient(
        "fibre",
        "crude/total fibre",
        fibre,
        "macros",
        "g",
        "g",
        vet=1.81,
        over_factor=2.5,
        w_over=1.0,
    ),
    # ---------------------------------------------------------- amino acids
    Nutrient(
        "arginine",
        "arginine",
        amino("arginine"),
        "amino acids",
        fmin=(3.30, 2.50),
        funit="g",
        aa_margin=True,
        vet=2944.64,
        over_factor=4.0,
    ),
    Nutrient(
        "histidine",
        "histidine",
        amino("histidine"),
        "amino acids",
        fmin=(0.87, 0.65),
        funit="g",
        aa_margin=True,
        vet=1297.03,
        over_factor=4.0,
    ),
    Nutrient(
        "isoleucine",
        "isoleucine",
        amino("isoleucine"),
        "amino acids",
        fmin=(1.44, 1.08),
        funit="g",
        aa_margin=True,
        vet=2278.46,
        over_factor=4.0,
    ),
    Nutrient(
        "leucine",
        "leucine",
        amino("leucine"),
        "amino acids",
        fmin=(3.40, 2.55),
        funit="g",
        aa_margin=True,
        vet=3794.13,
        over_factor=4.0,
    ),
    Nutrient(
        "lysine",
        "lysine",
        amino("lysine"),
        "amino acids",
        fmin=(1.13, 0.85),
        funit="g",
        aa_margin=True,
        vet=4101.94,
        over_factor=4.0,
    ),
    Nutrient(
        "methionine",
        "methionine",
        amino("methionine"),
        "amino acids",
        fmin=(0.57, 0.43),
        funit="g",
        aa_margin=True,
        vet=1300.21,
        over_factor=3.0,
    ),
    Nutrient(
        "methionine_cystine",
        "methionine + cystine",
        amino("methionine", "cysteine"),
        "amino acids",
        fmin=(1.13, 0.85),
        funit="g",
        aa_margin=True,
        over_factor=4.0,
    ),
    Nutrient(
        "cysteine",
        "cystine",
        amino("cysteine"),
        "amino acids",
        vet=541.57,
        over_factor=4.0,
    ),
    Nutrient(
        "phenylalanine",
        "phenylalanine",
        amino("phenylalanine"),
        "amino acids",
        fmin=(1.33, 1.00),
        funit="g",
        aa_margin=True,
        vet=2002.09,
        over_factor=4.0,
    ),
    Nutrient(
        "phenylalanine_tyrosine",
        "phenylalanine + tyrosine",
        amino("phenylalanine", "tyrosine"),
        "amino acids",
        fmin=(5.11, 3.83),
        funit="g",
        aa_margin=True,
        over_factor=4.0,
    ),
    Nutrient(
        "tyrosine",
        "tyrosine",
        amino("tyrosine"),
        "amino acids",
        vet=1579.61,
        over_factor=4.0,
    ),
    Nutrient(
        "threonine",
        "threonine",
        amino("threonine"),
        "amino acids",
        fmin=(1.73, 1.30),
        funit="g",
        aa_margin=True,
        vet=2208.56,
        over_factor=4.0,
    ),
    Nutrient(
        "tryptophan",
        "tryptophan",
        amino("tryptophan"),
        "amino acids",
        fmin=(0.44, 0.33),
        funit="g",
        aa_margin=True,
        vet=492.73,
        over_factor=4.0,
    ),
    Nutrient(
        "valine",
        "valine",
        amino("valine"),
        "amino acids",
        fmin=(1.70, 1.28),
        funit="g",
        aa_margin=True,
        vet=2511.67,
        over_factor=4.0,
    ),
    Nutrient(
        "taurine",
        f"taurine ({DIET_FORM})",
        other("taurine"),
        "amino acids",
        fmin=_TAURINE,
        funit="g",
        vet=250.0,
        w_short=1.0,
        over_factor=6.0,
    ),
    # ---------------------------------------------------------------- fats
    Nutrient(
        "linoleic_acid",
        "linoleic acid",
        fatty_acid("linoleic_acid"),
        "fats",
        "g",
        "g",
        fmin=(1.67, 1.25),
        vet=2.72,
        w_short=3.0,
        over_factor=2.0,
    ),
    Nutrient(
        "alpha_linolenic_acid",
        "alpha-linolenic",
        fatty_acid("alpha_linolenic_acid"),
        "fats",
        "g",
        "g",
        vet=0.10,
        w_short=3.0,
        over_factor=6.0,
    ),
    Nutrient(
        "arachidonic_acid",
        "arachidonic acid",
        fatty_acid("arachidonic_acid"),
        "fats",
        "g",
        "mg",
        fmin=(20.00, 15.00),
        vet=0.30,
        w_short=4.0,
        over_factor=4.0,
    ),
    Nutrient(
        "timnodonic_acid",
        "EPA",
        fatty_acid(EPA_KEY),
        "fats",
        "g",
        "g",
        vet=0.15,
        w_short=4.0,
        over_factor=4.0,
    ),
    Nutrient(
        "cervonic_acid",
        "DHA",
        fatty_acid(DHA_KEY),
        "fats",
        "g",
        "g",
        vet=0.30,
        w_short=4.0,
        over_factor=4.0,
    ),
    Nutrient(
        "epa_dha",
        "EPA + DHA",
        fatty_acid(EPA_KEY, DHA_KEY),
        "fats",
        "g",
        "g",
        fmax_kcal=2.80,
        fmax_kcal_src="NRC 2006 SUL (not FEDIAF)",
    ),
    Nutrient(
        "saturated",
        "saturated FA",
        fat_class("saturated"),
        "fats",
        "g",
        "g",
        vet=6.90,
        w_short=1.0,
        over_factor=1.6,
        w_over=2.0,
    ),
    Nutrient(
        "monounsaturated",
        "monounsaturated FA",
        fat_class("monounsaturated"),
        "fats",
        "g",
        "g",
        vet=4.23,
        w_short=1.0,
        over_factor=1.8,
        w_over=2.0,
    ),
    Nutrient(
        "polyunsaturated",
        "polyunsaturated FA",
        fat_class("polyunsaturated"),
        "fats",
        "g",
        "g",
        vet=3.40,
        w_short=2.0,
        over_factor=1.6,
        w_over=2.0,
    ),
    Nutrient(
        "cholesterol",
        "cholesterol",
        other("cholesterol"),
        "fats",
        "mg",
        "mg",
        vet=197.84,
        over_factor=2.0,
        w_over=1.5,
    ),
    # ------------------------------------------------------------ minerals
    Nutrient(
        "calcium",
        "calcium",
        mineral("calcium"),
        "minerals",
        funit="g",
        fmin=(1.33, 1.00),
        fmax_kcal=CALCIUM_MAX_G_PER_1000KCAL,
        fmax_kcal_src=P,
        vet=1359.50,
        over_factor=1.6,
        w_over=2.0,
    ),
    Nutrient(
        "phosphorus",
        "phosphorus",
        mineral("phosphorus"),
        "minerals",
        funit="g",
        fmin=(0.85, 0.64),
        fmax_kcal=PHOSPHORUS_MAX_G_PER_1000KCAL,
        fmax_kcal_src=P + " (footnote f limits INORGANIC P only)",
        vet=1358.73,
        over_factor=1.6,
        w_over=3.0,
    ),
    Nutrient(
        "potassium",
        "potassium",
        mineral("potassium"),
        "minerals",
        funit="g",
        fmin=(2.00, 1.50),
        vet=781.86,
        over_factor=2.0,
    ),
    Nutrient(
        "sodium",
        "sodium",
        mineral("sodium"),
        "minerals",
        funit="g",
        fmin=(0.25, 0.19),
        fmax_kcal=3.75,
        fmax_kcal_src="FEDIAF footnote e (shown safe for healthy cats)",
        vet=213.03,
        over_factor=3.0,
        w_over=2.0,
    ),
    Nutrient(
        "chloride",
        "chloride",
        mineral("chloride"),
        "minerals",
        funit="g",
        fmin=(0.39, 0.29),
        over_factor=3.0,
    ),
    Nutrient(
        "magnesium",
        "magnesium",
        mineral("magnesium"),
        "minerals",
        funit="g",
        fmin=(0.13, 0.10),
        fmax_kcal=MAGNESIUM_MAX_G_PER_1000KCAL,
        fmax_kcal_src=P,
        vet=59.48,
        over_factor=2.0,
        w_over=2.0,
    ),
    # ------------------------------------------------------- trace elements
    Nutrient(
        "copper",
        "copper",
        mineral("copper"),
        "trace elements",
        fmin=(1.67, 1.25),
        fmax_dm=2.80,
        fmax_dm_src=L,
        vet=0.93,
        over_factor=2.5,
        w_over=3.0,
    ),
    Nutrient(
        "iodine",
        "iodine",
        mineral("iodine"),
        "trace elements",
        fmin=(0.43, 0.33),
        fmax_dm=1.10,
        fmax_dm_src=L,
        vet=0.10,
        over_factor=3.0,
        w_over=3.0,
    ),
    Nutrient(
        "iron",
        "iron",
        mineral("iron"),
        "trace elements",
        fmin=(26.70, 20.00),
        fmax_dm=68.18,
        fmax_dm_src=L,
        vet=4.79,
        over_factor=3.0,
        w_over=3.0,
    ),
    Nutrient(
        "manganese",
        "manganese",
        mineral("manganese"),
        "trace elements",
        fmin=(1.67, 1.25),
        fmax_dm=17.00,
        fmax_dm_src=L,
        vet=0.12,
        over_factor=6.0,
        w_over=3.0,
    ),
    Nutrient(
        "selenium",
        f"selenium ({DIET_FORM})",
        mineral("selenium"),
        "trace elements",
        funit="ug",
        fmin=_SELENIUM,
        fmax_dm=56.80,
        fmax_dm_src=L + " (applies ONLY when Se is added as an additive)",
        fmax_dm_additive_only=True,
        vet=32.69 / 1000.0,
        over_factor=3.0,
        w_over=3.0,
    ),
    Nutrient(
        "zinc",
        "zinc",
        mineral("zinc"),
        "trace elements",
        fmin=(25.00, 18.80),
        fmax_dm=22.70,
        fmax_dm_src=L,
        vet=6.48,
        over_factor=3.0,
        w_over=2.0,
    ),
    # ------------------------------------------------------------- vitamins
    Nutrient(
        "vitamin_a_retinol",
        "vitamin A (retinol)",
        VITAMIN_A_GETTER,
        "vitamins",
        funit="IU_A",
        fmin=(1110.0, 833.0),
        fmax_kcal=100000.0,
        fmax_kcal_src=N + " adult & growth",
        vet=6501.38 * IU_A_MG,
        over_factor=6.0,
        w_over=3.0,
    ),
    Nutrient(
        "vitamin_d3",
        "vitamin D3",
        vitamin("vitamin_d3"),
        "vitamins",
        funit="IU_D",
        fmin=(83.30, 62.50),
        fmax_kcal=7500.0,
        fmax_kcal_src=N,
        fmax_dm=227.0,
        fmax_dm_src=L + " (applies ONLY if D3 is added, e.g. algal oil > 0)",
        fmax_dm_additive_only=True,
        vet=87.22 * IU_D_MG,
        over_factor=6.0,
        w_over=5.0,
    ),
    Nutrient(
        "vitamin_e",
        "vitamin E",
        vitamin_e_iu,
        "vitamins",
        internal="IU_E",
        funit="IU_E",
        fmin=(12.70, 9.50),
        vet=1.76 * 1.49,
        over_factor=20.0,
    ),
    # Vitamin K1 + K2 (MK-4 in chicken breast is the active mammalian vitamer).
    # FEDIAF has no numeric K minimum; 25 ug/1000 kcal is AAFCO's >25 % fish advisory.
    Nutrient(
        "vitamin_k",
        "vitamin K (K1+K2, fish rule)",
        vitamin("vitamin_k1", "vitamin_k2"),
        "vitamins",
        funit="ug",
        fmin=(25.0, 25.0),
        advisory_only=True,
        over_factor=20.0,
    ),
    Nutrient(
        "vitamin_b1",
        "vitamin B1",
        vitamin("vitamin_b1"),
        "vitamins",
        fmin=(1.47, 1.10),
        vet=0.58,
        over_factor=10.0,
    ),
    Nutrient(
        "vitamin_b2",
        "vitamin B2",
        vitamin("vitamin_b2"),
        "vitamins",
        fmin=(1.05, 0.80),
        vet=0.83,
        over_factor=10.0,
    ),
    Nutrient(
        "vitamin_b3",
        "vitamin B3",
        vitamin("vitamin_b3"),
        "vitamins",
        fmin=(10.50, 8.00),
        vet=12.71,
        over_factor=8.0,
    ),
    Nutrient(
        "vitamin_b5",
        "vitamin B5",
        vitamin("vitamin_b5"),
        "vitamins",
        fmin=(1.92, 1.44),
        vet=3.45,
        over_factor=10.0,
    ),
    Nutrient(
        "vitamin_b6",
        "vitamin B6",
        vitamin("vitamin_b6"),
        "vitamins",
        fmin=(0.83, 0.63),
        vet=0.79,
        over_factor=10.0,
    ),
    Nutrient(
        "vitamin_b8",
        "vitamin B8 (biotin)",
        vitamin("vitamin_b8"),
        "vitamins",
        funit="ug",
        fmin=(20.00, 15.00),
        vet=7.67 / 1000.0,
        over_factor=15.0,
    ),
    Nutrient(
        "vitamin_b9",
        "vitamin B9 (folate)",
        vitamin("vitamin_b9"),
        "vitamins",
        funit="ug",
        fmin=(253.0, 188.0),
        vet=44.16 / 1000.0,
        over_factor=15.0,
    ),
    Nutrient(
        "vitamin_b12",
        "vitamin B12",
        vitamin("vitamin_b12"),
        "vitamins",
        funit="ug",
        fmin=(5.87, 4.40),
        vet=16.28 / 1000.0,
        over_factor=30.0,
    ),
    Nutrient(
        "vitamin_c",
        "vitamin C (not required)",
        vitamin("vitamin_c"),
        "vitamins",
        vet=5.72,
        over_factor=20.0,
    ),
    # --------------------------------------------------------------- others
    Nutrient(
        "choline",
        "choline",
        other("choline"),
        "others",
        fmin=(800.0, 600.0),
        over_factor=4.0,
    ),
]
SPEC = {n.key: n for n in NUTRIENTS}

# =============================================================================
# 6.  FOOD REGISTRY & DAY-ASSIGNMENT MATRIX
# =============================================================================
WATER_TABLE = {"water": 100.0}
ALL_MEAL_KEYS = ("fish", "egg", "chicken", "beef")


@dataclass(frozen=True)
class Food:
    key: str
    label: str
    table: object
    allowed_meals: tuple[str, ...]
    prep: str = "raw"  # "raw" | "cooked"
    water_loss: float = 0.0
    fat_loss: float = 0.0
    mass_from_table: bool = True
    marine_oil: bool = False
    uniform_daily: bool = False  # True -> single identical dose across all 7 days
    lo: float = 0.0
    hi: float = 0.0
    min_if_used: float = 0.0  # semi-continuous threshold (>0 adds binary y)
    enabled: bool = True
    category: str = ""

    def resolve(self):
        return (
            self.table
            if isinstance(self.table, Mapping)
            else getattr(NT, str(self.table), None)
        )


FOOD_SPECS: list[Food] = [
    # ---- Fish day ONLY ------------------------------------------------------
    Food(
        "cod",
        "wild cod (raw)",
        "COD_TABLE",
        ("fish",),
        prep="raw",
        hi=200.0,
        min_if_used=15.0,
        enabled=FISH_SPECIES_ENABLED["cod"],
        category="fish_flesh",
    ),
    Food(
        "canned_mackerel",
        "canned jack mackerel",
        "CANNED_MACKEREL_TABLE",
        ("fish",),
        prep="raw",  # already cooked during canning
        lo=MIN_MACKEREL_FISH_G,
        hi=150.0,
        enabled=FISH_SPECIES_ENABLED["canned_mackerel"],
        category="fish_flesh",
    ),
    Food(
        "cod_roe",
        "cod roe (raw)",
        "COD_ROE_TABLE",
        ("fish",),
        prep="raw",
        hi=MAX_COD_ROE_FISH_G,
        min_if_used=5.0,
        enabled=ENABLE_COD_ROE,
        category="fish_extra",
    ),
    Food(
        "cod_liver_oil",
        "cod liver oil",
        "COD_LIVER_OIL_TABLE",
        ("fish",),
        prep="raw",
        marine_oil=True,
        hi=2.0,
        enabled=ENABLE_COD_LIVER_OIL,
        category="fish_oil",
    ),
    Food(
        "kelp",
        "kelp (raw wet, iodine backup)",
        "KELP_TABLE",
        ("fish",),
        prep="raw",
        hi=MAX_KELP_FISH_G,
        min_if_used=0.05,
        enabled=ENABLE_KELP,
        category="fish_extra",
    ),
    # ---- Egg + insect omelette day ONLY ------------------------------------
    Food(
        "egg",
        "whole egg (omelette)",
        "EGGS_TABLE",
        ("egg",),
        prep="cooked",
        water_loss=OMELETTE_WATER_LOSS,
        hi=EGG_G * EGGS_PER_OMELETTE_RANGE[1],
        category="egg",
    ),
    Food(
        "bsfl",
        "BSFL flour (omelette)",
        "BSFL_TABLE",
        ("egg",),
        prep="cooked",
        water_loss=OMELETTE_WATER_LOSS,
        hi=MAX_INSECT_FLOUR_G_PER_DAY,
        min_if_used=0.5,
        category="insect_flour",
    ),
    Food(
        "mealworms",
        "mealworm flour (omelette)",
        "MEALWORMS_TABLE",
        ("egg",),
        prep="cooked",
        water_loss=OMELETTE_WATER_LOSS,
        hi=MAX_INSECT_FLOUR_G_PER_DAY,
        min_if_used=0.5,
        category="insect_flour",
    ),
    Food(
        "yeast",
        "nutritional yeast (omelette)",
        "YEAST_TABLE",
        ("egg",),
        prep="cooked",
        water_loss=OMELETTE_WATER_LOSS,
        lo=MIN_OMELETTE_YEAST_G,
        hi=8.0,
        category="omelette_sup",
    ),
    Food(
        "pork_apple_crumble",
        "dried pork & apple (omelette)",
        "PORK_APPLE_CRUMBLE_TABLE",
        ("egg",),
        prep="cooked",
        water_loss=OMELETTE_WATER_LOSS,
        lo=OMELETTE_TOPPER_G,
        hi=OMELETTE_TOPPER_G,
        enabled=OMELETTE_TOPPER_G > 0.0,
        category="omelette_topper",
    ),
    # ---- Chicken day ONLY ---------------------------------------------------
    Food(
        "chicken_breast",
        "chicken breast (raw)",
        "CHICKEN_BREAST_TABLE",
        ("chicken",),
        prep="raw",
        hi=220.0,
        min_if_used=15.0,
        enabled=CHICKEN_CUTS_ENABLED["chicken_breast"],
        category="chicken_meat",
    ),
    Food(
        "chicken_thigh",
        "chicken thigh (raw, dark meat)",
        "CHICKEN_THIGH_TABLE",
        ("chicken",),
        prep="raw",
        hi=220.0,
        min_if_used=15.0,
        enabled=CHICKEN_CUTS_ENABLED["chicken_thigh"],
        category="chicken_meat",
    ),
    Food(
        "chicken_liver",
        "chicken liver (raw, 1 whole)",
        "CHICKEN_LIVER_TABLE",
        ("chicken",),
        prep="raw",
        hi=CHICKEN_LIVER_UNIT_G,
        min_if_used=CHICKEN_LIVER_UNIT_G,  # binary: 0 or 1 whole liver (44 g)
        enabled=CHICKEN_ORGANS_ENABLED["chicken_liver"],
        category="chicken_organ",
    ),
    Food(
        "chicken_heart",
        "chicken heart (raw, 1 whole)",
        "CHICKEN_HEART_TABLE",
        ("chicken",),
        prep="raw",
        hi=CHICKEN_HEART_UNIT_G,
        min_if_used=CHICKEN_HEART_UNIT_G,  # binary: 0 or 1 whole heart (6.1 g)
        enabled=CHICKEN_ORGANS_ENABLED["chicken_heart"],
        category="chicken_organ",
    ),
    # ---- Beef flesh & organs (disabled by default in Round 1) ---------------
    Food(
        "beef_strip_steak",
        "beef strip steak (raw)",
        "BEEF_STRIP_STEAK_TABLE",
        ("beef",),
        prep="raw",
        lo=MIN_BEEF_MEAT_G,
        hi=220.0,
        enabled=ENABLE_BEEF,
        category="beef_meat",
    ),
    Food(
        "beef_liver",
        "beef liver (raw)",
        "BEEF_LIVER_TABLE",
        ("chicken", "beef") if ENABLE_BEEF_ORGANS_ON_CHICKEN else ("beef",),
        prep="raw",
        hi=MAX_BEEF_ORGAN_ON_CHICKEN_G if (ENABLE_BEEF_ORGANS_ON_CHICKEN and not ENABLE_BEEF) else 35.0,
        min_if_used=5.0,
        enabled=ENABLE_BEEF or ENABLE_BEEF_ORGANS_ON_CHICKEN,
        category="beef_organ",
    ),
    Food(
        "beef_heart",
        "beef heart (raw)",
        "BEEF_HEART_TABLE",
        ("chicken", "beef") if ENABLE_BEEF_ORGANS_ON_CHICKEN else ("beef",),
        prep="raw",
        hi=MAX_BEEF_ORGAN_ON_CHICKEN_G if (ENABLE_BEEF_ORGANS_ON_CHICKEN and not ENABLE_BEEF) else 90.0,
        min_if_used=10.0,
        enabled=ENABLE_BEEF or ENABLE_BEEF_ORGANS_ON_CHICKEN,
        category="beef_organ",
    ),
    Food(
        "beef_spleen",
        "beef spleen (raw)",
        "BEEF_SPLEEN_TABLE",
        ("chicken", "beef") if ENABLE_BEEF_ORGANS_ON_CHICKEN else ("beef",),
        prep="raw",
        hi=MAX_BEEF_ORGAN_ON_CHICKEN_G if (ENABLE_BEEF_ORGANS_ON_CHICKEN and not ENABLE_BEEF) else 45.0,
        min_if_used=5.0,
        enabled=ENABLE_BEEF or ENABLE_BEEF_ORGANS_ON_CHICKEN,
        category="beef_organ",
    ),
    # ---- Any-day / Every-day foods & supplements ---------------------------
    # Mussels: optional & capped low on fish days; excluded from egg days; off on chicken by default.
    Food(
        "mussels",
        "blue mussels (boiled)",
        "MUSSELS_TABLE",
        ("fish", "chicken", "beef") if ALLOW_MUSSELS_ON_CHICKEN else ("fish",),
        prep="cooked",
        water_loss=MUSSELS_WATER_LOSS,
        hi=MAX_MUSSELS_FISH_G,
        min_if_used=10.0,
        enabled=ENABLE_MUSSELS,
        category="fish_extra",
    ),
    Food(
        "eggshells",
        "eggshell powder",
        "EGGSHELLS_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        mass_from_table=False,
        hi=4.0,
        category="calcium_source",
    ),
    Food(
        "bone_flour",
        "GRAU bone flour",
        "BONE_FLOUR_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        mass_from_table=False,
        hi=5.0,
        enabled=ENABLE_BONE_FLOUR,
        category="calcium_source",
    ),
    Food(
        "sunflower_oil",
        "sunflower oil (high-oleic)",
        "SUNFLOWER_OIL_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        hi=8.0,
        min_if_used=0.5,
        enabled=CULINARY_OILS_ENABLED["sunflower_oil"],
        category="daily_oil",
    ),
    Food(
        "wheat_germ_oil",
        "wheat germ oil (raw drizzle)",
        "WHEAT_GERM_OIL_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        hi=3.0,
        min_if_used=0.25,
        enabled=CULINARY_OILS_ENABLED["wheat_germ_oil"],
        category="daily_oil",
    ),
    Food(
        "ghee",
        "ghee (clarified butter)",
        "GHEE_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        hi=5.0,
        min_if_used=0.5,
        enabled=CULINARY_OILS_ENABLED["ghee"],
        category="daily_oil",
    ),
    Food(
        "algal_oil",
        "algal EPA/DHA oil",
        "ALGAL_OIL_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        marine_oil=True,
        hi=2.0,
        category="marine_oil",
    ),
    Food(
        "spirulina",
        "spirulina powder",
        "SPIRULINA_TABLE",
        ALL_MEAL_KEYS,
        prep="raw",
        uniform_daily=True,
        hi=2.0,
        category="daily_sup",
    ),
    Food(
        "water",
        "water / broth",
        WATER_TABLE,
        ALL_MEAL_KEYS,
        prep="raw",
        hi=300.0,
        category="hydration",
    ),
]


# =============================================================================
# 7.  PURIFIED PREMIX (scaled in MILLIGRAMS for crisp matrix conditioning)
#     contents_per_mg = model internal units (mg or IU_E) per 1 mg of product.
# =============================================================================
@dataclass(frozen=True)
class Premix:
    slug: str
    name: str
    contents_per_mg: dict[str, float]
    max_mg: float
    allowed_meals: tuple[str, ...]
    uniform_daily: bool
    cost_weight: float
    min_mg: float = 0.0


PREMIX: list[Premix] = [
    # Salt ONLY on omelette days (user A3).
    Premix(
        "salt",
        "table salt (NaCl, omelette only)",
        {"sodium": 0.3934, "chloride": 0.6066},
        max_mg=1500.0,
        allowed_meals=("egg",),
        uniform_daily=False,
        cost_weight=W_PREMIX_OTHER,
    ),
    # Taurine available every day (uniform daily dose; vet-recommended floor configurable).
    Premix(
        "taurine",
        "taurine (pure)",
        {"taurine": 1.0},
        max_mg=600.0,
        allowed_meals=ALL_MEAL_KEYS,
        uniform_daily=True,
        cost_weight=W_PREMIX_OTHER,
        min_mg=MIN_DAILY_TAURINE_PREMIX_MG,
    ),
    # Purified vitamin E available every day, minimized "as little as possible" (user A3).
    # 1 mg dl-alpha-tocopheryl acetate = 1.0 IU exactly (FEDIAF Table VII-14).
    Premix(
        "vit_e",
        "vitamin E (dl-alpha-tocopheryl acetate)",
        {"vitamin_e": 1.0},
        max_mg=50.0,
        allowed_meals=ALL_MEAL_KEYS,
        uniform_daily=True,
        cost_weight=W_VIT_E_PREMIX,
    ),
]
PREMIX_MAP = {p.slug: p for p in PREMIX}
for _p in PREMIX:
    for _k in _p.contents_per_mg:
        assert _k in SPEC, f"unknown nutrient {_k} in premix {_p.slug}"
        assert SPEC[_k].internal in ("mg", "IU_E"), f"{_k}: unsupported premix unit"


# =============================================================================
# 8.  PER-GRAM COEFFICIENTS (raw/as-weighed basis, post-preparation)
# =============================================================================
def _clean(node):
    if isinstance(node, Mapping):
        return {k: _clean(v) for k, v in node.items()}
    return 0.0 if node is None else float(node)


PROFILE, COEFF, KCAL_PG = {}, {}, {}
WEIGHT_PG, WATER_PG, DRY_PG, ASH_PG, FIBRE_PG, NFE_PG = {}, {}, {}, {}, {}, {}
MISSING_TABLES: list[Food] = []
TABLE_PROBLEMS: list[str] = []
MISSING_TIERS: set[str] = set()
FOODS: dict[str, Food] = {}

for _f in FOOD_SPECS:
    if not _f.enabled:
        continue
    _tbl = _f.resolve()
    if _tbl is None:
        MISSING_TABLES.append(_f)
        continue
    TABLE_PROBLEMS += validate_table(_tbl, _f.key)
    _p = _clean(scale_to_grams(_tbl, 1.0, sig=None))
    if _f.prep == "cooked":
        with warnings.catch_warnings(record=True) as _caught:
            warnings.simplefilter("always")
            _p = apply_cooking_degradation(
                _p, water_loss_rate=_f.water_loss, fat_loss_rate=_f.fat_loss, sig=12
            )
        MISSING_TIERS.update(str(w.message) for w in _caught)
    _s = summary(_p, sig=12)
    FOODS[_f.key] = _f
    PROFILE[_f.key] = _p
    WEIGHT_PG[_f.key] = _s["weight"] if _f.mass_from_table else 1.0
    WATER_PG[_f.key] = _s["water"]
    DRY_PG[_f.key] = max(0.0, WEIGHT_PG[_f.key] - _s["water"])
    ASH_PG[_f.key] = _s["ashes"]
    FIBRE_PG[_f.key] = _s["fibers"]
    NFE_PG[_f.key] = _s["nfe"]
    KCAL_PG[_f.key] = energy_kcal(_p, factors=FEDIAF_CAT_ME, include_fiber=False)
    COEFF[_f.key] = {n.key: n.getter(_p) for n in NUTRIENTS}

MARINE_OILS = tuple(k for k, f in FOODS.items() if f.marine_oil)
HAS_SELENIUM_ADDITIVE = any("selenium" in p.contents_per_mg for p in PREMIX)
DATA_MISSING = {
    n.key
    for n in NUTRIENTS
    if all(abs(COEFF[i][n.key]) < 1e-15 for i in COEFF)
    and all(n.key not in p.contents_per_mg for p in PREMIX)
}


def effective_max_dm_funit(n: Nutrient) -> tuple[float | None, str]:
    """Return effective DM maximum (in FEDIAF units/100 g DM) and source label.

    Under FEDIAF §3.1.3 & EU Reg. 1831/2003, EU legal maxima (L) apply to the
    total element only when it is added as a feed additive:
      - selenium: no Se additive in Round 1 -> prudent natural-food ceiling
        (250 ug/100 g DM; automatically reverts to 56.8 L if Se premix is added).
      - vitamin_d3: handled via an exact conditional binary indicator
        (227 IU/100 g DM active iff algal_oil > 0; otherwise 7500 IU/1000 kcal N).
    """
    if n.fmax_dm is None:
        return None, ""
    if n.key == "selenium" and not HAS_SELENIUM_ADDITIVE:
        return (
            NATURAL_SELENIUM_MAX_UG_PER_100G_DM,
            "prudent natural-food Se cap (EU 56.8 L applies only if Se additive is added)",
        )
    return n.fmax_dm, n.fmax_dm_src


# =============================================================================
# 9.  SCHEDULE ENUMERATION
# =============================================================================
@dataclass(frozen=True)
class Schedule:
    fish: int
    egg: int
    chicken: int
    beef: int = 0

    def active_meals(self) -> list[tuple[str, str, int]]:
        specs = [
            ("fish", "FISH MEAL", self.fish),
            ("egg", "EGG + INSECT OMELETTE", self.egg),
            ("chicken", "CHICKEN MEAL (raw)", self.chicken),
            ("beef", "BEEF MEAL (raw)", self.beef),
        ]
        return [(k, lbl, d) for k, lbl, d in specs if d > 0]

    @property
    def tag(self) -> str:
        if self.beef > 0:
            return f"{self.fish}f_{self.egg}e_{self.chicken}c_{self.beef}b"
        return f"{self.fish}f_{self.egg}e_{self.chicken}c"

    @property
    def label(self) -> str:
        parts = [f"{self.fish} fish", f"{self.egg} egg+insect", f"{self.chicken} chicken"]
        if self.beef > 0:
            parts.append(f"{self.beef} beef")
        return " + ".join(parts)


def enumerate_schedules() -> list[Schedule]:
    out: list[Schedule] = []
    for d_fish in range(FISH_DAYS_RANGE[0], FISH_DAYS_RANGE[1] + 1):
        for d_egg in range(EGG_DAYS_RANGE[0], EGG_DAYS_RANGE[1] + 1):
            d_meat = DAYS - d_fish - d_egg
            if not (MEAT_DAYS_RANGE[0] <= d_meat <= MEAT_DAYS_RANGE[1]):
                continue
            if ENABLE_BEEF:
                # Meat days begin with at least 1 chicken day; remaining meat days may be beef.
                for d_chicken in range(1, d_meat + 1):
                    out.append(Schedule(d_fish, d_egg, d_chicken, d_meat - d_chicken))
            else:
                out.append(Schedule(d_fish, d_egg, d_meat, 0))
    return out


# =============================================================================
# 10. SCIP LEXICOGRAPHIC CONVEX MIQP MODEL
# =============================================================================
class _MealExpr:
    def __init__(self, key: str, label: str, days: int, food_terms, premix_terms):
        self.key = key
        self.label = label
        self.days = days
        self.food_terms = food_terms  # [(scip_expr_grams, food_key)]
        self.premix_terms = premix_terms  # [(scip_var_mg, Premix)]

    def _f(self, table: Mapping[str, float]):
        return scip.quicksum(q * table[k] for q, k in self.food_terms if table[k] != 0.0)

    def premix_g(self):
        return scip.quicksum(0.001 * q_mg for q_mg, _p in self.premix_terms)

    def nutrient(self, key: str):
        food_part = scip.quicksum(
            q * COEFF[k][key] for q, k in self.food_terms if COEFF[k][key] != 0.0
        )
        pm_part = scip.quicksum(
            q_mg * p.contents_per_mg[key]
            for q_mg, p in self.premix_terms
            if key in p.contents_per_mg
        )
        return food_part + pm_part

    def kcal(self):
        return self._f(KCAL_PG)

    def weight(self):
        return self._f(WEIGHT_PG) + self.premix_g()

    def water(self):
        return self._f(WATER_PG)

    def dry(self):
        return self._f(DRY_PG) + self.premix_g()

    def marine_oil_g(self):
        return scip.quicksum(q for q, k in self.food_terms if k in MARINE_OILS)


class _WeekExpr:
    def __init__(self, meals: list[_MealExpr]):
        self.meals = meals

    def per_day(self, fn: Callable[[_MealExpr], object]):
        return scip.quicksum((m.days / DAYS) * fn(m) for m in self.meals)

    def nutrient(self, key: str):
        return self.per_day(lambda m: m.nutrient(key))

    def kcal(self):
        return self.per_day(_MealExpr.kcal)

    def dry(self):
        return self.per_day(_MealExpr.dry)

    def marine_oil_g(self):
        return self.per_day(_MealExpr.marine_oil_g)


def _build_scip(
    schedule: Schedule,
    tier: int,
    tier1_lock: float | None = None,
) -> dict:
    """Build a fresh SCIP Convex MIQP model for Tier 1 or Tier 2."""
    model = scip.Model(f"cat_{schedule.tag}_tier{tier}")
    model.hideOutput()
    model.setParam("limits/gap", SCIP_GAP)
    model.setParam("limits/absgap", SCIP_ABSGAP)
    model.setParam("numerics/feastol", SCIP_FEASTOL)
    model.setParam("limits/time", SCIP_TIME_LIMIT)

    active = schedule.active_meals()
    active_keys = [k for k, _lbl, _d in active]

    # ---- decision variables -------------------------------------------------
    x_meal: dict[tuple[str, str], scip.Variable] = {}
    x_daily: dict[str, scip.Variable] = {}
    y_bin: dict[tuple[str, str], scip.Variable] = {}
    n_egg = model.addVar(
        "n_egg",
        vtype="I",
        lb=EGGS_PER_OMELETTE_RANGE[0],
        ub=EGGS_PER_OMELETTE_RANGE[1],
    )

    for fkey, food in FOODS.items():
        if fkey == "egg":
            continue
        if food.uniform_daily:
            x_daily[fkey] = model.addVar(
                f"daily_{fkey}_g", vtype="C", lb=food.lo, ub=food.hi
            )
            continue
        for mkey in active_keys:
            if mkey not in food.allowed_meals:
                continue
            var = model.addVar(f"{mkey}_{fkey}_g", vtype="C", lb=food.lo, ub=food.hi)
            x_meal[(mkey, fkey)] = var
            if food.min_if_used > 0.0:
                b = model.addVar(f"use_{mkey}_{fkey}", vtype="B")
                y_bin[(mkey, fkey)] = b
                model.addCons(
                    var >= food.min_if_used * b, name=f"sc_lo_{mkey}_{fkey}"
                )
                model.addCons(var <= food.hi * b, name=f"sc_hi_{mkey}_{fkey}")

    pm_daily: dict[str, scip.Variable] = {}
    pm_meal: dict[tuple[str, str], scip.Variable] = {}
    for p in PREMIX:
        if p.uniform_daily:
            pm_daily[p.slug] = model.addVar(
                f"pm_daily_{p.slug}_mg", vtype="C", lb=p.min_mg, ub=p.max_mg
            )
        else:
            for mkey in active_keys:
                if mkey in p.allowed_meals:
                    pm_meal[(mkey, p.slug)] = model.addVar(
                        f"pm_{mkey}_{p.slug}_mg", vtype="C", lb=p.min_mg, ub=p.max_mg
                    )

    # ---- assemble meal & weekly linear expressions --------------------------
    meals: list[_MealExpr] = []
    for mkey, mlbl, mdays in active:
        f_terms = []
        if mkey == "egg" and "egg" in FOODS:
            f_terms.append((EGG_G * n_egg, "egg"))
        for fkey, var in x_daily.items():
            if mkey in FOODS[fkey].allowed_meals:
                f_terms.append((var, fkey))
        for (mk, fkey), var in x_meal.items():
            if mk == mkey:
                f_terms.append((var, fkey))

        p_terms = []
        for slug, var in pm_daily.items():
            if mkey in PREMIX_MAP[slug].allowed_meals:
                p_terms.append((var, PREMIX_MAP[slug]))
        for (mk, slug), var in pm_meal.items():
            if mk == mkey:
                p_terms.append((var, PREMIX_MAP[slug]))

        meals.append(_MealExpr(mkey, mlbl, mdays, f_terms, p_terms))

    week = _WeekExpr(meals)
    kcal = week.kcal()
    week_dm = week.dry()

    # ---- hard energy & physical shape constraints ---------------------------
    model.addCons(kcal >= KCAL_PER_DAY * (1.0 - KCAL_TOL), name="kcal_lo")
    model.addCons(kcal <= KCAL_PER_DAY * (1.0 + KCAL_TOL), name="kcal_hi")
    model.addCons(week_dm >= DRY[0], name="dry_lo")
    model.addCons(week_dm <= DRY[1], name="dry_hi")

    for m in meals:
        mk = m.kcal()
        mw, mwat = m.weight(), m.water()
        model.addCons(
            mk >= KCAL_PER_DAY * (1.0 - PER_MEAL_KCAL_HARD), name=f"{m.key}_kcal_lo"
        )
        model.addCons(
            mk <= KCAL_PER_DAY * (1.0 + PER_MEAL_KCAL_HARD), name=f"{m.key}_kcal_hi"
        )
        model.addCons(mw >= SERVED[0], name=f"{m.key}_served_lo")
        model.addCons(mw <= SERVED[1], name=f"{m.key}_served_hi")
        model.addCons(mwat >= MOISTURE[0] * mw, name=f"{m.key}_moist_lo")
        model.addCons(mwat <= MOISTURE[1] * mw, name=f"{m.key}_moist_hi")

    # ---- hard kitchen & meal-identity constraints ---------------------------
    # Fish day: minimum fish flesh, and cod <= MAX_COD_TO_MACKEREL_RATIO * canned_mackerel.
    fish_flesh = [
        x_meal[("fish", k)] for k in ("cod", "canned_mackerel") if ("fish", k) in x_meal
    ]
    if fish_flesh:
        model.addCons(
            scip.quicksum(fish_flesh) >= MIN_FISH_FLESH_G, name="fish_min_flesh"
        )
    if ("fish", "cod") in x_meal and ("fish", "canned_mackerel") in x_meal:
        model.addCons(
            x_meal[("fish", "cod")]
            <= MAX_COD_TO_MACKEREL_RATIO * x_meal[("fish", "canned_mackerel")],
            name="fish_cod_mackerel_ratio",
        )

    # Egg + insect omelette day: insect flours within [MIN, MAX] and ghee >= MIN_OMELETTE_GHEE_G.
    egg_flours = [
        x_meal[("egg", k)] for k in ("bsfl", "mealworms") if ("egg", k) in x_meal
    ]
    if egg_flours:
        total_insect = scip.quicksum(egg_flours)
        model.addCons(
            total_insect <= MAX_INSECT_FLOUR_G_PER_DAY, name="insect_max_cap"
        )
        model.addCons(
            total_insect >= MIN_INSECT_FLOUR_G_PER_EGG_DAY, name="insect_min_omelette"
        )
    if ("egg", "ghee") in x_meal and MIN_OMELETTE_GHEE_G > 0.0:
        model.addCons(
            x_meal[("egg", "ghee")] >= MIN_OMELETTE_GHEE_G, name="omelette_min_ghee"
        )

    # Chicken day: minimum total chicken flesh (breast + thigh) and organs <= flesh meat.
    chicken_flesh = [
        x_meal[("chicken", k)]
        for k in ("chicken_breast", "chicken_thigh")
        if ("chicken", k) in x_meal
    ]
    if chicken_flesh:
        model.addCons(
            scip.quicksum(chicken_flesh) >= MIN_CHICKEN_MEAT_G,
            name="chicken_min_flesh",
        )
    if ("chicken", "chicken_thigh") in x_meal and ("chicken", "chicken_breast") in x_meal:
        if MAX_CHICKEN_THIGH_TO_BREAST_RATIO is not None:
            model.addCons(
                x_meal[("chicken", "chicken_thigh")]
                <= MAX_CHICKEN_THIGH_TO_BREAST_RATIO * x_meal[("chicken", "chicken_breast")],
                name="chicken_thigh_breast_max",
            )
        if MIN_CHICKEN_THIGH_TO_BREAST_RATIO is not None:
            model.addCons(
                x_meal[("chicken", "chicken_thigh")]
                >= MIN_CHICKEN_THIGH_TO_BREAST_RATIO * x_meal[("chicken", "chicken_breast")],
                name="chicken_thigh_breast_min",
            )
    chicken_organs = [
        x_meal[("chicken", k)]
        for k in ("chicken_liver", "chicken_heart", "beef_liver", "beef_heart", "beef_spleen")
        if ("chicken", k) in x_meal
    ]
    if chicken_organs and chicken_flesh:
        model.addCons(
            scip.quicksum(chicken_organs)
            <= MAX_ORGAN_TO_MEAT_RATIO * scip.quicksum(chicken_flesh),
            name="chicken_organ_ratio",
        )

    # Every day: mandatory culinary oil/fat sum >= MIN_DAILY_CULINARY_OIL_G.
    for mkey in active_keys:
        oils = [
            x_meal[(mkey, k)]
            for k in ("sunflower_oil", "wheat_germ_oil", "ghee")
            if (mkey, k) in x_meal
        ]
        if oils and MIN_DAILY_CULINARY_OIL_G > 0.0:
            model.addCons(
                scip.quicksum(oils) >= MIN_DAILY_CULINARY_OIL_G,
                name=f"{mkey}_min_culinary_oil",
            )

    # Beef day (Round 2): beef organs <= beef strip steak.
    beef_organs = [
        x_meal[("beef", k)]
        for k in ("beef_liver", "beef_heart", "beef_spleen")
        if ("beef", k) in x_meal
    ]
    if beef_organs and ("beef", "beef_strip_steak") in x_meal:
        model.addCons(
            scip.quicksum(beef_organs)
            <= MAX_ORGAN_TO_MEAT_RATIO * x_meal[("beef", "beef_strip_steak")],
            name="beef_organ_ratio",
        )

    # Weekly n-6 : n-3 hard window.
    n6 = week.nutrient("linoleic_acid") + week.nutrient("arachidonic_acid")
    n3 = (
        week.nutrient("alpha_linolenic_acid")
        + week.nutrient("timnodonic_acid")
        + week.nutrient("cervonic_acid")
    )
    model.addCons(n6 - N6_N3[1] * n3 <= 0.0, name="n6n3_hi")
    model.addCons(n6 - N6_N3[0] * n3 >= 0.0, name="n6n3_lo")

    # ---- Tier 1: normalized dimensionless FEDIAF & legal compliance ---------
    # Every violation variable v >= 0 is dimensionless (1.0 == 100 % of scale ref).
    t1_terms: list[tuple[float, scip.Variable]] = []

    # Exact binary indicator for EU legal Vitamin D3 additive limit (227 IU/100 g DM):
    # Norsan algal_oil contains added D3; if algal_oil == 0 across all meals, only
    # natural fish/egg D3 is present and FEDIAF's 7500 IU/1000 kcal (N) max applies.
    algal_vars = [x_meal[(mk, "algal_oil")] for mk in active_keys if (mk, "algal_oil") in x_meal]
    y_d3_add = model.addVar("use_d3_additive", vtype="B") if algal_vars else None
    if y_d3_add is not None:
        max_algal_sum = len(algal_vars) * FOODS["algal_oil"].hi
        model.addCons(
            scip.quicksum(algal_vars) <= max_algal_sum * y_d3_add,
            name="d3_additive_indicator",
        )

    for n in NUTRIENTS:
        val = week.nutrient(n.key)
        lo = n.min_internal()
        if lo is not None and n.key not in DATA_MISSING and not n.advisory_only:
            ref = lo * KCAL_PER_DAY / 1000.0
            v = model.addVar(f"short_{n.key}", vtype="C", lb=0.0)
            model.addCons(
                val / ref - kcal / KCAL_PER_DAY + v >= 0.0, name=f"min_{n.key}"
            )
            t1_terms.append((W_FEDIAF_MIN, v))

        hi = n.max_kcal_internal()
        if hi is not None:
            ref = hi * KCAL_PER_DAY / 1000.0
            v = model.addVar(f"over_{n.key}", vtype="C", lb=0.0)
            model.addCons(
                val / ref - kcal / KCAL_PER_DAY - v <= 0.0, name=f"max_{n.key}"
            )
            t1_terms.append((W_FEDIAF_MAX, v))

        hi_dm_funit, _src = effective_max_dm_funit(n)
        if hi_dm_funit is not None:
            hi_dm = hi_dm_funit * n.f2i
            ref_dm = hi_dm * DRY_MATTER_G_PER_DAY / 100.0
            v = model.addVar(f"overdm_{n.key}", vtype="C", lb=0.0)
            if n.key == "vitamin_d3" and y_d3_add is not None:
                # Active iff y_d3_add == 1 (big-M = 25 in normalized units covers up to 5675 IU/100g DM)
                model.addCons(
                    val / ref_dm - week_dm / DRY_MATTER_G_PER_DAY - v
                    <= 25.0 * (1.0 - y_d3_add),
                    name="maxdm_vitamin_d3_conditional",
                )
            else:
                model.addCons(
                    val / ref_dm - week_dm / DRY_MATTER_G_PER_DAY - v <= 0.0,
                    name=f"maxdm_{n.key}",
                )
            t1_terms.append((W_LEGAL_MAX, v))

    # Protein-adjusted arginine (FEDIAF §3.3.2).
    arg = week.nutrient("arginine")
    prot = week.nutrient("protein")
    arg_min_i = SPEC["arginine"].min_internal()
    prot_min_i = SPEC["protein"].min_internal()
    assert arg_min_i is not None and prot_min_i is not None
    arg_slope = 20.0 * AA_DIGESTIBILITY_MARGIN  # mg arg / g extra CP
    arg_req = arg_min_i * kcal / 1000.0 + arg_slope * (
        prot - prot_min_i * kcal / 1000.0
    )
    arg_ref = arg_min_i * KCAL_PER_DAY / 1000.0
    v_arg = model.addVar("short_arg_prot", vtype="C", lb=0.0)
    model.addCons((arg - arg_req) / arg_ref + v_arg >= 0.0, name="arg_protein_rule")
    t1_terms.append((W_ARG, v_arg))

    # Weekly & per-meal Ca:P ratio bounds.
    p_min_i = SPEC["phosphorus"].min_internal()
    assert p_min_i is not None
    p_ref = p_min_i * KCAL_PER_DAY / 1000.0
    ca_w, ph_w = week.nutrient("calcium"), week.nutrient("phosphorus")
    v_cap_lo = model.addVar("ca_p_short", vtype="C", lb=0.0)
    v_cap_hi = model.addVar("ca_p_over", vtype="C", lb=0.0)
    model.addCons((ca_w - CA_P[0] * ph_w) / p_ref + v_cap_lo >= 0.0, name="ca_p_lo")
    model.addCons((ca_w - CA_P[1] * ph_w) / p_ref - v_cap_hi <= 0.0, name="ca_p_hi")
    t1_terms.append((W_CA_P, v_cap_lo))
    t1_terms.append((W_CA_P, v_cap_hi))

    for m in meals:
        cm, pm_expr = m.nutrient("calcium"), m.nutrient("phosphorus")
        v_mlo = model.addVar(f"{m.key}_ca_p_short", vtype="C", lb=0.0)
        v_mhi = model.addVar(f"{m.key}_ca_p_over", vtype="C", lb=0.0)
        model.addCons(
            (cm - CA_P_MEAL[0] * pm_expr) / p_ref + v_mlo >= 0.0,
            name=f"{m.key}_ca_p_lo",
        )
        model.addCons(
            (cm - CA_P_MEAL[1] * pm_expr) / p_ref - v_mhi <= 0.0,
            name=f"{m.key}_ca_p_hi",
        )
        t1_terms.append((0.5 * W_CA_P, v_mlo))
        t1_terms.append((0.5 * W_CA_P, v_mhi))

    # Dual Vitamin E oxidation rules (marine oil + PUFA/MUFA).
    e_min_i = SPEC["vitamin_e"].min_internal()
    assert e_min_i is not None
    e_ref = e_min_i * KCAL_PER_DAY / 1000.0
    e_floor = e_min_i * kcal / 1000.0
    vit_e = week.nutrient("vitamin_e")
    v_e_oil = model.addVar("short_vit_e_oil", vtype="C", lb=0.0)
    model.addCons(
        (vit_e - e_floor - VIT_E_IU_PER_G_MARINE_OIL * week.marine_oil_g()) / e_ref
        + v_e_oil
        >= 0.0,
        name="vitE_marine_oil",
    )
    v_e_unsat = model.addVar("short_vit_e_unsat", vtype="C", lb=0.0)
    model.addCons(
        (
            vit_e
            - e_floor
            - VIT_E_IU_PER_G_PUFA * week.nutrient("polyunsaturated")
            - VIT_E_IU_PER_G_MUFA * week.nutrient("monounsaturated")
        )
        / e_ref
        + v_e_unsat
        >= 0.0,
        name="vitE_unsat",
    )
    t1_terms.append((W_VIT_E, v_e_oil))
    t1_terms.append((W_VIT_E, v_e_unsat))

    # Tier 1 convex objective: L1 + LAMBDA_TIER1_QUAD * L2 via epigraph variable.
    t1_l1 = scip.quicksum(w * v for w, v in t1_terms)
    t1_quad_epi = model.addVar("t1_quad_epi", vtype="C", lb=0.0)
    model.addCons(
        scip.quicksum(w * LAMBDA_TIER1_QUAD * (v * v) for w, v in t1_terms)
        <= t1_quad_epi,
        name="t1_quad_epigraph",
    )
    t1_total = t1_l1 + t1_quad_epi

    if tier == 1:
        model.setObjective(t1_total, "minimize")
    else:
        assert tier1_lock is not None
        lock_rhs = tier1_lock + TIER1_LOCK_ABS + TIER1_LOCK_REL * abs(tier1_lock)
        model.addCons(t1_total <= lock_rhs, name="lock_tier1")

        # ---- Tier 2: purified Vit E minimization + smooth vet & balance ----
        t2_lin_terms = []
        t2_quad_terms = []

        # 1. Minimize purified Vitamin E ("as little as possible") + gentle cost on other premix.
        for p in PREMIX:
            if p.uniform_daily:
                t2_lin_terms.append(p.cost_weight * pm_daily[p.slug] / p.max_mg)
            else:
                for mkey in active_keys:
                    if (mkey, p.slug) in pm_meal:
                        d_m = dict((k, d) for k, _l, d in active)[mkey]
                        t2_lin_terms.append(
                            p.cost_weight
                            * (d_m / DAYS)
                            * pm_meal[(mkey, p.slug)]
                            / p.max_mg
                        )

        # 2. Weekly energy deviation (L1 + smooth L2).
        k_dev = model.addVar("kcal_dev", vtype="C", lb=0.0)
        model.addCons(k_dev >= (kcal - KCAL_PER_DAY) / KCAL_PER_DAY, name="kdev_pos")
        model.addCons(k_dev >= (KCAL_PER_DAY - kcal) / KCAL_PER_DAY, name="kdev_neg")
        t2_lin_terms.append(W_KCAL_DEV * k_dev)
        t2_quad_terms.append(W_KCAL_DEV * (k_dev * k_dev))

        # 3. Per-meal energy balance (soft deadband L1 + smooth L2 toward target).
        for m in meals:
            mk = m.kcal()
            d_soft = model.addVar(f"{m.key}_kcal_soft", vtype="C", lb=0.0)
            model.addCons(
                d_soft >= (mk - KCAL_PER_DAY * (1.0 + PER_MEAL_KCAL_SOFT)) / KCAL_PER_DAY
            )
            model.addCons(
                d_soft >= (KCAL_PER_DAY * (1.0 - PER_MEAL_KCAL_SOFT) - mk) / KCAL_PER_DAY
            )
            d_abs = model.addVar(f"{m.key}_kcal_abs", vtype="C", lb=0.0)
            model.addCons(d_abs >= (mk - KCAL_PER_DAY) / KCAL_PER_DAY)
            model.addCons(d_abs >= (KCAL_PER_DAY - mk) / KCAL_PER_DAY)
            t2_lin_terms.append(W_MEAL_KCAL * d_soft)
            t2_quad_terms.append(0.5 * W_MEAL_KCAL * (d_abs * d_abs))

        # 4. Ca:P sweet spot (weekly + gentle per-meal centering around 1.25 : 1).
        cap_dev = model.addVar("ca_p_sweet_dev", vtype="C", lb=0.0)
        model.addCons(cap_dev >= (ca_w - CA_P_SWEET * ph_w) / (CA_P_SWEET * p_ref))
        model.addCons(cap_dev >= (CA_P_SWEET * ph_w - ca_w) / (CA_P_SWEET * p_ref))
        t2_lin_terms.append(W_CA_P_SWEET * cap_dev)
        t2_quad_terms.append(W_CA_P_SWEET * (cap_dev * cap_dev))

        for m in meals:
            cm, pm_expr = m.nutrient("calcium"), m.nutrient("phosphorus")
            md = model.addVar(f"{m.key}_cap_sweet_dev", vtype="C", lb=0.0)
            model.addCons(md >= (cm - CA_P_SWEET * pm_expr) / (CA_P_SWEET * p_ref))
            model.addCons(md >= (CA_P_SWEET * pm_expr - cm) / (CA_P_SWEET * p_ref))
            t2_quad_terms.append(W_MEAL_CA_P_SWEET * (md * md))

        # 5. Vet macro & fatty-acid profile fidelity (smooth L1 + L2).
        for n in NUTRIENTS:
            tgt = n.vet_target()
            if tgt is None:
                continue
            val = week.nutrient(n.key)
            w = W_VET_FAT if n.group == "fats" else W_VET
            if n.w_short > 0.0:
                ds = model.addVar(f"vet_short_{n.key}", vtype="C", lb=0.0)
                model.addCons(val / tgt + ds >= 1.0, name=f"vet_lo_{n.key}")
                t2_lin_terms.append(w * n.w_short * ds)
                t2_quad_terms.append(w * n.w_short * LAMBDA_VET_QUAD * (ds * ds))
            lo = n.min_internal()
            # Trace elements & vitamins already have FEDIAF/EU maxima; prevent tiny vet
            # baselines (e.g. vet Mn = 21 % of FEDIAF min!) from distorting Tier 2.
            floor_mult = 2.5 if n.group in ("trace elements", "vitamins") else 1.05
            floor = 0.0 if lo is None else floor_mult * lo * KCAL_PER_DAY / 1000.0
            cap = max(n.over_factor * tgt, floor)
            de = model.addVar(f"vet_over_{n.key}", vtype="C", lb=0.0)
            # Normalize excess by `cap` (not tiny `tgt`) for clean conditioning.
            model.addCons(val / cap - de <= 1.0, name=f"vet_hi_{n.key}")
            t2_lin_terms.append(W_VET * n.w_over * de)
            if n.group in ("macros", "fats", "minerals"):
                t2_quad_terms.append(W_VET * n.w_over * LAMBDA_VET_QUAD * (de * de))

        # 6. Advisory / non-FEDIAF nutrients (evaluated at fixed KCAL_PER_DAY
        #    so they encourage Vitamin K without artificially depressing calories).
        adv_weights = {"vitamin_k": W_VIT_K_ADVISORY}
        for nkey, aw in adv_weights.items():
            n = SPEC[nkey]
            lo = n.min_internal()
            if lo is None or aw <= 0.0:
                continue
            ref_fixed = lo * KCAL_PER_DAY / 1000.0
            s_adv = model.addVar(f"adv_short_{nkey}", vtype="C", lb=0.0)
            model.addCons(week.nutrient(nkey) / ref_fixed + s_adv >= 1.0, name=f"adv_{nkey}")
            t2_lin_terms.append(aw * s_adv)

        # 7. Parsimony & safety: use mussels / cod_roe / kelp only when genuinely needed.
        day_map = {k: d for k, _l, d in active}
        for (mkey, fkey), bvar in y_bin.items():
            if fkey == "mussels":
                t2_lin_terms.append(W_MUSSELS_ACTIVE * bvar)
                t2_lin_terms.append(
                    W_MUSSELS_PER_G * (day_map[mkey] / DAYS) * x_meal[(mkey, fkey)]
                )
            elif fkey == "kelp":
                t2_lin_terms.append(W_KELP_ACTIVE * bvar)
                t2_lin_terms.append(
                    W_KELP_PER_G * (day_map[mkey] / DAYS) * x_meal[(mkey, fkey)]
                )
            elif fkey == "cod_roe":
                t2_lin_terms.append(W_OPTIONAL_ITEM * bvar)
                t2_lin_terms.append(
                    W_COD_ROE_PER_G * (day_map[mkey] / DAYS) * x_meal[(mkey, fkey)]
                )
            else:
                t2_lin_terms.append(W_OPTIONAL_ITEM * bvar)

        t2_lin_terms.append(
            GRAM_COST
            * (
                scip.quicksum(
                    (day_map[mk] / DAYS) * var
                    for (mk, fk), var in x_meal.items()
                    if fk not in ("water", "mussels", "kelp", "cod_roe")
                )
                + scip.quicksum(var for var in x_daily.values())
            )
        )

        t2_quad_epi = model.addVar("t2_quad_epi", vtype="C", lb=0.0)
        model.addCons(
            scip.quicksum(t2_quad_terms) <= t2_quad_epi, name="t2_quad_epigraph"
        )
        model.setObjective(scip.quicksum(t2_lin_terms) + t2_quad_epi, "minimize")

    return {
        "model": model,
        "x_meal": x_meal,
        "x_daily": x_daily,
        "y_bin": y_bin,
        "n_egg": n_egg,
        "pm_daily": pm_daily,
        "pm_meal": pm_meal,
        "t1_terms": t1_terms,
    }


def _extract_solution(schedule: Schedule, built: dict) -> dict:
    model: scip.Model = built["model"]
    active = schedule.active_meals()
    meal_foods: dict[str, dict[str, float]] = {k: {} for k, _l, _d in active}
    meal_premix_mg: dict[str, dict[str, float]] = {k: {} for k, _l, _d in active}

    n_egg_val = int(round(model.getVal(built["n_egg"])))
    if "egg" in meal_foods:
        meal_foods["egg"]["egg"] = EGG_G * n_egg_val

    daily_foods: dict[str, float] = {}
    for fkey, var in built["x_daily"].items():
        val = max(0.0, float(model.getVal(var)))
        daily_foods[fkey] = val
        for mk in meal_foods:
            if mk in FOODS[fkey].allowed_meals:
                meal_foods[mk][fkey] = val

    for (mk, fkey), var in built["x_meal"].items():
        val = max(0.0, float(model.getVal(var)))
        meal_foods[mk][fkey] = val

    daily_premix_mg: dict[str, float] = {}
    for slug, var in built["pm_daily"].items():
        val = max(0.0, float(model.getVal(var)))
        daily_premix_mg[slug] = val
        for mk in meal_premix_mg:
            if mk in PREMIX_MAP[slug].allowed_meals:
                meal_premix_mg[mk][slug] = val

    for (mk, slug), var in built["pm_meal"].items():
        val = max(0.0, float(model.getVal(var)))
        meal_premix_mg[mk][slug] = val

    t1_l1 = sum(w * max(0.0, float(model.getVal(v))) for w, v in built["t1_terms"])
    t1_quad = sum(
        w * LAMBDA_TIER1_QUAD * max(0.0, float(model.getVal(v))) ** 2
        for w, v in built["t1_terms"]
    )
    return {
        "schedule": schedule,
        "n_egg": n_egg_val,
        "meal_foods": meal_foods,
        "daily_foods": daily_foods,
        "meal_premix_mg": meal_premix_mg,
        "daily_premix_mg": daily_premix_mg,
        "tier1_l1": t1_l1,
        "tier1_j1": t1_l1 + t1_quad,
    }


def solve_schedule(schedule: Schedule) -> dict:
    t0 = time.perf_counter()
    b1 = _build_scip(schedule, tier=1)
    m1: scip.Model = b1["model"]
    m1.optimize()
    st1 = m1.getStatus()
    if st1 not in ("optimal", "timelimit") or m1.getNSols() == 0:
        return {"status": f"tier1_{st1}", "schedule": schedule}
    v1 = float(m1.getObjVal())
    gap1 = float(m1.getGap())

    b2 = _build_scip(schedule, tier=2, tier1_lock=v1)
    m2: scip.Model = b2["model"]
    m2.optimize()
    st2 = m2.getStatus()
    if st2 not in ("optimal", "timelimit") or m2.getNSols() == 0:
        return {"status": f"tier2_{st2}", "schedule": schedule, "tier1_j1": v1}

    elapsed = time.perf_counter() - t0
    sol = _extract_solution(schedule, b2)
    sol.update(
        {
            "status": "optimal" if (st1 == "optimal" and st2 == "optimal") else f"{st1}/{st2}",
            "tier1_opt": v1,
            "tier2_opt": float(m2.getObjVal()),
            "gap1": gap1,
            "gap2": float(m2.getGap()),
            "solve_s": elapsed,
        }
    )
    return sol


# =============================================================================
# 11. INDEPENDENT HIGHS MILP CROSS-CHECK (Tier 1 pure L1 lower bound)
# =============================================================================
def highs_cross_check_tier1_l1(schedule: Schedule) -> dict:
    """Solve the pure-L1 Tier 1 MILP independently using HiGHS."""
    h = highspy.Highs()
    h.silent()
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("mip_abs_gap", 1e-8)

    active = schedule.active_meals()
    active_keys = [k for k, _l, _d in active]
    day_map = {k: d for k, _l, d in active}

    col_idx: dict[str, int] = {}
    next_col = 0

    def add_var(name: str, lb: float, ub: float, obj: float = 0.0, integer: bool = False) -> int:
        nonlocal next_col
        idx = next_col
        next_col += 1
        col_idx[name] = idx
        h.addVar(lb, ub)
        if obj != 0.0:
            h.changeColCost(idx, obj)
        if integer:
            h.changeColIntegrality(idx, highspy.HighsVarType.kInteger)
        return idx

    def add_row(coeffs: dict[int, float], lb: float, ub: float) -> None:
        nz = [(i, float(c)) for i, c in coeffs.items() if abs(c) > 1e-15]
        idxs = [i for i, _c in nz]
        vals = [c for _i, c in nz]
        h.addRow(lb, ub, len(idxs), idxs, vals)

    def add_scaled(acc: dict[int, float], expr: dict[int, float], factor: float) -> None:
        for i, c in expr.items():
            acc[i] = acc.get(i, 0.0) + factor * c

    INF = highspy.kHighsInf

    # Variables
    v_negg = add_var(
        "n_egg", EGGS_PER_OMELETTE_RANGE[0], EGGS_PER_OMELETTE_RANGE[1], integer=True
    )
    v_xmeal: dict[tuple[str, str], int] = {}
    v_xdaily: dict[str, int] = {}
    v_ybin: dict[tuple[str, str], int] = {}
    for fkey, food in FOODS.items():
        if fkey == "egg":
            continue
        if food.uniform_daily:
            v_xdaily[fkey] = add_var(f"daily_{fkey}", food.lo, food.hi)
            continue
        for mk in active_keys:
            if mk not in food.allowed_meals:
                continue
            cid = add_var(f"{mk}_{fkey}", food.lo, food.hi)
            v_xmeal[(mk, fkey)] = cid
            if food.min_if_used > 0.0:
                bid = add_var(f"use_{mk}_{fkey}", 0.0, 1.0, integer=True)
                v_ybin[(mk, fkey)] = bid
                add_row({cid: 1.0, bid: -food.min_if_used}, 0.0, INF)
                add_row({cid: 1.0, bid: -food.hi}, -INF, 0.0)

    v_pmdaily: dict[str, int] = {}
    v_pmmeal: dict[tuple[str, str], int] = {}
    for p in PREMIX:
        if p.uniform_daily:
            v_pmdaily[p.slug] = add_var(f"pm_daily_{p.slug}", p.min_mg, p.max_mg)
        else:
            for mk in active_keys:
                if mk in p.allowed_meals:
                    v_pmmeal[(mk, p.slug)] = add_var(f"pm_{mk}_{p.slug}", p.min_mg, p.max_mg)

    # Meal linear maps: {col_id: coeff}
    def meal_food_items(mk: str) -> list[tuple[int, float, str]]:
        out = []
        if mk == "egg" and "egg" in FOODS:
            out.append((v_negg, EGG_G, "egg"))
        for fkey, cid in v_xdaily.items():
            if mk in FOODS[fkey].allowed_meals:
                out.append((cid, 1.0, fkey))
        for (m, fkey), cid in v_xmeal.items():
            if m == mk:
                out.append((cid, 1.0, fkey))
        return out

    def meal_premix_items(mk: str) -> list[tuple[int, Premix]]:
        out = []
        for slug, cid in v_pmdaily.items():
            if mk in PREMIX_MAP[slug].allowed_meals:
                out.append((cid, PREMIX_MAP[slug]))
        for (m, slug), cid in v_pmmeal.items():
            if m == mk:
                out.append((cid, PREMIX_MAP[slug]))
        return out

    def meal_table_expr(mk: str, tbl: Mapping[str, float], add_pm_g: bool = False) -> dict[int, float]:
        e: dict[int, float] = {}
        for cid, mult, fk in meal_food_items(mk):
            if tbl[fk] != 0.0:
                e[cid] = e.get(cid, 0.0) + mult * tbl[fk]
        if add_pm_g:
            for cid, _p in meal_premix_items(mk):
                e[cid] = e.get(cid, 0.0) + 0.001
        return e

    def meal_nut_expr(mk: str, nkey: str) -> dict[int, float]:
        e: dict[int, float] = {}
        for cid, mult, fk in meal_food_items(mk):
            c = COEFF[fk][nkey]
            if c != 0.0:
                e[cid] = e.get(cid, 0.0) + mult * c
        for cid, p in meal_premix_items(mk):
            if nkey in p.contents_per_mg:
                e[cid] = e.get(cid, 0.0) + p.contents_per_mg[nkey]
        return e

    def week_expr(fn) -> dict[int, float]:
        e: dict[int, float] = {}
        for mk in active_keys:
            add_scaled(e, fn(mk), day_map[mk] / DAYS)
        return e

    kcal_e = week_expr(lambda mk: meal_table_expr(mk, KCAL_PG))
    dm_e = week_expr(lambda mk: meal_table_expr(mk, DRY_PG, add_pm_g=True))
    add_row(kcal_e, KCAL_PER_DAY * (1.0 - KCAL_TOL), KCAL_PER_DAY * (1.0 + KCAL_TOL))
    add_row(dm_e, DRY[0], DRY[1])

    for mk in active_keys:
        mk_e = meal_table_expr(mk, KCAL_PG)
        mw_e = meal_table_expr(mk, WEIGHT_PG, add_pm_g=True)
        mwat_e = meal_table_expr(mk, WATER_PG)
        add_row(mk_e, KCAL_PER_DAY * (1.0 - PER_MEAL_KCAL_HARD), KCAL_PER_DAY * (1.0 + PER_MEAL_KCAL_HARD))
        add_row(mw_e, SERVED[0], SERVED[1])
        r_lo = dict(mwat_e)
        add_scaled(r_lo, mw_e, -MOISTURE[0])
        add_row(r_lo, 0.0, INF)
        r_hi = dict(mwat_e)
        add_scaled(r_hi, mw_e, -MOISTURE[1])
        add_row(r_hi, -INF, 0.0)

    # Structural rules (must mirror _build_scip 100%)
    fish_cols = [v_xmeal[("fish", k)] for k in ("cod", "canned_mackerel") if ("fish", k) in v_xmeal]
    if fish_cols:
        add_row({c: 1.0 for c in fish_cols}, MIN_FISH_FLESH_G, INF)
    if ("fish", "cod") in v_xmeal and ("fish", "canned_mackerel") in v_xmeal:
        add_row(
            {
                v_xmeal[("fish", "cod")]: 1.0,
                v_xmeal[("fish", "canned_mackerel")]: -MAX_COD_TO_MACKEREL_RATIO,
            },
            -INF,
            0.0,
        )
    egg_cols = [v_xmeal[("egg", k)] for k in ("bsfl", "mealworms") if ("egg", k) in v_xmeal]
    if egg_cols:
        add_row({c: 1.0 for c in egg_cols}, MIN_INSECT_FLOUR_G_PER_EGG_DAY, MAX_INSECT_FLOUR_G_PER_DAY)
    if ("egg", "ghee") in v_xmeal and MIN_OMELETTE_GHEE_G > 0.0:
        add_row({v_xmeal[("egg", "ghee")]: 1.0}, MIN_OMELETTE_GHEE_G, INF)
    ch_flesh = [
        v_xmeal[("chicken", k)]
        for k in ("chicken_breast", "chicken_thigh")
        if ("chicken", k) in v_xmeal
    ]
    if ch_flesh:
        add_row({c: 1.0 for c in ch_flesh}, MIN_CHICKEN_MEAT_G, INF)
    if ("chicken", "chicken_thigh") in v_xmeal and ("chicken", "chicken_breast") in v_xmeal:
        if MAX_CHICKEN_THIGH_TO_BREAST_RATIO is not None:
            add_row(
                {
                    v_xmeal[("chicken", "chicken_thigh")]: 1.0,
                    v_xmeal[("chicken", "chicken_breast")]: -MAX_CHICKEN_THIGH_TO_BREAST_RATIO,
                },
                -INF,
                0.0,
            )
        if MIN_CHICKEN_THIGH_TO_BREAST_RATIO is not None:
            add_row(
                {
                    v_xmeal[("chicken", "chicken_thigh")]: 1.0,
                    v_xmeal[("chicken", "chicken_breast")]: -MIN_CHICKEN_THIGH_TO_BREAST_RATIO,
                },
                0.0,
                INF,
            )
    ch_org = [
        v_xmeal[("chicken", k)]
        for k in ("chicken_liver", "chicken_heart", "beef_liver", "beef_heart", "beef_spleen")
        if ("chicken", k) in v_xmeal
    ]
    if ch_org and ch_flesh:
        row = {c: 1.0 for c in ch_org}
        for c in ch_flesh:
            row[c] = -MAX_ORGAN_TO_MEAT_RATIO
        add_row(row, -INF, 0.0)
    bf_org = [v_xmeal[("beef", k)] for k in ("beef_liver", "beef_heart", "beef_spleen") if ("beef", k) in v_xmeal]
    if bf_org and ("beef", "beef_strip_steak") in v_xmeal:
        row = {c: 1.0 for c in bf_org}
        row[v_xmeal[("beef", "beef_strip_steak")]] = -MAX_ORGAN_TO_MEAT_RATIO
        add_row(row, -INF, 0.0)
    for mk in active_keys:
        oils = [
            v_xmeal[(mk, k)]
            for k in ("sunflower_oil", "wheat_germ_oil", "ghee")
            if (mk, k) in v_xmeal
        ]
        if oils and MIN_DAILY_CULINARY_OIL_G > 0.0:
            add_row({c: 1.0 for c in oils}, MIN_DAILY_CULINARY_OIL_G, INF)

    # n-6 : n-3
    n6_e: dict[int, float] = {}
    add_scaled(n6_e, week_expr(lambda mk: meal_nut_expr(mk, "linoleic_acid")), 1.0)
    add_scaled(n6_e, week_expr(lambda mk: meal_nut_expr(mk, "arachidonic_acid")), 1.0)
    n3_e: dict[int, float] = {}
    for k in ("alpha_linolenic_acid", "timnodonic_acid", "cervonic_acid"):
        add_scaled(n3_e, week_expr(lambda mk, kk=k: meal_nut_expr(mk, kk)), 1.0)
    r_hi = dict(n6_e)
    add_scaled(r_hi, n3_e, -N6_N3[1])
    add_row(r_hi, -INF, 0.0)
    r_lo = dict(n6_e)
    add_scaled(r_lo, n3_e, -N6_N3[0])
    add_row(r_lo, 0.0, INF)

    # Exact binary indicator for conditional EU legal Vitamin D3 limit (iff algal_oil > 0)
    algal_cols = [v_xmeal[(mk, "algal_oil")] for mk in active_keys if (mk, "algal_oil") in v_xmeal]
    v_yd3 = None
    if algal_cols:
        v_yd3 = add_var("use_d3_additive", 0.0, 1.0, integer=True)
        row_d3 = {c: 1.0 for c in algal_cols}
        row_d3[v_yd3] = -(len(algal_cols) * FOODS["algal_oil"].hi)
        add_row(row_d3, -INF, 0.0)

    # Tier 1 elastic normalized constraints
    for n in NUTRIENTS:
        val_e = week_expr(lambda mk, kk=n.key: meal_nut_expr(mk, kk))
        lo = n.min_internal()
        if lo is not None and n.key not in DATA_MISSING and not n.advisory_only:
            ref = lo * KCAL_PER_DAY / 1000.0
            sv = add_var(f"s_{n.key}", 0.0, INF, obj=W_FEDIAF_MIN)
            row: dict[int, float] = {sv: 1.0}
            add_scaled(row, val_e, 1.0 / ref)
            add_scaled(row, kcal_e, -1.0 / KCAL_PER_DAY)
            add_row(row, 0.0, INF)
        hi = n.max_kcal_internal()
        if hi is not None:
            ref = hi * KCAL_PER_DAY / 1000.0
            ev = add_var(f"e_{n.key}", 0.0, INF, obj=W_FEDIAF_MAX)
            row = {ev: -1.0}
            add_scaled(row, val_e, 1.0 / ref)
            add_scaled(row, kcal_e, -1.0 / KCAL_PER_DAY)
            add_row(row, -INF, 0.0)
        hi_dm_funit, _src = effective_max_dm_funit(n)
        if hi_dm_funit is not None:
            hi_dm = hi_dm_funit * n.f2i
            ref_dm = hi_dm * DRY_MATTER_G_PER_DAY / 100.0
            ev = add_var(f"edm_{n.key}", 0.0, INF, obj=W_LEGAL_MAX)
            row = {ev: -1.0}
            add_scaled(row, val_e, 1.0 / ref_dm)
            add_scaled(row, dm_e, -1.0 / DRY_MATTER_G_PER_DAY)
            if n.key == "vitamin_d3" and v_yd3 is not None:
                row[v_yd3] = row.get(v_yd3, 0.0) + 25.0
                add_row(row, -INF, 25.0)
            else:
                add_row(row, -INF, 0.0)

    # Protein-adjusted arginine
    arg_e = week_expr(lambda mk: meal_nut_expr(mk, "arginine"))
    prot_e = week_expr(lambda mk: meal_nut_expr(mk, "protein"))
    arg_min_i = SPEC["arginine"].min_internal()
    prot_min_i = SPEC["protein"].min_internal()
    assert arg_min_i is not None and prot_min_i is not None
    arg_slope = 20.0 * AA_DIGESTIBILITY_MARGIN
    arg_ref = arg_min_i * KCAL_PER_DAY / 1000.0
    sv_arg = add_var("s_arg_prot", 0.0, INF, obj=W_ARG)
    row = {sv_arg: 1.0}
    add_scaled(row, arg_e, 1.0 / arg_ref)
    add_scaled(row, prot_e, -arg_slope / arg_ref)
    add_scaled(row, kcal_e, -(arg_min_i - arg_slope * prot_min_i) / (1000.0 * arg_ref))
    add_row(row, 0.0, INF)

    # Ca:P weekly & per-meal
    p_min_i = SPEC["phosphorus"].min_internal()
    assert p_min_i is not None
    p_ref = p_min_i * KCAL_PER_DAY / 1000.0
    ca_e = week_expr(lambda mk: meal_nut_expr(mk, "calcium"))
    ph_e = week_expr(lambda mk: meal_nut_expr(mk, "phosphorus"))
    sv_clo = add_var("s_cap_lo", 0.0, INF, obj=W_CA_P)
    sv_chi = add_var("s_cap_hi", 0.0, INF, obj=W_CA_P)
    row = {sv_clo: 1.0}
    add_scaled(row, ca_e, 1.0 / p_ref)
    add_scaled(row, ph_e, -CA_P[0] / p_ref)
    add_row(row, 0.0, INF)
    row = {sv_chi: -1.0}
    add_scaled(row, ca_e, 1.0 / p_ref)
    add_scaled(row, ph_e, -CA_P[1] / p_ref)
    add_row(row, -INF, 0.0)
    for mk in active_keys:
        cm = meal_nut_expr(mk, "calcium")
        pm_e = meal_nut_expr(mk, "phosphorus")
        sv1 = add_var(f"s_{mk}_cap_lo", 0.0, INF, obj=0.5 * W_CA_P)
        sv2 = add_var(f"s_{mk}_cap_hi", 0.0, INF, obj=0.5 * W_CA_P)
        r1 = {sv1: 1.0}
        add_scaled(r1, cm, 1.0 / p_ref)
        add_scaled(r1, pm_e, -CA_P_MEAL[0] / p_ref)
        add_row(r1, 0.0, INF)
        r2 = {sv2: -1.0}
        add_scaled(r2, cm, 1.0 / p_ref)
        add_scaled(r2, pm_e, -CA_P_MEAL[1] / p_ref)
        add_row(r2, -INF, 0.0)

    # Dual Vitamin E rules
    e_min_i = SPEC["vitamin_e"].min_internal()
    assert e_min_i is not None
    e_ref = e_min_i * KCAL_PER_DAY / 1000.0
    ve_e = week_expr(lambda mk: meal_nut_expr(mk, "vitamin_e"))
    mo_e = week_expr(
        lambda mk: {
            cid: mult
            for cid, mult, fk in meal_food_items(mk)
            if fk in MARINE_OILS
        }
    )
    pufa_e = week_expr(lambda mk: meal_nut_expr(mk, "polyunsaturated"))
    mufa_e = week_expr(lambda mk: meal_nut_expr(mk, "monounsaturated"))
    sv_eo = add_var("s_ve_oil", 0.0, INF, obj=W_VIT_E)
    r1 = {sv_eo: 1.0}
    add_scaled(r1, ve_e, 1.0 / e_ref)
    add_scaled(r1, kcal_e, -1.0 / KCAL_PER_DAY)
    add_scaled(r1, mo_e, -VIT_E_IU_PER_G_MARINE_OIL / e_ref)
    add_row(r1, 0.0, INF)

    sv_eu = add_var("s_ve_unsat", 0.0, INF, obj=W_VIT_E)
    r2 = {sv_eu: 1.0}
    add_scaled(r2, ve_e, 1.0 / e_ref)
    add_scaled(r2, kcal_e, -1.0 / KCAL_PER_DAY)
    add_scaled(r2, pufa_e, -VIT_E_IU_PER_G_PUFA / e_ref)
    add_scaled(r2, mufa_e, -VIT_E_IU_PER_G_MUFA / e_ref)
    add_row(r2, 0.0, INF)

    h.run()
    return {
        "status": h.modelStatusToString(h.getModelStatus()),
        "l1_min": float(h.getObjectiveValue()),
    }


# =============================================================================
# 12. INDEPENDENT POST-HOC RAW-TABLE AUDITOR
#     Recomputes every metric directly from raw `nutrients/*.py` tables via
#     `utils.scale_to_grams`, `apply_cooking_degradation`, and `combine_nutrition`
#     without touching any solver expression.
# =============================================================================
def audit_solution_from_raw_tables(sol: dict) -> dict:
    schedule: Schedule = sol["schedule"]
    active = schedule.active_meals()
    tol = 1e-4

    meal_audits: dict[str, dict] = {}
    weekly_nut: dict[str, float] = {n.key: 0.0 for n in NUTRIENTS}
    weekly_kcal = 0.0
    weekly_weight = 0.0
    weekly_water = 0.0
    weekly_dry = 0.0
    weekly_ash = 0.0
    weekly_fibre = 0.0
    weekly_nfe = 0.0
    weekly_marine_oil = 0.0
    weekly_k1 = 0.0
    weekly_k2 = 0.0
    weekly_unitemized_prot = 0.0

    violations: list[str] = []

    # 1. Verify hard Round 1 & placement rules directly on recipe dicts.
    if not ENABLE_BEEF:
        for mk, foods in sol["meal_foods"].items():
            if foods.get("beef_strip_steak", 0.0) > tol:
                violations.append(f"Round 1 beef_strip_steak exclusion violated: {mk}")
            if not ENABLE_BEEF_ORGANS_ON_CHICKEN:
                for bk in ("beef_liver", "beef_heart", "beef_spleen"):
                    if foods.get(bk, 0.0) > tol:
                        violations.append(f"Round 1 beef organ exclusion violated: {mk}.{bk}")
    if not ENABLE_BONE_FLOUR:
        for mk, foods in sol["meal_foods"].items():
            if foods.get("bone_flour", 0.0) > tol:
                violations.append(f"Round 1 bone_flour exclusion violated: {mk}")

    for mk, _lbl, mdays in active:
        foods = sol["meal_foods"][mk]
        pms = sol["meal_premix_mg"][mk]

        # Placement & palatability rules
        if mk != "fish":
            for fk in ("cod", "canned_mackerel", "cod_roe", "cod_liver_oil", "kelp"):
                if foods.get(fk, 0.0) > tol:
                    violations.append(f"Fish-only food {fk} appeared on {mk} day")
        else:
            if foods.get("cod", 0.0) + foods.get("canned_mackerel", 0.0) < MIN_FISH_FLESH_G - tol:
                violations.append(f"Fish day total fish flesh < {MIN_FISH_FLESH_G} g")
            if foods.get("canned_mackerel", 0.0) < MIN_MACKEREL_FISH_G - tol:
                violations.append(f"Fish day canned_mackerel < {MIN_MACKEREL_FISH_G} g")
            if foods.get("cod", 0.0) > MAX_COD_TO_MACKEREL_RATIO * foods.get("canned_mackerel", 0.0) + tol:
                violations.append(
                    f"Fish day cod exceeds {MAX_COD_TO_MACKEREL_RATIO:.2f} x canned_mackerel"
                )
            if foods.get("mussels", 0.0) > MAX_MUSSELS_FISH_G + tol:
                violations.append(f"Fish day mussels > {MAX_MUSSELS_FISH_G} g")
            if foods.get("cod_roe", 0.0) > MAX_COD_ROE_FISH_G + tol:
                violations.append(f"Fish day cod_roe > {MAX_COD_ROE_FISH_G} g")
            if foods.get("kelp", 0.0) > MAX_KELP_FISH_G + tol:
                violations.append(f"Fish day kelp > {MAX_KELP_FISH_G} g")
        if mk != "egg":
            for fk in ("egg", "bsfl", "mealworms", "yeast", "pork_apple_crumble"):
                if foods.get(fk, 0.0) > tol:
                    violations.append(f"Egg-only food {fk} appeared on {mk} day")
            if pms.get("salt", 0.0) > tol:
                violations.append(f"Omelette-only salt appeared on {mk} day")
        else:
            if foods.get("mussels", 0.0) > tol:
                violations.append("Mussels appeared on egg day (excluded)")
            if foods.get("yeast", 0.0) < MIN_OMELETTE_YEAST_G - tol:
                violations.append(f"Egg day yeast < {MIN_OMELETTE_YEAST_G} g")
            if CULINARY_OILS_ENABLED["ghee"] and foods.get("ghee", 0.0) < MIN_OMELETTE_GHEE_G - tol:
                violations.append(f"Egg day ghee < {MIN_OMELETTE_GHEE_G} g")
        if mk != "chicken":
            for fk in ("chicken_breast", "chicken_thigh", "chicken_liver", "chicken_heart"):
                if foods.get(fk, 0.0) > tol:
                    violations.append(f"Chicken-only food {fk} appeared on {mk} day")
        else:
            ch_br = foods.get("chicken_breast", 0.0)
            ch_th = foods.get("chicken_thigh", 0.0)
            ch_flesh_g = ch_br + ch_th
            if ch_flesh_g < MIN_CHICKEN_MEAT_G - tol:
                violations.append(f"Chicken day flesh meat < {MIN_CHICKEN_MEAT_G} g")
            if CHICKEN_CUTS_ENABLED["chicken_breast"] and CHICKEN_CUTS_ENABLED["chicken_thigh"]:
                if (
                    MAX_CHICKEN_THIGH_TO_BREAST_RATIO is not None
                    and ch_th > MAX_CHICKEN_THIGH_TO_BREAST_RATIO * ch_br + tol
                ):
                    violations.append(
                        f"Chicken thigh ({ch_th:.1f}g) exceeds {MAX_CHICKEN_THIGH_TO_BREAST_RATIO:.2f}x breast ({ch_br:.1f}g)"
                    )
                if (
                    MIN_CHICKEN_THIGH_TO_BREAST_RATIO is not None
                    and ch_th < MIN_CHICKEN_THIGH_TO_BREAST_RATIO * ch_br - tol
                ):
                    violations.append(
                        f"Chicken thigh ({ch_th:.1f}g) below {MIN_CHICKEN_THIGH_TO_BREAST_RATIO:.2f}x breast ({ch_br:.1f}g)"
                    )
            ch_hrt = foods.get("chicken_heart", 0.0)
            ch_liv = foods.get("chicken_liver", 0.0)
            if not (ch_hrt <= tol or abs(ch_hrt - CHICKEN_HEART_UNIT_G) <= tol):
                violations.append(f"Chicken heart not 0 or 1 whole heart ({CHICKEN_HEART_UNIT_G}g): {ch_hrt:.2f}g")
            if not (ch_liv <= tol or abs(ch_liv - CHICKEN_LIVER_UNIT_G) <= tol):
                violations.append(f"Chicken liver not 0 or 1 whole liver ({CHICKEN_LIVER_UNIT_G}g): {ch_liv:.2f}g")
            ch_org_g = sum(
                foods.get(k, 0.0)
                for k in ("chicken_liver", "chicken_heart", "beef_liver", "beef_heart", "beef_spleen")
            )
            if ch_org_g > MAX_ORGAN_TO_MEAT_RATIO * ch_flesh_g + tol:
                violations.append(
                    f"Chicken day organs ({ch_org_g:.1f}g) exceed {MAX_ORGAN_TO_MEAT_RATIO}x flesh ({ch_flesh_g:.1f}g)"
                )

        # Mandatory daily culinary oil/fat sum
        cul_oil_g = (
            foods.get("sunflower_oil", 0.0)
            + foods.get("wheat_germ_oil", 0.0)
            + foods.get("ghee", 0.0)
        )
        if cul_oil_g < MIN_DAILY_CULINARY_OIL_G - tol:
            violations.append(
                f"Mandatory daily culinary oil/fat < {MIN_DAILY_CULINARY_OIL_G} g on {mk} day: {cul_oil_g:.3f} g"
            )
        for p in PREMIX:
            if mk in p.allowed_meals and p.min_mg > 0.0:
                if pms.get(p.slug, 0.0) < p.min_mg - tol:
                    violations.append(
                        f"Premix {p.slug} on {mk} day < min {p.min_mg:.1f} mg: {pms.get(p.slug, 0.0):.2f} mg"
                    )

        # Insect flour cap on egg day
        if mk == "egg":
            ins_g = foods.get("bsfl", 0.0) + foods.get("mealworms", 0.0)
            if ins_g > MAX_INSECT_FLOUR_G_PER_DAY + tol:
                violations.append(
                    f"Insect flours > {MAX_INSECT_FLOUR_G_PER_DAY} g on egg day: {ins_g:.4f} g"
                )
            if not (
                EGGS_PER_OMELETTE_RANGE[0]
                <= sol["n_egg"]
                <= EGGS_PER_OMELETTE_RANGE[1]
            ):
                violations.append(f"n_egg out of range: {sol['n_egg']}")

        # Semi-continuous threshold checks
        for fkey, g in foods.items():
            mi = FOODS[fkey].min_if_used
            if mi > 0.0 and tol < g < mi - tol:
                violations.append(
                    f"Semi-continuous micro-dose on {mk}.{fkey}: {g:.4f} g < {mi} g"
                )

        # Recompute nutrient profile independently from raw tables
        tables = []
        extra_mass_g = 0.0
        marine_g = 0.0
        for fkey, g in foods.items():
            if g <= 1e-12:
                continue
            f = FOODS[fkey]
            raw_tbl = _clean(f.resolve())
            scaled = scale_to_grams(raw_tbl, g, sig=None)
            if f.prep == "cooked":
                scaled = apply_cooking_degradation(
                    scaled, water_loss_rate=f.water_loss, fat_loss_rate=f.fat_loss, sig=12
                )
            tables.append(scaled)
            if not f.mass_from_table:
                s_item = summary(scaled, sig=12)
                extra_mass_g += max(0.0, g - s_item["weight"])
            if f.marine_oil:
                marine_g += g

        combined = combine_nutrition(*tables, sig=None) if tables else {}
        s_comb = summary(combined, sig=12)
        pm_g = sum(pms.values()) * 0.001
        m_weight = s_comb["weight"] + extra_mass_g + pm_g
        m_water = s_comb["water"]
        m_dry = max(0.0, m_weight - m_water)
        m_kcal = energy_kcal(combined, factors=FEDIAF_CAT_ME, include_fiber=False)
        m_nut = {}
        for n in NUTRIENTS:
            val = n.getter(combined)
            for slug, mg in pms.items():
                if n.key in PREMIX_MAP[slug].contents_per_mg:
                    val += mg * PREMIX_MAP[slug].contents_per_mg[n.key]
            m_nut[n.key] = val

        # Check physical & energy hard bounds
        if not (KCAL_PER_DAY * (1 - PER_MEAL_KCAL_HARD) - 1e-2 <= m_kcal <= KCAL_PER_DAY * (1 + PER_MEAL_KCAL_HARD) + 1e-2):
            violations.append(f"{mk} kcal out of hard band: {m_kcal:.2f}")
        if not (SERVED[0] - 1e-2 <= m_weight <= SERVED[1] + 1e-2):
            violations.append(f"{mk} served weight out of band: {m_weight:.2f}")
        moist = m_water / max(m_weight, 1e-9)
        if not (MOISTURE[0] - 1e-3 <= moist <= MOISTURE[1] + 1e-3):
            violations.append(f"{mk} moisture out of band: {100 * moist:.2f}%")

        meal_audits[mk] = {
            "weight": m_weight,
            "water": m_water,
            "dry": m_dry,
            "kcal": m_kcal,
            "nut": m_nut,
            "marine_oil_g": marine_g,
        }

        frac = mdays / DAYS
        weekly_kcal += frac * m_kcal
        weekly_weight += frac * m_weight
        weekly_water += frac * m_water
        weekly_dry += frac * m_dry
        weekly_ash += frac * s_comb["ashes"]
        weekly_fibre += frac * s_comb["fibers"]
        weekly_nfe += frac * s_comb["nfe"]
        weekly_marine_oil += frac * marine_g
        weekly_k1 += frac * _get(_section(combined, "vitamins"), "vitamin_k1")
        weekly_k2 += frac * _get(_section(combined, "vitamins"), "vitamin_k2")
        weekly_unitemized_prot += frac * _get(_section(combined, "proteins"), "others")
        for n in NUTRIENTS:
            weekly_nut[n.key] += frac * m_nut[n.key]

    # Weekly hard bounds
    if not (KCAL_PER_DAY * (1 - KCAL_TOL) - 1e-2 <= weekly_kcal <= KCAL_PER_DAY * (1 + KCAL_TOL) + 1e-2):
        violations.append(f"Weekly kcal out of band: {weekly_kcal:.2f}")
    if not (DRY[0] - 1e-2 <= weekly_dry <= DRY[1] + 1e-2):
        violations.append(f"Weekly DM out of band: {weekly_dry:.2f}")
    n6 = weekly_nut["linoleic_acid"] + weekly_nut["arachidonic_acid"]
    n3 = (
        weekly_nut["alpha_linolenic_acid"]
        + weekly_nut["timnodonic_acid"]
        + weekly_nut["cervonic_acid"]
    )
    ratio_n6n3 = n6 / max(n3, 1e-9)
    if not (N6_N3[0] - 1e-3 <= ratio_n6n3 <= N6_N3[1] + 1e-3):
        violations.append(f"Weekly n6:n3 out of band: {ratio_n6n3:.3f}")

    # Evaluate FEDIAF status
    algal_used = any(
        sol["meal_foods"][mk].get("algal_oil", 0.0) > tol for mk, _l, _d in active
    )
    k1000 = weekly_kcal / 1000.0
    dm100 = weekly_dry / 100.0
    shorts, overs, advisories = [], [], []
    for n in NUTRIENTS:
        lo, hi = n.fediaf_min(), n.fmax_kcal
        act = weekly_nut[n.key] / n.f2i / k1000
        if n.key not in DATA_MISSING and lo is not None and act < lo * 0.995:
            if n.advisory_only:
                advisories.append((n, lo, act, n.unit_label + "/1000 kcal"))
            else:
                shorts.append((n, lo, act, n.unit_label + "/1000 kcal"))
        if hi is not None and act > hi * 1.005:
            overs.append((n, hi, act, n.fmax_kcal_src, n.unit_label + "/1000 kcal"))
        hi_dm_funit, dm_src = effective_max_dm_funit(n)
        if hi_dm_funit is not None:
            if n.key == "vitamin_d3" and not algal_used:
                continue  # EU D3 legal additive max does not apply without added D3
            act_dm = weekly_nut[n.key] / n.f2i / dm100
            if act_dm > hi_dm_funit * 1.005:
                overs.append((n, hi_dm_funit, act_dm, dm_src, n.unit_label + "/100 g DM"))

    return {
        "meals": meal_audits,
        "weekly_nut": weekly_nut,
        "weekly_kcal": weekly_kcal,
        "weekly_weight": weekly_weight,
        "weekly_water": weekly_water,
        "weekly_dry": weekly_dry,
        "weekly_ash": weekly_ash,
        "weekly_fibre": weekly_fibre,
        "weekly_nfe": weekly_nfe,
        "weekly_marine_oil": weekly_marine_oil,
        "weekly_k1": weekly_k1,
        "weekly_k2": weekly_k2,
        "weekly_unitemized_prot": weekly_unitemized_prot,
        "algal_used": algal_used,
        "n6_n3": ratio_n6n3,
        "shorts": shorts,
        "overs": overs,
        "advisories": advisories,
        "hard_violations": violations,
    }


# =============================================================================
# 13. REPORT
# =============================================================================
def _print_meal_block(mk: str, label: str, days: int, sol: dict, ma: dict) -> None:
    print(f"\n{label}  (x{days} day(s)/week)")
    foods = sol["meal_foods"][mk]
    pms = sol["meal_premix_mg"][mk]
    if mk == "egg":
        print(f"  {'whole eggs (omelette)':<30}: {sol['n_egg']:7d} egg(s) = {sol['n_egg'] * EGG_G:.0f} g")
    for fkey in (
        "cod",
        "canned_mackerel",
        "cod_roe",
        "cod_liver_oil",
        "kelp",
        "bsfl",
        "mealworms",
        "yeast",
        "pork_apple_crumble",
        "chicken_breast",
        "chicken_thigh",
        "chicken_liver",
        "chicken_heart",
        "beef_strip_steak",
        "beef_liver",
        "beef_heart",
        "beef_spleen",
        "mussels",
        "eggshells",
        "bone_flour",
        "ghee",
        "wheat_germ_oil",
        "sunflower_oil",
        "algal_oil",
        "water",
    ):
        g = foods.get(fkey, 0.0)
        if g > 1e-4:
            print(f"  {FOODS[fkey].label:<30}: {g:7.2f} g")
    if mk == "egg":
        ins_tot = foods.get("bsfl", 0.0) + foods.get("mealworms", 0.0)
        print(f"  {'  [total insect flours]':<30}: {ins_tot:7.2f} g   (cap <= {MAX_INSECT_FLOUR_G_PER_DAY:.1f} g)")
    for slug, mg in pms.items():
        if not PREMIX_MAP[slug].uniform_daily and mg > 1e-3:
            print(f"  {PREMIX_MAP[slug].name:<30}: {mg:7.1f} mg  ({mg / 1000:.3f} g)")
    w, wat, dm, kcal = ma["weight"], ma["water"], ma["dry"], ma["kcal"]
    cap = ma["nut"]["calcium"] / max(ma["nut"]["phosphorus"], 1e-9)
    print(
        f"  -> served: {w:6.1f} g | {kcal:5.0f} kcal | "
        f"{100 * wat / max(w, 1e-9):4.1f}% water | {dm:5.1f} g DM | Ca:P {cap:.2f}:1"
    )


def report(sol: dict, audit: dict) -> None:
    schedule: Schedule = sol["schedule"]
    kcal = audit["weekly_kcal"]
    dm = audit["weekly_dry"]
    k1000, dm100 = kcal / 1000.0, dm / 100.0

    print("=" * 92)
    print(f"CHOSEN WEEKLY PLAN : {schedule.label}   (Round {'2' if ENABLE_BEEF or ENABLE_BONE_FLOUR else '1: no beef/bone flour'})")
    print(
        f"Energy             : {kcal:.1f} kcal/day (FEDIAF cat 4/8.5/4 on NFE)   target {KCAL_PER_DAY:.0f}"
    )
    print(
        f"FEDIAF basis       : adult cat, {DIET_FORM} diet, {MER:.0f} kcal/kg BW^0.67 ({DENSITY_BASIS}); "
        f"cat actual MER {ACTUAL_MER:.0f}"
    )
    print(
        f"Solver             : SCIP {scip.Model().version():.2f} Convex MIQP "
        f"(gap1={sol['gap1']:.2e}, gap2={sol['gap2']:.2e}, {sol['solve_s']:.2f} s) | "
        f"Tier-1 L1={sol['tier1_l1']:.5f}, J1={sol['tier1_j1']:.5f}"
    )
    if sol.get("highs_l1") is not None:
        print(
            f"HiGHS cross-check  : exact MILP Tier-1 L1 lower bound = {sol['highs_l1']:.5f} "
            f"({sol['highs_status']})"
        )
    print(
        f"Raw-table audit    : {'PASS (0 hard violations)' if not audit['hard_violations'] else 'FAIL: ' + '; '.join(audit['hard_violations'])}"
    )
    print("=" * 92)

    # ---- per-meal recipes ---------------------------------------------------
    for mk, lbl, mdays in schedule.active_meals():
        _print_meal_block(mk, lbl, mdays, sol, audit["meals"][mk])

    # ---- uniform daily supplements & premix ---------------------------------
    print("\nUNIFORM DAILY SUPPLEMENTS & PREMIX  (same dose every day, all 7 days)")
    for fkey, g in sol["daily_foods"].items():
        if g > 1e-4:
            print(f"  {FOODS[fkey].label:<38}: {g:7.2f} g/day")
    for p in PREMIX:
        if p.uniform_daily:
            mg = sol["daily_premix_mg"].get(p.slug, 0.0)
            elems = ", ".join(
                f"{mg * c:.3g} {SPEC[k].internal.replace('IU_E', 'IU')} {SPEC[k].label}"
                for k, c in p.contents_per_mg.items()
            )
            print(f"  {p.name:<38}: {mg:7.2f} mg/day -> {elems}")

    # ---- weekly shopping list -----------------------------------------------
    print("\nWEEKLY SHOPPING LIST  (total raw/as-weighed for 7 days)")
    totals_g: dict[str, float] = {}
    for mk, _lbl, mdays in schedule.active_meals():
        for fkey, g in sol["meal_foods"][mk].items():
            if fkey == "water" or g <= 1e-4:
                continue
            totals_g[fkey] = totals_g.get(fkey, 0.0) + mdays * g
    for fkey, tot in sorted(totals_g.items(), key=lambda kv: -kv[1]):
        extra = f"  ({sol['n_egg'] * schedule.egg} whole eggs)" if fkey == "egg" else ""
        print(f"  {FOODS[fkey].label:<34}: {tot:7.1f} g/week{extra}")
    for p in PREMIX:
        tot_mg = sum(
            mdays * sol["meal_premix_mg"][mk].get(p.slug, 0.0)
            for mk, _lbl, mdays in schedule.active_meals()
        )
        if tot_mg > 1e-3:
            print(f"  {p.name:<34}: {tot_mg:7.1f} mg/week ({tot_mg / 1000:.2f} g)")

    # ---- FEDIAF compliance --------------------------------------------------
    print("\n" + "-" * 92)
    print("FEDIAF 2025 COMPLIANCE - WEEKLY AVERAGE  (minima & (N) maxima per 1000 kcal ME)")
    print("-" * 92)
    print(f"{'nutrient':<30}{'min':>10}{'actual':>12}{'max':>11}  unit   status")
    group = None
    for n in NUTRIENTS:
        lo, hi = n.fediaf_min(), n.fmax_kcal
        if lo is None and hi is None:
            continue
        if n.group != group:
            group = n.group
            print(f"  [{group}]")
        act = audit["weekly_nut"][n.key] / n.f2i / k1000
        if n.key in DATA_MISSING:
            st = "NO DATA"
        elif n.advisory_only and lo is not None and act < lo * 0.995:
            st = f"ADVISORY ({100 * act / lo:.0f} %)"
        elif lo is not None and act < lo * 0.995:
            st = f"SHORT ({100 * act / lo:.0f} %)"
        elif hi is not None and act > hi * 1.005:
            st = f"OVER ({100 * act / hi:.0f} % of max)"
        else:
            st = "ok"
        print(
            f"{n.label:<30}{'-' if lo is None else f'{lo:.4g}':>10}{act:>12.4g}"
            f"{'-' if hi is None else f'{hi:.4g}':>11}  {n.unit_label:<5}  {st}"
        )

    print("\nDRY-MATTER CEILINGS (EU Legal Maxima (L) when additive-present; prudent natural caps otherwise)")
    print(f"{'nutrient':<30}{'actual':>12}{'ceiling':>12}  unit/100 g DM  status")
    for n in NUTRIENTS:
        hi_dm_funit, _src = effective_max_dm_funit(n)
        if hi_dm_funit is None:
            continue
        act = audit["weekly_nut"][n.key] / n.f2i / dm100
        if n.key == "vitamin_d3" and not audit["algal_used"]:
            st = "ok (no D3 additive -> 7500 IU/1000 kcal N applies)"
        elif n.key == "selenium" and not HAS_SELENIUM_ADDITIVE:
            st = (
                "ok (natural cap; EU 56.8 L is additive-only)"
                if act <= hi_dm_funit * 1.005
                else f"OVER ({100 * act / hi_dm_funit:.0f} %)"
            )
        else:
            st = "ok" if act <= hi_dm_funit * 1.005 else f"OVER ({100 * act / hi_dm_funit:.0f} %)"
        print(f"{n.label:<30}{act:>12.4g}{hi_dm_funit:>12.4g}  {n.unit_label:<13}{st}")

    # ---- ratios & dynamic rules ---------------------------------------------
    wn = audit["weekly_nut"]
    print("\nRATIOS & DYNAMIC RULES")
    print(
        f"  Ca:P weekly average      : {wn['calcium'] / max(wn['phosphorus'], 1e-9):.2f} : 1"
        f"  (FEDIAF {CA_P[0]:.1f}..{CA_P[1]:.1f}, sweet spot {CA_P_SWEET})"
    )
    for mk, _lbl, _d in schedule.active_meals():
        mn = audit["meals"][mk]["nut"]
        print(
            f"  Ca:P {mk + ' meal':<20}: {mn['calcium'] / max(mn['phosphorus'], 1e-9):.2f} : 1"
            f"  (window {CA_P_MEAL[0]:.2f}..{CA_P_MEAL[1]:.2f})"
        )
    arg_min_i = SPEC["arginine"].min_internal()
    prot_min_i = SPEC["protein"].min_internal()
    assert arg_min_i is not None and prot_min_i is not None
    arg_req = arg_min_i * k1000 + (20.0 * AA_DIGESTIBILITY_MARGIN) * (
        wn["protein"] - prot_min_i * k1000
    )
    print(
        f"  Arginine (protein-adj.)  : need {arg_req:.0f} mg/day, have {wn['arginine']:.0f} mg/day"
    )
    print(
        f"  Tyrosine vs Phenylalanine: Tyr {wn['tyrosine']:.0f} mg vs Phe {wn['phenylalanine']:.0f} mg"
        f"  ({'Tyr >= Phe (black-coat optimal)' if wn['tyrosine'] >= wn['phenylalanine'] else 'Tyr < Phe'})"
    )
    e_floor = SPEC["vitamin_e"].min_internal() * k1000
    need_oil = e_floor + VIT_E_IU_PER_G_MARINE_OIL * audit["weekly_marine_oil"]
    need_unsat = (
        e_floor
        + VIT_E_IU_PER_G_PUFA * wn["polyunsaturated"]
        + VIT_E_IU_PER_G_MUFA * wn["monounsaturated"]
    )
    print(
        f"  Vitamin E (marine-oil)   : need {need_oil:.2f} IU/day, have {wn['vitamin_e']:.2f} IU/day"
        f"  (marine oil {audit['weekly_marine_oil']:.2f} g/day)"
    )
    print(
        f"  Vitamin E (PUFA+MUFA)    : need {need_unsat:.2f} IU/day, have {wn['vitamin_e']:.2f} IU/day"
        f"  (purified Vit E {sol['daily_premix_mg'].get('vit_e', 0.0):.2f} mg/day)"
    )
    kelp_weekly_avg_g = (
        schedule.fish / DAYS * sol["meal_foods"].get("fish", {}).get("kelp", 0.0)
    )
    kelp_i_ug = kelp_weekly_avg_g * COEFF.get("kelp", {}).get("iodine", 0.0) * 1000.0
    total_i_ug = wn["iodine"] * 1000.0
    print(
        f"  Iodine breakdown         : total {total_i_ug:.1f} ug/day "
        f"({total_i_ug / k1000:.0f} ug/1000 kcal, min {SPEC['iodine'].fediaf_min() * 1000:.0f} ug) | "
        f"natural food {total_i_ug - kelp_i_ug:.1f} ug + kelp {kelp_i_ug:.1f} ug"
    )
    if kelp_weekly_avg_g > 1e-4:
        print(
            "  WARNING (kelp iodine)    : kelp table is RAW wet kelp (500 ug I/g); do NOT substitute "
            "dried pet kelp powder without matching your jar's certified iodine concentration!"
        )
    print(
        f"  Vitamin K breakdown      : K1 {audit['weekly_k1'] * 1000:.2f} ug/day + "
        f"K2 (MK-4) {audit['weekly_k2'] * 1000:.2f} ug/day = "
        f"{(audit['weekly_k1'] + audit['weekly_k2']) * 1000:.2f} ug/day "
        f"({(audit['weekly_k1'] + audit['weekly_k2']) * 1000 / k1000:.1f} ug/1000 kcal)"
    )

    # ---- vet fidelity -------------------------------------------------------
    print("\n" + "-" * 92)
    print(f"FAT & MACRO PROFILE vs VET SHEET (vet x {VET_SCALE:.2f}, per day)")
    print("-" * 92)
    print(f"{'nutrient':<30}{'target':>12}{'actual':>12}{'%':>8}  unit")
    for n in NUTRIENTS:
        if n.group not in ("fats", "macros") or n.vet_target() is None:
            continue
        t, a = n.vet_target(), wn[n.key]
        print(f"{n.label:<30}{t:>12.4g}{a:>12.4g}{100 * a / t:>7.0f}%  {n.internal}")
    print(
        f"{'n-6 : n-3':<30}{'5.5':>12}{audit['n6_n3']:>12.2f}"
        f"{'':>8}  (window {N6_N3[0]}-{N6_N3[1]})"
    )

    # ---- physical summary + NRC energy cross-check --------------------------
    w, wat = audit["weekly_weight"], audit["weekly_water"]
    prot, fat = wn["protein"], wn["fat"]
    carb, ash = wn["carbs"], audit["weekly_ash"]
    fib, nfe = audit["weekly_fibre"], audit["weekly_nfe"]
    nrc = nrc_me_kcal(prot, fat, nfe, fib, dm, w)
    print("\n" + "-" * 92)
    print(
        f"Average day : {w:.1f} g served ({100 * wat / w:.1f}% water), "
        f"{dm:.1f} g DM, {kcal:.1f} kcal, {kcal / dm:.2f} kcal/g DM"
    )
    print(
        f"DM basis    : protein {100 * prot / dm:.1f}%, fat {100 * fat / dm:.1f}%, "
        f"carbs {100 * carb / dm:.1f}% (fibre {100 * fib / dm:.1f}%), "
        f"ash {100 * ash / dm:.1f}%   (vet: 61.1 / 24.0 / 2.0% NFE)"
    )
    print(
        f"Energy check: NRC 4-step (fibre-adjusted) = {nrc:.1f} kcal vs "
        f"{kcal:.1f} kcal linear ({100 * (nrc - kcal) / kcal:+.1f}%)"
    )
    print(
        f"Data note   : {audit['weekly_unitemized_prot']:.1f} g/day "
        f"({100 * audit['weekly_unitemized_prot'] / max(prot, 1e-9):.1f}% of protein) is in "
        "proteins['others'] (unitemized AAs in canned mackerel / cod roe / mealworms Arg+Trp / pork+apple topper)."
    )

    # ---- shortfalls / excesses / data blind spots ---------------------------
    if audit["shorts"] or audit["overs"]:
        print("\n" + "-" * 92)
        print("CORE FEDIAF SHORTFALLS / EXCESSES")
        print("-" * 92)
        for n, lim, a, u in audit["shorts"]:
            print(f"  SHORT {n.label:<28}: {a:.4g} vs min {lim:.4g} {u}")
        for n, lim, a, src, u in audit["overs"]:
            print(f"  OVER  {n.label:<28}: {a:.4g} vs max {lim:.4g} {u}  [{src}]")
    if audit["advisories"]:
        print("\n" + "-" * 92)
        print("NON-FEDIAF ADVISORIES")
        print("-" * 92)
        for n, lim, a, u in audit["advisories"]:
            print(
                f"  NOTE  {n.label:<28}: {a:.4g} vs ref {lim:.4g} {u}"
                "  [AAFCO >25% fish advisory; FEDIAF Table III-4b sets no numeric K min]"
            )


# =============================================================================
# 14. MAIN
# =============================================================================
def _startup_notes() -> None:
    for f in MISSING_TABLES:
        print(f"NOTE: nutrients.{f.table} not found -> '{f.key}' disabled.")
    if TABLE_PROBLEMS:
        print("NOTE: table sanity check:")
        for p in TABLE_PROBLEMS:
            print("   -", p)
    if MISSING_TIERS:
        print("NOTE: cooking used default retention tier for:")
        for t in sorted(MISSING_TIERS):
            print("   -", t)
    print(
        f"Shape : {SERVED_G_PER_DAY:.1f} g served, {DRY_MATTER_G_PER_DAY:.1f} g DM -> "
        f"{100 * _IMPLIED_MOISTURE:.1f}% water (allowed {100 * MOISTURE[0]:.0f}-{100 * MOISTURE[1]:.0f}%), "
        f"{KCAL_PER_DAY / DRY_MATTER_G_PER_DAY:.2f} kcal/g DM"
    )
    bw067 = CAT_BW_KG**0.67
    lo_mer, hi_mer = LIFESTYLE_MER[CAT_LIFESTYLE]
    print(
        f"Energy: {KCAL_PER_DAY:.0f} kcal/day = {ACTUAL_MER:.0f} kcal/kg BW^0.67 "
        f"(FEDIAF '{CAT_LIFESTYLE}': {lo_mer:.0f}-{hi_mer:.0f} = "
        f"{lo_mer * bw067:.0f}-{hi_mer * bw067:.0f} kcal/day -> "
        f"{'OK' if lo_mer <= ACTUAL_MER <= hi_mer else 'OUT OF BAND'})"
    )


def main() -> None:
    _startup_notes()
    schedules = enumerate_schedules()
    if not schedules:
        raise SystemExit("No valid weekly schedule for the configured day-count ranges.")

    results = []
    for sched in schedules:
        sol = solve_schedule(sched)
        if not sol["status"].startswith("optimal"):
            print(f"[{sched.label}] -> {sol['status']}")
            continue
        if CROSS_CHECK_HIGHS:
            hc = highs_cross_check_tier1_l1(sched)
            sol["highs_l1"] = hc["l1_min"]
            sol["highs_status"] = hc["status"]
        audit = audit_solution_from_raw_tables(sol) if VERIFY_RAW_TABLES else None
        sol["audit"] = audit
        results.append(sol)

    if not results:
        print("No feasible plan found. Check tolerances or ingredient upper bounds.")
        return

    def rank_key(r: dict):
        return (round(r["tier1_j1"], 5), round(r["tier2_opt"], 5))

    ranked = sorted(results, key=rank_key)
    best = ranked[0]

    print("\n" + "=" * 92)
    print("SCHEDULE COMPARISON (ranked by Tier-1 FEDIAF convex violation, then Tier-2 quality)")
    print("=" * 92)
    print(
        f"  {'schedule':<30}{'T1 J1':>9}{'T1 L1':>9}{'HiGHS L1':>10}"
        f"{'T2 score':>10}{'VitE mg':>9}{'short/ov':>10}  audit"
    )
    for r in ranked:
        aud = r["audit"]
        so = f"{len(aud['shorts'])}/{len(aud['overs'])}" if aud else "-"
        ok = "PASS" if (aud and not aud["hard_violations"]) else "FAIL"
        hl1 = f"{r['highs_l1']:9.5f}" if r.get("highs_l1") is not None else f"{'-':>9}"
        mark = " <- best" if r is best else ""
        print(
            f"  {r['schedule'].label:<30}{r['tier1_j1']:9.5f}{r['tier1_l1']:9.5f}"
            f"{hl1:>10}{r['tier2_opt']:10.4f}{r['daily_premix_mg'].get('vit_e', 0.0):9.2f}"
            f"{so:>10}  {ok}{mark}"
        )
    print()
    report(best, best["audit"])

    # Also summarize runner-up schedules concisely so the user sees all 3 options.
    if len(ranked) > 1:
        print("\n" + "=" * 92)
        print("RUNNER-UP SCHEDULE SUMMARIES")
        print("=" * 92)
        for r in ranked[1:]:
            aud = r["audit"]
            sh_txt = ", ".join(
                f"{n.key} ({100 * a / lim:.0f}%)" for n, lim, a, _u in aud["shorts"]
            ) or "none"
            ov_txt = ", ".join(
                f"{n.key} ({100 * a / lim:.0f}%)" for n, lim, a, _s, _u in aud["overs"]
            ) or "none"
            extras = []
            for mk, _l, _d in r["schedule"].active_meals():
                for fk in ("mussels", "cod_roe", "kelp"):
                    val = r["meal_foods"][mk].get(fk, 0.0)
                    if val > 1e-3:
                        extras.append(f"{fk}:{val:.2g}g")
            print(
                f"  [{r['schedule'].label}] eggs={r['n_egg']}/day | "
                f"VitE={r['daily_premix_mg'].get('vit_e', 0):.2f} mg/d | "
                f"extras=({', '.join(extras) or 'none'}) | "
                f"short: {sh_txt} | over: {ov_txt}"
            )


if __name__ == "__main__":
    main()
