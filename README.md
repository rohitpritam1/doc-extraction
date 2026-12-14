# Can we stop typing invoices by hand?

**Personal demonstration project.** Claude reads a receipt and gets all six checked fields right on 86 of 100 test receipts, against 45 of 100 for a rules-based script. A review rule fixed in advance (arithmetic cross-checks) caught only 2 of Sonnet's 14 wrong receipts. The model's own confidence did far better (5 wrong receipts approved out of 79), but that was found after seeing the test results and needs checking on fresh data. At the 98% accuracy bar assumed below, nothing tested is ready to approve without a person.

This test uses receipts, not invoices. See the limits.

## The decision

An accounts team types totals, tax and line items from receipts and invoices into a system. Someone has to decide: can software do the typing, how often will it be wrong, and which documents must still go to a person? The business number here is the **straight-through rate**: the share of documents that can be approved with no human, and how accurate those approved documents are.

## Recommendation

- **Decision**: do not let this approve documents on its own yet. Pilot it with a person checking the doubtful ones: Sonnet, routed on its own confidence (score 90 or above skips review). On the 100 test receipts that skips review for 79% of documents at 94% fully right.
- **Accuracy bar (an assumption, not a result)**: straight-through processing needs at least 98% of approved documents fully right. No rule tested reaches it. The nearest is confidence 95 or above: 58 receipts approved, 97% fully right (`results/20261214-062845_rescore_test_final/analysis.md`).
- **Cost (assumptions: 1 minute to review a flagged document, 2 minutes to type one by hand, $20 an hour)**: per 1,000 documents, Sonnet at confidence 90 costs $4.80 for the model plus 210 review minutes ($70.00), $74.80 in all. Typing all 1,000 by hand is 2,000 minutes ($666.67). Haiku costs $0.38. The two models report confidence on different scales (Sonnet clusters at 97, Haiku at 85 and 92), so the same cut of 90 clears only 47% of Haiku ($177.04 in all) and is not a fair comparison. At a similar approval rate (Haiku at 85 or above: 76% approved, 89% right, 8 wrong per 100) Haiku is $80.38 against $74.80 for Sonnet, a gap of about $6. At 80 or above Haiku is $50.38 with 9 wrong per 100. The cost table prices review minutes but not wrong documents that reach the books, so it cannot settle the model choice alone. 50 wrong documents per 1,000 still reach the books at Sonnet confidence 90 (the confidence 90 cut was chosen after seeing test results).
- **Revisit if**: finance sets a different accuracy bar or review time, the documents are scanned images (re-run with OCR text), or a few hundred labelled documents of your own give a different confidence curve.

## Data

- CORD v2, a public set of shop receipts with labelled fields (Hugging Face `naver-clova-ix/cord-v2`, licence CC BY 4.0). Mostly Indonesian receipts, amounts in rupiah.
- **Test set**: the 100 documents of the official test split. **Dev set**: 30 documents sampled with a fixed seed from the validation split. The baseline rules were edited against it (two versions). For the LLM prompt, only one dev run produced valid output (`dev_prompt_v3_sysfile`) and the test run followed about three minutes later, so the prompt was not tuned on dev in any real sense. Both sets are frozen in `eval/` (checksums in `eval/SHA256SUMS`). `eval/PROTOCOL.md` carries its own timestamp (2026-12-13 05:46 IST), earlier than the first run (05:46:27) and the test run (05:57). The public git history starts at publication, so the order can be checked from those timestamps, not from commits.
- The systems see **text only**. The text is rebuilt from the dataset's own word annotations (line by line, no field labels). This tests extraction, not OCR. It is also easier than real OCR text, because only words the annotators marked as relevant are in it (shop names and headers are missing).
- Fields scored: `total`, `subtotal`, `tax`, `cash_paid`, `change` and `items` (the list of line prices). A field absent from the labels must come back null.

## Approach

- **Baseline**: regular expressions and "last number on the line" rules, the kind a developer writes in a day. One round of edits after reading dev failures (47% on dev, up from 37%), then stopped.
- **LLM**: Claude Sonnet and Claude Haiku (`claude-sonnet-5-5` and `claude-haiku-5-5`, as recorded in the response cache), same prompt, asked for one JSON object. The reply is checked against a JSON schema and amounts are normalised (thousands separators, currency marks, `5.455` read as 5,455) before scoring. One retry if the reply is not valid.
- **Review rule** (fixed in the protocol before any result): approve a receipt only if the output is valid, a total is present, every cross-check that applies passes, and at least one applies. The cross-checks are: cash minus change equals total, line items add up to the subtotal or total, subtotal plus tax equals total.
- Why not an AI judge or a bigger pipeline: the labels are numbers, so plain exact match is the fairest score.

## Results (100 test receipts, 95% Wilson intervals in brackets)

