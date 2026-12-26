"""Link separately collected form and meaning ratings for prespecified targets."""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

import score_lex30


def link(scored, ratings, lemmas):
    by_trial = defaultdict(list)
    for token in scored:
        by_trial[token["analysis_session_key"], token["stimulus"]].append(token)
    seen = set()
    targets = {}
    for row in ratings:
        key = (row["analysis_session_key"], row["stimulus"])
        target = score_lex30.antbnc_normalize(row["target"].strip().lower(), lemmas)
        cue = score_lex30.antbnc_normalize(key[1], lemmas)
        if key in seen or key not in by_trial or len(by_trial[key]) != 4:
            raise ValueError(f"Missing or repeated trial {key}")
        if not target or target == cue or " " in target or targets.setdefault(key[1], target) != target:
            raise ValueError(f"Expected a common single-word target distinct from the cue for {key}")
        seen.add(key)
        form, meaning = row["form_recall"], row["meaning_recall"]
        if form not in {"0", "1", ""} or meaning not in {"0", "1", ""}:
            raise ValueError(f"Expected 0, 1 or missing for {key}")
        tokens = by_trial[key]
        hit = any(t["normalized_head"] == target and t["nj8_status"] == "in_list" for t in tokens)
        pending = any(t["nj8_status"] not in {"in_list", "no_response"} for t in tokens)
        yield dict(analysis_session_key=key[0], stimulus=key[1], target_head=target,
                   free_association_hit=1 if hit else "" if pending else 0,
                   form_recall=form, meaning_recall=meaning,
                   meaning_without_form=int(meaning == "1" and form == "0") if form and meaning else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scored", type=Path)
    parser.add_argument("ratings", type=Path)
    args = parser.parse_args()
    with args.scored.open(encoding="utf-8-sig", newline="") as a, args.ratings.open(encoding="utf-8-sig", newline="") as b:
        rows = list(link(csv.DictReader(a), csv.DictReader(b), score_lex30.load_antbnc(score_lex30.DEFAULT_ANTBNC_PATH)))
    if not rows:
        raise SystemExit("Supply rated targets from the independent tasks")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
