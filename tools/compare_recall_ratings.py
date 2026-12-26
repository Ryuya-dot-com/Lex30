"""Compare two independent recall or production rating sheets before adjudication."""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from pilot_evidence import read_decisions
from production_scoring import ANSWERS, read_ratings


def compare(left, right):
    if not left or left.keys() != right.keys():
        raise ValueError("Rate the same nonempty set of trials")
    sample = next(iter(left.values()))
    if ("meaning_category" in sample) != ("meaning_category" in next(iter(right.values()))):
        raise ValueError("Use rating sheets for the same version")
    if "slot" in sample:
        fields = ("word_decision", "relation")
        answers = ANSWERS
    else:
        fields = ("heard_decision", "meaning_decision")
        answers = ("heard_word", "japanese_meaning")
        if "heard_word" not in sample:
            fields = ("meaning_decision",)
            answers = ("japanese_meaning",)
        if "check_format" in sample:
            answers += ("check_format","check_prompt","check_options")
        if "meaning_category" in sample:
            fields += ("meaning_category",)
            answers += ("meaning_unknown", "clarification_answer", "clarification_unknown")
    counts = dict.fromkeys(fields, 0)
    rows = []
    for key, a in left.items():
        b = right[key]
        if a.keys() != b.keys() or any(a[k] != b[k] for k in answers):
            raise ValueError(f"Different raw answers for {key}")
        if a["reviewer"].strip().casefold() == b["reviewer"].strip().casefold():
            raise ValueError(f"Use independent raters for {key}")
        row = dict(a)
        row["reviewer"] = f'{a["reviewer"]} / {b["reviewer"]}'
        row["reason"] = f'{a["reason"]} / {b["reason"]}'
        pending = []
        for field in fields:
            if not a[field] or not b[field]:
                raise ValueError(f"Both reviewers must record {field} for {key}")
            counts[field] += a[field] == b[field]
            row[field + "_1"] = a[field]
            row[field + "_2"] = b[field]
            if a[field] != b[field] or a[field] == "uncertain":
                row[field] = "" if field == "meaning_category" else "uncertain"
                pending.append(field)
        if "meaning_category" in pending:
            row["meaning_decision"] = "uncertain"
        row["adjudicate"] = "|".join(pending)
        rows.append(row)
    return rows, counts


def agreement(rows, fields, strata=None):
    """Unweighted Cohen's kappa and symmetric category agreement, before adjudication."""
    groups = defaultdict(list)
    for r in rows:
        groups["overall", "all"].append(r)
        groups["stimulus", r["stimulus"]].append(r)
        if strata is not None:
            groups["proficiency", strata[r["analysis_session_key"]]].append(r)
    for (scope, group), subset in groups.items():
        for field in fields:
            pairs = [(r[field + "_1"], r[field + "_2"]) for r in subset]
            n = len(pairs)
            a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
            hits = Counter(x for x, y in pairs if x == y)
            expected = sum(a[k] * b[k] for k in a)
            # Use integer counts to handle zero marginal variation exactly.
            denom = n*n - expected
            kappa = (sum(hits.values())*n - expected) / denom if denom else ""
            for category in sorted(a.keys() | b.keys()):
                yield dict(scope=scope, group=group, field=field, n=n,
                           agreement=sum(hits.values())/n, kappa=kappa, category=category,
                           rater_1=a[category], rater_2=b[category], both=hits[category],
                           category_agreement=2*hits[category]/(a[category]+b[category]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ratings", nargs=2, type=Path)
    parser.add_argument("--agreement", type=Path, help="Separate agreement CSV.")
    parser.add_argument("--strata", type=Path, help="Optional analysis_session_key,proficiency CSV.")
    args = parser.parse_args()
    ratings = []
    for path in args.ratings:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            ratings.append(read_ratings(reader) if "slot" in (reader.fieldnames or []) else read_decisions(reader))
    rows, counts = compare(*ratings)
    strata = None
    if args.strata:
        if not args.agreement:
            parser.error("--strata requires --agreement")
        strata = {}
        with args.strata.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                key = r["analysis_session_key"]
                if not r["proficiency"].strip() or key in strata:
                    parser.error("Missing proficiency or duplicate session")
                strata[key] = r["proficiency"].strip()
        if any(r["analysis_session_key"] not in strata for r in rows):
            parser.error("Missing proficiency for a rated session")
    metrics = list(agreement(rows, counts, strata))
    if args.agreement:
        with args.agreement.open("x", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(metrics[0]))
            writer.writeheader()
            writer.writerows(metrics)
    for field, count in counts.items():
        k = next(m["kappa"] for m in metrics if m["field"] == field)
        print(f"{field} exact agreement {count}/{len(rows)}, kappa {k if k != '' else 'undefined'}", file=sys.stderr)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
