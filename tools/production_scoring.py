"""v0.7 production measures beside the historical Lex30 scores."""
import csv
import evidence_v08
import statistics
from collections import Counter, defaultdict

EXPERIMENTS = {"listening-recall-v0.7", "listening-control-v0.7"}
RELATIONS = ("semantic", "collocation", "form", "indirect", "unrelated", "uncertain")
DECISIONS = ("valid", "low_frequency", "invalid", "uncertain")
KEY = ("analysis_session_key", "stimulus", "slot")
ANSWERS = ("raw_response", "lookup_token", "normalized_head")
RATING_FIELDS = [*KEY, *ANSWERS, "word_decision", "relation", "reviewer", "reason"]


def read_ratings(rows):
    ratings = {}
    for row in rows:
        key = tuple(row[k] for k in KEY)
        if key in ratings:
            raise ValueError(f"Duplicate production rating {key}")
        if row["word_decision"] not in ("", *DECISIONS) or row["relation"] not in ("", *RELATIONS):
            raise ValueError(f"Invalid word or relation decision {key}")
        if (row["word_decision"] or row["relation"]) and not (row["reviewer"].strip() and row["reason"].strip()):
            raise ValueError(f"Production review needs reviewer and reason {key}")
        ratings[key] = row
    return ratings


def classify(t, decision):
    """Return source and extended class. Only human-verified off-list words can add points."""
    if t.nj8_status == "stimulus_repetition":
        return "cue_copy", "excluded"
    if not t.raw_response.strip():
        return "empty", "empty"
    if not t.is_lexical_token:
        return "nonlexical", "excluded" if decision == "invalid" else "pending"
    other = [b for b in (t.bnc_coca_band, t.ngsl_band) if b is not None]
    source = "nj8" if t.nj8_status == "in_list" else "other_list" if other else "unlisted"
    if decision == "invalid":
        return source, "excluded"
    # A substring of a mixed-script or malformed answer is insufficient evidence.
    if not decision and t.raw_response.strip() != t.response_token:
        return source, "pending"
    if decision == "uncertain":
        return source, "pending"
    if decision == "low_frequency" and (source == "nj8" or 1 in other):
        raise ValueError(f"Cannot overrule NJ8 or a K1 match with low_frequency: {t.lookup_token}")
    if source == "nj8":
        return source, "k2_plus" if t.nj8_score_token else "k1"
    if decision == "low_frequency" or (decision == "valid" and other and min(other) > 1):
        return source, "k2_plus"
    if decision == "valid":
        return source, "k1" if 1 in other else "valid_unranked"
    return source, "pending"


def evaluate(scored, summary, nj8, subtlex, review_path=None, *, experiment_id=None):
    ratings = {}
    if review_path:
        with review_path.open(encoding="utf-8-sig", newline="") as f:
            ratings = read_ratings(csv.DictReader(f))
    audit, seen = [], set()
    groups = defaultdict(list)
    for t in scored:
        key = t.analysis_session_key, t.stimulus, str(t.response_order)
        if key in seen or t.extra_tokens_in_slot:
            raise ValueError(f"Expected a unique single-word slot at {key}")
        seen.add(key)
        rating = ratings.pop(key, {})
        if rating and any(rating[k] != getattr(t, k) for k in ANSWERS):
            raise ValueError(f"Stale production review {key}")
        decision = rating.get("word_decision", "")
        source, status = classify(t, decision)
        if source in {"empty", "cue_copy", "nonlexical"} and decision not in {"", "invalid", "uncertain"}:
            raise ValueError(f"Review the spelling before accepting {key}")
        word = t.normalized_head
        freq = (subtlex.get(t.lookup_token) or subtlex.get(word) or {}).get("subtlex_lg10wf")
        row = dict(zip(KEY, key))
        row.update({k: getattr(t, k) for k in ANSWERS})
        row.update(manual_override_applied=t.manual_override_applied, manual_override_note=t.manual_override_note,
                   source=source, nj8_band=t.nj8_band, bnc_coca_band=t.bnc_coca_band,
                   ngsl_band=t.ngsl_band, extended_class=status, subtlex_lg10wf=freq,
                   word_decision=decision, relation=rating.get("relation", ""),
                   reviewer=rating.get("reviewer", ""), reason=rating.get("reason", ""))
        audit.append(row)
        groups[t.analysis_session_key].append(row)
    if ratings:
        raise ValueError("Production review contains unknown slots")
    for result in summary:
        rows = groups[result["analysis_session_key"]]
        result.update(summarize(rows, nj8))
        if experiment_id in evidence_v08.EXPERIMENTS:
            result["experiment_id"] = experiment_id
            evidence_v08.frequency_evidence(rows,result,nj8,subtlex)
    return audit


