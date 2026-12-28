# Cat Diet Optimizer — Requirements, Mathematical Formulation & Solver Evaluation

> **Scope:** Round 1 rework of `run_optimizer.py` for Sirio (`4.22 kg`, `270 kcal/day` FEDIAF cat ME, `233.4 g/day` served, `59.2 g/day` DM), FEDIAF 2025 compliant (adult cat, wet diet, conservative `75 kcal/kg BW^0.67` nutrient-density column). Beef, beef organs, and bone flour are excluded in Round 1 while keeping the model architecture ready to enable them in Round 2.

---

## 1. Formal Requirements

### 1.1 Weekly Meal-Type Structure
A 7-day week is partitioned into three distinct meal types $m \in \mathcal{M} = \{\text{fish}, \text{egg}, \text{chicken}\}$:

1. **Fish days:** $d_{\text{fish}} \in \{1, 2\}$
2. **Egg + insect flour (omelette) days:** $d_{\text{egg}} \in \{3, 4\}$
3. **Flesh meat days:** $d_{\text{meat}} \in \{1, 2\}$ — in Round 1, all meat days are **chicken days** ($d_{\text{chicken}} = d_{\text{meat}},\; d_{\text{beef}} = 0$).
4. **Week partition:** $d_{\text{fish}} + d_{\text{egg}} + d_{\text{chicken}} = 7$.

The exact set of feasible Round 1 weekly schedules has cardinality 3:
$$\mathcal{S}_1 = \Bigl\{ (2,\,3,\,2),\; (1,\,4,\,2),\; (2,\,4,\,1) \Bigr\}$$
where each triple is $(d_{\text{fish}},\, d_{\text{egg}},\, d_{\text{chicken}})$.

*(Round 2 extensibility: when beef is enabled later with $d_{\text{chicken}} \ge 1$ and $d_{\text{chicken}} + d_{\text{beef}} \in \{1, 2\}$, the enumerated schedule set grows to at most 5 quadruples.)*

### 1.2 Ingredient Scope, Preparation & Day-Assignment Rules

