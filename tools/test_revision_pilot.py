"""Regression tests for the listening pilot. All responses are simulated."""
import csv
import json
import unittest
from collections import Counter
from pathlib import Path

import compare_recall_ratings
import link_target_recall
import pilot_evidence as evidence
import recover_browser_backup as recovery
import run_pilot_analysis as pilot

ROOT = Path(__file__).resolve().parents[1]


def config(arm="recall"):
    return json.loads((ROOT / "configs" / f"listening-{arm}-v0.6.json").read_text())


def raw():
    cfg = config()
    return dict(ExperimentId=cfg["experimentId"], Participant="p", ParticipantSessionId="s", Stimulus="school",
                StimulusOrder="2", StimulusOrderPolicy="separated_random", StimulusSubset="all", Mode="listening",
                AudioVersion=cfg["audioVersion"], StimulusSetId=cfg["stimulusSetId"], AssociationInstructionStyle="free",
                FollowUpEnabled="true", FollowUpCompleted="true", HeardWord="school", AudioPlayCount="1",
                RecognitionTiming="immediate", MeaningRecallOrder="23", MeaningUnknown="false",
                JapaneseMeaning="学校", _source_file="s.csv")


def tokens():
    return [dict(analysis_session_key="s.csv::s::p", stimulus="school", nj8_status="no_response",
                 raw_response="", normalized_head="", response_order=str(i), nj8_score_token="0") for i in range(1, 5)]


