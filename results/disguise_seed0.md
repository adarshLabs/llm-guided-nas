# Disguised vs normal search: seed 0, budget 10

| Run | Best validation | Test of that cell | Distinct cells |
|---|---|---|---|
| Normal | 91.28 | 94.18 | 10 |
| Disguised | 90.08 | 93.49 | 9 |

Both runs start from the same 5 random cells. One seed each. No conclusion yet.

Recall probe: n = 50, the last 50 rows of `probe_gemini.jsonl`. The first 32 rows are from an interrupted run. The median rank is 167 either way.