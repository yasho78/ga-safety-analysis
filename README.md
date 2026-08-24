# GA Piston vs. Turbine Safety Analysis

Reproducible code for a conditional-fatality analysis of U.S. general aviation
accidents (NTSB, 2000–2020), comparing single vs. twin and piston vs. turbine
aircraft. This is the code behind the write-up shared in a pilots' discussion;
it is exploratory, not peer-reviewed, and the limitations below are load-bearing.

## TL;DR of the findings

- **Piston twins crash less often per flight hour than singles, but their
  crashes are more often fatal** (≈33% vs ≈18%). Net, their fatal-accident rate
  per hour is modestly *higher*.
- **The extra piston-twin lethality shows up in clear weather and disappears in
  the clouds** — a `piston_twin × IMC` interaction is negative and significant
  (interaction OR ≈ 0.48, p ≈ 1.6e-6); the piston-twin effect is ≈2.1 in VMC and
  ≈1.0 in IMC.
- **It is not mainly about the second engine.** Retractable-gear *singles* are
  far deadlier than fixed-gear singles (adjusted OR ≈ 1.64) — same pattern, no
  second engine involved. Much of the "twin penalty" tracks aircraft performance
  class (speed/mass/complexity), not engine count.
- **Turbine twins are the safest class**, but the data **cannot identify why.**
  Training/professionalism is a plausible but *untested and, with this data,
  untestable* candidate — see "What this analysis cannot do."

## The most important caveat: what the odds ratios mean

Every odds ratio here is **conditional on an accident having already occurred**
— P(fatal | accident). It is the *"how deadly if it happens"* number, **not**
per-flight-hour risk. An OR of ~1.9 for piston twins does **not** mean "1.9×
more likely to die per flight." Per-hour risk = accident rate × conditional
lethality, and piston twins have a *lower* accident rate. The two halves are
reported separately on purpose; do not multiply them in your head incorrectly.

## Repository layout

```
src/
  ga_sample.py              # single source of truth for the cohort definition
  gear_classifier.py        # fixed/retract gear inferred from make/model
  analysis_class_rates.py   # crude + adjusted OR by class; piston_twin×IMC
  analysis_within_factor.py # twin-vs-single splits within weather/rule/phase
  analysis_gear.py          # fixed vs retractable gear (crude + adjusted)
  analysis_severity.py      # deaths per fatal accident; multi-fatality mix
results/                    # JSON outputs written by the scripts
figures/                    # (optional) chart outputs
```

## Running it

```bash
pip install -r requirements.txt

# get the NTSB dataset (see "Data" below), then:
cd src
python analysis_class_rates.py   /path/to/NTSB_AviationData.csv
python analysis_within_factor.py /path/to/NTSB_AviationData.csv
python analysis_gear.py          /path/to/NTSB_AviationData.csv
python analysis_severity.py      /path/to/NTSB_AviationData.csv
```

Each script prints a summary and writes a JSON file into `results/`.

## Data

Not redistributed here. Download the NTSB aviation accident dataset ("AviationData")
from the NTSB (CAROL / avall export) and pass the CSV path on the command line.
The code expects the standard column names (`Event.Date`, `Aircraft.Category`,
`Number.of.Engines`, `Engine.Type`, `FAR.Description`, `Weather.Condition`,
`Broad.Phase.of.Flight`, `Total.*.Injuries`, `Make`, `Model`, `Amateur.Built`,
`Purpose.of.Flight`). File is read as `latin-1`.

## What this analysis cannot do (read before quoting a number)

1. **Accident-only / collider conditioning.** NTSB records are accidents, not
   flights or engine failures. A twin that loses an engine and diverts safely
   never appears. So every conditional rate is inside the "an accident happened"
   box; it says nothing about how likely you are to end up in that box. Exposure
   (per-flight-hour) rates in the write-up partially address this using FAA GA
   Survey hours, but those hours are approximate and not in this repo.

2. **`Aircraft.Category` is ~67% blank** in the raw file, so "airplane" is
   reconstructed from `Engine.Type` when the category is missing. This is an
   approximation.

3. **~10–27% of records are dropped for missing engine counts**, and the dropped
   set is more fatal on average — so rates are directional, not exact.

4. **Gear type is inferred from make/model** (~73% coverage), not recorded.
   The crude retract/fixed risk ratio was stable across widening passes of the
   classifier, but the rules are hand-built and imperfect. PRs welcome.

5. **No MTOW / wing loading / V_so in this repo.** The write-up's main model
   adds a per-model MTOW join (which lowers the piston-twin OR from ≈1.98 here to
   ≈1.85 there). That join table isn't included; without it these scripts report
   the no-MTOW version. Adding real wing-loading / stall-speed per make-model is
   the most valuable open extension (it would let the physical variables replace
   the turbine-single "class proxy" in the decomposition).

6. **Training / professionalism is not identified.** The turbine-twin vs.
   piston-twin gap is *consistent with* training mattering, but the same logic
   predicts a turbine-single vs. piston-single gap that does **not** appear, so
   the class rankings alone cannot establish training as a cause. Those fleets
   differ in crew, avionics, crashworthiness, mission, and maintenance all at
   once. The one clean piece of evidence that training moves the needle is the
   MU-2 / SFAR 108 before-after — which works precisely because it holds the
   airframe fixed, unlike anything computable from this dataset. The defensible
   pilot-facing statement is narrower: *of the factors that plausibly matter,
   training/currency is the one an individual pilot can actually control once the
   airframe is fixed* — a decision statement, not a causal claim.

7. **Outcome is ANY fatality, not a death count.** `analysis_severity.py` reports
   deaths-per-fatal-accident separately, but note that partly reflects occupancy
   (turbine twins carry more people), not only crash violence.

## License

MIT (see LICENSE). No warranty; do not use for operational or insurance decisions.
