"""Descriptive cue and response-slot evidence. No change to the Lex30 token benchmark."""
from __future__ import annotations

import math
import re
import statistics
import unicodedata
from collections import Counter, defaultdict

import score_lex30
from transcribe_spoken_lex30 import HOMOPHONE_LOOKUP


def pct(n, total):
    return round(100 * n / total, 2) if total else ""


def yes(value):
    return str(value).lower() in ("true", "1", "yes")


def normalize_answer(value):
    return re.sub(r"[\s。、.!！?？]+$", "", unicodedata.normalize("NFKC", value).strip())


def is_katakana(value):
    return bool(re.fullmatch("[ァ-ヿー]+", value))


def needs_clarification(word, answer, policy):
    value = normalize_answer(answer)
    return is_katakana(value) and value not in policy["distinctLoanwords"].get(word, [])


def validate_clarifications(ordered, policy):
    errors, pending = [], []
    last_recall = max((r.get("FollowUpSemanticEndedAt") or "" for r in ordered.values()), default="")
    for r in ordered.values():
        word = r["Stimulus"]
        required = policy.get("clarifyKatakana") and needs_clarification(word, r.get("JapaneseMeaning", ""), policy)
        answered = bool(r.get("ClarificationEndedAt"))
        if required:
            pending.append(r)
        if bool(required) != yes(r.get("ClarificationRequired")):
            errors.append(f"Unexpected clarification flag for {word}")
        if not required and any(r.get(k) for k in ("ClarificationAnswer", "ClarificationOrder",
                                                   "ClarificationStartedAt", "ClarificationEndedAt", "ClarificationUnknown",
                                                   "ClarificationRT(ms)")):
            errors.append(f"Unexpected extra answer for {word}")
        if not required:
            continue
        if not answered and not r.get("CompletedAt") and not yes(r.get("FollowUpCompleted")):
            continue  # The original meaning was saved before an interruption.
        order = r.get("ClarificationOrder") or ""
        start = r.get("ClarificationStartedAt") or ""
        if (not answered or not start or not r.get("FollowUpSemanticEndedAt") or start < last_recall or start > r["ClarificationEndedAt"]
                or not order.isdecimal() or not 1 <= int(order) <= len(ordered)
                or bool((r.get("ClarificationAnswer") or "").strip()) == yes(r.get("ClarificationUnknown"))):
            errors.append(f"Invalid clarification for {word}")
    pending.sort(key=lambda r: int(r["MeaningRecallOrder"]) if (r.get("MeaningRecallOrder") or "").isdecimal() else 0)
    for i, r in enumerate(pending, 1):
        if r.get("ClarificationEndedAt") and (r.get("ClarificationOrder") != str(i) or
                (i > 1 and (not pending[i-2].get("ClarificationEndedAt") or
                            (r.get("ClarificationStartedAt") or "") < pending[i-2]["ClarificationEndedAt"]))):
            errors.append(f"Out-of-order clarification for {r['Stimulus']}")
    return errors


