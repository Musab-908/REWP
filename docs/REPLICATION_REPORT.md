# Replication report: Moosbrugger et al., arXiv:2501.05000v5

**Setup.** Authors' 20 London communities x 50 households (hourly), 12 months training, test Q4 2013 (92 days), 5k-parameter models, Adam, 100 epochs, batch 256, L1 loss. Official model code (erc-fhv/loadforecasting, MIT, commit c76bb45) run on Google Colab (CPU runtime). Metric nMAE % = MAE / mean(actual); mean (population std) over 20 communities. 160 runs, 0 errors. Raw rows: `backend/results/results.jsonl`.

## Acceptance table (tolerance +/-1.0 pp on the mean)

| Model | TL | Paper | Ours | Diff (pp) | Result |
|---|---|---|---|---|---|
| Persistence | – | 12.79 (1.13) | 12.79 (1.13) | 0.00 | pass |
| KNN | – | 11.24 (0.93) | 11.24 (0.93) | 0.00 | pass |
| xLSTM | with | 11.16 (1.00) | 10.80 (0.93) | -0.36 | pass |
| LSTM | with | 10.84 (0.92) | 10.68 (0.84) | -0.16 | pass |
| Transformer | with | 10.91 (0.91) | 10.85 (0.93) | -0.06 | pass |
| xLSTM | without | 10.94 (0.86) | 10.91 (1.01) | -0.03 | pass |
| LSTM | without | 10.79 (0.82) | 10.62 (0.81) | -0.17 | pass |
| Transformer | without | 10.78 (0.82) | 10.79 (0.83) | +0.01 | pass |

Criteria 1-3 (best deep model, each deep model, Persistence and KNN within 1.0 pp): met. Persistence and KNN match the paper to two decimals, which also confirms the data and split.

## Qualitative findings
- **Deep vs. persistence (paired, same 20 communities, bootstrap 95% CI):** xLSTM -1.99 [-2.30, -1.64], LSTM -2.11 [-2.37, -1.81], Transformer -1.94 [-2.34, -1.50] pp. Paper: 1.8-2.0 pp; LSTM is slightly above that range.
- **KNN lies between persistence and the deep models:** KNN - persistence = -1.54 pp [-1.78, -1.30]; Transformer - KNN = -0.39 pp [-0.67, -0.09].
- **Ordering among deep models is not a result (criterion 5).** Paired differences: xLSTM-LSTM +0.13 [-0.02, +0.29]; xLSTM-Transformer -0.05 [-0.18, +0.09]; LSTM-Transformer -0.17 [-0.41, +0.04]. All intervals include or nearly include zero and the gaps are far below the 0.8-1.0 pp std across communities. Our LSTM is nominally best, as in the paper, but this is not statistically established.
- **Transfer learning at 12 months has no detectable effect** (with minus without): xLSTM -0.11 [-0.26, +0.04], LSTM +0.06 [-0.06, +0.18], Transformer +0.06 [-0.03, +0.15] pp. The paper says the effect can be slightly negative at 12 months; we see nominally negative for xLSTM (helps) and positive for LSTM/Transformer, all within noise. **The paper's xLSTM sign (11.16 with vs 10.94 without) is not reproduced**: our with-TL xLSTM is 0.36 pp lower than the paper's.

## Not replicated (out of scope by agreement)
Training-size, community-size and model-size sweeps, the 2-month transfer-learning benefit (1.97 pp), Appendix B rotating quarters, and the MILP battery case study.

## Caveats
- Newer software than the authors' (Python 3.13, torch 2.14, numpy 2.4) and a CPU runtime: small numeric differences are expected.
- Parameter counts: LSTM 4,928, Transformer 5,911, xLSTM 6,249 (paper: about 5k).
- We reused the authors' code and their selected communities; this is a reproduction of their pipeline, not an independent re-implementation. Persistence, the split logic and the leakage tests were written independently and agree exactly.
- Targets are from arXiv v5; the journal version (Next Energy 13, 100851) was not compared.
