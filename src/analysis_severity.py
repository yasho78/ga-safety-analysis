"""
analysis_severity.py — Severity, not probability.

The main models use ANY fatality (yes/no). This script answers the separate
question a reader may ask: when a crash IS fatal, how many die? It reports
deaths-per-fatal-accident by class and the share of fatal accidents killing
1 / 2 / 3 / 4+ people.

Caveat: deaths-per-fatal-accident partly reflects how many people were ABOARD
(turbine twins carry ~4, single pistons ~1.7), not only how violent the crash
was. To separate "deadlier crash" from "fuller cabin" you'd model deaths /
occupants — not done here.

Usage:  python analysis_severity.py /path/to/NTSB_AviationData.csv
"""

import sys, os, json
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
from ga_sample import build_sample, CLASS_ORDER, CLASS_LABELS


def main(csv_path, out=None):
    if out is None:
        out = os.path.join(RESULTS_DIR, "severity.json")
    c = build_sample(csv_path)
    rows = {}
    for k in CLASS_ORDER:
        s = c[c.cls == k]
        fat = s[s.fatal == 1]
        rows[k] = {
            "n": int(len(s)),
            "avg_occ": round(s.occ.mean(), 2),
            "deaths_per_fatal_accident": round(fat.nfat.mean(), 2) if len(fat) else None,
            "deaths_per_accident": round(s.nfat.mean(), 3),
            "max_deaths": int(s.nfat.max()),
            "pct_fatal_killing_1": round(100 * (fat.nfat == 1).mean(), 0) if len(fat) else None,
            "pct_fatal_killing_2": round(100 * (fat.nfat == 2).mean(), 0) if len(fat) else None,
            "pct_fatal_killing_3": round(100 * (fat.nfat == 3).mean(), 0) if len(fat) else None,
            "pct_fatal_killing_4plus": round(100 * (fat.nfat >= 4).mean(), 0) if len(fat) else None,
        }
    with open(out, "w") as fh:
        json.dump(rows, fh, indent=2)

    print(f"{'Class':22s} {'AvgOcc':>7} {'Deaths/FatalAcc':>16} {'4+ share':>9}")
    for k in CLASS_ORDER:
        r = rows[k]
        print(f"{CLASS_LABELS[k]:22s} {r['avg_occ']:7.2f} "
              f"{r['deaths_per_fatal_accident']:16.2f} {r['pct_fatal_killing_4plus']:8.0f}%")
    print(f"\nwrote {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python analysis_severity.py <NTSB_AviationData.csv>")
    main(sys.argv[1])
