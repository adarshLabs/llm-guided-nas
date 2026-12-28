## Table 1: median regret (accuracy points) on NAS-Bench-201, CIFAR-10

Regret = best CIFAR-10 test accuracy in the benchmark minus the test accuracy of the architecture with the best validation accuracy found so far.

### Table 1a: all seeds (baselines n = 100, LLM n = 20)

| Method | n | @10 median [IQR] | @20 median [IQR] | @50 median [IQR] |
|---|---|---|---|---|
| Random search | 100 | 1.275 [1.013, 1.638] | 1.118 [0.707, 1.366] | 0.672 [0.553, 1.017] |
| Regularized evolution | 100 | 1.275 [1.013, 1.638] | 1.118 [0.707, 1.366] | 0.537 [0.268, 0.682] |
| Local search | 100 | 1.215 [0.676, 1.971] | 0.723 [0.383, 1.135] | 0.010 [0.000, 0.505] |
| LLM-guided (ours) | 20 | 0.541 [0.150, 0.613] | 0.010 [0.010, 0.337] | 0.010 [0.010, 0.197] |
| LLM-guided, disguised | 20 | 1.302 [0.996, 1.586] | 1.262 [0.883, 1.586] | 1.212 [0.880, 1.586] |

Mann-Whitney U, LLM vs each baseline and the disguised run, two-sided, Holm-corrected over 12 tests:

| LLM vs | lookups | raw p | Holm p |
|---|---|---|---|
| Random search | 10 | 4.55e-11 | 5.46e-10 |
| Random search | 20 | 7.69e-11 | 7.69e-10 |
| Random search | 50 | 8.95e-10 | 7.16e-09 |
| Regularized evolution | 10 | 4.55e-11 | 5.46e-10 |
| Regularized evolution | 20 | 7.69e-11 | 7.69e-10 |
| Regularized evolution | 50 | 5.88e-06 | 1.77e-05 |
| Local search | 10 | 9.19e-08 | 6.44e-07 |
| Local search | 20 | 9.57e-06 | 1.91e-05 |
| Local search | 50 | 3.87e-01 | 3.87e-01 |
| LLM-guided, disguised | 10 | 1.89e-06 | 7.55e-06 |
| LLM-guided, disguised | 20 | 2.02e-07 | 1.01e-06 |
| LLM-guided, disguised | 50 | 9.96e-08 | 6.44e-07 |

### Table 1b: matched n (baseline seeds 0-19 only)

| Method | n | @10 median [IQR] | @20 median [IQR] | @50 median [IQR] |
|---|---|---|---|---|
| Random search | 20 | 1.328 [1.019, 1.584] | 1.118 [0.690, 1.315] | 0.736 [0.610, 1.182] |
| Regularized evolution | 20 | 1.328 [1.019, 1.584] | 1.118 [0.690, 1.315] | 0.478 [0.150, 0.671] |
| Local search | 20 | 1.171 [0.822, 2.023] | 0.736 [0.275, 1.197] | 0.000 [0.000, 0.490] |
| LLM-guided (ours) | 20 | 0.541 [0.150, 0.613] | 0.010 [0.010, 0.337] | 0.010 [0.010, 0.197] |
| LLM-guided, disguised | 20 | 1.302 [0.996, 1.586] | 1.262 [0.883, 1.586] | 1.212 [0.880, 1.586] |

Mann-Whitney U, LLM vs each baseline and the disguised run, two-sided, Holm-corrected over 12 tests:

| LLM vs | lookups | raw p | Holm p |
|---|---|---|---|
| Random search | 10 | 2.64e-06 | 1.58e-05 |
| Random search | 20 | 6.40e-07 | 5.82e-06 |
| Random search | 50 | 5.82e-07 | 5.82e-06 |
| Regularized evolution | 10 | 2.64e-06 | 1.58e-05 |
| Regularized evolution | 20 | 6.40e-07 | 5.82e-06 |
| Regularized evolution | 50 | 5.47e-04 | 1.64e-03 |
| Local search | 10 | 2.15e-05 | 8.59e-05 |
| Local search | 20 | 1.03e-02 | 2.06e-02 |
| Local search | 50 | 2.80e-01 | 2.80e-01 |
| LLM-guided, disguised | 10 | 1.89e-06 | 1.32e-05 |
| LLM-guided, disguised | 20 | 2.02e-07 | 2.22e-06 |
| LLM-guided, disguised | 50 | 9.96e-08 | 1.20e-06 |
