"""Two independent reports over one persisted CSV."""
import argparse
import csv
import json
from collections import Counter

def analyze(path, before, after, question):
    with open(path, encoding="utf-8", newline="") as data:
        rows = list(csv.DictReader(data))
    totals = Counter()
    for row in rows:
        totals[row["month"], row["customer"]] += int(row["cents"])
    customers = sorted({row["customer"] for row in rows})
    if question == "by-customer":
        return {name: totals[after, name] - totals[before, name] for name in customers}
    old = sum(totals[before, name] for name in customers)
    new = sum(totals[after, name] for name in customers)
    return {"before_cents": old, "after_cents": new, "change_cents": new - old}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", choices=["by-customer", "total"])
    parser.add_argument("--csv", default="sales.csv")
    args = parser.parse_args()
    print(json.dumps(analyze(args.csv, "2026-09", "2026-10", args.question), sort_keys=True))
