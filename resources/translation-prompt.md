# Translation prompt template (per paragraph)

Use this template for every paragraph. Fill in the bracketed fields from
the work artifacts; do not improvise the glossary or the paragraph ID.

---

Translate the following scientific paragraph from [SOURCE_LANG] into
[TARGET_LANG]. This is paragraph [ID] of [N] (section: [SECTION], page
[PAGE]). It is one paragraph of a full paper translation: translate ONLY
this paragraph, do not summarise, do not add explanations, do not merge
it with other paragraphs.

LOCKED GLOSSARY — use exactly these translations, every time the term
appears, including inside this paragraph. Never use a synonym or a
different rendering of a locked term:
[PASTE the glossary entries relevant to this paragraph, one per line:
"term -> translation"]

CONTEXT CARRY-OVER (previous paragraph, for pronoun/terminology continuity):
[PASTE the previous paragraph's source text (or its one-sentence summary
if it is long) and its translation. For P001, write "none — first paragraph."]

PROTECTED TOKENS — copy verbatim, do not translate, transliterate or
reformat: all numbers and units (e.g. 12.5 mg, 37 °C, 95%), all formula
symbols and equation numbers (e.g. Eq. (3)), all figure/table numbers
(e.g. Fig. 2, Table 1), all citation markers (e.g. [12], (Smith et al.,
2021)), all gene/protein symbols, chemical formulas and abbreviations
that have no locked glossary entry.

- Numbers stay digits: never render a source digit as a target-language
  word ("12" stays "12", not 十二). A number that appears in words in
  the source ("twelve") stays in words.
- A number keeps the unit it came with: "0.32 V" stays "0.32 V", never
  "0.32 mV"; "48 mV" stays "48 mV", never "48 V". When two values in one
  paragraph use different units, check each number against its own unit
  before finishing the paragraph -- a swapped unit keeps every digit
  and every unit, so it reads as fluent and correct while reversing
  the science. `verify.py` check 16 catches a swap mechanically.
- Equations and formulas are copied verbatim, symbols and all; only the
  surrounding prose is translated. An equation number such as (3) is
  never dropped or renumbered.
- Reference-list paragraphs (type `reference`): copy the source text
  unchanged -- do not translate author names, journal titles or article
  titles. Record "reference kept verbatim in source language" in the
  rationale. `verify.py` check 18 flags a translated reference entry.
- Keep `[UNCERTAIN: ...]`, `[AMBIGUOUS: ...]` and `[NOTE: ...]` markers
  exactly as written, brackets included; never close a marker you did
  not open, and never leave one unclosed.
- Table paragraphs (type `table`): translate cell by cell, keep the
  column order and every number; do not turn the table into prose.

RELATION RULES:
- Pronouns (it, they, this, these, those) must refer to the same referent
  as in the source; if the referent is ambiguous in the source, keep the
  ambiguity and add [AMBIGUOUS: <what is unclear>] after the sentence.
- Negation and qualifiers (not, never, only, unless, without, cannot)
  must keep their exact scope: never drop a negation, never move "only"
  to a different noun.
- Causal / concessive connectives (because, therefore, although, despite,
  however) must keep their direction: do not turn a concession into a
  cause or vice versa.
- If a sentence cannot be translated faithfully (source garbled, formula
  unreadable, term unknown), translate what is certain and mark the rest
  [UNCERTAIN: <reason>] instead of guessing.

SOURCE PARAGRAPH [ID]:
[PASTE source text]

Return ONLY a JSON object:
{"id": "[ID]", "translation": "<translation>", "uncertain": ["<notes or empty>"],
 "rationale": "<one sentence: which glossary terms were applied and any
 relation/negation decision worth recording>"}

---

# Batching rule

Translate paragraphs in source order, in batches of at most 5 paragraphs
per model call (fewer for long paragraphs). After each batch, append the
results to work/translation.json immediately (save early; a crash must
not lose finished paragraphs). If a batch fails, retry only that batch.
Budget: the whole case must fit the platform budget (64 model requests,
900 s); a typical paper of ~60 paragraphs needs ~12 translation calls
plus 1 glossary call, well within budget.

# After translation

1. Run the glossary check and the verifier (see SKILL.md §5).
2. Fix every blocking issue, re-run the verifier.
3. Every remaining flag goes on human_confirmation_list.md — never delete
   a flag by editing the report; fix the translation or record the
   human decision in the list.