Produced by `results/20261213-055729_test_final`, run through the Claude Code CLI. Cost is the API-list-price equivalent the CLI reports.

| System | total | subtotal | tax | cash paid | change | line items | **all fields** | invalid JSON | $ per 1,000 docs | seconds per doc |
|---|---|---|---|---|---|---|---|---|---|---|
| Rules baseline | 81% | 88% | 91% | 84% | 94% | 55% | **45%** (36-55) | 0% | 0.00 | 0.0 |
| Claude Haiku | 95% | 95% | 99% | 97% | 98% | 95% | **84%** (76-90) | 0% | 0.38 | 5.7 |
| Claude Sonnet | 95% | 95% | 100% | 98% | 99% | 96% | **86%** (78-91) | 0% | 4.80 | 4.7 |

Sonnet and Haiku are not distinguishable on all-fields accuracy. Both models saw the same 100 documents, so the right test is paired: 82 documents right for both, 4 only Sonnet got right, 2 only Haiku got right, 12 neither (exact McNemar p = 0.69). Haiku costs about one thirteenth as much per document. That is not the whole cost story: see the confidence rows below and the Recommendation. Full intervals for every cell are in `results/20261213-055729_test_final/report.md`. Seconds per doc include roughly 3 seconds of CLI start-up, so they overstate what a direct API call would take.

### Review rule: straight-through rate against accuracy

| System | Rule | Auto-approved | All fields correct among the approved | Wrong docs held back | Wrong docs let through |
|---|---|---|---|---|---|
| Rules baseline | strict (headline) | 48% | 79% (66-88) | 45 of 55 | 10 |
| Claude Haiku | strict (headline) | 75% | 84% (74-91) | 4 of 16 | 12 |
| Claude Sonnet | strict (headline) | 79% | 85% (75-91) | 2 of 14 | 12 |
| Claude Haiku | model confidence >= 90 (rule chosen after seeing test) | 47% | 89% (77-95) | 11 of 16 | 5 |
| Claude Haiku | strict and confidence >= 90 (rule chosen after seeing test) | 39% | 87% (73-94) | 11 of 16 | 5 |
| Claude Sonnet | model confidence >= 90 (rule chosen after seeing test) | 79% | 94% (86-97) | 9 of 14 | 5 |
| Claude Sonnet | strict and confidence >= 90 (rule chosen after seeing test) | 64% | 92% (83-97) | 9 of 14 | 5 |

The "lenient" variant in the protocol (approve even when nothing can be cross-checked) gives the same numbers as strict, because nearly every receipt has at least one check that applies.

**What this says.**
- The arithmetic rule I fixed in advance is weak. It held back only 2 of Sonnet's 14 wrong documents and moved accuracy among the approved from 86% (no review) to 85%. It is useful on the rules baseline, where the arithmetic often exposes the mistake.
- Confidence behaves very differently for the two models. Approving Sonnet at confidence 90 or above gives 79% straight-through at 94% accuracy. The same cut on Haiku gives 47% straight-through at 89%. Haiku is less often sure, and its sure answers are only slightly more accurate than all its answers (89% against 84%).
- The protocol did say the model's confidence would be reported at several thresholds. It did not fix a threshold. The 90 cut-off and the combined "strict and confidence" rows were chosen after seeing test results. They illustrate the idea and must be checked on fresh data before anyone relies on them. Every threshold from 70 to 95, for both models, is in `results/20261214-062845_rescore_test_final/analysis.md`.

### The confidence threshold moved from 80 to 90

On dev I looked at the combined rule (arithmetic rule and confidence) at 80: Sonnet approved 17 receipts and all 17 were right. For the test table I used 90 instead, and I should have said so. The reason is that dev cannot tell the two apart (at 90 the combined rule approved 14 of 14, also perfect), and on test the higher cut-off was the more accurate one. That is a choice made after seeing test, so it is post-hoc. Both results on test, Sonnet, arithmetic rule and confidence:

| Confidence cut-off | Approved | All fields right among the approved |
|---|---|---|
| 80 (the dev threshold) | 75% | 87% (65 of 75) |
| 90 (reported above) | 64% | 92% (59 of 64) |

So the "perfect on dev" result did not hold on test at either threshold.

![Per-field accuracy](docs/field_accuracy.png)
![Cost against accuracy](docs/cost_vs_accuracy.png)
![Straight-through trade-off](docs/straight_through.png)

## Where the remaining "errors" come from

I read the 12 Sonnet documents that were wrong and still auto-approved. Most are label conventions: the labels omit something that is printed (a total, a subtotal, a cash line) or include a zero-price line the model skipped. In a few the labels hold a defensible value that the model left empty, and in one the model multiplied 2 x 4.000 although the prompt says never to compute an amount. So 86% probably understates the model somewhat, and arithmetic checks cannot see label conventions. This was my own reading, not a computed result.

