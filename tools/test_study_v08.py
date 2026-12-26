"""Small deterministic cases for the five v0.8 study questions."""
import json
from pathlib import Path
import tempfile
import unittest

import compare_recall_ratings as comparison
import evidence_v08 as evidence
import pilot_evidence as pilot
import pilot_study as study
import production_scoring as production
from test_scoring_v07 import score


def config(arm):
    path = study.ROOT / ("configs/"+study.identifier(arm)+".json")
    return json.loads(path.read_text())


POLICY = config("B")["followUp"]["semantic"]
BANK = json.loads((study.ROOT/POLICY["materials"]).read_text())


def meaning(answer, fmt="", extra="", decision=None):
    row = dict(HeardWord="system",JapaneseMeaning=answer,AudioPlayCount="1",FollowUpCompleted=True,
               MeaningUnknown=not answer,CheckFormat=fmt,ClarificationRequired=bool(fmt),
               ClarificationAnswer=extra,ClarificationUnknown=bool(fmt and not extra))
    glosses = {"system":["システム","仕組み"]}
    return pilot.recall_trial(row,"system",glosses,{},decision or {},POLICY)


class Scores(unittest.TestCase):
    def test_shared_head_survives_removal(self):
        args = score([dict(Participant="p",Stimulus=w,Answer1="uniforms",Answer2="uniform")
                      for w in ("school","garden")])
        rows = production.evaluate(*args,experiment_id=study.identifier("A"))
        self.assertEqual(args[1][0]["candidate_k2_types"],1)
        self.assertEqual({r["cue_delta"] for r in rows},{0})
        self.assertEqual({r["types_without_cue"] for r in rows},{1})
        self.assertEqual(args[1][0]["majority_k2_heads"],"")
        self.assertEqual(args[1][0]["subtlex_covered_heads"],1)

    def test_unique_delta_and_majority(self):
        args = score([dict(Participant="p",Stimulus="garden",Answer1="uniform"),
                      dict(Participant="p",Stimulus="school",Answer1="student")])
        args[0][0].ngsl_band=1
        args[0][0].bnc_coca_band=1
        rows = production.evaluate(*args,experiment_id=study.identifier("A"))
        self.assertEqual({r["stimulus"]:r["cue_delta"] for r in rows},{"garden":1,"school":0})
        result = args[1][0]
        self.assertEqual(result["heads_nj8_only_k2"],1)
        self.assertEqual(result["majority_k2_heads"],0)
        self.assertEqual(result["common_heads"],1)
        self.assertEqual(result["type_frequency_coverage_pct"],50)

    def test_sampling_and_repetition(self):
        trials = [dict(participant_id=str(i),analysis_session_key=str(i),stimulus="test",proficiency="L",
                       completed=True,exposure_ok=i!=3,valid_first="uniform" if not i else "",
                       valid_heads="uniform|uniform" if i in (0,1) else "",production="empty" if i==2 else "k2_plus",
                       classified_tokens=1,k2_tokens=1,presentation_order=i+1,pending_count=0,off_list_valid=0,cue_delta=1)
                  for i in range(4)]
        pairs,cues = evidence.norm_tables(trials)
        self.assertEqual(len(pairs),2)
        self.assertEqual(pairs[0]["p_any"],2/3)
        self.assertEqual(pairs[0]["p_first"],1)
        self.assertEqual(cues[0]["exposures"],3)
        self.assertEqual(cues[0]["assigned"],4)
        self.assertEqual(cues[0]["empty_pct"],33.33)
        self.assertEqual(evidence.norm_tables(trials[-1:])[1][0]["exposures"],0)
        with self.assertRaises(ValueError):
            evidence.norm_tables(trials+trials)


