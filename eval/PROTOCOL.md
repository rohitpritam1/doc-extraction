# Evaluation protocol

Written 2026-12-13 05:46 IST, after the sets were frozen (see `SHA256SUMS`) and before any baseline rule,
prompt or review-rule was written or tuned.

## Data
- Source: CORD v2 receipts (`naver-clova-ix/cord-v2` on Hugging Face), licence CC BY 4.0.
- **Test set**: all 100 documents of the official test split, in dataset order. Never used for tuning.
- **Dev set**: 30 documents sampled with `random.Random(20261213)` from the 100-document validation split. All prompt and rule tuning uses only this set.
- The model and the baseline see **text only**. The text is rebuilt from the dataset's own word annotations (words grouped by line, lines top to bottom). No field labels are included. This tests extraction, not OCR.
- Disclosure: before freezing, I looked at the field-presence counts of the test split ground truth and printed two test receipts to design the field list and the text builder. No rule or prompt was written against them.

## Fields scored
`total`, `subtotal`, `tax`, `cash_paid`, `change` (each an amount or null) and `items` (the multiset of line prices on the receipt).
A field is correct when the normalised prediction equals the normalised ground truth. A field that is absent in the ground truth is expected to be null, and predicting a value there is wrong.
Amounts are normalised by `docext/norm.py` (currency symbols and thousands separators removed, trailing 1-2 digit group read as decimals). `items` is correct when the sorted lists of line prices are equal.
A document is "all correct" when every one of the six fields is correct.

## Systems
- (a) Baseline: regular expressions and line heuristics, as a developer would write in a day.
- (b) Claude Sonnet, text to JSON against a fixed schema.
- (c) Claude Haiku, same prompt.
Invalid JSON or schema violation after one retry counts as every field wrong for that document and is reported as the invalid-JSON rate.

## Metrics
Per-field accuracy, all-fields-correct rate, invalid-JSON rate, API-equivalent cost per 1,000 documents, mean latency per document. 95% Wilson intervals on every rate. Costs come from the Claude Code CLI report (API list-price equivalent). Cap for the whole project: USD 4.

## Review rule (decided now, tuned on dev only)
A document is **auto-approved** only if all of these hold, otherwise it goes to a person:
1. The output is valid JSON that passes the schema.
2. `total` is present.
3. Every applicable cross-check passes, and at least one cross-check is applicable:
   - cash check: if `cash_paid` and `change` are both present, `cash_paid - change` equals `total`.
   - items check: if there are items, their sum must match as described below.
   - totals check: if `subtotal` and `tax` are both present, `subtotal + tax` equals `total`.
   The items check passes if the item sum equals `subtotal`, or equals `total`, or plus `tax` equals `total`.
Amounts are compared to within 0.5 currency units.
The headline business number is the **straight-through rate** (share of documents auto-approved) and the **all-fields-correct rate of the auto-approved documents**, on the test set.
The same rule is applied to the baseline for a fair comparison.
Reported alongside as a trade-off curve: the rule above ("strict"), a lenient version (unverifiable documents are approved), and the model's own 0-100 self-reported confidence at several thresholds. Only the strict rule is the headline, chosen here before seeing any results. If dev shows it is unusable I will change it on dev and write the change in `docs/DECISIONS.md`.

## Runs
Every run is written to `results/` with a timestamp and is never overwritten. Model responses are cached on disk.

## Note added 2026-12-14 (after the runs; the text above is unchanged)
- This file carries its own timestamp. The public git history starts at publication, so the run timestamps in `results/`, not commits, show that it came first.
- In practice the baseline was edited twice against dev. For the LLM prompt only one dev run was valid (`dev_prompt_v3_sysfile`), and the test run followed about three minutes later.
- No accuracy bar was set here. The README now states an assumed one and labels it as an assumption.
- The model-confidence rows were listed above as a reported trade-off, but no threshold was fixed. The 90 cut-off was chosen after seeing test results.
