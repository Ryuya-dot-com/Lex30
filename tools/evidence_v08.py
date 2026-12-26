"""Additional checks for the v0.8 listening study. No inferred or imputed learner responses."""
from collections import Counter, defaultdict
import math
import statistics

EXPERIMENTS = {f"listening-{name}-v0.8" for name in ("recall", "control", "wait", "norm-x", "norm-y")}
VALID = {"k1", "k2_plus", "valid_unranked"}
TYPE_SCORES = {
    "bnc_k2_heads": "BNC/COCA K2+ distinct heads",
    "ngsl_k2_heads": "NGSL K2+ distinct heads",
    "majority_k2_heads": "K2+ majority among heads covered by all lists",
    "mean_subtlex_type_log_frequency": "SUBTLEX-US mean log frequency per distinct head",
}


def percentage(n,d):
    return round(100*n/d, 2) if d else ""


def nj8_low(head, rows, nj8):
    bands = [r["nj8_band"] for r in rows if r["nj8_band"] is not None]
    if not bands:
        return None
    return nj8[head] > 1000 if head in nj8 else min(bands) > 1


def distinct_evidence(rows, summary, nj8):
    """Remove each cue from its head's occurrences, preserving canonical NJ8 precedence."""
    groups = defaultdict(list)
    for r in rows:
        if r["extended_class"] in VALID:
            groups[r["normalized_head"]].append(r)
    delta, count = Counter(), Counter()
    for head, occurrences in groups.items():
        low = nj8_low(head, occurrences, nj8)
        if low is not None:
            count["nj8"] += int(low)
            for cue in {r["stimulus"] for r in occurrences}:
                rest = [r for r in occurrences if r["stimulus"] != cue]
                delta[cue] += int(low) - int(bool(nj8_low(head, rest, nj8)))
        for r in occurrences:
            r["candidate_head_k2"] = "" if low is None else int(low)
    if count["nj8"] != summary["candidate_k2_types"]:
        raise ValueError("Inconsistent distinct-head count")
    for r in rows:
        r.setdefault("candidate_head_k2", "")
        r["cue_delta"] = delta[r["stimulus"]]
        r["types_without_cue"] = summary["candidate_k2_types"] - r["cue_delta"]
    return groups


def valid_slot(r):
    return r["extended_class"] in VALID


def cue_evidence(trial, slots):
    first = slots[0]
    words = [r["normalized_head"] for r in slots if valid_slot(r)]
    trial.update(cue_delta=int(first["cue_delta"]), types_without_cue=int(first["types_without_cue"]),
                 valid_first=first["normalized_head"] if valid_slot(first) else "",
                 valid_heads="|".join(dict.fromkeys(words)), valid_count=len(words),
                 off_list_valid=sum(valid_slot(r) and r["source"]!="nj8" for r in slots),
                 pending_count=sum(r["extended_class"]=="pending" for r in slots))



