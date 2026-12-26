# Updated Lex30 Pilot Data Collection Design

Status: working design for low-stakes v0.7 pilot data collection. Items marked
`TBD` must be confirmed for the actual batch before administration.

Use separate batches for A (`listening-control-v0.7`) and B (`listening-recall-v0.7`, default).

Use this design before collecting a larger pilot batch. The goal is to make the
sample, inclusion rules, external criteria, and modality/order design known
before the analysis workbook is interpreted.

## Working Decisions For The Next Batch

| Decision Area | Working Decision |
| --- | --- |
| Primary form | Use `listening-recall-v0.7`. |
| Primary interpretation | Listening-triggered lexical association for descriptive pilot evidence; hearing and meaning are separate diagnostic observations. |
| Primary score reference | NJ8 token benchmark and distinct K2+ head candidate. Compare reviewed extensions and continuous frequency. |
| Sample target | At least 50 complete sessions for early item review; prefer 100+ complete sessions before stronger reliability interpretation. |
| Stimulus order | Separate related cues in randomized orders for both arms. Record actual position. |
| Modality comparison | Do not treat this batch as a written/listening parallel-form validation unless a separate counterbalanced design is added. |
| External criterion | Seek productive (PVLT) and receptive (UVLT) criteria plus an independent retest. Limit interpretation to item/QC evidence without criteria. |
| GPT metadata | Disabled by default; optional review metadata only if explicitly planned. |

## Study Boundary

- Intended use: low-stakes research, classroom diagnostic feedback, descriptive
  QC, and item-retention review.
- Primary interpretation: listening-triggered lexical association, not a
  validated placement or grading score.
- Target population: Japanese EFL learners; exact class, institution, and age or
  education level `TBD`.
- Setting: supervised classroom, lab, or researcher-managed session with a
  controlled browser/audio setup; exact site `TBD`.
- Expected proficiency range: `TBD`; avoid collecting only from a group expected
  to produce near-zero responses or only from a group expected to be near ceiling.
- L1 background, if relevant: expected Japanese L1 or Japan-based EFL context;
  record mixed-L1 participation if present.
- Administrator: `TBD`.
- Collection dates: `TBD`.

Required statement:

```text
The current v0.7 listening follow-up form is a frozen pilot form for descriptive
QC, item-retention review, and low-stakes research or classroom feedback. It is
not a validated final test and must not be used for placement, grading, or other
high-stakes decisions.
```

## Version And Administration

- Experiment ID: `listening-recall-v0.7`
- Hosting mode: GitHub Pages for formal administration, or localhost for
  rehearsal only; exact URL/server `TBD`.
- Administration device/browser: use the same browser family and device type
  throughout a batch when possible; record exact browser and device in batch
  notes.
- Audio setup: headphones or quiet speaker setup required; run an audible
  listen check before the participant starts.
- Preflight completed on the administration device/server: required before each
  collection session.
- Command-line freeze verification completed: required before each formal batch.
- Participant instructions used exactly as written in
  `docs/pilot_administration_protocol.md`: required.
- Deviations log location: use a protected batch-specific copy of
  `docs/pilot_batch_notes_template.md`; exact completed-note path `TBD`.

Pre-administration checks:

```bash
python3 tools/freeze_experiment.py listening-recall-v0.7 --verify
```

Open `researcher.html`, select the same experiment ID, and run the browser
preflight before copying or opening the participant URL.

## Sample Plan

- Planned participant groups: one or more intact Japanese EFL classes or
  researcher-recruited learner groups; group labels `TBD`.
- Target complete sessions: 50 minimum for early item review; 100+ preferred.
- Minimum complete sessions for early item review: 50.
- Recruitment source: `TBD`.
- Inclusion criteria: assigned anonymous participant ID, correct experiment ID,
  complete 30-item session, audio check passed, CSV collected, JSON archive
  collected when required by the study plan, and consent/ethics requirements met.
- Exclusion criteria for primary complete-case analysis: wrong experiment ID,
  `?devFallback=1`, failed or missing preflight, missing CSV, unresolved duplicate
  ID/session problem, known defective audio, or major nonstandard administration.
- Treatment of incomplete sessions: retain for workflow/QC review, but exclude
  from primary complete-case psychometrics unless a partial-session analysis is
  explicitly planned.
- Treatment of duplicate participant/session IDs: do not merge rows across
  sessions. Resolve from session IDs and deviation notes; include only one
  session in primary analysis when a documented retake rule exists.
- Treatment of audio/playback deviations: review before inclusion. Exclude from
  primary listening-form evidence when the participant did not hear the cue or
  when an audio file was missing or audibly defective.
- Treatment of high auto-advance or low filled-slot sessions: review before
  inclusion. Use `Participant_QC` and `Score_Diagnostics`; include in sensitivity
  analysis only unless the researcher documents a reason for primary inclusion.