def validate_trials(rows, config):
    errors = []
    positions = defaultdict(set)
    sessions = {}
    sequence = defaultdict(dict)
    timing = config["followUp"]["recognition"]["timing"]
    required = ["ParticipantSessionId", "Participant", "ExperimentId", "Stimulus", "StimulusOrder",
                "Mode", "StimulusSetId", "AudioVersion", "RecognitionTiming"]
    for i, r in enumerate(rows, 1):
        if any(not str(r.get(k) or "").strip() for k in required) or r["RecognitionTiming"] != timing:
            errors.append(f"Missing identifiers or incorrect timing at row {i}")
            continue
        if config.get("scoringVersion") == "0.7" and r.get("ExperimentVersion") != config["experimentVersion"]:
            errors.append(f"Incorrect v0.7 experiment version at row {i}")
        sid = r["ParticipantSessionId"]
        identity = (r["Participant"], r.get("_source_file"))
        if sessions.setdefault(sid, identity) != identity:
            errors.append(f"Inconsistent session metadata at row {i}")
        if (r.get("StimulusOrderPolicy") != "separated_random" or r.get("StimulusSubset") != "all"
                or r.get("AssociationInstructionStyle") != "free" or yes(r.get("FollowUpEnabled")) != (timing == "immediate")):
            errors.append(f"Unexpected administration settings at row {i}")
        for key in ("Stimulus", "StimulusOrder", "MeaningRecallOrder"):
            v = r.get(key, "")
            if key == "MeaningRecallOrder" and not v:
                continue
            if key != "Stimulus" and (not v.isdecimal() or not 1 <= int(v) <= len(config["stimuli"])):
                errors.append(f"Invalid {key} at row {i}")
            if v in positions[sid, key]:
                errors.append(f"Duplicate {key} at row {i}")
            positions[sid, key].add(v)
        if r["StimulusOrder"].isdecimal():
            sequence[sid][int(r["StimulusOrder"])] = r
        done = yes(r.get("FollowUpCompleted"))
        if timing == "none":
            if done or any(r.get(k) for k in ("HeardWord", "JapaneseMeaning", "MeaningRecallOrder")):
                errors.append(f"Unexpected follow-up in control at row {i}")
        elif done:
            has_answer = bool((r.get("JapaneseMeaning") or "").strip())
            if not r.get("MeaningRecallOrder") or has_answer == yes(r.get("MeaningUnknown")):
                errors.append(f"Expected one meaning or explicit unknown at row {i}")
        elif r.get("CompletedAt"):
            errors.append(f"Missing follow-up in a completed session at row {i}")
    for sid, ordered in sequence.items():
        if config.get("scoringVersion") == "0.7":
            errors.extend(validate_clarifications(ordered, config["followUp"]["semantic"]))
        for position, r in ordered.items():
            following = ordered.get(position + 1, {})
            if any(r["Stimulus"] in group and following.get("Stimulus") in group
                   for group in config["separatedCueGroups"]):
                errors.append(f"Adjacent related cues at {sid}, position {position}")
            if timing == "immediate":
                # Browser ISO timestamps use fixed-width UTC, including milliseconds.
                times = [r.get("StimulusEndedAt"), r.get("FollowUpRecognitionStartedAt"),
                         r.get("FollowUpRecognitionEndedAt"), following.get("StimulusStartedAt"),
                         r.get("FollowUpSemanticStartedAt"), r.get("FollowUpSemanticEndedAt")]
                observed = [t for t in times if t]
                if observed != sorted(observed):
                    errors.append(f"Hearing report out of sequence at {sid}, position {position}")
    return errors


def hearing_status(word, heard, nj8):
    heard = heard.strip().lower()
    if not heard:
        return "missing"
    if heard == word:
        return "exact"
    if heard in HOMOPHONE_LOOKUP.get(word, ()):
        return "homophone_review"
    if heard in nj8:
        return "other_word_review"
    if score_lex30.levenshtein_similarity(word, heard) >= .75:
        return "spelling_review"
    return "unmatched_review"


def meaning_status(word, response, unknown, glosses):
    value = unicodedata.normalize("NFKC", response).strip()
    if unknown:
        return "unknown"
    if not value:
        return "missing"
    if value not in glosses.get(word, ()) or (word, value) == ("course", "もちろん"):
        return "unmatched_review"
    if re.fullmatch("[ァ-ヿー]+", value):
        return "katakana_review"
    return "exact_gloss"


def read_decisions(rows):
    decisions = {}
    for row in rows:
        key = (row["analysis_session_key"], row["stimulus"])
        if key in decisions:
            raise ValueError(f"Duplicate recall decision: {key}")
        for field in ("heard_decision", "meaning_decision"):
            if row[field] not in ("", "accept", "reject", "uncertain"):
                raise ValueError(f"Unexpected {field}: {row[field]}")
            if row[field] and not (row["reviewer"].strip() and row["reason"].strip()):
                raise ValueError(f"Missing reviewer or reason for {key}")
        if row.get("meaning_category", "") not in ("", "A", "B", "C", "D"):
            raise ValueError(f"Invalid meaning category for {key}")
        if "meaning_category" in row and row["meaning_decision"] == "accept" and not row["meaning_category"]:
            raise ValueError(f"Accepted meaning requires a category for {key}")
        if row.get("meaning_category") and not row["meaning_decision"]:
            raise ValueError(f"Category requires a meaning decision for {key}")
        if row.get("adjudicate") and "meaning_category" in row and not row["meaning_category"]:
            raise ValueError(f"Obtain a third category judgment before import for {key}")
        decisions[key] = row
    return decisions


