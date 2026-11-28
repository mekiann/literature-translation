# Second-pass review checklist (review pass)

Run this pass **after** the first `verify.py` run and **before** assembling
`result.json`. It is the only step that judges translation *quality*:
`verify.py` checks tokens (numbers, terms, citations); this pass checks
meaning. A fluent mistranslation that keeps every number and term will
pass the verifier and must be caught here.

## When to run it

- Once per case, after Step 5 (verify) reports PASS or flags-only, and
  after every blocking issue is fixed.
- Re-run it on any paragraph you change afterwards; a fix that introduces
  a new error is worse than the error it fixed.

## How to run it

Review in source order, in batches of at most 5 paragraphs per model
call (same batching as translation, same context carry-over). For each
paragraph, read the source text, then the translation, then answer the
checklist below. Do **not** re-translate from memory: the source text in
`translation.json` is the text under review.

Write the findings to `/app/work/review_report.json` as you go (append
each batch immediately, same crash-safety rule as translation):

```json
{"paragraphs": [
  {"id": "P004",
   "findings": [
     {"check": "sentence-coverage",
      "severity": "blocking",
      "detail": "Source sentence 2 ('...') has no counterpart in the translation.",
      "status": "fixed",
      "fix": "Re-translated the sentence; re-ran verify.py."},
     {"check": "negation-scope",
      "severity": "flag",
      "detail": "'only' limits 'sulfides' in the source but limits the verb in the translation.",
      "status": "open",
      "fix": ""}
   ]},
  {"id": "P006", "findings": []}
 ],
 "summary": {"total_findings": 2, "blocking": 1, "flags": 1,
             "fixed": 1, "open": 1}}
```

- `severity: blocking` — the translation is wrong or incomplete; fix it
  before assembling the result.
- `severity: flag` — a judgement call (legitimate merge of two short
  clauses, a term with two defensible renderings); record it and either
  fix it or leave it `open` with the reason in `detail`. Open flags are
  copied into `result.json` limitations by `assemble_result.py` — never
  delete a finding to get a clean report.
- A paragraph with no findings still gets an entry with `"findings": []`:
  an empty review is evidence the paragraph was actually read.

## Checklist (every paragraph, in this order)

1. **Sentence coverage.** Does the translation cover *every* sentence of
   the source? Count sentences on both sides. A translation with fewer
   sentences than the source is a summary, not a translation — unless
   two short source sentences were legitimately merged into one target
   sentence, in which case record it as a flag with the sentence numbers.
   Cross-check against the `sentence-count-drop` flag from `verify.py`:
   every such flag must have a review finding (fixed or accepted).
2. **No added content.** Does the translation contain any claim, number,
   example or explanation that is not in the source? Cross-check the
   `number-added` flags from `verify.py`. Added content is always
   blocking: delete it.
3. **Pronoun referents.** For every pronoun (`it`, `they`, `this`,
   `these`, `those`, and their target-language equivalents), does it
   refer to the same thing as in the source? A pronoun whose referent
   changed (e.g. "it" = the model in the source, the method in the
   translation) is blocking.
4. **Negation and qualifier scope.** `not`, `never`, `only`, `unless`,
   `without`, `cannot`, `fail*` — is the negation still attached to the
   same word or clause? Moving "only" to a different noun, or dropping a
   "not", reverses the science. Cross-check the `negation-unverified`
   flags from `verify.py`.
5. **Connective direction.** `because` / `therefore` (cause),
   `although` / `despite` / `however` (concession), `if` / `unless`
   (condition): is the logical direction the same? Turning a concession
   into a cause is blocking.
6. **Term consistency across the document.** For every locked glossary
   term in this paragraph, is the translation the locked one — and is it
   the *same* rendering used in the title, abstract, body and captions?
   A term rendered one way in the abstract and another in the
   conclusion is blocking even if each paragraph passes `verify.py` on
   its own (the per-paragraph check cannot see across paragraphs).
   Re-check the whole document for a term after you fix it in one place.
7. **Numbers, units, formulas, citations — meaning, not just tokens.**
   `verify.py` confirms the digits are present; confirm they are
   attached to the right thing (e.g. 0.12 eV is the error for oxides,
   not for sulfides; Eq. (3) is cited where the source cites it).
8. **Tables and captions.** A table paragraph must still read as a
   table: same rows, same column order, every number kept. A caption
   must still name the same figure/table number as the source.
9. **Uncertainty honesty.** If a sentence was marked `[UNCERTAIN]` or
   `[AMBIGUOUS]`, is the mark still accurate after review — and is there
   any sentence that *should* be marked but is not? An unmarked guess is
   worse than a marked gap.
10. **No leftover source language.** Is any source-language phrase left
    untranslated (other than protected tokens: citations, abbreviations,
    symbols, file names)? Cross-check the `untranslated-fragment` flags
    from `verify.py`. A whole sentence left in the source language is
    blocking; a single kept term is a flag with the reason recorded.
11. **Markers closed, variants rejected.** Is every `[UNCERTAIN]` /
    `[AMBIGUOUS]` / `[NOTE: ...]` marker closed with `]`, and are the
    brackets and parentheses balanced? Did any paragraph use a glossary
    `variants` rendering (a translation the glossary explicitly
    rejected) instead of — or in addition to — the locked one?
    Cross-check the `marker-unbalanced` and `glossary-variant-used`
    flags from `verify.py`. An unclosed marker is blocking.
12. **Numbers keep their units, figures keep their labels.** For every
    "number + unit" pair in the source, is the number still attached to
    the same unit (0.32 V, not 0.32 mV; 48 mV, not 48 V)? Is every
    Figure/Table number still attached to its label (Figure 1 -> 图 1,
    not a bare "1" that happens to appear elsewhere)? Cross-check the
    `unit-attached-to-wrong-number`, `number-unit-pair-missing` and
    `figure-table-mismatch` findings from `verify.py`. A swapped unit
    or a dropped label is blocking: the digits all survive, so only
    this check sees it.
13. **References kept verbatim.** Is every reference-list paragraph an
    unchanged copy of its source (author names, journal and article
    titles in the source language)? Cross-check the
    `reference-not-verbatim` flags from `verify.py`. A translated
    reference entry is a flag with the reason recorded -- fix it by
    restoring the source text, not by editing the report.

## After the review pass

1. Fix every `blocking` finding in `translation.json` (re-translate the
   affected paragraph, never patch the report).
2. Re-run `verify.py` and `glossary.py check` on the fixed translation.
3. If the fix changed any glossary term, re-check term consistency in
   *every* paragraph that uses the term (check 6 again), not just the
   fixed one.
4. Only then assemble the result (`assemble_result.py --review
   work/review_report.json --glossary-check work/glossary_check.json`).
   Open flags stay open and are reported honestly.

## Limits

- The review pass is itself model-based: it can miss a subtle
  mistranslation, and it can raise a false flag on a legitimate
  translation choice. That is why its findings are recorded as
  `blocking` / `flag` with a written reason, and why the final
  `human_confirmation_list.md` still exists. The review pass raises the
  bar; it does not replace human judgement.
- The checklist is language-pair agnostic, but the examples assume
  EN→ZH. For ZH→EN, apply the same checks with the languages swapped.