class RevisionPilot(unittest.TestCase):
    def test_parallel_conditions_and_screening_candidates(self):
        for k in ("stimuli", "separatedCueGroups", "audioVersion", "breaks", "timerSeconds", "responseCount"):
            self.assertEqual(config()[k], config("control")[k])
        with (ROOT / "tools/generated/cue_screening_pool.csv").open() as f:
            pool = list(csv.DictReader(f))
        self.assertEqual(len(set(r["candidate"] for r in pool)), 60)
        self.assertEqual([r["candidate"] for r in pool[:30]], config()["stimuli"])
        for group in (pool[:30], pool[30:]):
            self.assertEqual(Counter(r["wordnet_primary_pos"] for r in group), dict(noun=18, verb=8, adjective=4))
            self.assertTrue(all(r[k] == "1" for r in group for k in ("nj8_band", "bnc_coca_band", "ngsl_band")))

    def test_protocol_mismatches(self):
        validate = pilot.validate_raw_rows_against_config
        self.assertEqual(validate([raw()], config()), [])
        self.assertTrue(validate([raw()], config("control")))
        self.assertTrue(validate([raw(), dict(raw(), Stimulus="return", StimulusOrder="3")], config()))
        self.assertTrue(validate([dict(raw(), MeaningUnknown="true")], config()))
        self.assertFalse(validate([dict(raw(), MeaningUnknown="true", JapaneseMeaning="")], config()))
        self.assertTrue(validate([dict(raw(), StimulusOrderPolicy="fixed")], config()))
        self.assertTrue(validate([dict(raw(), StimulusEndedAt="12", FollowUpRecognitionStartedAt="11")], config()))
        self.assertTrue(validate([raw(), dict(raw(), Stimulus="office", StimulusOrder="3", MeaningRecallOrder="2")], config()))

    def test_evidence_and_conservative_denominators(self):
        glosses = pilot.load_japanese_glosses()[0]
        check = lambda **kw: evidence.recall_trial(dict(raw(), **kw), "school", glosses, {}, {})
        self.assertTrue(check()["known"])
        self.assertFalse(check(AudioPlayCount="0")["identified"])
        self.assertFalse(check(JapaneseMeaning="学校ではない")["known"])
        self.assertFalse(check(HeardWord="schools")["identified"])
        self.assertFalse(check(JapaneseMeaning="スクール")["known"])
        katakana = check(JapaneseMeaning="ｽｸｰﾙ")
        self.assertTrue(katakana["known_including_katakana"])
        approved = evidence.recall_trial(dict(raw(), JapaneseMeaning="スクール"), "school", glosses, {},
                                         dict(heard_word="school", japanese_meaning="スクール", meaning_decision="accept"))
        self.assertFalse(approved["known"])
        self.assertTrue(approved["known_including_katakana"])
        self.assertEqual(evidence.hearing_status("course", "coarse", {}), "homophone_review")
        results = [dict(check(), production=p) for p in ["k2_plus", "empty", "unresolved", "k1_only"]]
        stats = evidence.nonproduction(results + [dict(katakana, production="k2_plus")])
        self.assertEqual(stats["known_cues"], 4)
        self.assertEqual(stats["classifiable_known_cues"], 3)
        self.assertEqual(stats["k2_nonproduction_percent"], 66.67)
        self.assertEqual(stats["k2_nonproduction_percent_inclusive"], 50)
        self.assertEqual(evidence.nonproduction([results[2]])["k2_nonproduction_percent"], "")

    def test_slot_outcomes_and_flags(self):
        words = tokens()
        words[0].update(nj8_status="in_list", raw_response="child", normalized_head="child")
        words[1].update(nj8_status="off_list", raw_response="unmatched")
        rows, slots = evidence.trial_evidence([raw()], words, {"school": ["学校"]}, {})
        self.assertEqual(rows[0]["production"], "unresolved")
        self.assertEqual([s["produced"] for s in slots], [1, "", 0, 0])
        self.assertEqual([s["k2"] for s in slots], [0, "", "", ""])
        self.assertEqual(rows[0]["meaning_order"], "23")
        diagnostics = [dict(stimulus="school", score_field="nj8_token_score", item_rest_correlation=-.2)]
        screen = evidence.cue_screen(rows + [dict(rows[0], first_response="teacher", identified=False)], diagnostics, {})[0]
        self.assertEqual(screen["first_entropy_bits"], 1)
        self.assertEqual(screen["dominance_percent"], 50)
        self.assertIn("negative_item_rest", screen["review_flags"])
        self.assertIn("check_hearing", screen["review_flags"])
        self.assertIn("dominant_first", screen["review_flags"])

    def test_adjudication_and_stale_answers(self):
        a = dict(analysis_session_key="s", stimulus="school", reviewer="A", reason="valid",
                 heard_word="schol", japanese_meaning="学校", heard_decision="accept", meaning_decision="accept")
        b = dict(a, reviewer="B", heard_decision="reject", reason="ambiguous")
        decisions = evidence.read_decisions
        rows, counts = compare_recall_ratings.compare(decisions([a]), decisions([b]))
        self.assertEqual(counts, {"heard_decision": 0, "meaning_decision": 1})
        self.assertEqual(rows[0]["heard_decision"], "uncertain")
        with self.assertRaises(ValueError):
            decisions([dict(a, reason="")])
        with self.assertRaises(ValueError):
            evidence.recall_trial(raw(), "school", {}, {}, a)
        self.assertTrue(evidence.recall_trial(dict(raw(), HeardWord="schol"), "school", {}, {}, a)["known"])

    def test_browser_rounding(self):
        row = recovery.base_row({}, response={"reactionTime": 26.5}, source_file="backup.json",
                                row_type="completed", answer_cols=[], flags=[])
        self.assertEqual(row["ReactionTime(ms)"], 27)

    def test_recovery_keys_and_incomplete_recognition(self):
        record = dict(stimulusOrder=2, recognition={"endedAt": "t", "heardWord": "school"})
        payload = dict(experiment={"recognitionTiming": "immediate"}, followUpResponses=[record])
        get = lambda: recovery.followup_values(payload, {"stimulusOrder": 2})
        self.assertFalse(get()["FollowUpCompleted"])
        record["semantic"] = dict(recallOrder=23, endedAt="t2", unknown=True)
        self.assertTrue(get()["FollowUpCompleted"])
        self.assertEqual(get()["MeaningRecallOrder"], 23)
        self.assertTrue(get()["MeaningUnknown"])

    def test_quantity_adjustment(self):
        pairs = [(i, y, n, str(i)) for i, (y, n) in enumerate([(2, 3), (3, 5), (5, 2), (4, 6), (7, 4)])]
        r = pilot.pearson_correlation([p[0] for p in pairs], [p[1] for p in pairs])
        adjusted = pilot.quantity_adjustment(pairs, r)
        self.assertLess(adjusted["partial_ci95_low"], adjusted["partial_r"])
        self.assertEqual(pilot.quantity_adjustment(pairs + [pairs[0]], r)["r_ci95_low"], "")
        self.assertEqual(pilot.fisher_interval(1, 10), ("", ""))

    def test_preselected_target(self):
        words = tokens()
        words[0].update(nj8_status="in_list", normalized_head="student")
        target = dict(analysis_session_key="s.csv::s::p", stimulus="school", target="students",
                      form_recall="", meaning_recall="1")
        result = list(link_target_recall.link(words, [target], {"students": "student"}))[0]
        self.assertEqual(result["free_association_hit"], 1)
        self.assertEqual(result["meaning_without_form"], "")
        with self.assertRaises(ValueError):
            list(link_target_recall.link(words, [dict(target, target="school")], {}))


if __name__ == "__main__":
    unittest.main()