def clarify_meaning(row, word, glosses, policy, decision, identified):
    original = normalize_answer(row.get("JapaneseMeaning", ""))
    extra = row.get("ClarificationAnswer", "").strip()
    explanation = normalize_answer(extra)
    unknown = yes(row.get("MeaningUnknown"))
    extra_unknown = yes(row.get("ClarificationUnknown"))
    if decision and (decision.get("clarification_answer") != extra
                     or yes(decision.get("clarification_unknown")) != extra_unknown
                     or yes(decision.get("meaning_unknown")) != unknown):
        raise ValueError(f"Stale meaning review for {word}")
    required = needs_clarification(word, original, policy)
    category = ("D" if unknown else "C" if required else "B" if is_katakana(original)
                else "A" if meaning_status(word, original, False, glosses) == "exact_gloss" else "")
    auto_category = category
    category = decision.get("meaning_category") or category
    md = decision.get("meaning_decision", "")
    if md == "accept" and category not in ("A", "B", "C"):
        raise ValueError(f"Accepted meaning requires a substantive category for {word}")
    if unknown and category != "D":
        raise ValueError(f"Explicit unknown cannot be reclassified for {word}")
    clarified = bool(explanation and not extra_unknown and explanation != original)
    eligible = (yes(row.get("FollowUpCompleted")) and bool(original) and not unknown
                and (clarified or (not required and category != "C")))
    if md == "accept" and not eligible:
        raise ValueError(f"Cannot accept missing, unknown or circular meaning for {word}")
    automatic = (category in ("A", "B") or (category == "C" and
                 meaning_status(word, explanation, False, glosses) == "exact_gloss"))
    accepted = bool(eligible and (md == "accept" if md else automatic))
    rejected = unknown or md == "reject" or (category == "C" and extra_unknown) or category == "D"
    outcome = ("supported" if accepted else "unsupported" if rejected else
               "pending" if yes(row.get("FollowUpCompleted")) else "incomplete")
    inclusive = accepted or (yes(row.get("FollowUpCompleted")) and not md and not rejected
                             and required and original in glosses.get(word, []))
    return dict(meaning_unknown=unknown, clarification_required=required,
                clarification_order=row.get("ClarificationOrder", ""), clarification_rt_ms=row.get("ClarificationRT(ms)", ""),
                clarification_answer=extra, clarification_unknown=extra_unknown,
                auto_category=auto_category, meaning_category=category, meaning_outcome=outcome,
                meaning_supported=accepted, known=identified and accepted,
                known_strict=identified and accepted and not is_katakana(original),
                known_including_katakana=identified and inclusive)


def recall_trial(row, word, glosses, nj8, decision, policy=None):
    heard = row.get("HeardWord", "").strip()
    meaning = row.get("JapaneseMeaning", "").strip()
    completed = yes(row.get("FollowUpCompleted"))
    audio_ok = int(row.get("AudioPlayCount") or 0) > 0 and not row.get("AudioErrorAt(ms)")
    h = hearing_status(word, heard, nj8)
    m = meaning_status(word, meaning, yes(row.get("MeaningUnknown")), glosses)
    if decision and (decision["heard_word"] != heard or decision["japanese_meaning"] != meaning):
        raise ValueError(f"Review no longer matches the raw answers for {word}")
    hd, md = decision.get("heard_decision", ""), decision.get("meaning_decision", "")
    identified = bool(heard and audio_ok and (hd == "accept" if hd else h == "exact"))
    supported = bool(completed and meaning and m != "unknown" and
                     (md == "accept" if md else m in {"exact_gloss", "katakana_review"}))
    katakana = bool(re.fullmatch("[ァ-ヿー]+", unicodedata.normalize("NFKC", meaning)))
    accepted = supported and not katakana
    result = dict(heard_word=heard, heard_confidence=row.get("HeardConfidence", ""), audio_ok=audio_ok,
                japanese_meaning=meaning, hearing_status=h, meaning_status=m,
                identified=identified, meaning_supported=accepted, known=identified and accepted,
                known_including_katakana=identified and supported, heard_decision=hd, meaning_decision=md,
                reviewer=decision.get("reviewer", ""), reason=decision.get("reason", ""))
    if policy and policy.get("clarifyKatakana"):
        result["raw_gloss_status"] = result.pop("meaning_status")
        result.update(clarify_meaning(row, word, glosses, policy, decision, identified))
    return result


