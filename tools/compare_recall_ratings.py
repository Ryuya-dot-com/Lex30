"""Compare independent ratings and prepare a CSV for adjudication."""
import argparse
import csv
import sys
from pathlib import Path

from pilot_evidence import read_decisions


def compare(left, right):
    if not left or left.keys() != right.keys():
        raise ValueError("Rate the same nonempty set of trials")
    counts = {"heard_decision": 0, "meaning_decision": 0}
    rows = []
    for key, a in left.items():
        b = right[key]
        if any(a[k] != b[k] for k in ("heard_word", "japanese_meaning")):
            raise ValueError(f"Different raw answers for {key}")
        if a["reviewer"].strip() == b["reviewer"].strip():
            raise ValueError(f"Use independent raters for {key}")
        row = dict(a)
        row["reviewer"] = f'{a["reviewer"]} / {b["reviewer"]}'
        row["reason"] = f'{a["reason"]} / {b["reason"]}'
        pending = []
        for field in counts:
            if not a[field] or not b[field]:
                raise ValueError(f"Both reviewers must record {field} for {key}")
            counts[field] += a[field] == b[field]
            row[field + "_1"] = a[field]
            row[field + "_2"] = b[field]
            if a[field] != b[field] or a[field] == "uncertain":
                row[field] = "uncertain"
                pending.append(field)
        row["adjudicate"] = "|".join(pending)
        rows.append(row)
    return rows, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ratings", nargs=2, type=Path)
    args = parser.parse_args()
    ratings = []
    for path in args.ratings:
        with path.open(encoding="utf-8-sig", newline="") as f:
            ratings.append(read_decisions(csv.DictReader(f)))
    rows, counts = compare(*ratings)
    for field, count in counts.items():
        print(f"{field} exact agreement {count}/{len(rows)}", file=sys.stderr)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