Working target:

- Collect at least 50 complete sessions for early item review.
- Prefer 100+ complete sessions before treating reliability estimates as stable.
- If complete sessions are below the stated threshold, label outputs as workflow
  and QC evidence only.

## External Criteria

Collect at least one linkable external criterion when feasible.

- Record a productive criterion such as PVLT, a receptive criterion such as UVLT
  and an independent Lex30 retest when feasible. Record versions, modality,
  test order and retest interval. A single receptive measure cannot establish
  productive validity.
- Source: `TBD`.
- Collection date: `TBD`.
- Linkage key: anonymous participant ID used in Lex30 exports.
- Scale/range: `TBD`.
- Missing-data rule: report missing criterion data; do not impute for the first
  pilot pass.
- Expected relationship with Lex30 score: positive association with NJ8 token and
  type scores, after participant QC and manual review decisions.
- Whether the criterion can be stored with Lex30 results: `TBD`; store outside
  public GitHub Pages content unless explicitly approved.

Candidate criteria:

- productive vocabulary levels test (PVLT),
- UVLT CAT Stage 1,
- vocabulary size or vocabulary level test,
- course placement level,
- TOEIC/CEFR proxy,
- teacher rating,
- existing lexical association measure.

If no external criterion is collected, report the pilot as item/QC evidence only
and do not make criterion-validity claims.

## Order And Modality Design

- Both arms use constrained randomization of the same cues. Use
  `Trial_Evidence.presentation_order` for actual association position.
  `Cue_Score_Matrix.stimulus_order` identifies the canonical item column.
  Check response completion, latency, auto-advance and K2+ yield by actual
  position, including the two sides of the break.
- Meaning order in B is independently randomized. Preserve the original
  session and cue for all joins. In v0.7, explanations follow all 30
  meanings. Check prompt order, latency, unknowns and pending decisions separately.
- Written form collected: no by default for the first listening-focused batch.
- Listening form collected: yes.
- If both modalities are collected, design: `TBD`; use a separately documented
  counterbalanced subset rather than treating shared cues as automatic parallel
  forms.
- Modality order: not applicable unless a written/listening subset is added.
- Washout interval: not applicable unless a written/listening subset is added.
- Counterbalancing rule: not applicable unless a written/listening subset is
  added.
- Whether identical cue reuse is acceptable: not assumed; must be justified if a
  modality comparison is added.

If no written/listening comparison is planned, state that the listening form is
being piloted on its own and do not interpret it as a validated parallel form.

## Raw Data Handling

- CSV collection folder:
  `results/raw_exports/A/` and `results/raw_exports/B/`
- JSON archive location: protected storage outside public GitHub Pages content;
  exact folder `TBD`.
- Participant ID format: anonymous IDs such as `L30-<group>-###`; do not use
  participant names or raw student numbers unless the ethics/data plan explicitly
  allows it.
- File naming check completed: required after each participant.
- Shared-device backup clearing procedure followed: required on shared devices
  after CSV and JSON collection are confirmed.
- Manual override CSV location, if used: protected batch-specific file; exact
  path `TBD`.
- Whether GPT metadata is used: no by default.

Rules:

- Do not edit raw CSV exports in place.
- Keep JSON downloads as raw archives.
- Use manual override CSV files only after human review.
- Treat GPT output as optional review metadata, not primary scoring.

## Analysis Plan

Default no-GPT analysis:

```bash
python3 tools/run_pilot_analysis.py results/raw_exports/B \
  --experiment-id listening-recall-v0.7
```

Primary review order:

1. `Decision_Summary`
2. `Participant_QC`
3. `Score_Diagnostics`
4. `Sensitivity`
5. `Review_Items`
6. `Item_Summary`
7. `Psychometrics`
8. `Item_Diagnostics`
9. `Cue_Score_Matrix`
10. `Multifaceted` and `Production_Evidence`
11. `Trial_Evidence` and `Cue_Screening`
12. `Summary` and `Scored_Tokens`
13. `Manifest`

Score-distribution checks:

- Inspect floor concentration before interpreting low mean scores.
- Inspect ceiling concentration before claiming the form differentiates stronger
  participants.
- Inspect sparse-response concentration before interpreting low scores as only
  vocabulary knowledge.
- Compare token/type scores and response-slot denominator percentages.
- Treat multiword answer slots as a score-inflation review issue.
- v0.7 blocks multiword answer slots in the browser and rejects them in
  analysis. Retain malformed rows for investigation. Legacy analyses report
  multiword sensitivity separately.

Follow-up checks:

- Confirm that follow-up completion is near complete before using the follow-up
  fields in item-level interpretation.
- Treat recognition confidence and typed heard word as cue-perception QC, not as
  the primary score.
