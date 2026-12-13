# Decisions

- **CORD v2 over SROIE.** CORD has clean, structured labels under CC BY 4.0, and it has line items, which makes a "do the numbers add up" review rule possible. SROIE (company, date, address, total) has no line items and a less clear licence. The cost: no dates or vendor names are scored.
- **Text, not images.** The dataset's word annotations give clean text, so the project tests extraction and not OCR. The CLI backend is text-only. This is the biggest gap against real invoices and is stated in the README.
- **Test set frozen first.** The official 100-document test split is untouched. Dev is a seeded 30 from validation. The protocol, with checksums, was written before any rule or prompt. I admit in the protocol that I looked at two test receipts and field counts to design the field list.
- **Business metric over model metric.** The headline is straight-through rate at a stated accuracy, not field accuracy alone, because that is what changes a finance team's workload.
- **Review rule fixed in advance, and it turned out weak.** The arithmetic rule caught 2 of 14 wrong Sonnet documents. I kept it as the headline anyway and reported the model-confidence rule separately as post-hoc, rather than swapping the headline after seeing test.
- **Baseline stopped after two versions (v1, v2).** A baseline tuned for many rounds on dev would be a straw man in reverse. One round of edits, then stop.
- **Haiku vs Sonnet reported as a cost question.** The accuracy gap is inside the noise at n=100, so the honest answer is "start with the cheap model".
- **Not done**: images and OCR, fine-tuning, vendor or date fields, multi-page documents, a review UI, calibrating the confidence score, a cascade (Haiku first, Sonnet for low confidence).
- **At 100x scale**: batch API and prompt caching for cost, a stratified weekly human sample for accuracy tracking, per-vendor layout drift alerts, and a confidence threshold calibrated on thousands of the company's own labelled documents.
