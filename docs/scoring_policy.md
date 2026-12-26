# Lex30 Pilot Scoring Policy

This policy covers both listening arms of v0.7 and identifies the v0.6 replication rules.

This policy supports administration checks, descriptive pilot review, classroom
diagnostic feedback, and item-retention decisions. It is not a validation claim
and does not justify placement, grading, or high-stakes decisions.

## Primary Principle

Scoring must remain deterministic and auditable. GPT/LLM output may be used only
as optional review metadata or reviewer support. GPT/LLM output must not change a
primary score unless a human reviewer records the same decision through a manual
override workflow.

## Primary List Hierarchy

For the current Japanese EFL pilot:

1. NJ8 is the primary score reference.
2. Nation BNC/COCA is a secondary vocabulary-family comparison.
3. NGSL is an auxiliary open-list comparison.

The browser and CLI should keep all three outputs because disagreements are
useful review evidence. Reports should name which list is being interpreted
rather than collapsing the lists into a single undocumented score.

## Current Machine-Scoring Rule

The current deterministic rule is:

```text
K1 = 0
K2+ = 1
off-list = review
stimulus repetition = 0
```

The historical type scores count the first normalized occurrence within
a session. The v0.7 candidate uses all eligible occurrences of each head.

## Production in v0.7

Read four measures together. No single measure has been validated for grading.

| Measure | Unit and decision |
| --- | --- |
| `valid_production_tokens` | Eligible English occurrences, including human-accepted words without a frequency band. |
| `nj8_token_score` | Historical K2+ token benchmark. Each qualifying occurrence earns a point. Keep the original uncorrected run for comparison. |
| `candidate_k2_types` | Distinct eligible NJ8 heads above rank 1,000 across the 30 trials. One head contributes at most once per session. |
| `k2_percent_valid_types` | 100 × candidate / all valid distinct heads. `k2_percent_classified_types` restricts the denominator to heads with NJ8 evidence. Blank means a zero denominator. |

Use AntBNC normalization after any documented corrections. Exclude copies of
the cue and invalid or pending occurrences. If the head itself has no NJ8
rank, use the lowest numbered observed NJ8 band of its eligible forms. Reusing
a word in all 120 slots gives at most one type, 90 within-cue repeats and
29 reuses across cues. Count valid types and both kinds of repetition separately.

### English validity and frequency

Inspect `production_evidence.csv` by session, cue and slot. It preserves the
raw, lookup and normalized forms, NJ8, BNC/COCA and NGSL bands, source,
reviewer decision and rationale. A spelling correction changes the lookup only
through a documented override. Compare reviewers using `production_rating.csv`.
One sheet covers nonempty responses other than cue copies. Enter both decisions.

- `word_decision` takes `valid`, `invalid`, `uncertain` or `low_frequency`.
  Whole-word NJ8 hits provisionally follow NJ8. Mixed text such as
  `uniform123` and off-list forms remain pending until review.
  Reject nonwords and record uncertainty about unresolved forms. Correct a
  transcription or spelling error with evidence before accepting it.
- `relation` takes `semantic`, `collocation`, `form`, `indirect`, `unrelated`
  or `uncertain`. Code meaning, conventional combinations, sound or spelling,
  an indirect link, an apparently unrelated response or insufficient evidence.
  Relation codes remain separate from word validity. Inspect them before
  deciding whether any exclusion rule merits a future validation study.

For a valid NJ8 miss, grant extended K2+ only when at least one auxiliary list
has a band and all available bands exceed K1. Any auxiliary K1 hit takes
precedence for that miss. With no ranks, `valid` adds to valid output only.
Use `low_frequency` only with documented independent frequency evidence.
It cannot overrule NJ8 or an auxiliary K1 hit. With mixed forms for one head,
use NJ8 first. With no NJ8 hit, all eligible occurrences must support K2+
for the extended type point. These provisional rules preserve the historical
benchmark even when the reviewer invalidates a response.

Compare `extended_k2_types` with the candidate. Examine the mean SUBTLEX-US
`Lg10WF` of covered valid tokens, using the lookup form then its head. Report
coverage alongside it. Lower log frequency indicates rarer words.
The session profile gives paired changes in rank from the benchmark to the
candidate and from the candidate to the extension and continuous measure.
Positive changes move toward rank 1. Use midranks for ties. Each pair uses
complete 30-cue sessions with both values observed. Fewer than two pairs
leave rank changes blank. Inspect exclusions, repeated participants and
proficiency before interpreting changes.

## Multiword Answer Slots

Lex30 administration asks for up to four responses per stimulus. A response slot
should normally contain one lexical response.

For the current v0.7 pilot, the browser asks participants to add one English
word at a time and blocks multiword responses before advancing. The v0.7 analysis rejects
multiword slots. Legacy scoring retains the all-token path for auditability.

Required safeguards:

- Report `multiword_response_slots` and `extra_tokens_in_response_slots`.
- Use response-slot denominator percentages when comparing participants.
- Treat sessions or items with frequent multiword slots as review cases before
  interpreting scores.
- Do not silently drop extra words in a slot.

