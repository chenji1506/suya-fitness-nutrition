#!/usr/bin/env python3
"""Scale nutrition-label values to an actual consumed amount."""
import argparse, json

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--serving-g", type=float, required=True, help="Actual consumed grams")
    p.add_argument("--per-100g", action="store_true", help="Input nutrient values are per 100 g; default is per stated serving")
    p.add_argument("--label-serving-g", type=float, help="Label serving size in grams; required when not --per-100g")
    for n in ("energy","protein","fat","carbs","sugars","fiber","sodium"):
        p.add_argument("--"+n, type=float)
    a = p.parse_args()
    import math
    if any(isinstance(v,float) and (not math.isfinite(v) or v<0) for v in vars(a).values()): p.error("invalid numeric input")
    if a.serving_g < 0: p.error("serving-g must not be negative")
    if not a.per_100g and (a.label_serving_g is None or a.label_serving_g <= 0):
        p.error("--label-serving-g > 0 is required unless --per-100g is set")
    factor = a.serving_g/100 if a.per_100g else a.serving_g/a.label_serving_g
    vals = {}
    for n in ("energy","protein","fat","carbs","sugars","fiber","sodium"):
        v = getattr(a,n)
        if v is not None: vals[n] = round(v*factor, 3)
    print(json.dumps({"consumed_g":a.serving_g,"basis":"per 100 g" if a.per_100g else f"per {a.label_serving_g} g label serving",
                      "calculated_for_consumed_amount":vals,
                      "note":"Values are scaled from the supplied label; this tool does not verify label compliance."}, ensure_ascii=False, indent=2))
if __name__ == "__main__": main()
