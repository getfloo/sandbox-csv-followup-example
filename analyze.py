"""Each invocation reads the same bytes it verifies, with no interpreter state."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path


def analyze(path, before, after, question, expected_sha=None, customer=None):
    data = Path(path).read_bytes()
    if expected_sha is not None and sha256(data).hexdigest() != expected_sha:
        raise ValueError("CSV changed")
    totals = Counter()
    rows = list(csv.DictReader(io.StringIO(data.decode(), newline="")))
    for row in rows:
        totals[row["month"], row["customer"]] += int(row["cents"])
    customers = sorted({row["customer"] for row in rows})
    changes = {name: totals[after, name] - totals[before, name] for name in customers}
    if question == "by-customer":
        return changes
    if question == "without":
        if customer not in changes:
            raise ValueError("missing selected customer")
        return {"excluded": customer, "other_change_cents": sum(changes.values()) - changes[customer]}
    if question != "total":
        raise ValueError("unknown question")
    old = sum(totals[before, name] for name in customers)
    new = sum(totals[after, name] for name in customers)
    return {"before_cents": old, "after_cents": new, "change_cents": new - old}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", choices=["by-customer", "total", "without"])
    parser.add_argument("--csv", default="sales.csv")
    parser.add_argument("--sha256")
    parser.add_argument("--customer")
    args = parser.parse_args()
    answer = analyze(args.csv, "2026-09", "2026-10", args.question, args.sha256, args.customer)
    if args.question == "without":
        with open("remaining.csv", "w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(["excluded", "other_change_cents"])
            writer.writerow([answer["excluded"], answer["other_change_cents"]])
    print(json.dumps(answer, sort_keys=True))
