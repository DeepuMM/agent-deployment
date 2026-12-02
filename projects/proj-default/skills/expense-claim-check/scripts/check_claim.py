"""Compare an expense claim with the policy limit. Prints JSON; no network, no files."""
import argparse
import json

LIMITS = {   # per night or per day, as in references/limits.md
    "hotel-domestic": (2500, "THB per night"),
    "hotel-international": (180, "USD per night"),
    "meals-domestic": (600, "THB per day"),
}

parser = argparse.ArgumentParser()
parser.add_argument("--category", required=True, choices=sorted(LIMITS))
parser.add_argument("--amount", required=True, type=float, help="amount per night or per day")
parser.add_argument("--units", type=int, default=1, help="number of nights or days")
args = parser.parse_args()

limit, unit = LIMITS[args.category]
over = max(0.0, args.amount - limit)
print(json.dumps({"category": args.category, "within_policy": over == 0, "limit": f"{limit:,} {unit}",
                  "over_by": round(over, 2), "total_over": round(over * args.units, 2)}))