def trial_evidence(raw_rows, scored, glosses, decisions, *, config=None, production=None):
    """Join on the original trial, never on a shuffled meaning position."""
    policy = (config or {}).get("followUp", {}).get("semantic")
    audit = {(p["analysis_session_key"], p["stimulus"], p["slot"]): p for p in production or []}
    by_trial = defaultdict(list)
    for token in scored:
        by_trial[token["analysis_session_key"], token["stimulus"]].append(token)
    nj8 = score_lex30.load_nj8(score_lex30.DEFAULT_NJ8_PATH)
    trials, slots = [], []
    seen = set()
    for r in raw_rows:
        sid = score_lex30.analysis_session_key(r["_source_file"], r["ParticipantSessionId"].strip(), r["Participant"].strip())
        word = r["Stimulus"].strip()
        key = sid, word
        if key in seen or key not in by_trial:
            raise ValueError(f"Missing or repeated trial: {key}")
        seen.add(key)
        base = dict(analysis_session_key=sid, participant_id=r["Participant"], experiment_id=r["ExperimentId"],
                    stimulus=word, presentation_order=r["StimulusOrder"], completed=bool(r.get("CompletedAt")))
        tokens = by_trial[key]
        if sorted(int(t["response_order"]) for t in tokens) != [1, 2, 3, 4]:
            raise ValueError(f"Expected four single-word slots for {key}")
        valid, unresolved = [], False
        extended = []
        for t in sorted(tokens, key=lambda t: int(t["response_order"])):
            classified = t["nj8_status"] == "in_list"
            empty = not t["raw_response"].strip()
            if classified:
                valid.append(t)
            elif not empty:
                unresolved = True
            extra = {}
            if production is not None:
                status = audit[(*key, t["response_order"])]["extended_class"]
                extended.append(status)
                extra["extended_class"] = status
            slots.append(dict(**base, **extra, slot=t["response_order"], status=t["nj8_status"],
                              produced=int(classified) if classified or empty else "",
                              k2=int(t["nj8_score_token"]) if classified else ""))
        k2 = sum(int(t["nj8_score_token"]) for t in valid)
        state = "k2_plus" if k2 else "unresolved" if unresolved else "k1_only" if valid else "empty"
        check = {}
        if r["RecognitionTiming"] == "immediate":
            check = recall_trial(r, word, glosses, nj8, decisions.get(key, {}), policy)
        if extended:
            check["extended_production"] = ("k2_plus" if "k2_plus" in extended else
                "unresolved" if set(extended) & {"pending", "valid_unranked", "excluded"} else
                "k1_only" if "k1" in extended else "empty")
        trial = dict(**base, meaning_order=r.get("MeaningRecallOrder", ""), audio_plays=r.get("AudioPlayCount", ""),
                     first_response=valid[0]["normalized_head"] if valid and valid[0]["response_order"] == "1" else "",
                     classified_tokens=len(valid), k2_tokens=k2, production=state, **check)
        trials.append(trial)
    if set(decisions) - seen:
        raise ValueError("Recall review contains unknown trials")
    return trials, slots


def blind_review(trials):
    fields = ("analysis_session_key", "stimulus", "heard_word", "japanese_meaning")
    if trials and "clarification_answer" in trials[0]:
        fields += ("meaning_unknown", "clarification_answer", "clarification_unknown")
    return [dict({k: t[k] for k in fields}, **({"meaning_category": ""} if "meaning_unknown" in t else {}),
                 heard_decision="", meaning_decision="", reviewer="", reason="")
            for t in trials]


