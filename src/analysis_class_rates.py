"""
analysis_class_rates.py — Class-level fatality rates + the main adjusted model.

Produces:
  * crude fatality rate, RR, OR by class
  * the primary logistic regression (adjusted OR, conditional on an accident)
  * the piston_twin x IMC interaction (does the twin penalty vanish in IMC?)

Usage:  python analysis_class_rates.py /path/to/NTSB_AviationData.csv
"""

import sys, os, json
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
import numpy as np
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

from ga_sample import build_sample, CLASS_ORDER, CLASS_LABELS


def main(csv_path, out=None):
    if out is None:
        out = os.path.join(RESULTS_DIR, "class_rates.json")
    c = build_sample(csv_path)

    # --- crude rates by class (single piston as baseline) ---
    base = c[c.cls == "SEP"].fatal.mean()
    rows = {}
    for k in CLASS_ORDER:
        s = c[c.cls == k]
        p = s.fatal.mean()
        rr = p / base
        cor = (p / (1 - p)) / (base / (1 - base)) if k != "SEP" else 1.0
        rows[k] = {"n": int(len(s)), "fatal_pct": round(100 * p, 2),
                   "avg_occ": round(s.occ.mean(), 2),
                   "crude_RR": round(rr, 2), "crude_OR": round(cor, 2)}

    # --- primary adjusted model (SEP/Part91/VMC reference) ---
    f = ("fatal ~ is_piston_twin + is_turbine_twin + is_turbine_single + occ_c "
         "+ is_experimental + is_imc + is_instructional + is_business "
         "+ is_part135 + is_part137")
    m = smf.glm(f, data=c, family=sm.families.Binomial()).fit()

    def orrow(t):
        b = m.params[t]; lo, hi = m.conf_int().loc[t]
        return {"OR": round(float(np.exp(b)), 3),
                "CI": [round(float(np.exp(lo)), 3), round(float(np.exp(hi)), 3)],
                "p": float(m.pvalues[t])}
    adjusted = {t: orrow(t) for t in
                ["is_piston_twin", "is_turbine_twin", "is_turbine_single",
                 "is_imc", "occ_c", "is_part135", "is_part137"]}

    # --- piston_twin x IMC interaction ---
    cc = c[c["Weather.Condition"].isin(["VMC", "IMC"])].copy()
    cc["ptw_x_imc"] = cc["is_piston_twin"] * cc["is_imc"]
    fi = ("fatal ~ is_piston_twin + is_imc + ptw_x_imc + is_turbine_twin "
          "+ is_turbine_single + occ_c + is_experimental + is_instructional "
          "+ is_part135 + is_part137")
    mi = smf.glm(fi, data=cc, family=sm.families.Binomial()).fit()
    b_pt = mi.params["is_piston_twin"]; b_int = mi.params["ptw_x_imc"]
    cov = mi.cov_params()
    var = (cov.loc["is_piston_twin", "is_piston_twin"]
           + cov.loc["ptw_x_imc", "ptw_x_imc"]
           + 2 * cov.loc["is_piston_twin", "ptw_x_imc"])
    z = (b_pt + b_int) / np.sqrt(var)
    interaction = {
        "interaction_OR": round(float(np.exp(b_int)), 3),
        "interaction_p": float(mi.pvalues["ptw_x_imc"]),
        "piston_twin_OR_VMC": round(float(np.exp(b_pt)), 3),
        "piston_twin_OR_IMC": round(float(np.exp(b_pt + b_int)), 3),
        "piston_twin_IMC_combined_p": float(2 * (1 - stats.norm.cdf(abs(z)))),
    }

    result = {"crude_by_class": rows, "adjusted_model": adjusted,
              "imc_interaction": interaction, "model_N": int(len(c))}
    with open(out, "w") as fh:
        json.dump(result, fh, indent=2)

    # console summary
    print(f"N = {len(c)}")
    for k in CLASS_ORDER:
        r = rows[k]
        print(f"  {CLASS_LABELS[k]:22s} N={r['n']:6d}  fatal={r['fatal_pct']:5.1f}%  "
              f"crudeOR={r['crude_OR']}")
    pt = adjusted["is_piston_twin"]
    print(f"\nAdjusted piston-twin OR (given a crash) = {pt['OR']} "
          f"CI{pt['CI']} p={pt['p']:.2e}")
    print(f"Piston-twin x IMC: VMC OR={interaction['piston_twin_OR_VMC']}, "
          f"IMC OR={interaction['piston_twin_OR_IMC']} "
          f"(interaction p={interaction['interaction_p']:.2e})")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python analysis_class_rates.py <NTSB_AviationData.csv>")
    main(sys.argv[1])
