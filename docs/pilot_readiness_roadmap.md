# Updated Lex30 Pilot Readiness Roadmap

The next low-stakes Japanese EFL pilot measures English words produced in timed
association to spoken cues. v0.8 adds validation experiments to the v0.7 pilot. Keep all earlier
forms available for replication and use a separate directory per experiment. Frozen files preserve materials. Placement,
grading and individual diagnoses remain outside the study scope. Keep v0.4 for historical replication only.

## Current roadmap after the v0.7 review

The issue numbers in this section refer to the v0.7 review. v0.8 is the
[research pilot on GitHub Pages](https://ryuya-dot-com.github.io/Lex30/researcher.html).
Use [the v0.8 study workflow](pilot_data_collection_design.md#v08-study-workflow).
The order below reflects implementation priority. Keep v0.7 intact for replication.

| Priority | Issue | v0.8 software | Evidence required for adoption |
| --- | --- | --- | --- |
| 1 | 1. Reliability of distinct heads | Compute D on each whole session, and D minus D without each cue. Link repeat sessions and compare XX, YY, XY, YX separately. Report absolute single-measure ICC with 95% interval, measurement error, bias and paired differences. Keep alpha and split halves labelled as token-only. | Randomize sequence, repeat after roughly 2–3 weeks and plan precision. Inspect drift, form effects and interval bounds. ICC .80 is a provisional planning target only. |
| 2 | 5. Japanese EFL norms | Screen 60 candidates in two complementary 30-cue forms. Balance exposure within proficiency stratum. Estimate first and any-of-four probabilities, entropy, dominance, empty trials, independent hearing and meaning checks, unique contribution and K2+ yield. Include reviewed English responses beyond NJ8. | Review voice, senses, loanwords and item effects. For 50 usable first responses per cue per stratum, three strata and 80% yield, plan about 375 participants. Revisit precision. Review identification or meaning below 90%, dominance ≥50%, empty above 10%, token item-rest below .20 and bottom-quartile entropy, contribution or yield. These flags do not establish DIF or mandate removal. |
| 3 | 2. Listening interference | Single-play A, immediate report B and wait-matched C, with later meanings for B and C. Record technical retries, actual waits and delay from play to report. Link separate listening and written checks. Test equivalence of output, distinct K2+ and first onset with prespecified margins. | Calibrate C on pilot B. Power the contrasts separately. Examine retry sensitivity. Require 90% intervals inside meaningful limits. B versus C includes typing and anticipation. Consider A for production if B changes performance. |
| 4 | 3. Frequency robustness | Compare token benchmark, three list-specific type scores, majority on comparable heads, continuous type frequency and an output-plus-frequency model. Report missing coverage, disagreements, ranks, retest and independent criterion evidence. | Prespecify primary models and validate on unseen learners with productive and receptive criteria. Inspect subgroup stability. No automatic winner. |
| 5 | 4. Fairness of clarification | Sample ordinary answers and loanword exceptions with known probability alongside all possible transcriptions. Compare paraphrase, example, context and recognition separately. Preserve the first answer, uncertainty and independent ratings. | Compare strict, inclusive, explanation and adjudicated results by cue, proficiency and response group. Use sampling weights for population estimates and check against independent meanings. Test for differential burden. |

### v0.8 local verification

The five software changes above are implemented. Browser rehearsals completed all 30 trials
in A, B, C, X and Y. The completed JSON backups reproduced all populated listening fields
in the corresponding CSVs. The four independent checks completed 30 trials each.
The browser tests also covered failed playback, technical retry, prevention of early
advance, researcher preflight and earlier v0.6 and v0.7 conditions.

The Python regression suite passed 39 tests. Simulated batches exercised cross-form
aggregation, dual ratings and reanalysis, wait calibration, paired changes and all seven
criterion models. Base R controls checked absolute agreement under systematic drift,
pairwise missingness, equivalence, retry exclusion and disjoint training and test IDs.
All five v0.8 material locks and four older listening locks passed local verification.
These checks establish software behavior. Learner evidence and material review remain open.

To repeat the checks, use Python with the project dependencies, base R, and Node with
Playwright and Chromium available. Run from the repository root.

```bash
python3 -m unittest discover -s tools -p 'test_*.py'
Rscript tools/test_study_v08.R
node tools/test_recall_browser.cjs
node tools/test_v08_browser.cjs
for form in control recall wait norm-x norm-y
do
  python3 tools/validate_release.py "listening-$form-v0.8"
done
```

### Adoption decisions

v0.9 selects a provisional 30 using reviewed learner norms. Freeze the chosen audio, scoring unit,
administration and primary comparisons before independent validation for v1.0.
No placement, grading or individual diagnosis is supported by these engineering checks.

Research informing the design includes [Lex30 reliability](https://doi.org/10.1177/0265532209354771),
[ICC selection](https://doi.org/10.1016/j.jcm.2016.02.012),
[phonological vocabulary](https://doi.org/10.1111/lang.12668),
[frequency measures](https://doi.org/10.1016/j.system.2013.08.002),
[loanword effects](https://doi.org/10.1080/15434303.2016.1210611) and
[meaning recognition and recall](https://doi.org/10.1177/02655322231162853).
The specific thresholds, wait schedule and sampling policy are local design choices.

## Historical roadmap after the v0.6 review

The issue numbers below refer to the review of v0.6. The v0.6 work is recorded separately below.
The v0.7 default was B. Publication, learner data collection and final score selection are separate decisions.

| Milestone | Review issue | Change and acceptance criterion |
| --- | --- | --- |
| v0.7 | 1. Repetition | Keep the historical token count. Count qualifying normalized heads once across 30 trials, report valid output, unique types, proportions and within/across-cue reuse. Independently code semantic, collocational, form-based, indirect, unrelated and unclear responses. Reusing one word in 120 slots must yield at most one type. |
| v0.7 | 3. Off-list responses | Separate English validity from frequency. Audit NJ8, BNC/COCA and NGSL, adjudicate unfamiliar forms and corrections, compare benchmark, extended and continuous scores. Bound non-production over all supported cues, including unresolved trials. Check rank changes and criterion correlations by proficiency before adopting a rule. |
| v0.7 | 4. Japanese recall | Distinguish clear gloss, different-form loanword, possible transcription and wrong/unknown. Ask for a paraphrase only after all meanings. Keep original, clarification, adjudication and sensitivity results. Compare independent ratings, category agreement and Cohen’s kappa by item and proficiency. |
| v0.8 | 2. Interference | Pilot single-play A (association), B (immediate report and later meanings) and C (later meanings plus waits matched to pilot B). Randomize within proficiency strata. Separate technical retries and record time from playback to report. Use independent listening checks. Predefine meaningful bounds and power for TOST on output, K2+ types and first onset. Require 90% intervals within bounds. ±0.20 SD is a planning example only. B versus C still includes anticipation and typing. |
| v0.8 → v0.9 | 5. Cue norms | Prepare the 30 alternatives and balance 60 cues in 30-item forms across three proficiency strata. Estimate first-response and any-of-four probabilities separately. With 50 usable first responses per cue per stratum, 80% yield implies about 375 learners before precision checks. Inspect recognition and meaning below 90%, dominance ≥50%, bottom-quartile entropy or yield, empty trials above 10%, item-rest below .20, subgroup and loanword effects. Flags prompt review. Confirm the selected 30 in an independent sample. |
| v1.0 | Validation | Compare candidate scores with independent productive and receptive criteria, retest agreement, parallel forms and held-out performance. Assess rank shifts, differential missingness and score precision before any change of intended use. |

Evidence informing these decisions includes [task effects on vocabulary scores](https://doi.org/10.1002/tesq.356),
[lexical counting rules](https://doi.org/10.7820/vli.v10.2.mizumoto),
[loanword effects in Japanese](https://doi.org/10.29140/vli.v13n1.1234),
[equivalence testing](https://doi.org/10.1177/1948550617697177) and
[multiple-response association norms](https://doi.org/10.3758/s13428-018-1115-7).
The thresholds and scoring rules are pilot choices. See the [scoring policy](scoring_policy.md)
and [study workflow](pilot_data_collection_design.md).

## Historical v0.6 priorities and acceptance evidence

| Priority | Revision | Software acceptance | Evidence still required from learners |
| --- | --- | --- | --- |
| 1 | Immediate heard-word report (issue 2) | After each locked response, capture heard word and confidence with no cue, replay or feedback. Break after check 15. Provide an association-only control. | Randomly assign A/B, compare production, K2+ count and first onset with uncertainty. Check spelling, replays and audio ambiguity. |
| 1 | Japanese meaning recall (issue 3) | Replace the 99 predictable choices with 30 independently shuffled written prompts, including explicit unknown. Preserve original trial keys through export and recovery. | Double-code responses and compare strict and katakana-inclusive decisions. Test any future choice module separately for balanced keys and distractor quality. |
| 2 | Cue selection (issue 1) | Screen a 60–90 cue pool, separate related cues in randomized orders and report first-response dominance, entropy, nonresponse, identification, K2+ yield and item-rest evidence. | Collect comparable responses per candidate across proficiency levels and orders. Review loanwords, sense and pronunciation, then choose and independently validate 30. |
| 2 | Interpret non-production (issue 4) | Distinguish K1-only, empty and unresolved responses. Restrict the conditional denominator to supported cue identification and meaning. Separate matched-target recall research. | Compare preselected identical targets across form and meaning recall before making any cross-task inference. |
| 2 | Quantity and frequency (issue 5) | Retain the NJ8 token benchmark. Compare output, tokens, types and proportion, external associations and separate slot models. | Obtain independent productive and receptive criteria, retest data and a held-out sample before choosing a primary score. |

The revisions draw on [original cue criteria](https://doi.org/10.1016/S0346-251X%2899%2900058-5),
[phonological knowledge](https://doi.org/10.1111/lang.12668),
[meaning recall and recognition](https://doi.org/10.1177/02655322231162853),
[loanword effects](https://doi.org/10.1080/15434303.2016.1210611),
[form and meaning recall](https://doi.org/10.1080/15434303.2019.1649409),
[Lex30 and speaking](https://doi.org/10.1080/09571736.2016.1191527) and
[association task validation](https://doi.org/10.1017/S0272263121000164).
Thresholds, timing and control conditions are local pilot decisions.

## v0.7 baseline and continuing safeguards

Local v0.7 checks cover both 30-cue arms, B with and without clarification,
the two v0.6 flows, backup recovery, repeated heads in 120 slots, off-list
adjudication, two-rater agreement, missing-data bounds and paired rank changes.
The inputs are simulated. Selection of the primary score still requires learner data.

### Available for pilot rehearsal

- Both v0.7 conditions with frozen config and audio hashes. Both v0.6 conditions remain available. See the [collection design](pilot_data_collection_design.md#revision-pilot-workflow) for the end-to-end procedure.
- Researcher preflight for config, freeze metadata, and audio availability.
- Browser CSV/JSON exports with session, timing, audio-play, autosave, and
  follow-up data.
- Participant export filenames include session IDs.
- Participant page fails closed when config loading fails, except explicit
  `?devFallback=1` development runs.
- Batch analysis workbook with `Decision_Summary`, `Data_Dictionary`, QC sheets,
  review items, psychometrics, cue-level score matrix, token-level scoring, and
  manifest.
- Workbook decision columns for researcher notes and separate, importable
  independent ratings for produced words, cue relations, heard words and meanings.
- Raw-batch validation against selected experiment metadata/stimuli.
- Output-directory overwrite protection unless `--force` is explicitly used.
- Session-level scoring summaries through `analysis_session_key`.
- v0.7 browser blocking for multiword answer slots, with legacy/recovery
  multiword QC and response-slot denominator score percentages retained.
- Analysis manifest script/data hashes and runtime metadata.
- Cue score matrix, descriptive Cronbach-alpha diagnostics, split-half
  reliability, bootstrap CIs, and item-total/item-rest diagnostics for complete
  sessions.
- Score-distribution floor/ceiling and sparse-response diagnostics through
  `score_diagnostics.csv` and the workbook `Score_Diagnostics` sheet.
- Optional external-criteria linkage and descriptive criterion/convergent
  correlation outputs through `--external-criteria`.
- Audio-mode response timer starts after the first audio `play` event, with
  exported load/playable/failure/autoplay-blocked/error/timer-start fields.
- Saved browser backups include a 14-day retention timestamp and visible clear
  controls that require the matching Participant ID.
- Researcher page locks participant URL copy/open actions until preflight passes
  for the selected version.
- Pilot scoring policy is documented in `docs/scoring_policy.md`.
- Researcher/teacher administration protocol is documented in
  `docs/pilot_administration_protocol.md`.
- Pilot data-collection working design is documented in
  `docs/pilot_data_collection_design.md`.
- Batch notes and deviation tracking template is documented in
  `docs/pilot_batch_notes_template.md`.

Current interpretation boundary:

- Use current outputs for administration checks, descriptive pilot review, item
  review, and researcher workflow decisions.
- Do not use current scores for placement, grading, or final-form claims.
- GPT annotation remains optional review metadata and is not part of primary
  scoring.
- Spelling is preserved as typed unless a documented manual override is applied.

## Phase 0: Construct And Form Decision

Goal: define what Updated Lex30 is measuring and which form is being piloted
before adding more implementation or collecting larger samples.

Working decision for the next pilot:

- Use v0.8 B as the rehearsal default. Assign A, B or C explicitly for comparisons and X or Y separately for the norms study.
- Treat `updated-written-easycue-posbalanced-pilot-v0.3` as a comparison or
  development form until its own status, administration design, and validation
  plan are documented.
- Treat the original `lex30-original-written-v1` as a baseline/comparison form,
  not as evidence that the updated listening form is already validated.

Decisions to document:

1. Intended use.
   State whether the tool is for research, classroom diagnostic feedback,
   low-stakes formative assessment, or a later validated test candidate.

2. Primary interpretation.
   Decide whether the primary construct is written lexical association,
   listening-triggered lexical association, or modality comparison.

3. Target population.
   Specify learner population, age/education context, L1 background if relevant,
   and expected proficiency range.

4. Cue-selection rationale.
   v0.3 intentionally keeps all cues in NJ8 K1 / BNC-COCA K1 / NGSL K1 and
   approximates the original Lex30 POS profile. Document whether the priority is
   accessibility for Japanese EFL learners, comparability to original Lex30 cue
   structure, response dispersion, or parallel written/listening forms.

5. Modality plan.
   If written and listening forms are compared, specify within-subject vs
   between-subject design, modality order, washout interval, counterbalancing,
   and whether identical cue reuse is acceptable.

Gate to administration hardening:

- Default pilot form and comparison forms are named.
- Target population and use boundary are written.
- Written/listening relationship is explicit.
- Fixed-order vs randomized/counterbalanced administration is decided for the
  pilot sample.

## Phase 1: Administration Hardening

Goal: reduce data-loss, timing, audio, and device-context risks before collecting
a larger pilot sample.

Implemented hardening:

1. Audio timing.
   The response timer starts only after the first audio `play` event in audio
   mode. Exports log loaded, playable, play failure, autoplay-blocked,
   audio-error, and timer-start states.

2. Shared-device recovery.
   Keep saved backups available, but add clearer shared-device handling:
   matching participant ID is required for saved-backup download and clearing;
   backups now carry a 14-day retention timestamp.

3. Pilot administration checklist.
   Required browser/server setup, preflight pass, headphone/audio check,
   CSV+JSON collection, backup handling, and data-storage procedure are
   documented in `docs/pilot_administration_protocol.md`.

4. Researcher preflight enforcement.
   `Copy URL` and `Open Participant Page` are locked until preflight passes for
   the selected version. The check requires HTTP(S) serving, config/freeze
   consistency, and audio availability for audio-presented versions.

Remaining tasks:

1. Audio perceptual QC gate.
   Preserve the current human-approved Matilda American English audio, but make
   the acceptance criteria explicit: target accent, intelligibility, absence of
   misleading stress or vowel quality, device/headphone listen-through, and any
   pronunciation-risk notes. The number/early replacement history should remain
   auditable through the audio manifest and QC folders.

Gate to larger pilot:

- Preflight passes on the actual administration device/server.
- Audio timing logs distinguish loaded/played/failed/autoplay-blocked states.
- Timer starts after audible cue onset in listening mode.
- Export filenames, session IDs, and backup procedure are confirmed.
- Researchers can recover or archive data without exposing prior participants on
  shared devices.
- Researchers have a short administration protocol they can follow without
  reading the codebase.

## Phase 2: Scoring Policy Freeze

Goal: write a stable scoring specification before interpreting pilot scores.

Pilot policy now documented in `docs/scoring_policy.md`:

1. Multiword answer slots.
   The v0.7 and v0.8 browser asks participants to add one English word at a time
   and blocks multiword advance. Both versions reject multiword slots in analysis.
   Historical forms retain multiword counts and sensitivity checks.

2. Spelling and typo handling.
   Typed responses are preserved. Automatic GPT correction is outside the
   primary scoring path. Manual overrides require a recorded reviewer decision
   and rationale.

3. Proper nouns, non-English forms, abbreviations, and compounds.
   These are review categories unless the study protocol explicitly allows
   another treatment.

4. Stimulus repetition.
   Current repetition detection is lemma-based through AntBNC normalization.
   Repetitions receive zero score credit under the current machine rule.

5. Primary list hierarchy.
   NJ8 is the current primary Japanese EFL pilot reference; BNC/COCA and NGSL
   remain secondary/auxiliary comparisons.

Final-form pending decisions:

- Compare the all-token pilot rule with first-token or other multiword-slot
  policies before final validation.
- Decide whether final repetition handling should use exact form, lemma, or word
  family.
- Calibrate reviewer agreement on spelling, off-list forms, compounds, proper
  nouns, and non-English responses.

Gate to score reporting:

- A scoring-policy document exists.
- Manual override rules are documented.
- Multiword slots have a fixed primary-score rule.
- Review categories are stable enough for two researchers to apply consistently.
- GPT/LLM use is explicitly limited to optional annotation or reviewer support.

## Phase 3: Reviewer Calibration

Goal: make human review reliable enough that manual decisions do not become an
uncontrolled scoring variable.

Tasks:

1. Calibration set.
   Use a small batch of real or sample responses containing spelling errors,
   off-list forms, compounds, proper nouns, non-English responses, and multiword
   slots. Use `docs/reviewer_calibration_protocol.md` and
   `examples/reviewer_calibration_decisions_template.csv`.

2. Independent coding.
   Have at least two researchers apply the scoring policy independently before
   comparing decisions.

3. Disagreement resolution.
   Record disagreement types and revise the scoring policy if the rules are not
   operational enough.

4. Audit trail.
   Preserve final decisions in workbook decision columns or a manual override
   CSV before rerunning analysis.

Gate to primary pilot scoring:

- Reviewer agreement is acceptable for the intended low-stakes use, or
  disagreements are explicitly reported.
- All manual override categories have examples.
- Manual decisions can be reproduced from the saved workbook/CSV trail.

## Phase 4: Pilot Data Collection Design

Goal: collect data that can support item-retention and reliability decisions.

Design tasks:

1. Sample plan.
   Specify target participant groups, proficiency range, minimum sample size,
   exclusion rules, and whether incomplete sessions are analyzed descriptively or
   excluded from primary summaries. As a working planning target, aim for at
   least 50 complete sessions for early item review and preferably 100+ complete
   sessions before treating reliability estimates as stable. Use
   `docs/pilot_data_collection_design.md` to record the final plan before
   collecting a larger batch.

2. External criteria.
   Collect at least one linkable external criterion when feasible: vocabulary
   size/level test, course placement, TOEIC/CEFR proxy, teacher rating, or an
   existing lexical association measure. If no criterion is collected, label the
   pilot as item/QC evidence only.

3. Order effects.
   Use constrained random order in v0.6, v0.7 and v0.8. Inspect actual presentation
   position and response slot separately from canonical cue identity.

4. Modality comparison.
   If the listening version is intended as a parallel form, collect written and
   listening data from a subset of participants with a documented order and
   washout plan.

Gate to psychometric analysis:

- Batch contains only the intended experiment/version.
- Complete-case count meets the stated pilot threshold.
- External criteria, if used, are cleanly linked by participant/session ID.
- Manual review decisions are preserved before rerunning analysis.
- Modality/order design is known rather than inferred after collection.

## Phase 5: Pilot Psychometrics

Goal: turn pilot data into evidence for item retention and score interpretation.

Implemented diagnostics:

- Cue-by-session score matrix.
- Paired absolute agreement and measurement error for session-level distinct heads.
- Per-cue deletion effects, conditional on the rest of that session.
- Descriptive Cronbach-alpha diagnostics for complete token score matrices.
- Odd/even token split-half reliability with Spearman-Brown adjustment.
- Random-split and bootstrap split-half reliability intervals.
- Bootstrap CIs for mean total score and alpha.
- Cue-level `item_diagnostics.csv` with item-total and item-rest correlations.
- Score distribution fields and QC summaries in the workbook.
- Floor/ceiling and sparse-response diagnostics for token/type score fields in
  `score_diagnostics.csv` and the workbook `Score_Diagnostics` sheet.
- All-token vs first-token-per-slot multiword sensitivity in
  `multiword_sensitivity.csv` and the workbook `Sensitivity` sheet.
- Optional external-criteria linkage with `external_criteria_linked.csv`,
  `external_criteria_correlations.csv`, and matching workbook sheets when
  `--external-criteria` is supplied.

Next diagnostics:

1. Sensitivity analyses.
   Compare scores before and after manual spelling decisions. Use the implemented
   multiword sensitivity output to decide whether the all-token pilot rule
   materially affects interpretation.

2. Criterion/convergent interpretation.
   If external vocabulary/proficiency data exist, review linkage quality,
   missingness, sample size, and correlations before making any criterion
   validity claim.

Gate to final-form candidate:

- Item-retention decisions are documented.
- Reliability and score-distribution diagnostics are acceptable for the intended
  research use.
- Manual review sensitivity does not materially change interpretation, or the
  dependency is explicitly reported.
- Listening-specific issues do not cluster around particular cues or devices.
- Cue-level decisions are traceable to evidence, not only researcher intuition.

## Phase 6: Final-Form Candidate

Goal: create a candidate that can be frozen and then validated in a new sample.

Tasks:

1. Form revision decision record.
   For every retained, revised, replaced, or dropped cue, record evidence from
   response productivity, item-rest correlation, modality effects, audio QC,
   POS/ambiguity review, and review-token burden.

2. Revise or retain stimuli.
   Use item QC, response productivity, timing, audio issues, POS/ambiguity
   review, and review-token burden.

3. Freeze candidate config and audio.
   Generate a new freeze manifest after any stimulus/audio/config change.

4. Prepare administration documentation.
   Include participant instructions, researcher checklist, data-handling notes,
   scoring-policy document, and interpretation limits.

5. Validation study.
   Collect a new sample for validation rather than validating only on the item
   selection pilot.

Gate to consequential use:

- Final form is validated on a fresh sample.
- Reliability, validity, and scoring policy are documented.
- Score interpretation is tied to the validated population and use case.
- Limitations of the listening modality and GPT review metadata are explicit.

## v0.6 implementation and remaining learner evidence

Both first-priority changes and the three second-priority analysis paths are
implemented for local rehearsal. Browser tests exercise both 30-cue flows,
language switching, committed responses and the shuffled meaning keys.
Regression tests cover scoring, missing answers, adjudication and recovery.
Simulated data establish software behavior only.

1. Complete [independent audio checks](audio_perceptual_qc_checklist.md) and
   pilot the instructions. Predefine assignment, exclusion rules, precision
   targets and acceptable changes in output and latency. Randomize learners
   within proficiency bands to A or B. Inspect the differences and intervals
   before retaining the immediate report in a larger study.
2. Have two reviewers score heard forms and Japanese meanings independently.
   Resolve disagreement and compare strict and katakana-inclusive results.
   Keep the original multiple-choice module in the historical version.
3. Review pronunciation, loanwords and sense ambiguity for the 60 candidates.
   Prepare audio and glosses for reviewed alternatives under a separate form ID.
   Balance exposure across proficiency levels and positions, then examine cue
   diagnostics before proposing substitutions. Confirm the selected 30 using a
   separate sample.
4. Use the conditional non-production rate descriptively. If the research
   question concerns specific words, collect the independent form and meaning
   ratings for prespecified targets and link them separately.
5. Compare quantity, frequency, type and proportion measures against independent
   productive and receptive criteria. Inspect retest agreement and hold-out
   performance before selecting a primary score. Preserve the historical
   benchmark for comparison.

## Operational Rules

- Do not mix raw CSV exports from different experiment IDs in primary analysis.
- Preserve workbook decisions before rerunning analysis into an existing output
  folder.
- Keep browser JSON files as raw archives; use CSV as the primary batch-analysis
  input.
- Treat LLM/GPT output as optional review metadata, not primary scoring.
- Treat all releases as pilots until validated for a stated use.
- Treat written/listening comparisons as a design question, not as an automatic
  consequence of sharing the same cue list.
