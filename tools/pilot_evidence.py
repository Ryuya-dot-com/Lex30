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
        decisions[key] = row
    return decisions


def recall_trial(row, word, glosses, nj8, decision):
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
    return dict(heard_word=heard, heard_confidence=row.get("HeardConfidence", ""), audio_ok=audio_ok,
                japanese_meaning=meaning, hearing_status=h, meaning_status=m,
                identified=identified, meaning_supported=accepted, known=identified and accepted,
                known_including_katakana=identified and supported, heard_decision=hd, meaning_decision=md,
                reviewer=decision.get("reviewer", ""), reason=decision.get("reason", ""))


def trial_evidence(raw_rows, scored, glosses, decisions):
    """Join on the original trial, never on a shuffled meaning position."""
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
        for t in sorted(tokens, key=lambda t: int(t["response_order"])):
            classified = t["nj8_status"] == "in_list"
            empty = not t["raw_response"].strip()
            if classified:
                valid.append(t)
            elif not empty:
                unresolved = True
            slots.append(dict(**base, slot=t["response_order"], status=t["nj8_status"],
                              produced=int(classified) if classified or empty else "",
                              k2=int(t["nj8_score_token"]) if classified else ""))
        k2 = sum(int(t["nj8_score_token"]) for t in valid)
        state = "k2_plus" if k2 else "unresolved" if unresolved else "k1_only" if valid else "empty"
        check = {}
        if r["RecognitionTiming"] == "immediate":
            check = recall_trial(r, word, glosses, nj8, decisions.get(key, {}))
        trial = dict(**base, meaning_order=r.get("MeaningRecallOrder", ""), audio_plays=r.get("AudioPlayCount", ""),
                     first_response=valid[0]["normalized_head"] if valid and valid[0]["response_order"] == "1" else "",
                     classified_tokens=len(valid), k2_tokens=k2, production=state, **check)
        trials.append(trial)
    if set(decisions) - seen:
        raise ValueError("Recall review contains unknown trials")
    return trials, slots


def blind_review(trials):
    fields = ("analysis_session_key", "stimulus", "heard_word", "japanese_meaning")
    return [dict({k: t[k] for k in fields}, heard_decision="", meaning_decision="", reviewer="", reason="")
            for t in trials]


def nonproduction(trials):
    out = {}
    for column, suffix in (("known", ""), ("known_including_katakana", "_inclusive")):
        known = Counter(t["production"] for t in trials if t[column])
        n = sum(known.values()) - known["unresolved"]
        out["known_cues" + suffix] = sum(known.values())
        out["classifiable_known_cues" + suffix] = n
        out["k2_nonproduction_percent" + suffix] = pct(known["k1_only"] + known["empty"], n)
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