Before any final-form validation, inspect the sensitivity analysis for any
legacy/recovered multiword rows. The full pilot pipeline writes this comparison
to `multiword_sensitivity.csv` and the workbook `Sensitivity` sheet.

## Spelling And Typos

Spelling is preserved as typed. The scorer must not automatically correct
responses, and GPT must not be used for automatic spelling correction in the
primary scoring path.

A manual spelling override is allowed only when all of the following are true:

- The intended English word is highly probable from the typed form.
- The correction does not change the response into a different plausible word.
- The decision is recorded in `manual_overrides.csv` or workbook decision
  columns.
- The reviewer records who made the decision and why. In v0.7 the
  `--manual-overrides` file needs a single word in `corrected_form` and
  a `note` with the reviewer and reason. The optional `stimulus` restricts
  a token substitution to one cue. Each rule affects all matching sessions
  in the batch, so split batches if the same form has different intended words.

Examples:

- `helth` may be reviewed as a likely spelling of `health`.
- `person` typed correctly must stay `person`.
- Ambiguous forms should remain as typed and be reported as review items.

## Proper Nouns, Non-English Forms, Abbreviations, And Compounds

Use these pilot rules unless a study protocol pre-registers a different rule:

- Proper nouns: review-only unless the study intentionally allows them.
- Non-English responses: review-only and normally excluded from primary English
  lexical scoring.
- Abbreviations: review-only unless they are listed lexical items or documented
  common English forms.
- Hyphenated compounds: score deterministically when recognized by the
  tokenizer/list pipeline; otherwise review.
- Open compounds entered as multiple words: follow the multiword slot rule and
  flag the slot.

## Stimulus Repetition

Stimulus repetition is currently detected through normalized/lemma-based
matching using the available AntBNC normalization fallback. A response that
repeats the stimulus does not receive lexical score credit.

Before final-form validation, decide whether repetition should be exact-form,
lemma-based, or word-family-based. The current pilot reports enough token detail
to audit this decision.

## Spoken Response Transcription And Homophone Sensitivity

For `v0.5` spoken forms (`continuous_4` and `discrete_naming`), raw `.zip`
archives are processed offline via `tools/transcribe_spoken_lex30.py`:

- ASR transcripts are researcher-review inputs, not unverified ground truth.
  Inspect `spoken_transcription_review.csv` (especially low-confidence segments,
  cue-bleed overlaps, and homophone-flagged items) and rerun with
  `--apply-review-csv` before final reporting.
- Spoken homophones (e.g., `night`/`knight`, `write`/`right`) cannot be
  disambiguated by phonology alone. The scorer flags homophone-group tokens and
  reports deterministic sensitivity bounds (`homophone_conservative_nj8_score`
  assigning the highest-frequency/lowest-credit homophone vs
  `homophone_lenient_nj8_score` assigning the lowest-frequency/highest-credit
  homophone) alongside the transcribed primary score.

## Secondary Multifaceted Diagnostics (6 Dimensions)

Alongside the unchanged primary deterministic binary score (`K1 = 0`, `K2+ = 1`),
`score_lex30.py` and `run_pilot_analysis.py` output secondary diagnostic indices
in `multifaceted_summary.csv` and the `Multifaceted` workbook sheet:

1. **Frequency Sophistication**: polytomous band totals (`K1=0, K2=1, K3=2, K4+=3`)
   reported as token sum (`nj8_polytomous_token_score`), deduplicated first-type sum
   (`nj8_polytomous_type_score`), clang-filtered first-type sum
   (`nj8_polytomous_type_no_clang_score`), single-cue non-recycled polytomous sum
   (`nj8_unique_cue_polytomous_no_clang_score`), and Empirical-Bayes smoothed type rate
   (`nj8_eb_type_sophistication`, $k=20, \mu_0=0.35$), alongside continuous log-rank,
   SUBTLEX-US `Lg10CD`, and `wordfreq` Zipf means. Use
   `python3 tools/simulate_lex30_scoring.py` to evaluate these scoring rules across
   Japanese EFL proficiency, verbosity, word-recycling, and listening/spoken scenarios.
2. **Retrieval Fluency**: slot-1 onset latency (`mean_rt1_onset_ms`,
   `median_rt1_onset_ms`), inter-response interval (`mean_iri_ms`), and 5s/10s
   time-cutoff K2+ scores.
3. **Phonological vs Semantic Processing & Recycling**: cue-response form/clang ratio,
   cross-cue lemma repetition/perseveration diagnostics (`cross_cue_repeated_tokens`,
   `cross_cue_recycling_percent`, `max_cues_per_lemma`), and homophone sensitivity bounds.
4. **Network Structure & Chaining**: lexical TTR, intra-item POS diversity,
   response-to-response chaining index (`sim(R_t, R_{t-1}) - sim(R_t, Cue)`),
   forward flow, and bundled cue-response association strength (`tools/data/lex30_association_norms.csv`,
   overridable via `--association-norms`).
5. **Psycholinguistic & Morphological Depth**: Brysbaert concreteness mean,
   Shannon POS entropy, noun-bias ratio, derivational suffix ratio, and word length.
