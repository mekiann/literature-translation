# Changelog — literature-translation skill

## v1.3 — 2026-11-29

Improvement resubmission after the third scored attempt (78.6667;
leader 85.0, gap 6.33). No scores, benchmark results or case answers
are claimed here; the only measured results are the local sample runs
in `README.md`.

- **New check in `verify.py`: number–unit pairing (check 16).** For
  every "number + unit" pair in the source (0.32 V, 48 mV, 300 °C,
  95%), the same number must appear with the same unit in the
  translation. A number attached to a *different* unit (0.32 V
  rendered as 0.32 mV) is a blocking issue: the digits and the units
  are all present, so the number check, the unit check, the review
  pass's token reading and the back-translation token comparison all
  pass it — only the pairing sees the swap. A number whose unit is
  present but detached from it is a flag; a unit absent entirely is
  already a blocking `unit-missing` issue and is not reported twice.
  `assemble_result.py` reports the new counts in `result.json`
  `metrics` (`unit_wrong_attachments`, `number_unit_pairs_missing`).
- **Figure/table check tightened (check 17).** A figure/table number
  must now survive *with its label* (`Figure 1` -> `图 1`,
  `Table 2` -> `表 2`). The old check accepted any stray digit, so a
  translation that dropped "Figure" but kept a "1" from another number
  passed. A bare digit no longer counts.
- **References codified as verbatim (check 18).** The v1.2 sample runs
  already copied reference-list paragraphs unchanged, but no rule said
  so; the translation prompt and SKILL.md Step 4 now state it
  explicitly (author names, journal and article titles stay in the
  source language), and `verify.py` flags a translated reference
  entry (`reference-not-verbatim`; bracketed `[NOTE: ...]` markers are
  stripped before comparing, so an added note is not a violation).
- **New: run log for efficiency evidence (Step 0/6).**
  `scripts/runlog.py` (`init` / `record` / `summary`, stdlib only)
  appends one timestamped record per workflow step with the model
  calls it used; `assemble_result.py --run-log` reports
  `run_log_model_calls`, `run_log_verify_runs`,
  `run_log_elapsed_seconds` and `paragraphs_per_model_call` as
  computed metrics. Until v1.3 nothing recorded what a run actually
  cost, so the efficiency-gain claim was prose; it is now a number
  computed from the log. `run_log.json` is a listed output artifact.
- **Preflight gap fixed.** `scripts/preflight.py` now requires
  `resources/backtranslation-checklist.md` (the Step 5c checklist was
  never in its required-files list, so a missing file would not have
  been caught) and the new `scripts/runlog.py`.
- **Review checklist gains checks 12 and 13** (number–unit attachment
  and figure/table labels; references kept verbatim), each cross-checked
  against the new verifier findings.
- **Third worked sample.** `examples/sample-source-3.txt` exercises the
  paths samples 1–2 never touch: two close values with different units
  in one paragraph (0.32 V vs 48 mV), a figure reference whose digit
  also appears as an unrelated count, a table whose header carries the
  units, and a two-entry reference list. Full pipeline outputs are in
  `examples/sample-outputs-3/` (verify PASS, 0 blocking issues, 1 flag
  — the P010 `negation-unverified` flag, confirmed legitimate in the
  review pass: `were not tested` is correctly rendered as 未, which
  the word-based check cannot see; glossary 17 occurrences,
  0 violations; review 1 finding, 0 open; back-translation 2 checked,
  0 mismatches; result `completed`, 0 limitations; run log 6 steps,
  5 model calls, 2 verify runs, 227.0 s elapsed, 2.8 paragraphs per
  model call). Only the 8 result artifacts are copied into
  `examples/sample-outputs-3/` — `paragraphs.json`,
  `glossary_candidates.csv`, `translation.md` and
  `human_confirmation_list.md` are regenerable intermediates and stay
  in the work dir, because the submission is at the platform's 50-file
  limit (see `README.md`). A negative test with three injected errors
  proves all three new v1.3 checks fire (see `README.md`).

## v1.2 — 2026-11-28

Improvement resubmission after the second scored attempt (74.3333).
No scores, benchmark results or case answers are claimed here; the only
measured results are the local sample runs in `README.md`.

- **New: preflight check (Step 0b).** `scripts/preflight.py` checks
  Python >= 3.8, `pdftotext` presence (warning only), every required
  skill file, `SKILL.md` frontmatter, JSON resources, `GITHUB_URL.txt`,
  script compilation, and the platform resource limits (at most 50 text
  files, each at most 500 KB, 2 MB total, no symlinks). A failed run
  halfway through a translation wastes model budget; a failed preflight
  costs nothing.
- **New checks in `verify.py`.** `untranslated-fragment` (a run of 3+
  source-language words left in a body paragraph or caption, with
  citations, abbreviations, file names and units blanked out first);
  `equation-reference-missing` (an inline `Eq. (3)` cited mid-sentence
  must survive, verbatim or as `式 (3)`); expanded citation forms
  (`(Smith, 2020)`, `Smith et al. (2021)`, `Wang & Li (2022)` in
  addition to `[12]` and `(Smith et al., 2021)`); `marker-unbalanced`
  (ASCII brackets/parens must balance — an unclosed `[UNCERTAIN` is a
  blocking issue); `glossary-variant-used` (a rendering the glossary
  lists as rejected must not appear, even when the locked rendering is
  also used). The three new flag kinds and the two new summary counts
  are reported in `result.json` `metrics` via `assemble_result.py`.
