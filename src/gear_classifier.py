"""
gear_classifier.py — Derive fixed vs. retractable landing gear from make/model.

The NTSB dataset has no gear-type field, so this is inferred from make and model
strings. Coverage is ~73% of single-engine piston records; the remaining ~27%
are left 'unknown' and excluded from the gear analysis.

The crude retract/fixed fatality risk ratio was stable (1.86-1.87) across
successive widening passes of these rules, which is the main evidence that the
unclassified remainder is not biasing the result. Still, treat gear-based
numbers as approximate: they depend on this rule table, not on recorded data.

Rules are intentionally explicit (not ML) so any reviewer can audit and extend
them. Additions welcome via PR.
"""

import re


def classify_gear(make, model):
    """Return 'fixed', 'retract', or 'unknown' for a single-engine piston type."""
    mk = str(make).upper().strip()
    m = str(model).upper().strip().replace(" ", "")

    # ---------------- RETRACTABLE ----------------
    if mk.startswith("MOONEY") and "M20" in m:
        return "retract"
    if mk.startswith(("BEECH", "RAYTHEON", "HAWKER BEECH")):
        # Bonanza 33/35/36 retract; exclude fixed-gear Musketeer/Sport/Sundowner/Skipper (19/23/77)
        if re.search(r"(33|35|36)", m) and not re.search(
                r"(A23|B23|C23|A19|B19|C19|M19|77|SKIPPER|SPORT|SUNDOWNER|MUSKETEER|SIERRA)", m):
            return "retract"
        if "SIERRA" in m or re.search(r"(B24|C24)", m):
            return "retract"
        if re.search(r"(A23|B23|C23|A19|B19|C19|M19|77|SKIPPER|SPORT|SUNDOWNER|MUSKETEER)", m) or m == "23":
            return "fixed"
    if mk.startswith("PIPER"):
        if any(x in m for x in ["PA-24", "PA24", "PA-28R", "PA28R", "PA-32R", "PA32R", "PA-46", "PA46"]):
            return "retract"
        if any(x in m for x in ["PA-18", "PA18", "PA-12", "PA12", "PA-11", "PA11",
                                "PA-22", "PA22", "PA-20", "PA20", "PA-16", "PA16",
                                "PA-25", "PA25", "PA-38", "PA38", "J3", "J-3", "J4", "J5"]):
            return "fixed"
        if ("PA-28" in m or "PA28" in m) and "PA-28R" not in m and "PA28R" not in m:
            return "fixed"
        if ("PA-32" in m or "PA32" in m) and "PA-32R" not in m and "PA32R" not in m:
            return "fixed"
    if mk.startswith("CESSNA"):
        if "RG" in m or re.match(r"^T?P?210", m) or m in ("R182", "TR182", "R172K"):
            return "retract"
        if re.match(r"^(120|140|150|152|170|172|175|177|180|182|185|188|205|206|207|"
                    r"A185|U206|A188|TU206|T206|T207|T182|195|305)", m):
            return "fixed"
    if mk.startswith("BELLANCA"):
        if any(x in m for x in ["17-30", "17-31", "VIKING"]):
            return "retract"
        if re.search(r"(7|8)(GCBC|ECA|KCAB|ACA|GCAA)", m):
            return "fixed"
    if "NAVION" in m:
        return "retract"
    if (mk.startswith("COMMANDER") or mk.startswith("ROCKWELL") or mk.startswith("AERO COMMANDER")) \
            and re.search(r"(112|114)", m):
        return "retract"
    if mk.startswith("AERO COMMANDER") and "100" in m:
        return "fixed"
    if mk.startswith("GLOBE") and "GC-1" in m:  # Globe/Temco Swift
        return "retract"
    if mk.startswith("LAKE"):  # amphibian, retract
        return "retract"

    # ---------------- FIXED ----------------
    if mk.startswith("CIRRUS"):
        return "fixed"
    if mk.startswith("DIAMOND") and re.search(r"(DA20|DA40|DA-20|DA-40)", m) and "DA42" not in m:
        return "fixed"
    if any(mk.startswith(x) for x in ["AERONCA", "CHAMPION", "AMERICAN CHAMPION", "MAULE",
                                      "TAYLORCRAFT", "LUSCOMBE", "STINSON", "ERCOUPE",
                                      "CUBCRAFTERS", "CUB CRAFTERS", "AVIAT", "PITTS",
                                      "KITFOX", "FLIGHT DESIGN", "EVEKTOR", "HELIO"]):
        return "fixed"
    if mk.startswith("GRUMMAN") and any(x in m for x in ["AA-5", "AA5", "AA-1", "AA1", "G-164", "TIGER", "CHEETAH"]):
        return "fixed"
    if (mk.startswith("AMERICAN GENERAL") or mk.startswith("GULFSTREAM AMER")) \
            and any(x in m for x in ["AA-5", "AA5", "AA-1", "AA1", "TIGER", "CHEETAH"]):
        return "fixed"
    if mk.startswith("AIR TRACTOR") or (mk.startswith("WSK") and "M-18" in m):
        return "fixed"
    if mk.startswith("DE HAVILLAND") and "DHC-2" in m:
        return "fixed"
    if mk.startswith("BOEING") and re.search(r"(PT|A75|B75|E75|STEARMAN)", m):
        return "fixed"

    return "unknown"
