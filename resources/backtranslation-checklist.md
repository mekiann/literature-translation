# Back-translation spot-check (Step 5c)

Run this check **after** the second-pass review (Step 5b) and **before**
assembling `result.json`. It is a round-trip test: translate a few of
the finished translations back into the source language and compare
protected tokens. It catches a class of error neither `verify.py` nor
the review pass can see on its own — a translation that is fluent and
keeps every digit, but quietly changes what a number or a negation
attaches to (e.g. 0.12 eV moves from oxides to sulfides in the round
trip, or "only sulfides" comes back as "sulfides only in part").

## When to run it

- Once per case, on at most **3 paragraphs**: pick the ones with the
  most protected tokens (numbers, units, formulas, citations) and the
  most negations/qualifiers — usually the abstract, a results paragraph
  and a methods paragraph. Three paragraphs cost at most 1 model call
  and stay well inside the platform budget.
- Skip it only when the case has fewer than 3 body paragraphs; record
  the skip in `result.json` limitations.

## How to run it

1. Take the paragraph's `translation` from `translation.json` and
   translate it back into the source language, without looking at the
   original source text. Work from the translation alone: reading the
   source first would defeat the test.
2. Compare the back-translation with the original source text, token by
   token, for these things only (this is not a fluency judgement):
   - every number and unit in the source appears in the back-translation
     with the same digits;
   - every figure/table number, equation number and citation marker
     appears;
   - every negation/qualifier (`not`, `never`, `only`, `unless`,
     `without`, `cannot`) is still attached to the same word or clause;
   - every locked glossary term comes back as the same source term
     (a term that comes back as a different source term means the
     locked translation was ambiguous or wrong).
3. Write findings to `/app/work/backtranslation_report.json` as you go:

```json
{"paragraphs": [
  {"id": "P004",
   "back_translation": "<back-translation>",
   "mismatches": [
     {"kind": "number-attached-to-wrong-noun",
      "detail": "0.12 eV is the error for oxides in the source but for sulfides in the back-translation."}
   ]},
  {"id": "P006", "back_translation": "<...>", "mismatches": []}
 ],
 "summary": {"checked": 2, "mismatches": 1}}
```

- A paragraph with no mismatches still gets an entry with
  `"mismatches": []`: an empty check is evidence it was actually run.
- A mismatch is never fixed by editing the report. Fix the forward
  translation (or, if the locked glossary term itself is the problem,
  fix the glossary and re-translate every paragraph that uses the
  term), then re-run `verify.py` and `glossary.py check` on the fixed
  translation.
- `assemble_result.py --backtranslation work/backtranslation_report.json`
  records the checked count and the mismatch count in `result.json`
  `metrics` and lists open mismatches in `limitations`.

## Limits

- Back-translation is itself model-based, so a mismatch can be an
  artefact of the backward pass rather than an error in the forward
  translation: confirm each mismatch against the source before fixing
  anything, and record the confirmation in `detail`.
- It checks meaning only through protected tokens and negation scope;
  it does not judge style, and it cannot catch a mistranslation that
  preserves all tokens (that is what the Step 5b review pass is for).
- Three paragraphs are a spot check, not a full audit: it samples the
  riskiest paragraphs, it does not certify the whole document.