def norm_tables(trials, item_stats=()):
    """Use one QC-approved exposure per learner and cue within a single assignment."""
    rest = {}
    for r in item_stats:
        if r["score_field"]=="nj8_token_score":
            word = r["stimulus"]
            # Per-batch correlations cannot be averaged or overwritten.
            rest[word] = r["item_rest_correlation"] if word not in rest else ""
    groups, seen = defaultdict(list), set()
    assigned, totals = Counter(),Counter()
    for r in trials:
        for level in ("all",r.get("proficiency")):
            if level:
                assigned[level,r["stimulus"]] += 1
                groups[level,r["stimulus"]]
        totals[r["analysis_session_key"]] += int(r["k2_tokens"])
        if str(r["completed"]).lower() != "true" or str(r["exposure_ok"]).lower() != "true":
            continue
        key = r["participant_id"], r["stimulus"]
        if key in seen:
            raise ValueError(f"Repeated exposure in norms: {key}")
        seen.add(key)
        groups["all", r["stimulus"]].append(r)
        if r.get("proficiency"):
            groups[r["proficiency"], r["stimulus"]].append(r)
    pairs, cues = [], []
    for (group, cue), rows in sorted(groups.items()):
        first = Counter(r["valid_first"] for r in rows if r["valid_first"])
        any4 = Counter(w for r in rows for w in set(r["valid_heads"].split("|")) if w)
        n, f = len(rows), sum(first.values())
        for word, count in sorted(any4.items()):
            pairs.append(dict(proficiency=group,cue=cue,response=word,exposures=n,first_valid=f,
                              first_count=first[word],any_count=count,p_first=first[word]/f if f else "",
                              p_any=count/n))
        def evidence(field):
            observed = [int(r[field]) for r in rows if r.get(field,"") != ""]
            return len(observed), percentage(sum(observed),len(observed))
        hearing_n, hearing = evidence("independent_hearing")
        meaning_n, meaning = evidence("independent_meaning")
        total = sum(int(r["classified_tokens"]) for r in rows)
        x = [int(r["k2_tokens"]) for r in rows]
        y = [totals[r["analysis_session_key"]]-v for r,v in zip(rows,x)]
        correlation = statistics.correlation(x,y) if len(set(x))>1 and len(set(y))>1 else ""
        cues.append(dict(proficiency=group,cue=cue,assigned=assigned[group,cue],exposures=n,first_valid=f,
                         first_entropy=-sum(v/f*math.log2(v/f) for v in first.values()) if f else "",
                         dominance_pct=percentage(max(first.values(),default=0),f),
                         empty_pct=percentage(sum(r["production"]=="empty" for r in rows),n),
                         k2_yield_pct=percentage(sum(int(r["k2_tokens"]) for r in rows),total),
                         mean_unique_contribution=statistics.mean(int(r["cue_delta"]) for r in rows) if n else "",
                         pending_slots=sum(int(r["pending_count"]) for r in rows),
                         off_list_valid=sum(int(r["off_list_valid"]) for r in rows),
                         mean_position=statistics.mean(int(r["presentation_order"]) for r in rows) if n else "",
                         item_rest=correlation,batch_item_rest=rest.get(cue,"") if group=="all" else "",
                         hearing_n=hearing_n,hearing_pct=hearing,meaning_n=meaning_n,meaning_pct=meaning))
    for group in {r["proficiency"] for r in cues}:
        subset = [r for r in cues if r["proficiency"]==group]
        for r in subset:
            flags = []
            if r["exposures"] < r["assigned"]:
                flags.append("playback_exclusions")
            if r["first_valid"] < 50:
                flags.append("limited_first")
            for field, threshold in (("hearing_pct",90), ("meaning_pct",90), ("item_rest",.2)):
                if r[field] == "":
                    flags.append("missing_"+field)
                elif float(r[field]) < threshold:
                    flags.append("low_"+field)
            if r["dominance_pct"] != "" and r["dominance_pct"] >= 50:
                flags.append("dominant")
            if r["empty_pct"] != "" and r["empty_pct"] > 10:
                flags.append("empty")
            for field in ("first_entropy","mean_unique_contribution","k2_yield_pct"):
                values = [s[field] for s in subset if s[field] != ""]
                if len(values)>1 and r[field] != "" and r[field] <= statistics.quantiles(values,method="inclusive")[0]:
                    flags.append("bottom_quartile_"+field)
            r["review_flags"] = "|".join(flags)
    return pairs, cues


def frequency_evidence(rows, summary, nj8, subtlex):
    groups = distinct_evidence(rows,summary,nj8)
    counts = Counter()
    frequencies = []
    for head, records in groups.items():
        votes = []
        for source in ("nj8","bnc_coca","ngsl"):
            bands = [r[source+"_band"] for r in records if r[source+"_band"] is not None]
            low = nj8_low(head,records,nj8) if source=="nj8" else (min(bands)>1 if bands else None)
            votes.append(low)
            if low is not None:
                counts[source+"_coverage"] += 1
                counts[source] += int(low)
        if None in votes:
            label = "unlisted" if all(v is None for v in votes) else "partial"
        else:
            label = { (False,False,False):"all_k1", (True,True,True):"all_k2",
                      (True,False,False):"nj8_only_k2", (False,True,True):"nj8_only_k1" }.get(tuple(votes),"mixed")
            counts["common"] += 1
            counts["majority"] += sum(votes)>=2
        counts[label] += 1
        freq = subtlex.get(head,{}).get("subtlex_lg10wf")
        if freq is not None:
            frequencies.append(freq)
        for r in records:
            r.update(head_agreement=label, type_lg10wf=freq,
                     majority_k2="" if None in votes else int(sum(votes)>=2))
    for r in rows:
        r.setdefault("head_agreement","")
        r.setdefault("type_lg10wf",None)
        r.setdefault("majority_k2","")
    n = len(groups)
    # A missing list cannot establish zero low-frequency heads.
    summary.update(bnc_k2_heads=counts["bnc_coca"] if counts["bnc_coca_coverage"] else "",
                   ngsl_k2_heads=counts["ngsl"] if counts["ngsl_coverage"] else "",
                   majority_k2_heads=counts["majority"] if counts["common"] else "",
                   bnc_covered_heads=counts["bnc_coca_coverage"],ngsl_covered_heads=counts["ngsl_coverage"],
                   common_heads=counts["common"],subtlex_covered_heads=len(frequencies),
                   type_frequency_coverage_pct=percentage(len(frequencies),n),
                   mean_subtlex_type_log_frequency=round(statistics.fmean(frequencies),5) if frequencies else "")
    for label in ("all_k1","all_k2","nj8_only_k2","nj8_only_k1","mixed","partial","unlisted"):
        summary["heads_"+label] = counts[label]