6. **Cue evidence** in v0.7 B includes immediate identification and written
   Japanese meaning recall. The historical v0.4 field
   `productive_retrieval_gap_percent` is retained solely for replication.

These secondary indices are descriptive research profiles and never overwrite or
reweight primary binary Lex30 scores.

## Immediate identification and meaning recall

The association score is computed before considering the following evidence.
Arm A has no follow-up scores. In B, use the original session and cue
to join the independent meaning order. Treat heard-word reports as delayed by
the association interval and potentially dependent on spelling. They cannot
alone identify perceptual errors.

1. **Hearing.** Require a recorded play without an audio error. Initially
   accept a case-insensitive exact form. Identification rates exclude missing or
   failed playback and count blank reports after successful playback as unsupported. Separate missing answers, known
   homophones, competing words, possible misspellings and other responses for
   inspection. Similarity of at least 0.75 is a review aid. A reviewer may
   accept an unambiguous typo with a rationale. Confidence is descriptive.
2. **Meaning.** In v0.7 B collect all 30 original meanings first. Normalize
   Japanese text with NFKC, strip terminal punctuation and whitespace for
   matching and keep the original text. Use the following four categories.
   Unmatched text requires review. Keep `auto_category`, final
   `meaning_category` and `meaning_outcome` separate.

   | Code | Interpretation | Provisional decision |
   | --- | --- | --- |
   | A | Clear Japanese meaning | Accept a whole gloss match. Review paraphrases, negations and もちろん for *course*. |
   | B | Loanword of a different form | The initial exceptions are *begin* → スタート, *mother* → ママ and *father* → パパ. Review their suitability in the target group. |
   | C | Possible transcription | Other katakana-only answers prompt a paraphrase in the original recall order after the last meaning. Require a different explanation. Accept a clear matching gloss or an independently approved explanation. |
   | D | Incorrect or explicitly unknown | Record explicit unknown separately. Review incorrect answers. No credit. |

   Repeating the same form provides no clarification. An unknown clarification
   gives no support. Keep an interrupted response separate. The browser stores
   the original, prompt flag, order, explanation or unknown, timing and latency.
   Reviewers see the answers and unknown flags without automatic scores.

3. **Independent review.** On `recall_rating.csv` enter the category, a
   separate `accept`, `reject` or `uncertain` judgment for hearing and meaning,
   reviewer code and reason. Use the [review workflow](pilot_data_collection_design.md#revision-pilot-workflow)
   for both rating sheets. Category agreement is twice the count where both
   chose that category divided by the sum of their counts for it. Examine this
   alongside exact agreement and Cohen’s kappa before resolving disagreements.
   Unresolved decisions provide no positive evidence. Missing hearing,
   playback failure, explicit unknown or a required but missing or circular
   explanation cannot be promoted by a rating.

4. **Sensitivity to katakana.** The main result requires supported hearing
   and meaning. The strict variant excludes all original katakana-only
   answers. The inclusive variant additionally allows listed katakana
   without a conclusive paraphrase when no explicit unknown, rejection or
   unresolved manual judgment intervenes. In v0.6 B the strict variant
   remains the main result and no clarifications are collected.

5. **Conditional non-production.** For supported cues, classify production
   as K2+ present, K1 only, empty or unresolved. Any K2+ suffices. Otherwise,
   unclassified material or copying the cue leaves that trial unresolved.
   Let N be all supported cues, D the count with only K1 or no answers, and
   U the unresolved count. Report the classifiable rate 100 × D / (N − U).
   In v0.7 also report the lower bound 100 × D / N and upper bound
   100 × (D + U) / N. For N = 25, D = 8 and U = 3, the classifiable rate is
   36.36% and the bounds are 32–44%. These extremes describe missing
   classifications. They carry no confidence level. A zero denominator gives
   a blank. Keep unresolved and empty counts visible.
   Use the same bounds with strict and inclusive hearing-plus-meaning support
   and with the extended production rule under main support. Rejected material
   earns no points and remains unresolved for this conservative rate unless a
   K2+ word settles the trial. The rate describes observed associations and
   cannot establish a failure to retrieve a specific target.

## Manual Review Workflow

1. Run the no-GPT analysis first.
2. Open `pilot_workbook.xlsx`.
3. Review `Decision_Summary`, `Participant_QC`, `Review_Items`, and
   `Item_Summary`. If multiword slots are present, also review `Sensitivity`.
4. For reviewer calibration, use `docs/reviewer_calibration_protocol.md` and
   `examples/reviewer_calibration_decisions_template.csv`.
5. Record optional decisions in blue workbook columns or in
   `manual_overrides.csv`.
6. Preserve the workbook or override CSV before rerunning analysis with
   `--force`.
7. If GPT annotation is used, treat it as reviewer-support metadata only.

For pilot score reporting, report:

- the deterministic score output,
- the number of review items,
- the number and type of manual overrides,
- multiword-slot counts,
- and whether GPT metadata was generated.

## Researcher Reporting Boundary

Reports should state:

- the experiment ID and version,
- whether the form was listening or written,
- the score reference list,
- whether manual overrides were used,
- whether GPT metadata was used,
- and that v0.3 is a pilot form, not a validated final test.