- Inspect Japanese recall, unknowns, missing responses and adjudication separately.
  The legacy multiple-choice fields are unused in both v0.7 arms.

External-criteria analysis, if available:

- Confirm the linkage key before merging data.
- Preserve the unmerged raw criterion file.
- Report missing criterion data.
- Correlate Lex30 scores with the external criterion only after participant QC
  and manual review decisions are documented.

External criterion CSV template:

```text
examples/external_criteria_template.csv
examples/uvlt_cat_external_criteria_template.csv
```

Reviewer calibration and audio QC templates:

```text
docs/reviewer_calibration_protocol.md
docs/audio_perceptual_qc_checklist.md
examples/reviewer_calibration_decisions_template.csv
examples/audio_perceptual_qc_template.csv
```

External criterion command:

```bash
python3 tools/run_pilot_analysis.py results/raw_exports/B \
  --experiment-id listening-recall-v0.7 \
  --external-criteria path/to/external_criteria.csv
```

## Revision pilot workflow

### 1. Compare the burden of immediate reporting

Use one session per person. Randomly assign participants 1:1 within proficiency
strata before giving out the version-specific links. The browser default does
not allocate participants. Keep a protected allocation record and separate
directories for each arm. Match device, audio setup, instructions for the
associations and breaks. Check attrition, audio failures and deviations by arm.
Predefine acceptable changes and sample size for the desired interval widths.

Run these commands from the repository root with new protected output folders.
Use only QC-reviewed complete batches for the R comparisons.

```bash
python3 tools/validate_release.py listening-control-v0.7
python3 tools/validate_release.py listening-recall-v0.7
python3 tools/run_pilot_analysis.py results/raw_exports/A --experiment-id listening-control-v0.7 --output-dir results/analysis/A
python3 tools/run_pilot_analysis.py results/raw_exports/B --experiment-id listening-recall-v0.7 --output-dir results/analysis/B
Rscript tools/compare_pilot.R arms results/analysis/A results/analysis/B
```

Read the B minus A mean differences and Welch 95% intervals for output,
K2+ counts, types, proportion and first-key latency. These are unadjusted
comparisons. Examine proficiency strata and missing latencies before inference.
The arms differ in anticipated follow-ups as well as reporting between trials.
A small or imprecise difference alone cannot establish equivalence.

### 2. Review production and recall independently

1. Preserve raw files, provisional outputs and any documented spelling decisions.
   Apply spelling corrections through `--manual-overrides` before distributing
   the final rating sheets. Use the same correction file on reanalysis.