| Ingredient (`key`) | Round 1 | Preparation & Thermal Model | Fish Day | Egg+Insect Day | Chicken Day | Portion / Practicality Rule |
|---|:---:|---|:---:|:---:|:---:|---|
| `cod` | Yes | Raw (as weighed) | Allowed | 0 | 0 | Semi-continuous: $0$ or $\ge 15\text{ g}$ (`hi=200 g`); capped `cod <= 2.5 * canned_mackerel` (matches user's `200:85` ratio) |
| `canned_mackerel` | Yes | Canned (already cooked; no extra degradation) | **Required** | 0 | 0 | Mandatory $\ge 50\text{ g}$ (`hi=150 g`) on fish days for palatability |
| `cod_roe` | Yes | Raw | Allowed | 0 | 0 | Fish days only; optional & capped low for cost: $0$ or $[5, 10]\text{ g}$ (gentle Tier-2 price penalty) |
| `cod_liver_oil` | Yes | Raw (marine oil) | Allowed | 0 | 0 | Fish days only (`hi=2.0 g`) |
| `kelp` | Yes | Raw wet kelp (`81.6%` water; `500 ug I/g`) | Allowed | 0 | 0 | Fish days only; optional iodine fallback: $0$ or $[0.05, 0.5]\text{ g}$ (strong Tier-2 safety/parsimony penalty) |
| `egg` | Yes | Cooked (omelette, 15% water loss) | 0 | **Required** | 0 | Indivisible whole eggs: $n_{\text{egg}} \in \{1, 2\}$ ($50\text{ g}$ each) |
| `bsfl` | Yes | Cooked (inside omelette, 15% water loss) | 0 | Allowed | 0 | Combined `bsfl + mealworms` $\in [1.0,\, 15.0]\text{ g/day}$ |
| `mealworms` | Yes | Cooked (inside omelette, 15% water loss) | 0 | Allowed | 0 | Combined `bsfl + mealworms` $\in [1.0,\, 15.0]\text{ g/day}$ |
| `yeast` | Yes | Cooked (inside omelette, 15% water loss) | 0 | **Required** | 0 | Egg days only (inside omelette), $\ge 2.0\text{ g}$ (`hi=8.0 g`) to help mask insect flour taste |
| `chicken_breast` | Yes | Raw | 0 | 0 | Allowed | Semi-continuous: $0$ or $[15, 220]\text{ g}$; combined `chicken_breast + chicken_thigh >= 60 g` |
| `chicken_thigh` | Yes | Raw (dark meat) | 0 | 0 | Allowed | Semi-continuous: $0$ or $[15, 220]\text{ g}$; combined `chicken_breast + chicken_thigh >= 60 g` |
| `chicken_liver` | Yes | Raw | 0 | 0 | Allowed | Chicken days only; eco-friendly whole organ: `0` or `1` whole liver (`44.0 g`) |
| `chicken_heart` | Yes | Raw | 0 | 0 | Allowed | Chicken days only; eco-friendly whole organ: `0` or `1` whole heart (`6.1 g`) |
| `mussels` | Yes | Cooked (boiled, 30% water loss) | Allowed | **0** | Optional (off by default) | Optional & capped low on fish days: $0$ or $[10, 40]\text{ g}$; excluded from egg days |
| `eggshells` | Yes | Raw (`mass_from_table=False`) | Allowed | Allowed | Allowed | Per-meal dose to balance Ca:P on each meal type |
| `ghee` | Yes | Raw / pan fat (anhydrous butterfat) | Allowed | **Required** | Allowed | $\ge 1.0\text{ g}$ on egg days (omelette cooking & palatability); $0$ or $[0.5, 5.0]\text{ g}$ on other days |
| `wheat_germ_oil` | Yes | Raw drizzle (added after cooking) | Allowed | Allowed | Allowed | $0$ or $[0.25, 3.0]\text{ g}$ (natural Vitamin E source: `2.23 IU/g`) |
| `sunflower_oil` | Yes | Raw drizzle (high-oleic) | Allowed | Allowed | Allowed | $0$ or $[0.5, 8.0]\text{ g}$; mandatory daily sum `sunflower_oil + wheat_germ_oil + ghee >= 1.0 g` every day |
| `algal_oil` | Yes | Raw (marine oil, contains added D3) | Allowed | Allowed | Allowed | Per-meal dose allowed any day (`hi=2.0 g`; triggers EU `227 IU/100 g DM` D3 limit if `> 0`) |
| `spirulina` | Yes | Raw | Allowed | Allowed | Allowed | Uniform daily scoop every day ($0 \le x_{\text{spirulina}} \le 2.0\text{ g/day}$) |
| `water` | Yes | Raw (hydration / broth) | Allowed | Allowed | Allowed | Per-meal hydration to match wet-food shape |
| `salt` (premix NaCl) | Yes | Raw (purified) | 0 | Allowed | 0 | **Omelette days only** |
| `taurine` (premix) | Yes | Raw (purified) | Allowed | Allowed | Allowed | Uniform daily dose every day |
| `vit_e` (premix) | Yes | Raw (purified, `dl-α-tocopheryl acetate`) | Allowed | Allowed | Allowed | Uniform daily dose every day, **minimized as much as possible** (`0.00 mg` attained via wheat germ oil) |
| `beef_liver`, `beef_heart`, `beef_spleen` | **Optional fallback (off)** | Raw | 0 | 0 | Toggle (`ENABLE_BEEF_ORGANS_ON_CHICKEN`) | Not needed in Round 1 (`0.00000` FEDIAF violation without them); ready to toggle on |
| `beef_strip_steak`, `bone_flour` | **No (Round 2)** | — | 0 | 0 | 0 | Excluded in Round 1; retained in food registry for Round 2 |

### 1.3 Nutritional, Physical, and Safety Requirements (FEDIAF 2025)
1. **Energy (FEDIAF §7.2.2.2 b cat linear ME: $4\,\text{CP} + 8.5\,\text{CF} + 4\,\text{NFE}$):**
   - Weekly average energy within $\pm 4\%$ of $270\text{ kcal/day}$ (`[259.2, 280.8] kcal/day`).
   - Each meal type $m$ within $\pm 40\%$ hard band (`[162, 378] kcal`) and softly penalized outside $\pm 15\%$ (`[229.5, 310.5] kcal`) plus smooth quadratic tracking toward $270\text{ kcal}$.
   - Post-hoc cross-check against the nonlinear NRC 4-step fiber-adjusted ME equation.
2. **Physical portion shape:**
   - Weekly average dry matter within $\pm 15\%$ of $59.2\text{ g/day}$ (`[50.32, 68.08] g/day`).
   - Each meal type served weight within $\pm 12\%$ of $233.4\text{ g}$ (`[205.4, 261.4] g`).
   - Each meal type moisture within `[68.6%, 80.6%]` (clamped inside `[60%, 86%]`, matching wet-diet basis $>60\%$).
3. **FEDIAF 2025 minima (Table III-4b, adult cat, 75 kcal/kg $\text{BW}^{0.67}$ column, wet-diet columns for taurine & selenium):**
   - Applied on the **weekly average per 1000 kcal ME**.
   - Essential amino acids scaled by $\alpha_{\text{AA}} = 1.10$ (FEDIAF §3.2.1 low-digestibility margin when insect chitin is present).
   - Protein-adjusted arginine rule (FEDIAF §3.3.2 / Table VII-13): $+20\alpha_{\text{AA}}\text{ mg}$ arginine per gram of crude protein above the FEDIAF protein minimum.
4. **FEDIAF nutritional maxima (N), NRC SUL, prudent caps, and EU legal maxima (L) (FEDIAF §3.1.3):**
   - Per-1000-kcal maxima for Vitamin A (`100,000 IU` N), Vitamin D3 (`7,500 IU` N), Sodium (`3.75 g` footnote e), EPA+DHA (`2.80 g` NRC SUL), and prudent caps on Ca (`5.0 g`), P (`4.0 g`), Mg (`0.40 g`). *(Neither FEDIAF 2025 nor NRC 2006 sets a feline dietary cholesterol maximum; cholesterol is tracked softly in Tier 2 against the vet sheet.)*
   - Dry-matter basis EU legal maxima (Table III-4a, per `100 g DM`) apply legally **only when the element is added as a feed additive** (FEDIAF §3.1.3):
     - **Iron (`68.18 mg` L)** applies unconditionally (fortified nutritional yeast adds Fe); **Cu (`2.80 mg`), I (`1.10 mg`), Mn (`17.0 mg`), Zn (`22.70 mg`)** are retained as conservative ceilings.
     - **Selenium:** Round 1 adds **zero selenium additive** (and every natural animal food in `nutrients/` sits at `87–395 µg Se / 100 g DM`). Applying the additive-only EU limit `56.8 µg/100 g DM` to unfortified natural meat/fish is legally inapplicable and mathematically distorts dry matter; Round 1 uses a prudent natural-food ceiling (`250 µg / 100 g DM`, well below NRC safe tolerances), and automatically reverts to `56.8 µg / 100 g DM` if a Se premix is ever enabled.
     - **Vitamin D3 (`227 IU / 100 g DM` L):** modeled with an **exact binary conditional indicator** $y_{\text{D3\_add}} \in \{0, 1\}$ that activates `227 IU / 100 g DM` **if and only if** `algal_oil > 0` (Norsan algal oil adds synthetic D3); when `algal_oil = 0`, only natural fish/egg D3 is present and FEDIAF's `7,500 IU / 1000 kcal` (N) limit applies.
5. **Full Tier-1 Iodine & Non-FEDIAF Vitamin K Advisory:**
   - **`iodine` (Promoted to Full Tier 1 Core FEDIAF 2025):** All 23 curated non-insect nutrient tables now carry literature-cited iodine concentrations (Matvaretabellen, Frida, ANSES CIQUAL, USDA/FDA/ODS). Both the FEDIAF minimum (`0.43 mg / 1000 kcal`) and the EU dry-matter maximum (`1.10 mg / 100 g DM`) are enforced directly in Tier 1. Raw `kelp` (`500 ug I/g`) is available as a strongly penalized safety fallback on fish days (`W_KELP_ACTIVE = 1.0`, `W_KELP_PER_G = 5.0`) so natural fish + egg iodine is always preferred first.
   - **`vitamin_k` (`K1 + K2`):** FEDIAF Table III-4b sets no numeric Vitamin K minimum (`25 µg/1000 kcal` is AAFCO's `>25% fish` advisory). Tracked softly in Tier 2 advisory (`advisory_only=True`) and reported with full K1 + K2 (MK-4) breakdown.
6. **Ratios & dynamic oxidation rules:**
   - **Ca:P ratio:** weekly average in $[1.0, 2.0]$ (soft sweet spot `1.25 : 1`); each meal type $m$ in $[0.95, 2.10]$ so no single day swings sharply.
   - **$\omega$-6 : $\omega$-3 fatty acid ratio:** weekly average in $[2.5, 12.0]$ (vet target `5.5 : 1`).
   - **Vitamin E dynamic floors (two simultaneous rules):**
     - Marine-oil rule (FEDIAF §3.3.2): $\text{VitE} \ge \text{VitE}_{\min} + 7.5\,\text{IU/g} \times (\text{cod\_liver\_oil} + \text{algal\_oil})$.
     - Unsaturated-fat rule: $\text{VitE} \ge \text{VitE}_{\min} + 1.0\,\text{IU/g}\cdot\text{PUFA} + 0.15\,\text{IU/g}\cdot\text{MUFA}$.
7. **Lexicographic Priority Hierarchy:**
   - **Tier 1 (Core FEDIAF 2025 & Legal Compliance):** Minimize weighted shortfalls/excesses against all **38** core FEDIAF Table III-4b minima (including iodine), nutritional/legal/prudent maxima (including conditional D3 additive limit), Ca:P bands, protein-adjusted arginine, and dual Vitamin E floors.
   - **Tier 2 (Purified Vitamin E Minimization + Vet Profile Fidelity + Balance + Advisory & Safety/Simplicity):** Lock Tier 1 at its proven global optimum, then smoothly minimize purified `vit_e`, weekly & per-meal energy deviation, Ca:P sweet-spot deviation, vet fatty-acid/macro deviations ($L_2 + L_1$, normalized by `cap` for excesses), fixed-scale advisory tracking (`vitamin_k`), safety/cost penalties (`kelp`, `cod_roe`, `mussels`), and parsimony penalties on optional binaries.

---

## 2. Mathematical Formulation & Real Numeric Examples

### 2.1 Index Sets and Per-Gram Coefficients
Fix one weekly schedule $s = (d_{\text{fish}}, d_{\text{egg}}, d_{\text{chicken}}) \in \mathcal{S}_1$.

For each ingredient $i \in \mathcal{I}$, let its post-preparation (raw or cooked with `renormalize=False`) per-1-gram-raw coefficients be:
- $e_i$: metabolizable energy ($\text{kcal/g raw}$),
- $w_i, h_i, \delta_i$: served weight, water mass, dry matter ($\text{g/g raw}$), with $\delta_i = \max(0, w_i - h_i)$,
- $c_{i,k}$: nutrient $k$ content per gram raw (in model internal units: `g`, `mg`, or `IU_E`),
- $\mathcal{I}_m \subseteq \mathcal{I}$: the subset of ingredients permitted on meal type $m \in \mathcal{M}$.

**Real coefficients from `nutrients/*.py` (with omelette 15% water loss, mussels 30% water loss, chicken & cod raw):**

| Ingredient $i$ | $e_i$ (kcal/g) | $w_i$ (g/g) | $\delta_i$ (g/g) | Ca (mg/g) | P (mg/g) | Zn (mg/g) | Cu (mg/g) | I (µg/g) | Vit E (IU/g) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cod` (raw) | 0.725 | 0.997 | 0.186 | 0.160 | 2.030 | 0.0045 | 0.0002 | 1.800 | 0.0095 |
| `canned_mackerel` | 1.463 | 1.004 | 0.312 | 2.407 | 3.007 | 0.0102 | 0.0015 | 0.300 | 0.0153 |
| `cod_roe` (raw) | 1.149 | 1.006 | 0.266 | 0.080 | 4.030 | 0.0450 | 0.0012 | 1.950 | 0.1535 |
| `cod_liver_oil` (raw) | 8.500 | 1.000 | 1.000 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.000 | 0.0000 |
| `kelp` (raw wet) | 0.448 | 1.001 | 0.185 | 1.700 | 0.400 | 0.0120 | 0.0010 | 500.000 | 0.0134 |
| `egg` (cooked omelette) | 1.303 | 0.870 | 0.240 | 0.538 | 1.901 | 0.0124 | 0.0007 | 0.432 | 0.0107 |
| `bsfl` (cooked omelette) | 4.505 | 1.001 | 0.956 | 19.423 | 7.328 | 0.7991 | 0.0189 | 0.000 | 0.0000 |
| `mealworms` (cooked omelette) | 4.432 | 0.914 | 0.914 | 1.139 | 5.640 | 0.2034 | 0.0582 | 0.000 | 0.0121 |
| `yeast` (cooked omelette) | 2.930 | 0.976 | 0.923 | 1.823 | 10.705 | 0.0000 | 0.0000 | 0.000 | 0.0000 |
| `chicken_breast` (raw) | 1.123 | 1.002 | 0.263 | 0.053 | 2.133 | 0.0068 | 0.0004 | 0.010 | 0.0083 |
| `chicken_thigh` (raw) | 1.138 | 1.010 | 0.248 | 0.071 | 1.850 | 0.0158 | 0.0006 | 0.030 | 0.0026 |
| `chicken_liver` (raw) | 1.116 | 1.000 | 0.235 | 0.080 | 2.973 | 0.0267 | 0.0050 | 0.020 | 0.0104 |
| `chicken_heart` (raw) | 1.443 | 1.000 | 0.264 | 0.164 | 1.803 | 0.0656 | 0.0033 | 0.020 | 0.0000 |
| `mussels` (boiled) | 0.776 | 0.749 | 0.185 | 0.250 | 1.891 | 0.0154 | 0.0009 | 1.382 | 0.0067 |
| `eggshells` (raw) | 0.072 | 1.000 | 1.000 | 401.000 | 0.990 | 0.0051 | 0.0077 | 0.000 | 0.0000 |
| `ghee` (raw) | 8.467 | 1.000 | 0.998 | 0.040 | 0.031 | 0.0001 | 0.0000 | 0.010 | 0.0417 |
| `wheat_germ_oil` (raw) | 8.500 | 1.000 | 1.000 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.000 | 2.2261 |
| `sunflower_oil` (raw) | 8.501 | 1.000 | 1.000 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.000 | 0.6120 |
| `algal_oil` (raw) | 8.410 | 0.996 | 0.996 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.000 | 0.9701 |
| `spirulina` (raw) | 3.555 | 0.987 | 0.923 | 1.185 | 4.715 | 0.0265 | 0.0610 | 0.200 | 0.0745 |

### 2.2 Decision Variables
- **Continuous meal-specific quantities:** $x_{m,i} \in [0, U_{m,i}]$ (grams raw/as-weighed per day of meal type $m$, for $i \in \mathcal{I}_m$).
  - Mandatory daily culinary oil/fat sum: $x_{m,\text{sunflower\_oil}} + x_{m,\text{wheat\_germ\_oil}} + x_{m,\text{ghee}} \ge 1.0\text{ g}$ for every $m \in \mathcal{M}$, plus $x_{\text{egg},\text{ghee}} \ge 1.0\text{ g}$ for cooking the omelette.
  - For omelette salt (in mg, better conditioned than g): $x_{\text{egg},\text{salt}} \in [0, 1500]\text{ mg}$ ($0$ on fish and chicken days).
- **Uniform daily supplements (identical dose every day):**
  - $x_{\text{spirulina}} \in [0, 2.0]\text{ g/day}$,
  - $p_{\text{taurine}} \in [0, 600]\text{ mg/day}$,
  - $p_{\text{vit\_e}} \in [0, 50]\text{ mg/day}$ (where $1\text{ mg} = 1\text{ IU}$ `dl-α-tocopheryl acetate`).
- **Integer whole eggs (omelette day):**
  - $n_{\text{egg}} \in \{1, 2\} \subset \mathbb{Z}$, defining $x_{\text{egg},\text{egg}} = 50 \cdot n_{\text{egg}}$.
- **Binary semi-continuous indicators (eliminate micro-portions & enforce whole organs):**
  - For every optional food $(m, i)$ with practical minimum threshold $L_{m,i} > 0$ (e.g., `cod`/`chicken_breast`/`chicken_thigh` $L = 15\text{ g}$, `mussels` $L = 10\text{ g}$, `cod_roe` $L = 5\text{ g}$, `sunflower_oil`/`ghee` $L = 0.5\text{ g}$, `wheat_germ_oil` $L = 0.25\text{ g}$, `kelp` $L = 0.05\text{ g}$, `chicken_liver` $L = U = 44.0\text{ g}$, `chicken_heart` $L = U = 6.1\text{ g}$):
    $$y_{m,i} \in \{0, 1\}, \qquad L_{m,i}\, y_{m,i} \;\le\; x_{m,i} \;\le\; U_{m,i}\, y_{m,i}$$

### 2.3 Linear Aggregation Expressions
For each meal type $m \in \mathcal{M}$:
$$E_m(x) = \sum_{i \in \mathcal{I}_m} e_i\, x_{m,i}, \qquad W_m(x) = \sum_{i \in \mathcal{I}_m} w_i\, x_{m,i}, \qquad H_m(x) = \sum_{i \in \mathcal{I}_m} h_i\, x_{m,i}, \qquad \text{DM}_m(x) = \sum_{i \in \mathcal{I}_m} \delta_i\, x_{m,i}$$
$$N_{m,k}(x) = \sum_{i \in \mathcal{I}_m} c_{i,k}\, x_{m,i}$$
*(with premix mg quantities converted by $10^{-3}\text{ g/mg}$ for mass/DM and directly in mg/IU for nutrient contributions).*

Weekly daily averages (linear because $d_m$ is fixed for schedule $s$):
$$\bar{E}(x) = \frac{1}{7}\sum_{m \in \mathcal{M}} d_m E_m(x), \qquad \overline{\text{DM}}(x) = \frac{1}{7}\sum_{m \in \mathcal{M}} d_m \text{DM}_m(x), \qquad \bar{N}_k(x) = \frac{1}{7}\sum_{m \in \mathcal{M}} d_m N_{m,k}(x)$$

### 2.4 Real Concrete Math Examples of Key Constraints

#### Example 1 — Realistic Palatability, Egg-Day Insect Flour (`<= 15 g/day`), and Eco-Friendly Whole Organs
- **Egg + insect omelette day (no mussels, pan-fried in ghee, wheat germ oil drizzled raw after cooking):**
  $$1.0 \;\le\; x_{\text{egg},\text{bsfl}} + x_{\text{egg},\text{mealworms}} \;\le\; 15.0\text{ g}, \qquad x_{\text{egg},\text{yeast}} \ge 2.0\text{ g}, \qquad x_{\text{egg},\text{ghee}} \ge 1.0\text{ g}, \qquad x_{\text{egg},\text{mussels}} = 0$$
  With $n_{\text{egg}} = 2$ ($100\text{ g}$ raw egg), $12.81\text{ g}$ BSFL + $1.95\text{ g}$ mealworms ($14.76\text{ g}$ total), $2.17\text{ g}$ yeast, $1.00\text{ g}$ ghee, $3.00\text{ g}$ raw wheat germ oil, and $2.00\text{ g}$ spirulina:
  $$E_{\text{egg}} = 100(1.303) + 12.81(4.505) + 1.95(4.432) + 2.17(2.930) + 1.00(8.467) + 3.00(8.500) + 2.00(3.555) \approx 244\text{ kcal}$$
  hitting target daily energy cleanly with zero mussels and zero purified Vitamin E.
- **Fish day (proven palatable mackerel + cod ratio, optional capped mussels/roe/kelp):**
  $$x_{\text{fish},\text{canned\_mackerel}} \ge 50\text{ g}, \qquad x_{\text{fish},\text{cod}} \le 2.5\,x_{\text{fish},\text{canned\_mackerel}}, \qquad x_{\text{fish},\text{mussels}} \le 40\text{ g}, \qquad x_{\text{fish},\text{cod\_roe}} \le 10\text{ g}$$
  At the optimal $(2, 3, 2)$ solution ($173.8\text{ g}$ cod + $72.2\text{ g}$ mackerel = `2.41:1`), natural fish + egg iodine hits **100%** of FEDIAF (`116.1 ug/day`) with **0 g mussels, 0 g cod roe, and 0 g kelp**!
- **Chicken day (eco-friendly 1-bird nose-to-tail whole organs + breast/thigh flexibility):**
  $$x_{\text{chicken},\text{chicken\_breast}} + x_{\text{chicken},\text{chicken\_thigh}} \ge 60\text{ g}, \qquad x_{\text{chicken},\text{chicken\_heart}} = 6.1\,y_{\text{ch\_heart}}, \qquad x_{\text{chicken},\text{chicken\_liver}} = 44.0\,y_{\text{ch\_liver}}$$
  $$x_{\text{chicken},\text{chicken\_liver}} + x_{\text{chicken},\text{chicken\_heart}} \;\le\; x_{\text{chicken},\text{chicken\_breast}} + x_{\text{chicken},\text{chicken\_thigh}}$$

#### Example 2 — Dimensionless Normalized FEDIAF Minimum (Zinc, avoiding $10^9$ ill-conditioning)
FEDIAF 2025 adult wet cat (75-column) requires $L_{\text{Zn}} = 25.0\text{ mg / 1000 kcal ME}$.
At target $E^* = 270\text{ kcal/day}$, the characteristic scale is $R_{\text{Zn}} = 25.0 \times \frac{270}{1000} = 6.75\text{ mg/day}$.

Raw linear constraint (clearing the $\bar{E}(x)$ denominator):
$$\bar{N}_{\text{Zn}}(x) + S_{\text{Zn}} \;\ge\; \frac{25.0}{1000}\,\bar{E}(x)$$
Dividing both sides by $R_{\text{Zn}} = 6.75\text{ mg/day}$ yields the **dimensionless normalized constraint** with dimensionless slack $s_{\text{Zn}} = S_{\text{Zn}} / R_{\text{Zn}} \ge 0$ (representing exact fractional shortfall, e.g. $s_{\text{Zn}} = 0.05 \iff 5\%$ short):
$$\frac{\bar{N}_{\text{Zn}}(x)}{6.75} - \frac{\bar{E}(x)}{270.0} + s_{\text{Zn}} \;\ge\; 0$$
Compare this with **Vitamin K1** ($L_{\text{K1}} = 0.025\text{ mg / 1000 kcal}$, $R_{\text{K1}} = 0.00675\text{ mg/day}$):
- Unnormalized constraint has coefficients $O(10^{-7})$ vs Calcium's $O(400)$ — a **$10^9$ matrix condition ratio**!
- Normalized constraint $\frac{\bar{N}_{\text{K1}}(x)}{0.00675} - \frac{\bar{E}(x)}{270} + s_{\text{K1}} \ge 0$ has RHS $0$ and coefficients $O(10^{-2}\text{ to }10^{0})$ — **6 orders of magnitude better conditioned**!

*Real Zinc budget check on $(2, 3, 2)$:*
- BSFL ($9.9\text{ g} \times 3$ egg days $= 29.7\text{ g/wk}$): $29.7 \times 0.7991 = 23.73\text{ mg/wk}$
- Chicken heart ($70\text{ g} \times 2$ days $= 140\text{ g/wk}$): $140 \times 0.0656 = 9.18\text{ mg/wk}$
- Chicken liver ($30\text{ g} \times 2$ days) + breast ($120\text{ g} \times 2$ days): $1.60 + 1.63 = 3.23\text{ mg/wk}$
- Cod roe ($30\text{ g} \times 2$ days) + mackerel ($120\text{ g} \times 2$ days): $2.70 + 2.45 = 5.15\text{ mg/wk}$
- Mussels ($50\text{ g} \times 5$ days) + eggs ($300\text{ g/wk}$) + spirulina ($14\text{ g/wk}$): $3.85 + 0.84 + 0.37 = 5.06\text{ mg/wk}$
- Total $= 46.35\text{ mg/wk} = 6.62\text{ mg/day}$ vs $6.75\text{ mg/day}$ needed — showing why the optimizer's joint choice of BSFL vs mealworms, chicken heart, cod roe, and optional mussels is mathematically decisive!

#### Example 3 — EU Legal Dry-Matter Maximum (Copper & Zinc)
FEDIAF Table III-4a gives EU legal maxima strictly per `100 g DM`. For Copper ($U_{\text{Cu}}^{\text{DM}} = 2.80\text{ mg / 100 g DM}$, scale $R_{\text{Cu}}^{\text{DM}} = 2.80 \times 0.592 = 1.6576\text{ mg/day}$):
$$\frac{\bar{N}_{\text{Cu}}(x)}{1.6576} - \frac{\overline{\text{DM}}(x)}{59.2} - e_{\text{Cu}}^{\text{DM}} \;\le\; 0, \qquad e_{\text{Cu}}^{\text{DM}} \ge 0$$

#### Example 4 — Weekly and Per-Meal Ca:P Linearized Ratio Constraints
With phosphorus reference scale $P_{\text{ref}} = 0.85 \times 1000 \times \frac{270}{1000} = 229.5\text{ mg/day}$:
- Weekly bounds $[1.0, 2.0]$:
  $$\frac{\bar{N}_{\text{Ca}} - 1.0\,\bar{N}_{\text{P}}}{229.5} + s_{\text{CaP}}^{-} \ge 0, \qquad \frac{\bar{N}_{\text{Ca}} - 2.0\,\bar{N}_{\text{P}}}{229.5} - s_{\text{CaP}}^{+} \le 0$$
- Per-meal bounds $[0.95, 2.10]$ for each $m \in \{\text{fish}, \text{egg}, \text{chicken}\}$:
  $$\frac{N_{m,\text{Ca}} - 0.95\,N_{m,\text{P}}}{229.5} + s_{m,\text{CaP}}^{-} \ge 0, \qquad \frac{N_{m,\text{Ca}} - 2.10\,N_{m,\text{P}}}{229.5} - s_{m,\text{CaP}}^{+} \le 0$$
- *Real kitchen check:* On a chicken day with $140\text{ g}$ breast + $40\text{ g}$ heart + $20\text{ g}$ liver, $N_{\text{chicken,P}} \approx 430\text{ mg}$ and $N_{\text{chicken,Ca}} \approx 16\text{ mg}$. To hit the sweet spot `1.25 : 1` ($538\text{ mg Ca}$), eggshell powder ($401\text{ mg Ca/g}$) needs $x_{\text{chicken},\text{eggshells}} \approx \frac{538 - 16}{401} = 1.30\text{ g}$. By contrast, on a fish day with $120\text{ g}$ canned mackerel (which already contains $289\text{ mg Ca}$ from soft fish bones!), eggshell drops to $\approx 0.75\text{ g}$ — which is why per-meal eggshell dosing is essential.

#### Example 5 — Protein-Adjusted Arginine (FEDIAF §3.3.2)
FEDIAF adds $+20\text{ mg}$ arginine per gram crude protein above the tabulated protein minimum ($83.3\text{ g / 1000 kcal}$), with digestibility factor $\alpha_{\text{AA}} = 1.10$:
- Base arginine min: $L_{\text{arg}} = 3300 \times 1.10 = 3630\text{ mg / 1000 kcal}$ ($R_{\text{arg}} = 980.1\text{ mg/day}$).
- Extra slope: $20 \times 1.10 = 22.0\text{ mg arg / g extra CP}$.
$$\bar{N}_{\text{arg}}(x) + S_{\text{arg}}^{\text{prot}} \;\ge\; 3.630\,\bar{E}(x) + 22.0\Bigl(\bar{N}_{\text{prot}}(x) - 0.0833\,\bar{E}(x)\Bigr) = 22.0\,\bar{N}_{\text{prot}}(x) + 1.7974\,\bar{E}(x)$$
Notice how simplifying reveals a clean positive linear combination of protein and energy! Dividing by $980.1$ normalizes it to $O(1)$.

#### Example 6 — Dual Vitamin E Oxidation Floors & Minimizing Purified Vitamin E
Base FEDIAF Vitamin E floor: $L_{\text{VitE}} = 12.7\text{ IU / 1000 kcal}$ ($R_{\text{VitE}} = 3.429\text{ IU/day}$).
Let $\bar{G}_{\text{marine}}(x) = \frac{d_{\text{fish}}}{7} x_{\text{fish},\text{cod\_liver\_oil}} + \frac{1}{7}\sum_{m} d_m x_{m,\text{algal\_oil}}$ be the weekly-average marine oil mass (g/day). Then:
1. **Fish/marine-oil rule:**
   $$\bar{N}_{\text{VitE}}(x) + S_{E,\text{oil}} \;\ge\; 0.0127\,\bar{E}(x) + 7.5\,\bar{G}_{\text{marine}}(x)$$
2. **Unsaturated-fatty-acid rule:**
   $$\bar{N}_{\text{VitE}}(x) + S_{E,\text{unsat}} \;\ge\; 0.0127\,\bar{E}(x) + 1.0\,\bar{N}_{\text{PUFA}}(x) + 0.15\,\bar{N}_{\text{MUFA}}(x)$$

*Numeric check (supplement-free Vitamin E via cold-pressed wheat germ oil):* On the winning $(2,3,2)$ plan ($2.0\text{ g}$ cod liver oil on 2 fish days $\Rightarrow \bar{G}_{\text{marine}} = 0.57\text{ g/day}$, PUFA $= 3.91\text{ g/day}$, MUFA $= 4.45\text{ g/day}$), Rule 1 requires $3.43 + 7.5(0.57) = 7.71\text{ IU/day}$ and Rule 2 requires $3.43 + 1.0(3.91) + 0.15(4.45) = 8.01\text{ IU/day}$. Raw cold-pressed wheat germ oil (`2.226 IU/g` natural d-α-tocopherol) at `2.3–3.0 g/day` (`2.80 g/day` weekly average $\Rightarrow 6.23\text{ IU/day}$) plus natural tocopherols from fish, eggs, chicken, ghee, and spirulina (`1.78 IU/day`) delivers **`8.01 IU/day`**, driving purified `vit_e` to **`0.00 mg/day` (`0.00 IU/day`)**!

#### Example 7 — Omelette-Only Salt for Chloride & Sodium
Weekly chloride minimum is $0.39\text{ g / 1000 kcal} = 105.3\text{ mg/day} = 737.1\text{ mg/week}$.
With `spirulina` contributing $4.20\text{ mg Cl/g}$ ($58.8\text{ mg/week}$ at $2\text{ g/day}$) and `salt` ($0.6066\text{ mg Cl/mg salt}$) restricted exclusively to omelette days ($d_{\text{egg}} \in \{3, 4\}$):
$$\frac{d_{\text{egg}}}{7} \cdot 0.6066\, x_{\text{egg},\text{salt}} + 4.20\, x_{\text{spirulina}} + S_{\text{Cl}} \;\ge\; 0.39\,\bar{E}(x)$$
For $d_{\text{egg}} = 4$, this requires $x_{\text{egg},\text{salt}} \approx 279\text{ mg}$ ($0.28\text{ g}$) per omelette day!

#### Example 8 — Convex Quadratic ($L_2$) vs Pure $L_1$ Lexicographic Objectives
- **Tier 1 (FEDIAF & Legal Compliance):**
  $$\min \; J_1(s, e) = \sum_{j \in \mathcal{C}_1} w_j \Bigl( v_j + \lambda_1\, v_j^2 \Bigr)$$
  where $v_j \ge 0$ are the normalized dimensionless shortfalls/excesses (minima including iodine, maxima, EU DM legal limits, Ca:P, Arg-protein, Vit E) and $\lambda_1 = 1.0$.
  - When every requirement is attainable (as in all 3 Round-1 schedules after wiring in `chicken_thigh`, `wheat_germ_oil`, `ghee`, `kelp`, and curated iodine values), $J_1^* = 0$ with $v_j = 0\;\forall j$ (identical to pure $L_1$).
  - Under tighter hypothetical restrictions where some nutrient has an unavoidable residual shortfall, the strictly convex $v_j^2$ term prevents bang-bang degeneracy and drives every *attainable* nutrient cleanly to `0`.
- **Tier 2 (Purified Vit E Minimization + Smooth Vet Fidelity + Meal Balance + Safety & Simplicity):**
  Lock Tier 1:
  $$J_1(s, e) \;\le\; J_1^* + \varepsilon_{\text{abs}} + \varepsilon_{\text{rel}} J_1^*$$
  *(where $\varepsilon_{\text{abs}} = 10^{-6}$, $\varepsilon_{\text{rel}} = 10^{-4}$)*, and minimize:
  $$\min \; J_2 = w_{\text{vitE}}\left(\frac{p_{\text{vit\_e}}}{50}\right) + w_{\text{kcal}}\left[\left(\frac{\bar{E}-E^*}{E^*}\right)^2 + \frac{|\bar{E}-E^*|}{E^*}\right] + \sum_{m \in \mathcal{M}} w_{\text{mk}}\left[\left(\frac{E_m - E^*}{E^*}\right)^2 + \frac{d^{\text{soft}}_m}{E^*}\right] + w_{\text{CaP}}\left(\frac{\bar{N}_{\text{Ca}} - 1.25\bar{N}_{\text{P}}}{1.25 P_{\text{ref}}}\right)^2 + \sum_{k \in \mathcal{V}} w_k^{\text{vet}}\Bigl(\text{dev}_k + \lambda_{\text{vet}}\,\text{dev}_k^2\Bigr) + J_{\text{parsimony}}$$
  where $J_{\text{parsimony}}$ strongly discourages `kelp` unless natural iodine falls short (`W_KELP_ACTIVE = 1.0`, `W_KELP_PER_G = 5.0`), applies gentle cost/palatability penalties to `mussels` and `cod_roe`, and penalizes unnecessary optional binaries and premixes so extras appear **only when genuinely needed**.

---

## 3. Solver Evaluation ("Speed doesn't matter")

Our per-schedule model has roughly:
- **~50–70 continuous variables** (ingredient grams, uniform supplements, normalized slacks/deviations),
- **~10–15 integer/binary variables** ($n_{\text{egg}} \in \{1, 2\}$ + semi-continuous optional food indicators $y_{m,i} \in \{0, 1\}$),
- **~180–220 strictly linear constraints** (normalized to $O(1)$),
- **Convex quadratic ($L_2$) + linear ($L_1$) objective** in a 2-tier lexicographic scheme.

Thus, the exact mathematical problem class is **Lexicographic Mixed-Integer Convex Quadratic Programming (MIQP)** (with pure linear constraints; and if nonlinear NRC energy were ever embedded directly, **MINLP**).

### Candidate Comparison

| Solver / Ecosystem | Native Problem Class | Global Optimality Proof | License | Suitability Verdict for This Problem |
|---|---|---:|---|---|
| **SCIP (`pyscipopt`)** | LP, MILP, **Convex MIQP**, Nonconvex MIQCP, **MINLP** | **Yes** (`gap = 0.0`) | Apache 2.0 | **Best overall primary solver.** Solves our exact Lexicographic Convex MIQP (integer eggs + binary semi-continuous thresholds + smooth $L_2$ quadratic penalties) to **proven global optimality** via exact branch-and-bound + outer approximation/SOCP. Directly supports indicator constraints and future nonlinear NRC MINLP extensions. Clean, self-contained PyPI wheel (bundles SCIP + SoPlex + PaPILO), no commercial keys. |
| **HiGHS (`highspy`)** | LP, MILP, continuous QP *(no MIQP)* | **Yes** (MILP/QP) | MIT | **Best open-source MILP solver & ideal independent cross-checker.** World-class simplex/interior-point/branch-and-cut numerics, far cleaner than CBC. Cannot natively solve MIQP (integers + quadratic objective simultaneously), so we pair it as an **independent Tier-1 MILP cross-verification engine** alongside SCIP. |
| **PuLP + CBC** *(legacy)* | LP, MILP only | Yes (MILP only) | EPL | **Inferior — retire.** No quadratic/MIQP support (forces jagged $L_1$ corner solutions); inferior presolve and known lexicographic re-solve tolerance fragility (the previous script had to hack around CBC infeasibility on locks). |
| **CVXPY + Clarabel/OSQP** | Continuous QP/SOCP (+ MILP/MIQP via external MIP solver) | Only with MIP backend | Apache 2.0 | Good modeling syntax, but Clarabel/OSQP are continuous-only; solving MIQP still delegates to SCIP anyway while adding translation overhead and version coupling. Direct `pyscipopt` gives exact control over tolerances, epigraph quadratics, and indicator constraints with minimal dependencies. |
| **OR-Tools CP-SAT** | Integer CP / SAT | Yes (integer) | Apache 2.0 | Poor fit for continuous nutrient blending spanning $10^9$ raw magnitude ratios; requires artificial integer discretization of microgram-level nutrients. |
| **SciPy `minimize` / DE** | Continuous local NLP / metaheuristic | **No** | BSD | Unsuitable: cannot handle integer/binary constraints natively, no global optimality proof, fragile on ~180 coupled tight ratio constraints. |
| **Gurobi / CPLEX** | LP, MILP, MIQP, MINLP | Yes | Proprietary | Commercial license required; unnecessary when open-source SCIP solves a 70-variable MIQP to 0.00% gap in ~0.2–2 seconds. |

### Selected Architecture
- **Primary Solver:** **SCIP (`pyscipopt`, Apache 2.0)** solving the exact **Lexicographic Convex MIQP** (Tier 1 FEDIAF compliance -> exact lock -> Tier 2 purified Vit E minimization, vet profile fidelity, smooth meal balance & simplicity) to proven global optimality (`limits/gap = 0.0`).
- **Independent Verification Solver:** **HiGHS (`highspy`, MIT)** optionally cross-checking the pure-linear Tier 1 FEDIAF lower bound (`L1` MILP) to confirm zero solver-engine bias and exact numerical agreement.
- **Matrix Conditioning:** All nutrient constraints normalized by characteristic daily targets $R_k$ and trace premixes scaled in `mg`, keeping constraint coefficients within $O(10^{-3}\text{ to }10^{1})$.
