"""
analysis_within_factor.py — Piston-twin vs. single-piston fatality rate,
computed separately WITHIN each level of weather, operating rule, and phase.

These are unadjusted within-cell rates (not a fitted interaction) — they show
where the raw gap concentrates. The adjusted piston_twin x IMC interaction lives
in analysis_class_rates.py.

Usage:  python analysis_within_factor.py /path/to/NTSB_AviationData.csv
"""

import sys, os, json
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
from ga_sample import build_sample


def rate(sub):
    return (len(sub), round(100 * sub.fatal.mean(), 1) if len(sub) else None)


def main(csv_path, out=None):
    if out is None:
        out = os.path.join(RESULTS_DIR, "within_factor.json")
    c = build_sample(csv_path)
    sep = c[c.cls == "SEP"]; ptw = c[c.cls == "PistonTwin"]
    out_d = {}

    # weather
    for w in ["VMC", "IMC"]:
        s = rate(sep[sep["Weather.Condition"] == w])
        t = rate(ptw[ptw["Weather.Condition"] == w])
        out_d.setdefault("weather", {})[w] = {"sep": s, "ptwin": t}

    # operating rule
    rules = {"Part 91: General Aviation": "Part 91",
             "Part 135: Air Taxi & Commuter": "Part 135",
             "Part 137: Agricultural": "Part 137"}
    for far, lab in rules.items():
        s = rate(sep[sep["FAR.Description"] == far])
        t = rate(ptw[ptw["FAR.Description"] == far])
        out_d.setdefault("rule", {})[lab] = {"sep": s, "ptwin": t}

    # phase (populated pre-2008 window)
    cc = c[(c.year >= 2000) & (c.year <= 2007) & (c["Broad.Phase.of.Flight"].notna())]
    s_sep = cc[cc.cls == "SEP"]; s_ptw = cc[cc.cls == "PistonTwin"]
    for ph in ["TAKEOFF", "CLIMB", "CRUISE", "APPROACH", "LANDING", "MANEUVERING"]:
        s = rate(s_sep[s_sep["Broad.Phase.of.Flight"] == ph])
        t = rate(s_ptw[s_ptw["Broad.Phase.of.Flight"] == ph])
        out_d.setdefault("phase", {})[ph] = {"sep": s, "ptwin": t}

    with open(out, "w") as fh:
        json.dump(out_d, fh, indent=2)

    print("Weather (SEP vs PistonTwin fatality %):")
    for w, d in out_d["weather"].items():
        print(f"  {w}: SEP {d['sep'][1]}% (n={d['sep'][0]})  "
              f"PTwin {d['ptwin'][1]}% (n={d['ptwin'][0]})")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python analysis_within_factor.py <NTSB_AviationData.csv>")
    main(sys.argv[1])
