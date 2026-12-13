# Can we stop typing invoices by hand?

**Personal demonstration project.** Claude reads a receipt and gets all six checked fields right on 86 of 100 test receipts, against 45 of 100 for a rules-based script. A simple review rule sends the doubtful receipts to a person.

## The decision

An accounts team types totals, tax and line items from receipts and invoices into a system. Someone has to decide: can software do the typing, how often will it be wrong, and which documents must still go to a person? The business number here is the **straight-through rate**: the share of documents that can be approved with no human, and how accurate those approved documents are.

## Data

- CORD v2, a public set of shop receipts with labelled fields (Hugging Face `naver-clova-ix/cord-v2`, licence CC BY 4.0). Mostly Indonesian receipts, amounts in rupiah.
- **Test set**: the 100 documents of the official test split. **Dev set**: 30 documents sampled with a fixed seed from the validation split, used for all prompt and rule tuning. Both are frozen in `eval/` (checksums in `eval/SHA256SUMS`). `eval/PROTOCOL.md` was written before any rule or prompt.
- The systems see **text only**. The text is rebuilt from the dataset's own word annotations (line by line, no field labels). This tests extraction, not OCR. It is also easier than real OCR text, because only words the annotators marked as relevant are in it (shop names and headers are missing).
- Fields scored: `total`, `subtotal`, `tax`, `cash_paid`, `change` and `items` (the list of line prices). A field absent from the labels must come back null.

## Approach

- **Baseline**: regular expressions and "last number on the line" rules, the kind a developer writes in a day. One round of edits after reading dev failures (47% on dev, up from 37%), then stopped.
- **LLM**: Claude Sonnet and Claude Haiku, same prompt, asked for one JSON object. The reply is checked against a JSON schema and amounts are normalised (thousands separators, currency marks, `5.455` read as 5,455) before scoring. One retry if the reply is not valid.
- **Review rule** (fixed in the protocol before any result): approve a receipt only if the output is valid, a total is present, every cross-check that applies passes, and at least one applies. The cross-checks are: cash minus change equals total, line items add up to the subtotal or total, subtotal plus tax equals total.
- Why not an AI judge or a bigger pipeline: the labels are numbers, so plain exact match is the fairest score.

## Results (100 test receipts, 95% Wilson intervals in brackets)

Produced by `results/20261213-055729_test_final`, run through the Claude Code CLI. Cost is the API-list-price equivalent the CLI reports.

| System | total | subtotal | tax | cash paid | change | line items | **all fields** | invalid JSON | $ per 1,000 docs | seconds per doc |
|---|---|---|---|---|---|---|---|---|---|---|
| Rules baseline | 81% | 88% | 91% | 84% | 94% | 55% | **45%** (36-55) | 0% | 0.00 | 0.0 |
| Claude Haiku | 95% | 95% | 99% | 97% | 98% | 95% | **84%** (76-90) | 0% | 0.38 | 5.7 |
| Claude Sonnet | 95% | 95% | 100% | 98% | 99% | 96% | **86%** (78-91) | 0% | 4.80 | 4.7 |

Sonnet and Haiku are not distinguishable on 100 documents (the intervals overlap almost completely), and Haiku costs about one thirteenth as much. Full intervals for every cell are in `results/20261213-055729_test_final/report.md`. Seconds per doc include roughly 3 seconds of CLI start-up, so they overstate what a direct API call would take.

### Review rule: straight-through rate against accuracy

| System | Rule | Auto-approved | All fields correct among the approved | Wrong docs held back | Wrong docs let through |
|---|---|---|---|---|---|
| Rules baseline | strict (headline) | 48% | 79% (66-88) | 45 of 55 | 10 |
| Claude Haiku | strict (headline) | 75% | 84% (74-91) | 4 of 16 | 12 |
| Claude Sonnet | strict (headline) | 79% | 85% (75-91) | 2 of 14 | 12 |
| Claude Sonnet | model confidence >= 90 (not in protocol) | 79% | 94% (86-97) | 9 of 14 | 5 |
| Claude Sonnet | strict and confidence >= 90 (not in protocol) | 64% | 92% (83-97) | 9 of 14 | 5 |

The "lenient" variant in the protocol (approve even when nothing can be cross-checked) gives the same numbers as strict, because nearly every receipt has at least one check that applies.