2. Make two independent copies of `production_rating.csv` for each arm and
   `recall_rating.csv` for B. Use the [production](scoring_policy.md#production-in-v07)
   and [recall](scoring_policy.md#immediate-identification-and-meaning-recall)
   rubrics. Keep trial keys and original answers intact. Use distinct reviewer
   codes and record a reason. Keep decisions and criteria outside raw export
   and output folders. The commands below illustrate B.
3. Compare the two sets before adjudication. The optional strata file has
   one `analysis_session_key,proficiency` pair per rated session. Omit both
   `--strata` options if there is no proficiency information. Use new paths
   for each comparison and preserve both original rating files.

```bash
python3 tools/compare_recall_ratings.py path/to/words1.csv path/to/words2.csv \
  --agreement results/analysis/word-agreement.csv --strata path/to/strata.csv \
  > results/analysis/word-comparison.csv
python3 tools/compare_recall_ratings.py path/to/recall1.csv path/to/recall2.csv \
  --agreement results/analysis/recall-agreement.csv --strata path/to/strata.csv \
  > results/analysis/recall-comparison.csv
```

4. Have a third reviewer inspect `adjudicate` flags in copies of the two
   comparisons. Keep both original judgments. Enter the final decision and
   category where relevant, reviewer code and rationale in the unnumbered
   fields. Leave unresolved judgments `uncertain`. Resolve category conflicts
   before import. If an answer or spelling changed, obtain fresh ratings.
5. Rerun in a separate directory. For A, select its experiment ID and omit
   `--recall-review`. Omit `--external-criteria` if unavailable.

```bash
python3 tools/run_pilot_analysis.py results/raw_exports/B \
  --production-review path/to/words-adjudicated.csv \
  --recall-review path/to/recall-adjudicated.csv \
  --external-criteria path/to/criteria.csv --output-dir results/analysis/B-reviewed
```

Compare agreement overall, by cue and by proficiency. Report paired counts
and marginal distributions along with exact agreement, category agreement
and unweighted Cohen’s kappa. A shared `uncertain` is an agreement that
still requires inspection. Empty kappa means undefined owing to constant
margins. Treat small groups descriptively.

### 3. Screen cues

The [candidate pool](../tools/generated/cue_screening_pool.csv) contains the
30 recorded items plus 30 alternatives. Recreate it with
`python3 tools/generate_pilot_configs.py --screening-pool`. Save human ratings
in a separate copy. Each set has 18 nouns, 8 verbs and 4 adjectives by primary
WordNet POS, in K1 across NJ8, BNC/COCA and NGSL. Inspect possible senses,
loanword familiarity, concreteness, homophones and independent listener
judgments. Record and approve alternatives before a separate exposure study.
Counterbalance candidate blocks and positions across learners within proficiency
bands. Aim for at least 50 usable first responses per candidate for early review.
This planning target does not guarantee precision.

The cue screening table groups by cue within the selected arm. Check modal
first-response share and Shannon entropy in bits among classified slot-1
responses, empty trials, unresolved trials, identification, audio problems,
K2+ yield among classified tokens, and corrected item-rest correlation.
Review dominance of at least 50%, identification below 90%, K2+ yield below the
within-batch first quartile or negative item-rest correlation. Limited first
responses and audio problems also trigger inspection. These local flags never
remove items automatically. Missing norm coverage is recorded separately.
Select 30 only after checking stability across strata and confirm them with
new learners.

### 4. Study specific targets separately

Prespecify one shared associate for each selected cue before viewing learner
responses. In a separate task elicit the English form from a controlled meaning
prompt first. Later test the meaning of that same English target. Avoid feedback
and log order and interval. Keep this study separate from the cue-meaning block.
Fill the [target rating template](../examples/target_recall_template.csv) with
adjudicated 1 or 0 ratings, leaving missing values blank. Use one row per
session and cue. The linker uses AntBNC heads and preserves missing outcomes.

```bash
python3 tools/link_target_recall.py results/analysis/B-reviewed/pilot_scored.csv path/to/targets.csv
```

Tabulate form and meaning outcomes jointly and compare with spontaneous
production of that exact target. A different valid associate provides no
evidence of inability to retrieve the target.

### 5. Separate quantity and frequency

Use the [criterion template](../examples/external_criteria_template.csv).
Compare the historical NJ8 K2+ token count, valid output, eligible distinct
K2+ heads and their share of valid types. For the reviewed extension and
SUBTLEX-US frequency, inspect paired rank changes, coverage and associations
with the same external criteria. Repeat after QC within proficiency strata.
Keep interim criteria and final validation samples separate.
Compare raw correlations and partial correlations controlling for classified
output. Approximate Fisher 95% intervals assume independent learners. Duplicate
or missing learner IDs suppress the intervals and partial estimates. Blank
values also cover insufficient cases, constant variables or collinearity.
Retest correlations alone do not establish agreement. Examine paired changes,
uncertainty and agreement separately before treating scores as interchangeable.

```bash
Rscript tools/compare_pilot.R slots results/analysis/B-reviewed
Rscript tools/compare_pilot.R slots results/analysis/A
```

The optional slot analysis requires R and lme4. It fits separate binary
mixed models for classified production versus an empty slot and for K2+
versus K1 given classified production. Include slot as a factor, position per
ten cues and crossed random intercepts for participant and stimulus. Check
counts, excluded slots, optimizer messages and singular fits before reading
the log-odds and approximate Wald intervals. Later slots depend on earlier
production. Examine sparse cells and learner-by-cue dependence in a larger
sample before confirmatory use.

## Decision Log

Record decisions before rerunning analysis into an existing output folder.

| Date | Decision | Rationale | Decided By | Evidence/File |
| --- | --- | --- | --- | --- |
| 2026-07-06 | Use v0.4 listening follow-up as the next primary administration form. | Keeps the Lex30 free-association core, reuses frozen v0.3 audio, and adds post-association recognition/semantic diagnostics; not final validation evidence. | Superseded by v0.6 | `configs/updated-listening-easycue-posbalanced-followup-pilot-v0.4.freeze.json` |
| 2026-07-06 | Keep fixed stimulus order for the first larger listening batch. | Avoids introducing a new variant before initial item/QC evidence; analyze order effects descriptively. | Superseded by v0.6 | `StimulusOrder` export and `Item_Summary` |
| 2026-07-06 | Target 50 complete sessions minimum, 100+ preferred. | Supports early item review while avoiding overinterpretation of unstable reliability estimates. | Working plan | `docs/pilot_readiness_roadmap.md` |
| 2026-07-06 | Disable GPT metadata by default. | Primary scoring remains deterministic and auditable. | Working plan | `docs/scoring_policy.md` |

## Stop Conditions

Stop collection and resolve the issue before continuing if:

- researcher preflight fails,
- command-line freeze verification fails,
- the wrong experiment ID is opened,
- audio is missing or audibly defective,
- participant IDs are wrong or duplicated unexpectedly,
- CSV downloads cannot be collected,
- JSON archives are missing when the study plan requires them,
- the browser uses `?devFallback=1` in a real session.