## What I would do in production

- **Routing**: auto-approve on confidence (and cross-checks as a second opinion), route the rest to a review screen that shows the extracted fields beside the document. Measure the real threshold on a few hundred of the company's own documents first.
- **Monitoring**: sample 2-5% of auto-approved documents each week for a person to check. Track straight-through rate, sampled accuracy, invalid JSON rate and cost per document. Alert when the sampled accuracy drops.
- **Cost**: at the model prices here, 100,000 receipts cost about 38 dollars with Haiku and about 480 with Sonnet. The review queue costs more than the model (see the Recommendation). A cascade (Haiku first, Sonnet for the rest) was not tested, and Haiku's confidence needs its own cut-off, not Sonnet's, before it is tried.
- **Failure modes**: new layouts, other currencies and number formats, scanned images where OCR is the weak point, and fields the labels never covered.
- **Owners**: finance owns the review queue and the accuracy bar, data science owns prompts and the weekly sample, engineering owns the integration.

## Honest limits

- Text only. Real invoices arrive as images or PDFs, and OCR errors would lower every number here.
- One dataset, mostly Indonesian food-shop receipts, short documents. No dates, vendor names or addresses are scored because this dataset has no such labels. Other layouts, languages and long multi-page invoices are untested.
- 100 test documents give wide intervals (about plus or minus 8 points). The Sonnet-Haiku gap is inside that.
- The labels have their own conventions and some gaps (see above). The title says invoices but the data is receipts.
- The arithmetic review rule was set before results. The confidence cut-off (90) and the combined rows were chosen after seeing test results. The protocol did list confidence at several thresholds as a reported trade-off.
- The prompt tells the model the text is "OCR output" that "may contain noise". The text here is clean annotation text. I left the prompt as it was so the results match the cached responses. It is a mis-description of the task, and probably harmless.
- The cost-benefit lines in the Recommendation use assumed review times and wage. They are not measurements.
- Exact versions of the two models are known only from the response cache, not stored in the first result rows. New runs store `model_used` and the raw reply in each row.
- Cost and latency come from the Claude Code CLI, not the API. Latency includes CLI start-up.
- About 0.77 dollars of the total spend went on two dev runs that were invalid because a multi-line system prompt was mangled on the Windows command line (every reply ignored the schema). They are kept in `results/` (`*_prompt_v1`, `*_prompt_v2`, all-zero scores) and the bug is fixed in `docext/llm.py`.

## How to run

Windows (PowerShell or cmd):

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
python -m docext.fetch                                   # download CORD v2 test + validation, checks SHA-256
python -m docext.prepare                                 # freeze eval/test.jsonl and eval/dev.jsonl (already committed)
python -m docext.run --backend claude-cli --split test   # baseline + Sonnet + Haiku, writes results/<timestamp>_test/
python -m docext.report                                  # charts in docs/, tables in the run folder
python -m docext.analysis                                # confidence thresholds, paired test, review-queue cost
python -m pytest tests
```

macOS and Linux:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m docext.fetch
.venv/bin/python -m docext.prepare
.venv/bin/python -m docext.run --backend claude-cli --split test
.venv/bin/python -m docext.report
.venv/bin/python -m docext.analysis
.venv/bin/python -m pytest tests
```

- Results here were produced with Python 3.11.9 and Claude Code 2.1.346 on Windows. The CLI flags used (`--system-prompt-file`, `--setting-sources`) depend on the CLI version.
- Models: `claude-sonnet-5-5` and `claude-haiku-5-5` (aliases `sonnet` and `haiku` resolved to these in the response cache). Aliases can move, so pin the full ids with `--model` if you re-run later.
- `--backend api` (or `LLM_BACKEND=api`) uses the Anthropic SDK with `ANTHROPIC_API_KEY`. The api-backend price table in `docext/llm.py` should be checked against current pricing.
- `--backend claude-cli` uses a signed-in Claude Code CLI, no key needed. This produced all numbers here. Cost is the API-list-price equivalent it reports.
- Responses are cached in `data/cache/` (not committed), so a re-run with the cache is free. Without it, a re-run makes new paid calls and replies can differ slightly. A spend cap (USD 4 by default, `DOCEXT_CAP_USD`) is enforced from `results/ledger.jsonl`.
- `python -m docext.analysis` needs only the committed result files (the model ids line also reads the cache if present).
- Runtime for the test run: about 5 minutes. Cost: 0.48 dollars for Sonnet and 0.04 for Haiku on the 100 test documents. Total project spend is in `results/ledger.jsonl` and was under the 4 dollar cap, including dev runs and the invalid ones.
- `wilson()` in `docext/score.py` is a plain implementation of the Wilson score interval (no dependency).
