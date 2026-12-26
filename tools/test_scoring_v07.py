"""Simulated v0.7 responses and independent judgments."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

import compare_recall_ratings as comparison
import pilot_evidence as evidence
import production_scoring as production
import recover_browser_backup as recovery
import score_lex30 as scorer


ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "configs/listening-recall-v0.7.json").read_text())
POLICY = CONFIG["followUp"]["semantic"]


def score(raw):
    nj8 = {"uniform": 1200, "student": 420}
    scored = scorer.score_rows(raw, nj8=nj8, antbnc={"uniforms": "uniform"},
                               bnc_coca={"mitochondria": dict(head="mitochondria", rank=8100)},
                               ngsl={})
    return scored, scorer.aggregate(scored), nj8, {"uniform": {"subtlex_lg10wf": 3.1}}


def recall(word, response, extra="", rating=None, **changes):
    row = dict(HeardWord=word, JapaneseMeaning=response, AudioPlayCount="1", FollowUpCompleted=True,
               ClarificationAnswer=extra, **changes)
    glosses = {"system": ["システム", "仕組み"], "school": ["学校"]}
    return evidence.recall_trial(row, word, glosses, {}, rating or {}, POLICY)


class Production(unittest.TestCase):
    def test_same_normalized_word_in_all_slots(self):
        raw = [dict(Participant="p", Stimulus=w, Answer1="uniforms", Answer2="uniform",
                    Answer3="uniforms", Answer4="uniform") for w in CONFIG["stimuli"]]
        args = score(raw)
        audit = production.evaluate(*args)
        row = args[1][0]
        self.assertEqual(len(audit), 120)
        self.assertEqual(row["nj8_token_score"], 120)
        self.assertEqual(row["candidate_k2_types"], 1)
        self.assertEqual(row["valid_production_tokens"], 120)
        self.assertEqual(row["within_cue_repeats"], 90)
        self.assertEqual(row["across_cue_reuses"], 29)
        self.assertEqual(row["k2_percent_valid_types"], 100)
        self.assertEqual(row["mean_subtlex_log_frequency"], 3.1)
        self.assertEqual(row["subtlex_covered_tokens"], 120)

    def test_ratings_and_stale_corrections(self):
        args = score([dict(Participant="p", Stimulus="school", Answer1="mitochondria", Answer2="zzzzz",
                           Answer3="school", Answer4="student")])
        audit = production.evaluate(*args)
        result = args[1][0]
        self.assertEqual([r["source"] for r in audit], ["other_list", "unlisted", "cue_copy", "nj8"])
        self.assertEqual(result["pending_tokens"], 2)
        self.assertEqual(result["extended_k2_types"], 0)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.csv"

            def rerun(first, second):
                with path.open("w") as f:
                    w = csv.DictWriter(f, fieldnames=production.RATING_FIELDS, extrasaction="ignore")
                    w.writeheader()
                    for item, decision in zip(audit, [first, second]):
                        w.writerow(dict(item, word_decision=decision, relation="unrelated",
                                        reviewer="judge", reason="simulated"))
                return production.evaluate(*args, review_path=path)

            rerun("valid", "invalid")
            self.assertEqual(result["extended_k2_types"], 1)
            self.assertEqual(result["candidate_k2_types"], 0)
            self.assertEqual(result["relation_unrelated"], 2)
            self.assertEqual(result["valid_production_tokens"], 2)
            rerun("valid", "valid")
            self.assertEqual(result["valid_unranked_tokens"], 1)
            rerun("valid", "low_frequency")
            self.assertEqual(result["extended_k2_types"], 2)
            args[0][0].ngsl_band = 1
            self.assertEqual(rerun("valid", "invalid")[0]["extended_class"], "k1")
            with self.assertRaisesRegex(ValueError, "K1"):
                rerun("low_frequency", "invalid")
            audit[0]["lookup_token"] = "different"
            with self.assertRaisesRegex(ValueError, "Stale"):
                rerun("valid", "invalid")

    def test_empty_and_repeated_cue(self):
        args = score([dict(Participant="p", Stimulus="uniform", Answer1="uniforms")])
        production.evaluate(*args)
        row = args[1][0]
        self.assertEqual(row["valid_production_types"], 0)
        self.assertEqual(row["k2_percent_valid_types"], "")
        self.assertEqual(row["mean_subtlex_log_frequency"], "")

    def test_mixed_text_needs_review(self):
        args = score([dict(Participant="p", Stimulus="school", Answer1="uniform123", Answer2="学校")])
        audit = production.evaluate(*args)
        self.assertEqual(args[1][0]["nj8_token_score"], 1)
        self.assertEqual(args[1][0]["candidate_k2_types"], 0)
        self.assertEqual([r["extended_class"] for r in audit], ["pending", "pending", "empty", "empty"])

    def test_independent_word_and_relation_decisions(self):
        a = dict(analysis_session_key="s", stimulus="school", slot="1", reviewer="one", reason="example",
                 raw_response="uniform", normalized_head="uniform", lookup_token="uniform",
                 relation="semantic", word_decision="valid")
        b = dict(a, reviewer="two", relation="collocation")
        left = production.read_ratings([a])
        rows, counts = comparison.compare(left, production.read_ratings([b]))
        self.assertEqual(counts, {"word_decision": 1, "relation": 0})
        self.assertEqual(rows[0]["adjudicate"], "relation")
        self.assertEqual(rows[0]["word_decision"], "valid")
        with self.assertRaisesRegex(ValueError, "independent"):
            comparison.compare(left, left)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            production.read_ratings([a, a])

    def test_rank_changes_use_pairwise_midrank(self):
        rows = [dict(completed=True, trials=30, nj8_token_score=t, candidate_k2_types=c,
                     extended_k2_types=e, mean_subtlex_log_frequency=f)
                for t, c, e, f in [(20, 1, 2, 1), (5, 2, 2, 4), (5, 3, 3, "")]]
        rows.append(dict(rows[0], completed=False))
        production.add_rank_changes(rows, 30)
        self.assertEqual([r["rank_change_candidate_vs_tokens"] for r in rows], [-2, .5, 1.5, ""])
        self.assertEqual([r["rank_change_extended_vs_candidate"] for r in rows], [.5, -.5, 0, ""])
        self.assertEqual([r["rank_change_subtlex_vs_candidate"] for r in rows], [1, -1, "", ""])
        self.assertEqual(rows[0]["rank_n_subtlex_vs_candidate"], 2)


class JapaneseRecall(unittest.TestCase):
    def test_categories_and_support(self):
        clearly = recall("school", "学校。")
        loan = recall("begin", "スタート")
        explained = recall("system", "ｼｽﾃﾑ", "仕組み")
        unknown = recall("system", "", MeaningUnknown=True)
        self.assertEqual([t["meaning_category"] for t in (clearly, loan, explained, unknown)], list("ABCD"))
        self.assertTrue(clearly["known_strict"])
        self.assertTrue(loan["known"] and explained["known"])
        self.assertFalse(loan["known_strict"] or explained["known_strict"] or unknown["known"])
        self.assertFalse(recall("system", "システム", ClarificationUnknown=True)["known_including_katakana"])
        circular = recall("system", "システム", "ｼｽﾃﾑ！")
        self.assertTrue(circular["known_including_katakana"])
        self.assertEqual(circular["meaning_outcome"], "pending")

    def test_review_guard(self):
        rating = dict(heard_word="system", japanese_meaning="システム", clarification_answer="仕組みです",
                      meaning_unknown="False", clarification_unknown="False", meaning_category="C",
                      meaning_decision="accept")
        self.assertTrue(recall("system", "システム", "仕組みです", rating)["known"])
        with self.assertRaisesRegex(ValueError, "Stale"):
            recall("system", "システム", "別の回答", rating)
        with self.assertRaisesRegex(ValueError, "circular"):
            recall("system", "システム", "システム", dict(rating, clarification_answer="システム"))
        with self.assertRaisesRegex(ValueError, "unknown"):
            recall("system", "システム", "", dict(rating, meaning_category="A", clarification_answer="",
                                                  clarification_unknown=True), ClarificationUnknown=True)

    def test_nonproduction_extremes(self):
        base = recall("school", "学校")
        trials = [dict(base, production=s, extended_production="k2_plus" if s == "unresolved" else s)
                  for s in (["empty"]*4 + ["k1_only"]*4 + ["unresolved"]*3 + ["k2_plus"]*14)]
        stats = evidence.nonproduction(trials + [dict(trials[0], known=False)])
        self.assertEqual(stats["known_cues"], 25)
        self.assertEqual(stats["k2_nonproduction_percent"], 36.36)
        self.assertEqual(stats["k2_nonproduction_lower"], 32)
        self.assertEqual(stats["k2_nonproduction_upper"], 44)
        self.assertEqual(stats["k2_nonproduction_upper_extended"], 32)
        self.assertEqual(evidence.nonproduction([dict(trials[0], known=False)])["k2_nonproduction_lower"], "")

    def test_timing_and_recovery(self):
        row = dict(Stimulus="system", MeaningRecallOrder="1", JapaneseMeaning="システム",
                   FollowUpSemanticEndedAt="10", FollowUpCompleted="true", ClarificationRequired="true",
                   ClarificationOrder="1", ClarificationAnswer="仕組み", ClarificationStartedAt="13",
                   ClarificationEndedAt="15")
        other = dict(Stimulus="begin", MeaningRecallOrder="2", JapaneseMeaning="スタート", FollowUpSemanticEndedAt="12")
        check = lambda **kw: evidence.validate_clarifications({1: dict(row, **kw), 2: other}, POLICY)
        self.assertFalse(check())
        self.assertTrue(check(ClarificationStartedAt="11"))
        self.assertTrue(check(ClarificationOrder="2"))
        self.assertTrue(check(ClarificationUnknown="true"))
        record = dict(stimulusOrder=2, recognition=dict(endedAt="t"), semantic=dict(
            recallOrder=1, japaneseMeaning="システム", endedAt="u", clarificationRequired=True))
        payload = dict(experiment=dict(recognitionTiming="immediate"), followUpResponses=[record])
        values = lambda: recovery.followup_values(payload, {"stimulusOrder": 2})
        self.assertFalse(values()["FollowUpCompleted"])
        record["clarification"] = dict(answer="仕組み", endedAt="v", order=1)
        self.assertTrue(values()["FollowUpCompleted"])
        self.assertEqual(values()["JapaneseMeaning"], "システム")
        self.assertEqual(values()["ClarificationAnswer"], "仕組み")

    def test_category_disagreement_requires_resolution(self):
        a = dict(analysis_session_key="s", stimulus="school", reviewer="one", reason="simulation",
                 heard_word="school", japanese_meaning="学校", meaning_unknown=False, clarification_unknown=False,
                 clarification_answer="", heard_decision="accept", meaning_decision="accept", meaning_category="A")
        b = dict(a, reviewer="two", meaning_category="D", meaning_decision="reject")
        rows, counts = comparison.compare(evidence.read_decisions([a]), evidence.read_decisions([b]))
        self.assertEqual(counts["meaning_category"], 0)
        self.assertEqual(rows[0]["meaning_decision"], "uncertain")
        with self.assertRaisesRegex(ValueError, "third"):
            evidence.read_decisions(rows)
        rows[0].update(reviewer="third", reason="whole gloss", meaning_category="A", meaning_decision="accept")
        decisions = evidence.read_decisions(rows)
        self.assertTrue(recall("school", "学校", rating=decisions["s", "school"])["known"])

    def test_agreement_by_category_and_stratum(self):
        values = [dict(analysis_session_key="s", stimulus=str(i), meaning_category_1=a, meaning_category_2=b)
                  for i, (a, b) in enumerate(zip("AABB", "AAAB"))]
        metrics = list(comparison.agreement(values, ["meaning_category"], {"s": "low"}))
        self.assertEqual(metrics[0]["agreement"], .75)
        self.assertEqual(metrics[0]["kappa"], .5)
        self.assertEqual(metrics[0]["category_agreement"], .8)
        self.assertEqual(next(r["kappa"] for r in metrics if r["scope"] == "stimulus" and r["group"] == "0"), "")
        self.assertEqual(next(r["n"] for r in metrics if r["scope"] == "proficiency"), 4)


if __name__ == "__main__":
    unittest.main()
