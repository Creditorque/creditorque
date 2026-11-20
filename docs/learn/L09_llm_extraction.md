# L09 — LLM extraction you can audit

Version 0.5 · Used by: p4, p3 · Design: [05 §5](../design/05_p4_knowledge_layer.md) · Skill: `llm-extract`

## 1. The question

A language model reads a filing and returns "net leverage 3.8x, target below 3x by 2020". How do
you know that is what the filing says, that it was knowable on that date, and how often the model
gets it wrong?

## 2. Intuition first

Treat the model as a fast junior analyst whose notes you cannot trust until checked. You would
ask a junior three things: *show me where it says that* (a quote you can find in the document),
*fill in this form, not an essay* (a fixed schema), and *how often are your notes right?* (check
a sample by hand and count). An extraction pipeline asks the model the same three things,
mechanically, on every item.

There is a fourth problem a junior does not have: the model has read the future. It may "know"
that a company later defaulted, and that knowledge can leak into what it extracts from a 2019
filing. A quote requirement limits this, because the quote must exist in the 2019 text; hiding
names and dates (masking) tests whether what remains still depends on memory.

```mermaid
flowchart TD
    S["Section text<br/>(from a filing with a known acceptance time)"] --> L["LLM call<br/>fixed schema, quote required"]
    L --> V{"JSON valid<br/>against schema?"}
    V -->|no, after one retry| F["Record failure, count it"]
    V -->|yes| Q{"Quote found<br/>in the section?"}
    Q -->|no| D["Drop item, count it<br/>(hallucination rate)"]
    Q -->|yes| K["Keep: fact + span +<br/>recorded_at = acceptance time"]
    K --> H["Hand-check a sample<br/>precision with an interval"]
```

## 3. Precise version

- **Schema-constrained output.** Each call returns JSON validated against a JSON Schema. Items
  that fail validation after one retry are recorded with `ok = false`, never filled with defaults.
- **Source span.** Each item carries `quote`, at most 25 words copied verbatim. Verification:
  normalise both quote and section text (collapse whitespace, unify curly quotes and dashes,
  lower-case), then require an exact substring match. The match position gives
  `char_start, char_end` in the section; adding the section offset gives the position in the
  document. Items whose quote is not found are dropped and counted.
- **Rates reported** (each with its denominator):
  `schema failure rate = failed calls / calls`;
  `quote failure rate = dropped items / items returned`;
  `precision = items judged correct / items hand-checked`, where *correct* means the value, unit
  and period match the quoted text.
- **Interval for precision.** With `k` correct of `n` checked, report the Wilson 95 % interval
  `(p + z²/2n ± z·√(p(1−p)/n + z²/4n²)) / (1 + z²/n)`, `p = k/n`, `z = 1.96`. It behaves sensibly
  at `k = n`, where the plain normal interval collapses to zero width.
- **Cache key** = sha256 of (task, template version, model, rendered prompt, schema). Same key,
  no new call: a rerun is reproducible and free; a template change invalidates only its task.
- **Point in time.** A fact inherits `recorded_at` = the source document's acceptance time. The
  model's knowledge is not point in time; the quote check bounds what it can add, and the masked
  rerun measures what memory still contributes.

## 4. Worked example

A 10-K section yields 40 items. 3 quotes cannot be found in the text: quote failure rate
3 / 40 = 7.5 %, those 3 are dropped. Of the 37 kept, 30 are hand-checked; 28 are right.

| Measure | Value |
|---|---|
| Precision | 28 / 30 = 0.933 |
| Wilson 95 % interval | 0.787 to 0.982 |
| If all 30 were right | 1.000, interval 0.886 to 1.000 |

The interval is the honest summary: 30 checks cannot distinguish 80 % from 98 % precision. A claim
like "the extractor is 95 % accurate" needs roughly 10 times more labels.

