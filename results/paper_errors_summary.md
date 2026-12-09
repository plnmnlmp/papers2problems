# Errors found in source papers: abstracted summary

The papers are theoretical cond-mat papers (2018–2023) analysed while authoring benchmark problems. Each paper was
checked against an independent model and computation of our own. The summary covers 22 papers and 77 entries of the
error register, plus misprints that were not registered. Papers are not identified. Date: 2026-12-09.

**How each item was confirmed:**

- **B** — by our own bench, a computation independent of the paper's method; usually two independent routes.
- **A** — by an independent derivation during model reconciliation, symbolic or as a literal numerical evaluation; not
  rechecked on the bench.
- **X** — by another exact check: enumeration, algebra against the LaTeX source, or the paper's own quotations.
- **S** — suspected only: from reading or an estimate, not verified.

By the main status: about 39 entries are B, about 25 are A, about 5 are X, and about 8 are S. In about 10 entries a
sub-claim was left unchecked. In one sub-claim the paper turned out to be right.

## 1. Wrong exponents and functional forms

- Growth exponent of a stochastic system with memory is a wrong combination of the memory exponent. **B**, two routes.
- "Universal" power law of the excess energy under slow driving with a zero-temperature bath is actually logarithmic.
  The mechanism was carried over from a different environment. **B**, three routes; a blind solver reproduced it
  independently.
- General exponent formula for nonlinear driving fails for steep protocols. **A**
- Gap exponent within a Gaussian truncation is wrong (−1/2, not −1/3). **A**
- Low-field response claimed analytic, with an oscillating term "dropped by RG". The leading term is non-analytic,
  with a non-integer power. **A**, Bethe-ansatz thermodynamics.
- Claimed late-time entanglement law: in one case the entropy grows logarithmically without saturating; in another
  the formula is used outside its validity. **A**
- "Sharp saturation" is only asymptotic. **A**
- Effective hopping claimed at second order for all sizes. It vanishes beyond the smallest size; the true order is
  much higher. **B**, exact perturbation theory and exact diagonalization.
- Fit form of a transition probability has the wrong small-parameter behaviour (exponential instead of cubic). **B**
- A claimed saturation is absent: the quantity keeps growing as a power law. A channel claimed absent gives a finite
  contribution. A claimed linear growth does not exist. **A**
- Two-dimensional damping rate is missing its logarithm. **B**

## 2. Wrong prefactors and normalizations

- Prefactor of a mean fixation time is off by 8.4 %. **B**, exact arithmetic.
- A spurious spin sum doubles the coupling in a gap equation. **B**, variational calculation and Lanczos; whether the
  paper's figure used it is unchecked.
- A lost 1/area factor in a class of diagrams produces a spurious frequency-independent term. **B**
- Quasiparticle-pair formula gives one half (bosons) or one quarter (fermions) of the exact late-time value. The
  mutual-information weight is half of what the definition gives. **A**
- A factor 2 in a correlation decay rate makes a derived effective temperature wrong by a factor 2. A correlator
  amplitude is too low by √(2π) and 2π. **A**
- Optimal-time coefficient is off by a factor of about 1.75. **A**
- Temperature coefficient of a lattice asymptotic is correct only in a limit (7/24 instead of 0.625 at a generic
  point). **B**, two routes.
- In a rate equation, an edge weight has the wrong exponent (1/2 instead of ln 2) and a decay rate is wrong
  (1/4 instead of 1/2). **B**
- Tail slope of a large-deviation function is wrong (c − 1/c instead of c − 1); the printed value is excluded at more
  than 80σ. **B**, two routes; the prefactor part is unchecked.
- A boundary formula gives 0.199 where the true value is 0.289. **B**, two routes.
- Continuum substitutions are used on a lattice at finite momentum, so a slope comes out 3–16 % too low. **B**, about
  35 000 disorder realizations; also **A**.
- A prefactor rule is applied outside its conditions and fails by √2 on a test distribution. The paper's own number
  is right by coincidence. **B**; the number itself was checked and is correct.
- Estimate of the transition temperature violates the exact clean-limit value; its slope is 0.42 instead of 0.47.
  **A**, plus literal thermodynamic integration.

## 3. Overstated range of validity; limits

- Asymptotic formula claimed for a whole parameter interval holds only on part of it. **B**, two routes and a
  parameter scan.
