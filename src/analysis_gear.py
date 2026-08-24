"""
analysis_gear.py — Fixed vs. retractable gear among single-engine pistons.

A within-class test of the "complexity/energy, not engine count" hypothesis:
if faster/heavier/more complex airframes are deadlier in a crash, retractable-
gear singles should be worse than fixed-gear singles — with no second engine
involved. They are.

Gear type is DERIVED from make/model (see gear_classifier.py), ~73% coverage.
Numbers are therefore approximate. Note the frequent, almost-never-fatal gear-up
landing biases the retract CONDITIONAL rate downward, so the adjusted OR is if
anything conservative for serious accidents.

Usage:  python analysis_gear.py /path/to/NTSB_AviationData.csv
"""

import sys, os, json
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf

from ga_sample import build_sample
from gear_classifier import classify_gear


def main(csv_path, out=None):
    if out is None:
        out = os.path.join(RESULTS_DIR, "gear.json")
    c = build_sample(csv_path)
    sep = c[c.cls == "SEP"].copy()
    sep["gear"] = [classify_gear(mk, md) for mk, md in zip(sep["Make"], sep["Model"])]

    n_total = len(sep)
    n_class = int((sep.gear != "unknown").sum())
    coverage = round(100 * n_class / n_total, 1)

    m = sep[sep.gear.isin(["fixed", "retract"])].copy()
    m["is_retract"] = (m.gear == "retract").astype(int)

    ps = m[m.is_retract == 0].fatal.mean()
    pr = m[m.is_retract == 1].fatal.mean()
    crude_or = (pr / (1 - pr)) / (ps / (1 - ps))

    f = ("fatal ~ is_retract + is_imc + occ_c + is_experimental "
         "+ is_instructional + is_business + is_part135")
    res = smf.glm(f, data=m, family=sm.families.Binomial()).fit()
    b = res.params["is_retract"]; lo, hi = res.conf_int().loc["is_retract"]

    result = {
        "coverage_pct": coverage,
        "fixed_n": int((m.is_retract == 0).sum()),
        "retract_n": int((m.is_retract == 1).sum()),
        "fixed_fatal_pct": round(100 * ps, 1),
        "retract_fatal_pct": round(100 * pr, 1),
        "crude_RR": round(pr / ps, 2),
        "crude_OR": round(crude_or, 2),
        "adjusted_OR": round(float(np.exp(b)), 3),
        "adjusted_CI": [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)],
        "adjusted_p": float(res.pvalues["is_retract"]),
        "log_odds_attenuation_pct": round(100 * (np.log(crude_or) - b) / np.log(crude_or), 0),
    }
    with open(out, "w") as fh:
        json.dump(result, fh, indent=2)

    print(f"coverage {coverage}%  (fixed n={result['fixed_n']}, retract n={result['retract_n']})")
    print(f"fixed {result['fixed_fatal_pct']}%  retract {result['retract_fatal_pct']}%  "
          f"crude RR {result['crude_RR']}")
    print(f"adjusted OR {result['adjusted_OR']} CI{result['adjusted_CI']} "
          f"p={result['adjusted_p']:.2e}  "
          f"({result['log_odds_attenuation_pct']:.0f}% of log-odds removed by controls)")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python analysis_gear.py <NTSB_AviationData.csv>")
    main(sys.argv[1])
