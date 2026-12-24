#!/usr/bin/env python3
"""Minimal USDA FoodData Central client using Python stdlib only."""
import argparse, json, os, sys, urllib.parse, urllib.request, urllib.error

BASE = "https://api.nal.usda.gov/fdc/v1"

def request(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent":"suya-fitness-nutrition/3.2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--page-size", type=int, default=5)
    d = sub.add_parser("food"); d.add_argument("fdc_id", type=int)
    a = p.parse_args()
    key = os.environ.get("USDA_API_KEY", "DEMO_KEY")
    try:
        if a.cmd == "search":
            if not 1 <= a.page_size <= 25: p.error("page-size must be 1..25")
            qs = urllib.parse.urlencode({"api_key":key,"query":a.query,"pageSize":a.page_size})
            data = request(BASE+"/foods/search?"+qs)
            out = [{"fdcId":x.get("fdcId"),"description":x.get("description"),"dataType":x.get("dataType"),
                    "brandOwner":x.get("brandOwner"),"foodNutrients":x.get("foodNutrients",[])} for x in data.get("foods",[])]
        else:
            data = request(BASE+f"/food/{a.fdc_id}?"+urllib.parse.urlencode({"api_key":key}))
            out = data
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except urllib.error.HTTPError as e:
        print(json.dumps({"error":"HTTP error","status":e.code}),file=sys.stderr); sys.exit(2)
    except Exception as e:
        print(json.dumps({"error":type(e).__name__}),file=sys.stderr); sys.exit(2)
if __name__ == "__main__": main()
