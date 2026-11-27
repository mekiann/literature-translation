# Changelog — literature-translation skill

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