**What this says.** The arithmetic rule held back only 2 of Sonnet's 14 wrong documents. It barely improves accuracy over no review (86% to 85%). It is useful on the rules baseline, where the arithmetic often exposes the mistake. The model's own confidence score did better: approving only confidence 90 or above gives 79% straight-through at 94% accuracy. Those two confidence rows were added after seeing test results. They are an illustration, not a protocol result, and the confidence threshold would have to be checked on fresh data before anyone relied on it. On dev, a similar combined rule looked perfect (17 of 17), and it did not hold on test.

![Per-field accuracy](docs/field_accuracy.png)
![Cost against accuracy](docs/cost_vs_accuracy.png)
![Straight-through trade-off](docs/straight_through.png)

## Where the remaining "errors" come from

I read the 12 Sonnet documents that were wrong and still auto-approved. None is clearly a reading mistake. In 11 the labels omit something that is printed (a total, a subtotal, a cash line) or include a zero-price line the model skipped. The twelfth is a line where the model multiplied 2 x 4.000 and the labels did not. So 86% understates the model, and arithmetic checks cannot see label conventions. This was my own reading, not a computed result.

## What I would do in production

- **Routing**: auto-approve on confidence and cross-checks together, route the rest to a review screen that shows the extracted fields beside the document. Measure the real threshold on a few hundred of the company's own documents first.
- **Monitoring**: sample 2-5% of auto-approved documents each week for a person to check. Track straight-through rate, sampled accuracy, invalid JSON rate and cost per document. Alert when the sampled accuracy drops.
- **Cost**: at the Haiku price here, 100,000 receipts cost about 38 dollars. Sonnet is about 480. Use Haiku first and send only low-confidence documents to Sonnet (not tested here).
- **Failure modes**: new layouts, other currencies and number formats, scanned images where OCR is the weak point, and fields the labels never covered.
- **Owners**: finance owns the review queue and the accuracy bar, data science owns prompts and the weekly sample, engineering owns the integration.

## Honest limits

- Text only. Real invoices arrive as images or PDFs, and OCR errors would lower every number here.
- One dataset, mostly Indonesian food-shop receipts, short documents. No dates, vendor names or addresses are scored because this dataset has no such labels. Other layouts, languages and long multi-page invoices are untested.
- 100 test documents give wide intervals (about plus or minus 8 points). The Sonnet-Haiku gap is inside that.
- The labels have their own conventions and some gaps (see above).
- The review rule was set before results but only the dev set informed the prompt. The confidence rows were chosen after seeing test.
- Cost and latency come from the Claude Code CLI, not the API. Latency includes CLI start-up.
- About 0.77 dollars of the total spend went on two dev runs that were invalid because a multi-line system prompt was mangled on the Windows command line (every reply ignored the schema). They are kept in `results/` (`*_prompt_v1`, `*_prompt_v2`, all-zero scores) and the bug is fixed in `docext/llm.py`.

## How to run

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
python -m docext.fetch                                   # download CORD v2 test + validation text and labels
python -m docext.prepare                                 # freeze eval/test.jsonl and eval/dev.jsonl (already committed)
python -m docext.run --backend claude-cli --split test   # baseline + Sonnet + Haiku, writes results/<timestamp>_test/
python -m docext.report                                  # charts in docs/, tables in the run folder
python -m pytest tests
```

- `--backend api` (or `LLM_BACKEND=api`) uses the Anthropic SDK with `ANTHROPIC_API_KEY`. The api-backend price table in `docext/llm.py` should be checked against current pricing.
- `--backend claude-cli` uses a signed-in Claude Code CLI, no key needed. This produced all numbers here.
- Responses are cached in `data/cache/`, so reruns are free. A spend cap (USD 4 by default, `DOCEXT_CAP_USD`) is enforced from `results/ledger.jsonl`.
- Runtime for the test run: about 5 minutes. Cost: 0.48 dollars for Sonnet and 0.04 for Haiku on the 100 test documents. Total project spend is in `results/ledger.jsonl` and was under the 4 dollar cap, including dev runs and the invalid ones.
- `wilson()` in `docext/score.py` is copied from the sibling `llm-eval-kit` project (no dependency on it).
