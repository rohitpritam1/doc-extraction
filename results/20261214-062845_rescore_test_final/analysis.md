Re-score of `20261213-055729_test_final` (test) and `20261213-055433_dev_prompt_v3_sysfile` (dev). No model calls.

Models in the response cache: {'claude-sonnet-5-5': 129, 'claude-haiku-5-5': 129}

| Split | Model | Rule | Approved | All fields right among approved | Wrong let through | Wrong held back |
|---|---|---|---|---|---|---|
| test | sonnet | confidence >= 70 | 97 of 100 | 85 of 97 (88% (80-93)) | 12 | 2 of 14 |
| test | sonnet | confidence >= 80 | 93 of 100 | 83 of 93 (89% (81-94)) | 10 | 4 of 14 |
| test | sonnet | confidence >= 85 | 87 of 100 | 79 of 87 (91% (83-95)) | 8 | 6 of 14 |
| test | sonnet | confidence >= 90 | 79 of 100 | 74 of 79 (94% (86-97)) | 5 | 9 of 14 |
| test | sonnet | confidence >= 95 | 58 of 100 | 56 of 58 (97% (88-99)) | 2 | 12 of 14 |
| test | sonnet | arithmetic and confidence >= 70 | 78 of 100 | 67 of 78 (86% (76-92)) | 11 | 3 of 14 |
| test | sonnet | arithmetic and confidence >= 80 | 75 of 100 | 65 of 75 (87% (77-93)) | 10 | 4 of 14 |
| test | sonnet | arithmetic and confidence >= 85 | 70 of 100 | 62 of 70 (89% (79-94)) | 8 | 6 of 14 |
| test | sonnet | arithmetic and confidence >= 90 | 64 of 100 | 59 of 64 (92% (83-97)) | 5 | 9 of 14 |
| test | sonnet | arithmetic and confidence >= 95 | 49 of 100 | 47 of 49 (96% (86-99)) | 2 | 12 of 14 |
| test | haiku | confidence >= 70 | 91 of 100 | 80 of 91 (88% (80-93)) | 11 | 5 of 16 |
| test | haiku | confidence >= 80 | 85 of 100 | 76 of 85 (89% (81-94)) | 9 | 7 of 16 |
| test | haiku | confidence >= 85 | 76 of 100 | 68 of 76 (89% (81-95)) | 8 | 8 of 16 |
| test | haiku | confidence >= 90 | 47 of 100 | 42 of 47 (89% (77-95)) | 5 | 11 of 16 |
| test | haiku | confidence >= 95 | 13 of 100 | 12 of 13 (92% (67-99)) | 1 | 15 of 16 |
| test | haiku | arithmetic and confidence >= 70 | 72 of 100 | 63 of 72 (88% (78-93)) | 9 | 7 of 16 |
| test | haiku | arithmetic and confidence >= 80 | 69 of 100 | 60 of 69 (87% (77-93)) | 9 | 7 of 16 |
| test | haiku | arithmetic and confidence >= 85 | 62 of 100 | 54 of 62 (87% (77-93)) | 8 | 8 of 16 |
| test | haiku | arithmetic and confidence >= 90 | 39 of 100 | 34 of 39 (87% (73-94)) | 5 | 11 of 16 |
| test | haiku | arithmetic and confidence >= 95 | 12 of 100 | 11 of 12 (92% (65-99)) | 1 | 15 of 16 |
| dev | sonnet | confidence >= 70 | 29 of 30 | 27 of 29 (93% (78-98)) | 2 | 0 of 2 |
| dev | sonnet | confidence >= 80 | 25 of 30 | 24 of 25 (96% (80-99)) | 1 | 1 of 2 |
| dev | sonnet | confidence >= 85 | 22 of 30 | 21 of 22 (95% (78-99)) | 1 | 1 of 2 |
| dev | sonnet | confidence >= 90 | 21 of 30 | 20 of 21 (95% (77-99)) | 1 | 1 of 2 |
| dev | sonnet | confidence >= 95 | 17 of 30 | 16 of 17 (94% (73-99)) | 1 | 1 of 2 |
| dev | sonnet | arithmetic and confidence >= 70 | 21 of 30 | 20 of 21 (95% (77-99)) | 1 | 1 of 2 |
| dev | sonnet | arithmetic and confidence >= 80 | 17 of 30 | 17 of 17 (100% (82-100)) | 0 | 2 of 2 |
| dev | sonnet | arithmetic and confidence >= 85 | 15 of 30 | 15 of 15 (100% (80-100)) | 0 | 2 of 2 |
| dev | sonnet | arithmetic and confidence >= 90 | 14 of 30 | 14 of 14 (100% (78-100)) | 0 | 2 of 2 |
| dev | sonnet | arithmetic and confidence >= 95 | 12 of 30 | 12 of 12 (100% (76-100)) | 0 | 2 of 2 |
| dev | haiku | confidence >= 70 | 29 of 30 | 26 of 29 (90% (74-96)) | 3 | 0 of 3 |
| dev | haiku | confidence >= 80 | 24 of 30 | 23 of 24 (96% (80-99)) | 1 | 2 of 3 |
| dev | haiku | confidence >= 85 | 22 of 30 | 21 of 22 (95% (78-99)) | 1 | 2 of 3 |
| dev | haiku | confidence >= 90 | 14 of 30 | 14 of 14 (100% (78-100)) | 0 | 3 of 3 |
| dev | haiku | confidence >= 95 | 5 of 30 | 5 of 5 (100% (57-100)) | 0 | 3 of 3 |
| dev | haiku | arithmetic and confidence >= 70 | 21 of 30 | 19 of 21 (90% (71-97)) | 2 | 1 of 3 |
| dev | haiku | arithmetic and confidence >= 80 | 16 of 30 | 16 of 16 (100% (81-100)) | 0 | 3 of 3 |
| dev | haiku | arithmetic and confidence >= 85 | 14 of 30 | 14 of 14 (100% (78-100)) | 0 | 3 of 3 |
| dev | haiku | arithmetic and confidence >= 90 | 10 of 30 | 10 of 10 (100% (72-100)) | 0 | 3 of 3 |
| dev | haiku | arithmetic and confidence >= 95 | 3 of 30 | 3 of 3 (100% (44-100)) | 0 | 3 of 3 |