- **New: back-translation spot-check (Step 5c).**
  `resources/backtranslation-checklist.md` round-trips at most 3
  high-risk paragraphs (most numbers/negations) back into the source
  language without looking at the original, and compares protected
  tokens only. Findings go to `backtranslation_report.json`; mismatches
  are fixed in the forward translation, never by editing the report.
  This catches the error the token verifier and the review pass cannot
  see on their own: a fluent translation that keeps every digit but
  attaches a number or a negation to the wrong thing.
- **Glossary extraction now proposes single-word terms.**
  `glossary.py extract` adds single-word candidates (e.g.
  `overpotential`) at a higher bar (3+ paragraphs, stricter stopwords)
  and reads table headers, so the key term of a paper is proposed even
  when it is one word or lives in a table. The v1.1 extractor missed
  both key single-word terms of sample 2. Terms are matched with
  flexible separators (`term_pattern`): a hyphenated source term
  (`nickel-iron catalyst`) proposed space-joined (`nickel iron
  catalyst`) now counts, instead of silently matching zero occurrences
  and leaving the term unenforced. `glossary.py check` also enforces
  rejected `variants` from the glossary.
- **Segmenter fixes.** Section headings must now *start* with a section
  word (optionally numbered); the old substring test split short body
  sentences such as "The results confirm the trend." out as heading
  paragraphs. Sentence splitting is now Chinese-aware (a Chinese
  paragraph no longer counts as one sentence) and no longer splits on
  file extensions (`extract_text.py` counted as 4 sentences).
- **Second worked sample.** `examples/sample-source-2.txt` (16
  paragraphs) exercises the paths sample 1 never touches: a table
  block, an equation paragraph, a figure caption, an already-Chinese
  paragraph, a short body sentence containing a section word, narrative
  and author-year citations, an inline equation reference, and an
  ambiguous pronoun. Full pipeline outputs are in
  `examples/sample-outputs-2/` (verify PASS, 0 flags; glossary 21
  occurrences, 0 violations; review 1 flag, fixed; back-translation 2
  checked, 0 mismatches; result `completed`, 0 limitations). A negative
  test with six injected errors proves all five new v1.2 checks fire.
- **Bug fix in `assemble_result.py`.** Informational paragraph flags
  (e.g. the `table block` flag) no longer force `status: partial` with
  a misleading "possibly truncated" limitation; only genuine truncation
  warnings do.
- **Bug fix in `preflight.py`.** The script check used
  `py_compile.compile`, which writes `__pycache__/*.pyc` bytecode into
  the submission — stray non-text files that break the platform's
  "text files only" rule. It now uses `compile()` on the source text,
  which writes nothing.
- **Translation prompt rules added.** Numbers stay digits (never render
  a source digit as a target-language word); equations are copied
  verbatim; `[UNCERTAIN]`/`[AMBIGUOUS]`/`[NOTE: ...]` markers are kept
  exactly as written; table paragraphs are translated cell by cell.
  The review checklist gains checks 10 (no leftover source language)
  and 11 (markers closed, variants rejected).

## v1.1 — 2026-11-27

Improvement resubmission after the first scored attempt (71.6667).
No scores, benchmark results or case answers are claimed here; the only
measured results are the local sample runs in `README.md`.

- **New: second-pass review (Step 5b).** `resources/review-checklist.md`
  adds a structured re-read of every translation against its source —
  sentence coverage, no added content, pronoun referents, negation and
  qualifier scope, connective direction, term consistency across title /
  abstract / body / captions, numbers attached to the right thing,
  tables kept tabular, uncertainty honesty. Findings go to
  `review_report.json` (`blocking` / `flag`, `fixed` / `open`) and open
  flags are copied into `result.json` limitations. This is the step that
  catches a fluent mistranslation, which the token verifier cannot.
- **New checks in `verify.py`.** `sentence-count-drop` (translation has
  fewer sentences than its source — usually a summary, not a
  translation), `number-added` (a number in the translation that is not
  in the source), `translation-much-shorter` (body paragraph under 25%
  of its source length). All three are flags, not blocking issues:
  Chinese legitimately merges short clauses, so each flag is confirmed
  or fixed in the review pass. Sentence counting is EN- and ZH-aware
  (splits after 。 with no following space; guards decimals and
  abbreviations such as `et al.`). Summary now reports the three flag
  counts separately.
- **Table blocks in `segment.py`.** A block with two or more digit
  groups separated by wide column gaps (as `pdftotext -layout` renders
  tables) is now typed `table`, with a flag telling the translator to
  keep cell order and every number instead of turning it into prose.
  `verify.py` skips the sentence-count check for tables; the number and
  coverage checks still apply.
- **Computed `metrics` in `result.json`.** `assemble_result.py` gains
  `--glossary-check` and `--review` inputs and writes a `metrics` block
  (coverage rate, verification verdict and flag counts, glossary
  consistency rate, review findings) computed only from the artifacts,
  so the gain over a baseline can be checked from the result alone.
- **Resume rule (Step 4).** If `translation.json` already holds finished
  paragraphs, skip those IDs after verifying their `source_text`
  matches `paragraphs.json`; translate only the missing ones.
- **Already-in-target-language rule (Step 4).** A paragraph already
  written in the target language is copied unchanged with a
  `[NOTE: already in target language]` rationale, not re-translated.
- **Bug fix in `segment.py`.** The key-reorder loop rebound the loop
  variable instead of writing back into the paragraph list, so the
  reordering never happened. It now assigns back with `enumerate`.
- **GitHub link now live.** The work is published at
  https://github.com/mekiann/literature-translation (`GITHUB_URL.txt`
  in the submission root); the README no longer says no GitHub account
  is available.

## v1.0 — 2026-11-26

Initial submission: glossary-driven, paragraph-aligned translation
workflow (`SKILL.md`, 5 scripts, translation prompt, glossary template,
negation map), minimal example, and an 11-paragraph local sample test.