def summarize(rows, nj8):
    valid = [r for r in rows if r["extended_class"] in {"k1", "k2_plus", "valid_unranked"}]
    by_head = defaultdict(list)
    for r in valid:
        by_head[r["normalized_head"]].append(r)
    # Classify each head once, after excluding cue copies and rejected occurrences.
    # Use the canonical rank when available, then the lowest numbered attested band.
    candidate = extended = classified = within = across = 0
    for head, occurrences in by_head.items():
        cues = len({r["stimulus"] for r in occurrences})
        within += len(occurrences) - cues
        across += cues - 1
        bands = [r["nj8_band"] for r in occurrences if r["nj8_band"] is not None]
        if bands:
            classified += 1
            low = nj8[head] > 1000 if head in nj8 else min(bands) > 1
            candidate += low
            extended += low
        elif all(r["extended_class"] == "k2_plus" for r in occurrences):
            extended += 1
    freq = [r["subtlex_lg10wf"] for r in valid if r["subtlex_lg10wf"] is not None]
    relations = Counter(r["relation"] for r in rows)
    return dict(valid_production_tokens=len(valid), valid_production_types=len(by_head),
                candidate_k2_types=candidate, classified_nj8_types=classified,
                k2_percent_valid_types=round(100 * candidate / len(by_head), 2) if by_head else "",
                k2_percent_classified_types=round(100 * candidate / classified, 2) if classified else "",
                within_cue_repeats=within, across_cue_reuses=across,
                extended_k2_types=extended, extended_k2_tokens=sum(r["extended_class"] == "k2_plus" for r in valid),
                pending_tokens=sum(r["extended_class"] == "pending" for r in rows),
                valid_unranked_tokens=sum(r["extended_class"] == "valid_unranked" for r in valid),
                other_list_tokens=sum(r["source"] == "other_list" for r in rows),
                unlisted_tokens=sum(r["source"] == "unlisted" for r in rows),
                mean_subtlex_log_frequency=round(statistics.fmean(freq), 4) if freq else "",
                subtlex_covered_tokens=len(freq), **{"relation_" + k: relations[k] for k in RELATIONS})


RANK_COMPARISONS = {
    "candidate_vs_tokens": ("candidate_k2_types", "nj8_token_score"),
    "extended_vs_candidate": ("extended_k2_types", "candidate_k2_types"),
    "subtlex_vs_candidate": ("mean_subtlex_log_frequency", "candidate_k2_types"),
}


def add_rank_changes(sessions, cue_count):
    """Positive changes move toward rank 1. Use the same complete cases within each pair."""
    complete = [r for r in sessions if r["completed"] and r["trials"] == cue_count]
    comparisons = dict(RANK_COMPARISONS)
    if sessions and "majority_k2_heads" in sessions[0]:
        comparisons.update({f+"_vs_candidate":(f,"candidate_k2_types") for f in evidence_v08.TYPE_SCORES})
    for name, (alternative, reference) in comparisons.items():
        paired = [r for r in complete if r[alternative] != "" and r[reference] != ""]

        def midranks(field):
            values = [float(r[field]) for r in paired]
            counts = Counter(values)
            ranks, ahead = {}, 0
            for value in sorted(counts, reverse=not field.startswith("mean_subtlex")):
                ranks[value] = ahead + (counts[value] + 1) / 2
                ahead += counts[value]
            return [ranks[v] for v in values]

        for r in sessions:
            r["rank_change_" + name] = ""
            r["rank_n_" + name] = len(paired)
        if len(paired) >= 2:
            for r, base, new in zip(paired, midranks(reference), midranks(alternative)):
                r["rank_change_" + name] = base - new