def nonproduction(trials):
    out = {}
    variants = [("known", "", "production"), ("known_including_katakana", "_inclusive", "production")]
    include_bounds = bool(trials and "known_strict" in trials[0])
    if include_bounds:
        variants.extend([("known_strict", "_strict", "production"), ("known", "_extended", "extended_production")])
        for label in ("A", "B", "C", "D"):
            out["meaning_" + label] = sum(t["meaning_category"] == label for t in trials)
        out["meaning_pending"] = sum(t["meaning_outcome"] == "pending" for t in trials)
        out["clarifications_required"] = sum(t["clarification_required"] for t in trials)
        out["clarifications_unknown"] = sum(t["clarification_unknown"] for t in trials)
    for column, suffix, state_key in variants:
        known = Counter(t[state_key] for t in trials if t[column])
        n = sum(known.values()) - known["unresolved"]
        out["known_cues" + suffix] = sum(known.values())
        out["classifiable_known_cues" + suffix] = n
        out["k2_nonproduction_percent" + suffix] = pct(known["k1_only"] + known["empty"], n)
        if include_bounds:
            total = sum(known.values())
            definite = known["k1_only"] + known["empty"]
            out["k2_nonproduction_lower" + suffix] = pct(definite, total)
            out["k2_nonproduction_upper" + suffix] = pct(definite + known["unresolved"], total)
        for state in ("k2_plus", "k1_only", "empty", "unresolved"):
            out["known_" + state + suffix] = known[state]
    return out


def cue_screen(trials, item_diagnostics, norms):
    rest = {r["stimulus"]: r["item_rest_correlation"] for r in item_diagnostics if r["score_field"] == "nj8_token_score"}
    norm_words = {cue for cue, _ in norms}
    by_cue = defaultdict(list)
    for t in trials:
        by_cue[t["stimulus"]].append(t)
    results = []
    for word, rows in sorted(by_cue.items()):
        first = Counter(t["first_response"] for t in rows if t["first_response"])
        n = sum(first.values())
        entropy = -sum((f/n)*math.log2(f/n) for f in first.values()) if n else None
        checks = [t for t in rows if "identified" in t]
        heard = [t for t in checks if t["audio_ok"]]
        classified = sum(t["classified_tokens"] for t in rows)
        results.append(dict(stimulus=word, presented=len(rows), first_valid=n,
                            dominant_first="|".join(sorted(w for w in first if first[w] == max(first.values()))),
                            dominance_percent=pct(max(first.values(), default=0), n),
                            first_entropy_bits=round(abs(entropy), 4) if n else "",
                            audio_issues=sum(not t["audio_ok"] for t in checks) if checks else "",
                            replays=sum(int(t["audio_plays"] or 0) > 1 for t in rows),
                            hearing_missing=sum(t["hearing_status"] == "missing" for t in heard) if checks else "",
                            identification_n=len(heard) if checks else "",
                            identification_percent=pct(sum(t["identified"] for t in heard), len(heard)),
                            classified_tokens=classified, k2_yield_percent=pct(sum(t["k2_tokens"] for t in rows), classified),
                            no_response_percent=pct(sum(t["production"] == "empty" for t in rows), len(rows)),
                            unresolved_trials=sum(t["production"] == "unresolved" for t in rows),
                            mean_position=round(statistics.mean(int(t["presentation_order"]) for t in rows), 2),
                            norm_available=word in norm_words, item_rest=rest.get(word, "")))
    yields = sorted(r["k2_yield_percent"] for r in results if r["k2_yield_percent"] != "")
    q1 = statistics.quantiles(yields, method="inclusive")[0] if len(yields) > 1 else None
    for r in results:
        flags = []
        if r["audio_issues"]:
            flags.append("check_audio")
        if r["first_valid"] < 50:
            flags.append("limited_first_responses")
        if r["identification_percent"] != "" and r["identification_percent"] < 90:
            flags.append("check_hearing")
        if r["dominance_percent"] != "" and r["dominance_percent"] >= 50:
            flags.append("dominant_first")
        if q1 is not None and r["k2_yield_percent"] != "" and r["k2_yield_percent"] < q1:
            flags.append("low_yield")
        if r["item_rest"] != "" and float(r["item_rest"]) < 0:
            flags.append("negative_item_rest")
        r["review_flags"] = "|".join(flags)
    return results