Paired Sonnet vs Haiku, all six fields, 100 test documents: both right 82, only Sonnet right 4, only Haiku right 2, neither 12. Exact McNemar p = 0.69.

Accuracy bar (assumption): 98% of approved documents fully right, at least 10 approved.

| Model | Confidence >= | Approved | Accuracy | Meets bar |
|---|---|---|---|---|
| sonnet | 70 | 97 | 88% | False |
| sonnet | 80 | 93 | 89% | False |
| sonnet | 85 | 87 | 91% | False |
| sonnet | 90 | 79 | 94% | False |
| sonnet | 95 | 58 | 97% | False |
| sonnet | 98 | 11 | 91% | False |
| sonnet | 99 | 3 | 67% | False |
| sonnet | 100 | 0 | n/a | False |
| haiku | 70 | 91 | 88% | False |
| haiku | 80 | 85 | 89% | False |
| haiku | 85 | 76 | 89% | False |
| haiku | 90 | 47 | 89% | False |
| haiku | 95 | 13 | 92% | False |
| haiku | 98 | 0 | n/a | False |
| haiku | 99 | 0 | n/a | False |
| haiku | 100 | 0 | n/a | False |

Review queue cost per 1,000 documents. ASSUMPTIONS: 1 minute to review a flagged document, 2 minutes to type one by hand, $20 per hour.

| Rule | Auto-approved | Accuracy | Wrong docs let through per 1,000 | Docs to review | Review minutes | Review USD | Model USD | Model plus review USD |
|---|---|---|---|---|---|---|---|---|
| Sonnet, arithmetic rule | 79% | 85% | 120 | 210 | 210 | 70.00 | 4.80 | 74.80 |
| Sonnet, confidence >= 90 | 79% | 94% | 50 | 210 | 210 | 70.00 | 4.80 | 74.80 |
| Sonnet, confidence >= 95 | 58% | 97% | 20 | 420 | 420 | 140.00 | 4.80 | 144.80 |
| Haiku, arithmetic rule | 75% | 84% | 120 | 250 | 250 | 83.33 | 0.38 | 83.71 |
| Haiku, confidence >= 90 | 47% | 89% | 50 | 530 | 530 | 176.67 | 0.38 | 177.04 |
| Haiku, confidence >= 85 (similar approval rate to Sonnet at 90) | 76% | 89% | 80 | 240 | 240 | 80.00 | 0.38 | 80.38 |
| Haiku, confidence >= 80 | 85% | 89% | 90 | 150 | 150 | 50.00 | 0.38 | 50.38 |

The two models report confidence on different scales (Sonnet clusters at 97, Haiku at 85 and 92), so one raw cut-off is not a like-for-like comparison. The Haiku rows at 85 and 80 give a comparison at a similar approval rate. Review minutes are priced, but errors that reach the books are not, so this table cannot settle the model choice alone.

Typing all 1,000 by hand: 2000 minutes, 666.67 USD.