class Design(unittest.TestCase):
    def test_arms_and_repeat_balance(self):
        rows = [dict(participant_id=str(i),proficiency=str(i%3)) for i in range(36)]
        for design,labels in (("retest","XX XY YX YY"),("norms","X Y"),("arms","A B C")):
            assignment = study.assign(rows,design,25)
            self.assertEqual(assignment,study.assign(rows,design,25))
            for level in ("0","1","2"):
                seq = [r["sequence"] for r in assignment if r["proficiency"]==level]
                self.assertEqual(set(seq),set(labels.split()))
                self.assertEqual(len(set(seq.count(x) for x in seq)),1)
        with self.assertRaises(ValueError):
            study.assign(rows+rows,"arms",25)
        self.assertEqual(len(set(config("X")["stimuli"]+config("Y")["stimuli"])),60)

    def test_calibration_uses_report_interval(self):
        trials = [dict(experiment_id=study.identifier("B"),completed="True",participant_id="p",stimulus=str(i),
                       report_rt_ms=str(i+100),exposure_ok=str(i>0),play_to_report_ms="6000") for i in range(30)]
        waits = study.calibration(trials)
        self.assertEqual(waits["waitSource"],"pilot_B")
        self.assertEqual(waits["calibrationTrials"],29)
        self.assertEqual(min(waits["waitScheduleMs"]),101)
        self.assertEqual(max(waits["waitScheduleMs"]),129)
        with self.assertRaises(ValueError):
            study.calibration(trials+trials)

    def test_wait_cannot_have_hearing(self):
        row = dict(Stimulus="system",WaitSource="rehearsal",TechnicalRetries="0",AudioErrorCount="0",
                   AudioPlayCount="1",AudioEndedCount="1",**{"WaitPlanned(ms)":"3000","WaitActual(ms)":"3001"})
        self.assertIsNone(pilot.validate_v08(row,config("C"),BANK))
        row["HeardWord"]="system"
        self.assertIn("Unexpected report",pilot.validate_v08(row,config("C"),BANK))

    def test_check_selection_and_key(self):
        row = dict(Stimulus="system",TechnicalRetries="0",AudioErrorCount="0",AudioPlayCount="1",
                   AudioEndedCount="1",JapaneseMeaning="システム",FollowUpSemanticEndedAt="done",
                   CheckGroup="transcription",CheckProbability="1",CheckFormat="recognition",
                   CheckOptions="|".join(BANK["system"]["choices"]),CheckKey=BANK["system"]["choices"][0],
                   ClarificationRequired="true")
        self.assertIsNone(pilot.validate_v08(row,config("B"),BANK))
        for changes in [dict(CheckProbability="0.2"),dict(CheckKey="wrong"),dict(ClarificationRequired="false")]:
            self.assertTrue(pilot.validate_v08(dict(row,**changes),config("B"),BANK))

    def test_independent_file_must_be_paired_and_reviewed(self):
        rows = [dict(participant_id="p",experiment_id=study.identifier("B"),stimulus=w,mode="audio_meaning",
                     position=i,unknown="false",technical_retries=0,answer="意味",score="1",reviewer="R")
                for i,w in enumerate(config("B")["stimuli"],1)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"check.csv"
            study.write(path,rows)
            study.join_checks(rows,[path])
            self.assertEqual(rows[0]["independent_meaning"],"1")
            with self.assertRaises(ValueError):
                study.join_checks(rows,[path,path])
            wrong = Path(tmp)/"unreviewed.csv"
            study.write(wrong,[dict(r,reviewer="") for r in rows])
            with self.assertRaises(ValueError):
                study.join_checks(rows,[wrong])


class Clarification(unittest.TestCase):
    def test_failed_extra_is_indeterminate(self):
        for fmt in ("paraphrase","example","context","recognition"):
            r = meaning("システム",fmt)
            self.assertEqual(r["meaning_outcome"],"indeterminate")
            self.assertTrue(r["meaning_inclusive"])
            self.assertFalse(r["meaning_supported"])
            self.assertEqual(r["meaning_adjudicated"],"")
            self.assertTrue(meaning("仕組み",fmt)["meaning_supported"])
        self.assertEqual(meaning("")["meaning_outcome"],"unsupported")
        self.assertTrue(meaning("システム","paraphrase","仕組み")["known_explanation"])
        self.assertFalse(meaning("システム","recognition","仕組み")["known"])
        self.assertFalse(meaning("システム","example","仕組み")["known"])

    def test_blind_wait_raters_and_stale_prompt(self):
        r = dict(meaning("システム","example","仕組み"),analysis_session_key="s",stimulus="system")
        del r["heard_word"]
        template = pilot.blind_review([r])[0]
        self.assertNotIn("heard_decision",template)
        def rate(who):
            return pilot.read_decisions([dict(template,meaning_decision="accept",meaning_category="C",
                                              reviewer=who,reason="example")])
        rows,fields = comparison.compare(rate("r1"),rate("r2"))
        self.assertEqual(set(fields),{"meaning_decision","meaning_category"})
        review = dict(rows[0],heard_word="system")
        self.assertTrue(meaning("システム","example","仕組み",review)["meaning_adjudicated"])
        with self.assertRaises(ValueError):
            meaning("システム","context","仕組み",review)

    def test_weight_separates_formats_and_rules(self):
        rows = []
        for group,prob,fmt,correct in (("other",.2,"example",True),("transcription",1,"example",False),
                                     ("transcription",1,"context",False)):
            rows.append(dict(check_group=group,check_format=fmt,check_probability=prob,proficiency="L",stimulus="go",
                             experiment_id=study.identifier("C"),meaning_outcome="supported",clarification_rt_ms=300,
                             clarification_unknown="False",check_correct="",**{"meaning_"+r:str(correct) for r in study.RULES}))
        summary = study.sensitivity(rows)
        one = [r for r in summary if r["proficiency"]==r["cue"]==r["group"]=="all" and r["rule"]=="strict"]
        self.assertEqual({r["format"]:r["support_pct"] for r in one},
                         {"all_responses":33.33,"example":83.33,"context":0})
        self.assertTrue(all(r["nonproduction_pct"]=="" for r in one))


if __name__=="__main__":
    unittest.main()
