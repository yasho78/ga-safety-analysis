"""
ga_sample.py — Shared sample construction for the GA piston/turbine safety analysis.

Every analysis script imports build_sample() from here so the cohort definition
lives in exactly one place. This mirrors the filtering chain documented in the
PDF (Section 2): modern era, fixed-wing airplanes, 1-2 engines, non-airline,
<=19 occupants, classified into four powerplant/airframe classes.

IMPORTANT CAVEATS (see README):
  * Aircraft.Category is blank on ~67% of raw records, so "airplane" is
    reconstructed from Engine.Type when Category is missing. This is an
    approximation, not a clean category filter.
  * ~10-27% of records are dropped for missing engine counts, non-randomly
    (the dropped set is more fatal on average). Rates are therefore
    directional, not exact.
  * The outcome is ANY fatality (>=1 death), not a death count and not a
    per-occupant rate. All odds ratios are CONDITIONAL ON AN ACCIDENT having
    occurred (collider conditioning) — they are NOT per-flight-hour risk.
"""

import pandas as pd
import numpy as np

# Engine types treated as fixed-wing-capable when Aircraft.Category is blank.
FIXED_WING_ENGINES = ["Reciprocating", "Turbo Prop", "Turbo Fan", "Turbo Jet", "Unknown"]

# Rotorcraft makes that leak through the blank-category path and must be dropped.
ROTOR_MAKES = ["ROBINSON", "SCHWEIZER", "BELL", "SIKORSKY", "HUGHES",
               "ENSTROM", "BRANTLY", "HILLER"]

# Operating rules excluded so the cohort is general aviation, not airline.
AIRLINE_RULES = ["Part 121: Air Carrier", "Part 125: 20+ seats", "Part 129: Foreign"]

INJURY_COLS = ["Total.Fatal.Injuries", "Total.Serious.Injuries",
               "Total.Minor.Injuries", "Total.Uninjured"]


def load_raw(csv_path):
    """Load the NTSB AviationData CSV with the encoding it actually ships in."""
    return pd.read_csv(csv_path, low_memory=False, encoding="latin-1")


def build_sample(csv_path, year_min=2000, year_max=2020, occ_cap=19):
    """
    Return the analysis cohort as a DataFrame with derived columns:
      year, occ (occupants aboard), fatal (0/1), nfat (fatal count),
      cls (SEP / SET / PistonTwin / TurbineTwin), and the model dummies.

    Rows outside the four target classes are dropped.
    """
    df = load_raw(csv_path)
    df["Event.Date"] = pd.to_datetime(df["Event.Date"], errors="coerce")
    df["year"] = df["Event.Date"].dt.year

    # --- modern era window ---
    c = df[(df["year"] >= year_min) & (df["year"] <= year_max)].copy()

    # --- fixed-wing airplanes (category, or engine-inferred when category blank) ---
    c = c[(c["Aircraft.Category"] == "Airplane") |
          ((c["Aircraft.Category"].isna()) & (c["Engine.Type"].isin(FIXED_WING_ENGINES)))]
    c = c[c["Aircraft.Category"] != "Helicopter"]
    c = c[~c["Make"].astype(str).str.upper().str.strip().isin(ROTOR_MAKES)]

    # --- 1 or 2 engines, non-airline ---
    c = c[c["Number.of.Engines"].isin([1.0, 2.0])]
    c = c[~c["FAR.Description"].isin(AIRLINE_RULES)]

    # --- occupants and outcome ---
    for col in INJURY_COLS:
        c[col] = pd.to_numeric(c[col], errors="coerce").fillna(0)
    c["occ"] = c[INJURY_COLS].sum(axis=1)
    c = c[c["occ"] <= occ_cap]
    c["fatal"] = (c["Total.Fatal.Injuries"] > 0).astype(int)
    c["nfat"] = c["Total.Fatal.Injuries"]

    # --- class assignment ---
    recip = c["Engine.Type"] == "Reciprocating"
    turb = c["Engine.Type"].isin(["Turbo Prop", "Turbo Fan", "Turbo Jet", "Turbo Shaft"])
    twin = c["Number.of.Engines"] == 2.0
    single = c["Number.of.Engines"] == 1.0
    c["cls"] = np.select(
        [single & recip, single & turb, twin & recip, twin & turb],
        ["SEP", "SET", "PistonTwin", "TurbineTwin"], default="Other")
    c = c[c["cls"].isin(["SEP", "SET", "PistonTwin", "TurbineTwin"])].copy()

    # --- model dummies ---
    c["is_piston_twin"] = (c["cls"] == "PistonTwin").astype(int)
    c["is_turbine_twin"] = (c["cls"] == "TurbineTwin").astype(int)
    c["is_turbine_single"] = (c["cls"] == "SET").astype(int)
    c["is_imc"] = (c["Weather.Condition"] == "IMC").astype(int)
    c["is_experimental"] = (c["Amateur.Built"] == "Yes").astype(int)
    c["is_instructional"] = (c["Purpose.of.Flight"] == "Instructional").astype(int)
    c["is_business"] = (c["Purpose.of.Flight"] == "Business").astype(int)
    c["is_part135"] = (c["FAR.Description"] == "Part 135: Air Taxi & Commuter").astype(int)
    c["is_part137"] = (c["FAR.Description"] == "Part 137: Agricultural").astype(int)
    c["occ_c"] = c["occ"]

    return c


CLASS_ORDER = ["SEP", "SET", "PistonTwin", "TurbineTwin"]
CLASS_LABELS = {
    "SEP": "Single-Engine Piston",
    "SET": "Single-Engine Turbine",
    "PistonTwin": "Piston Twin",
    "TurbineTwin": "Turbine Twin",
}
