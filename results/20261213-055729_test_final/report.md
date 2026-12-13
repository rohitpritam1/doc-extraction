Run: `20261213-055729_test_final`  backend: claude-cli

| System | total | subtotal | tax | cash_paid | change | items | all fields | invalid JSON | $ / 1,000 docs | s / doc |
|---|---|---|---|---|---|---|---|---|---|---|
| Rules baseline | 81% (72-87) | 88% (80-93) | 91% (84-95) | 84% (76-90) | 94% (88-97) | 55% (45-64) | 45% (36-55) | 0% (0-4) | 0.00 | 0.0 |
| Claude Haiku | 95% (89-98) | 95% (89-98) | 99% (95-100) | 97% (92-99) | 98% (93-99) | 95% (89-98) | 84% (76-90) | 0% (0-4) | 0.38 | 5.7 |
| Claude Sonnet | 95% (89-98) | 95% (89-98) | 100% (96-100) | 98% (93-99) | 99% (95-100) | 96% (90-98) | 86% (78-91) | 0% (0-4) | 4.80 | 4.7 |

| System | Rule | Auto-approved | Accuracy of auto-approved | Wrong docs caught | Wrong docs missed |
|---|---|---|---|---|---|
| Rules baseline | strict | 48% (38-58) | 79% (66-88) | 45 | 10 |
| Rules baseline | lenient | 48% (38-58) | 79% (66-88) | 45 | 10 |
| Claude Haiku | strict | 75% (66-82) | 84% (74-91) | 4 | 12 |
| Claude Haiku | lenient | 75% (66-82) | 84% (74-91) | 4 | 12 |
| Claude Haiku | confidence >= 90 | 47% (38-57) | 89% (77-95) | 11 | 5 |
| Claude Haiku | strict + confidence >= 90 | 39% (30-49) | 87% (73-94) | 11 | 5 |
| Claude Sonnet | strict | 79% (70-86) | 85% (75-91) | 2 | 12 |
| Claude Sonnet | lenient | 79% (70-86) | 85% (75-91) | 2 | 12 |
| Claude Sonnet | confidence >= 90 | 79% (70-86) | 94% (86-97) | 9 | 5 |
| Claude Sonnet | strict + confidence >= 90 | 64% (54-73) | 92% (83-97) | 9 | 5 |
