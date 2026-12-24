#!/usr/bin/env python3
"""Offline body metrics calculators. Estimates only; not a medical diagnostic tool."""
import argparse
import json

def bmi(weight, height_cm):
    if weight <= 0 or height_cm <= 0:
        raise ValueError("weight and height must be positive")
    h = height_cm / 100.0
    return weight / (h * h)

def bmr(weight, height_cm, age, sex):
    if min(weight, height_cm, age) <= 0:
        raise ValueError("weight, height and age must be positive")
    # Mifflin-St Jeor; sex coefficient is a model input, not an identity inference.
    base = 10 * weight + 6.25 * height_cm - 5 * age
    s = sex.lower()
    if s in ("male", "m"):
        return base + 5
    if s in ("female", "f"):
        return base - 161
    raise ValueError("sex must be male or female for this equation; do not guess")

def tdee(weight, height_cm, age, sex, activity):
    if activity <= 0:
        raise ValueError("activity multiplier must be positive")
    return bmr(weight, height_cm, age, sex) * activity

def macros(kcal, goal):
    if kcal <= 0:
        raise ValueError("TDEE must be positive")
    # Illustrative balanced split only, not individualized medical prescription.
    ratios = {"cut": (0.30, 0.30, 0.40), "maintain": (0.25, 0.30, 0.45), "bulk": (0.25, 0.25, 0.50)}
    p, f, c = ratios[goal]
    return {"protein_g": round(kcal*p/4, 1), "fat_g": round(kcal*f/9, 1), "carb_g": round(kcal*c/4, 1),
            "note": "Illustrative ratio; personalize using applicable guidance, food preferences and medical context."}

def one_rm(weight, reps, formula):
    if weight <= 0 or reps <= 0 or reps > 15:
        raise ValueError("weight must be positive and reps must be 1..15")
    if reps == 1:
        return weight
    if formula == "epley":
        return weight * (1 + reps/30)
    if formula == "brzycki":
        return weight * 36 / (37-reps)
    if formula == "lombardi":
        return weight * (reps ** 0.10)
    raise ValueError("unknown formula")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("bmi")
    q.add_argument("--weight-kg", type=float, required=True); q.add_argument("--height-cm", type=float, required=True)
    q = sub.add_parser("bmr")
    q.add_argument("--weight-kg", type=float, required=True); q.add_argument("--height-cm", type=float, required=True)
    q.add_argument("--age", type=int, required=True); q.add_argument("--sex", choices=["male","female"], required=True)
    q = sub.add_parser("tdee")
    q.add_argument("--weight-kg", type=float, required=True); q.add_argument("--height-cm", type=float, required=True)
    q.add_argument("--age", type=int, required=True); q.add_argument("--sex", choices=["male","female"], required=True)
    q.add_argument("--activity", type=float, required=True, help="Approximate multiplier, e.g. 1.2/1.375/1.55/1.725/1.9")
    q = sub.add_parser("macros")
    q.add_argument("--tdee", type=float, required=True); q.add_argument("--goal", choices=["cut","maintain","bulk"], required=True)
    q = sub.add_parser("one-rm")
    q.add_argument("--weight-kg", type=float, required=True); q.add_argument("--reps", type=int, required=True)
    q.add_argument("--formula", choices=["epley","brzycki","lombardi"], default="epley")
    a = p.parse_args()
    if a.cmd == "bmi": out = {"bmi": round(bmi(a.weight_kg,a.height_cm),2), "note":"Screening index; not a diagnosis."}
    elif a.cmd == "bmr": out = {"bmr_kcal_day": round(bmr(a.weight_kg,a.height_cm,a.age,a.sex)), "formula":"Mifflin-St Jeor", "note":"Estimated resting energy expenditure."}
    elif a.cmd == "tdee": out = {"tdee_kcal_day": round(tdee(a.weight_kg,a.height_cm,a.age,a.sex,a.activity)), "formula":"Mifflin-St Jeor × user-supplied activity multiplier", "note":"Estimate; calibrate against consistent observed trends."}
    elif a.cmd == "macros": out = macros(a.tdee,a.goal)
    else: out = {"estimated_1rm_kg": round(one_rm(a.weight_kg,a.reps,a.formula),1), "formula":a.formula, "note":"Estimate; avoid maximal testing if not appropriately trained."}
    print(json.dumps(out, ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