A quote that differs only in line breaks (`"$1.2 billion of\nsenior notes"` versus
`"$1.2 billion of senior notes"`) passes after normalisation. A paraphrase ("senior notes of
$1.2bn") fails, by design: the check proves the words are there, not that the model understood them.

## 5. In this repository

- `common/llm.py`: the only place that calls `claude -p` (schema, cache, one retry, ledger of calls).
- `p4_knowledge_layer/extract.py`: per-section prompts, quote verification, item counts.
- `p4_knowledge_layer/prompts/`: schemas and templates, each with a version string.
- `reports/p4/`: the pilot and accuracy tables with sample sizes.

## 6. Common mistakes

- Trusting a fluent answer because it has numbers in it. Fluency is not evidence; the quote is.
- Verifying that a quote exists but not that it supports the value (the quote says "$1.2 billion",
  the value is 12,000). Quote verification measures hallucination; only hand-checking measures precision.
- Fixing the prompt until the pilot looks good, then reporting the pilot's accuracy. The tuned
  pilot is the training set; precision must be measured on items the prompt was not tuned on.
- Reporting precision without `n`. "100 % correct" on 8 items is a Wilson interval of 0.68 to 1.
- Forgetting that a rerun with a new template version is a new extraction: cache old and new
  separately and say which one a table describes.

## 7. Check yourself

<details><summary>1. Quote verification passes on 100 % of items. Is the extractor accurate?</summary>

Not necessarily. Every quote exists, but the extracted value, unit or period can still be wrong
(billions read as millions, a 2017 figure tagged 2018). Only hand-checking measures that.
</details>

<details><summary>2. Why lower-case and collapse whitespace before matching, but not allow fuzzy matching?</summary>

Line breaks, spacing and quote characters change when HTML becomes text; they carry no meaning.
A fuzzy match would also accept a quote with a changed number ("3.8x" vs "3.9x"), which is the
error the check exists to catch.
</details>

<details><summary>3. The masked rerun finds fewer alerts than the unmasked one. What does that suggest?</summary>

Some alerts depended on the model recognising the company or the period, that is, on memory of
what happened later. Those alerts are not evidence that the text alone gave a warning.
</details>

## 8. What building it taught me

**1. The quote check almost never fails; that does not make the extractor right.** Across three
template versions on the pilot, 1 of 393 returned quotes was not in the text. The errors that
mattered had valid quotes: a nine-month amount labelled "next 12 months", operating cash flow
labelled free cash flow, a dividend payment typed as a dividend change. Section 6's first point,
seen in practice.

**2. Every prompt fix can break something else.** v2 added "month only → last day of the
month"; the model then rewrote three exact dates ("November 20" became November 30). Each rule in
the prompt is a hope; each rule that can be checked mechanically (value inside the quote, stated
day equals extracted date) should be, in code, on every item.

**3. My own quick checks were wrong twice.** A substring test said every value was inside its
quote; it was matching "3" inside "31". And I marked a debt figure wrong that was right, because
the table's columns run prior year → current year. Labels are measurements with their own error
rate: check column headers, and have the precision sample labelled by someone who did not tune
the prompt.

**4. Cost was a third of the estimate.** 5.8 s and about $0.036 per section at list price;
the design had assumed 20 s. The input is almost all section text, so the 60,000
character cap matters more than the schema size.

**5. At scale, the checker was the first thing to fail.** On 30 issuers the value-in-quote check
flagged 259 of 3,933 items; most were right, written in whole dollars ("$750,000,000") that the
check did not convert. After the fix: 71 of 4,143, mostly face value versus carrying value. The
quote failure rate rose from 0 of 136 on the pilot to 81 of 4,224 (1.9 %) on documents the
prompt was not tuned on, which is the honest number.

**6. With no person to label, two labellers that disagree are worth more than one that is
sure.** Two LLM agents labelled 120 items independently and agreed on 90 % of rows. Scoring only
agreed rows gives 0.939 (Wilson 0.873 to 0.972); counting all 22 unclear rows as wrong gives
0.767. The truth is somewhere in between, and the gap is the price of not having a person.
The errors they agreed on are of the kind no quote check finds: whose debt it is, what a ratio
is called, a flag set without support.

**7. Masking is a claim; test it before relying on it.** Replacing names, tickers and
subsidiary abbreviations and shifting every year by 12 left the alerts unchanged, which looked
like the answer. A one-call probe ("which company is this?") then named both issuers with high
confidence: executives' names, the address, products and acquisitions were still in the text.
Without the probe, "alerts survive masking" would have been reported as "alerts are text-borne".
Run the probe first, and widen the masking until it fails, before paying for extraction.

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261120 | First version, written before building p4 |
| 0.2 | 20261120 | Section 8 from the extraction pilot (templates v1–v3) |
| 0.3 | 20261120 | Section 8 point 5 from the 30-issuer run |
| 0.4 | 20261120 | Section 8 point 6 from the agent-labelled precision sample |
| 0.5 | 20261120 | Section 8 point 7 from the masked replay |

## References

- Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference.
  *Journal of the American Statistical Association*.
- Sarkar, S. and Vafa, K. (2024). Lookahead Bias in Pretrained Language Models. Working paper.