- "Valid for any size when disorder is strong": the formula turns negative at large sizes (0.36 against the exact
  0.61). **B**, two routes and Monte Carlo.
- A power-law tail extrapolated to all distances contradicts normalization. **B**; one regime unchecked.
- Correlation-length formula is non-uniform: it diverges at a special point where the lattice value is finite.
  **B**, two routes.
- An apparent "restoration" effect is an artifact of the order of limits. **B**
- Independence of a parameter holds only in linearization. **B**, two routes.
- Activation gap presented as generic holds only below a threshold coupling. **B**
- Order of two limits is not specified, and the ground state depends on it. **B**, exact diagonalization.
- "No exact expression is possible": false at a special parameter point (unitary equivalence). **B**
- Rule for an oscillation period fails when a gcd condition is violated. **B**, two reductions and a closed form.
- Modality threshold and the direction of the modality transition are wrong. **B**, three routes.
- "No steady state" is false above threshold values of the exponent. **B**, two routes.
- Claimed 2D asymptotic isotropy is wrong. **A**, literal evaluation of the exact integral.

## 4. Uncontrolled approximations and numerical artifacts

- A tree (Husimi-type) approximation loses all loops of a lattice layer: 10–25 % off the exact Kasteleyn solution. It
  predicts a finite specific-heat jump where the lattice gives a divergence. **A**; the form of the divergence is **S**.
- Tree recursion is too shallow to converge near the transition. **S**, literal iteration of the recursion.
- Pair approximation for a chain: the dropped terms are 3.3 times larger than the kept one. **A**
- One-loop expansion with a bare propagator is uncontrolled in the claimed large-N family, and diagrams claimed to
  vanish do not. **A**, closed form by two channels; the effect on the final numbers is unchecked.
- A second-order formula drops three-site terms. Equivalence of two models beyond first order is unjustified. **B**
- Transition order and threshold were inferred from one finite sample; disorder acts as a marginal random field.
  **B**, Wang–Landau in the reachable regime.
- A stability threshold is taken for a continuous transition line; the transition is first order. **A**
- Leakage assumed into one channel only; 3 % goes elsewhere. **B**, two schemes and the full model.
- A state called an "upper bound" is not the maximizer in an analogous model. **B** in the analogue; the original
  model is unchecked.
- A "rigorous bound" rests on an unstated assumption. **S**

## 5. Wrong mechanism or interpretation

- High-temperature periodicity explained by a free-fermion analogy; in the strong-coupling limit that harmonic
  vanishes. **B**
- Finite damping at zero frequency: the mechanism is an artifact (the lost factor of section 2); the effect exists in
  another form, as a logarithmic divergence. **B**
- Explanation of an extremum contradicts the approximation in which it was obtained. **S**, internal contradiction.
- A condition and the explanation of a figure rest on a false premise. **B** for the premise; the true cause is
  unchecked.
- Symmetry group misidentified; a claimed scheme dependence of the critical behaviour is false. **A**, exact arguments.
- A contribution is called dominant while a smooth term of the same origin is ignored. **A** that the term exists;
  **S** that it dominates.
- A fit is attributed to the wrong activation energy. **B**
- A correlator claimed real (identical to the thermal one) has a nonzero phase. **A**
- Factorization for two clouds in a common random potential is wrong. **A**
- A "combinatorial factor" actually contains energy denominators; its value is right. **X**

## 6. Internal inconsistencies and leftovers

- A model equation contradicts the paper's own text and a later formula (exclusive versus independent channels).
  **X**, quotations.
- Wrong energy in the hole term of a compact Green's function. An occupation jump placed on the wrong surface. A limit
  replaced by a substitution. **B**
- A formula from an earlier draft remains in the final text; the old version is commented out in the source.
  **X**, algebra and the source; also **B**.
- Supplementary numbers disagree with two independent codes that agree with each other; the cause was not found. **S**
- A lifetime is missing a factor −2/ħ. **S**
- Wording of a normalization ("energy per site"); minor. **X**
- "Range much smaller than system size" is questionable. **S**, weak.

## 7. Misprints (not entered in the register)

- Wrong sign of the imaginary parts in a table of polynomial roots. Confirmed by recomputing the roots.
- Misplaced frequency factors in a pair of equations; harmless at unit frequency. Confirmed by a hand derivation.
- A doubled sign in a partition-function term, a wrong index in a definition, a wrong symbol for an initial value.
  **S**, by reading.
