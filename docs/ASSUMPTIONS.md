# ASSUMPTIONS and verified facts

| # | Item | Status |
|---|------|--------|
| 1 | EC selection: the 20 communities x 50 households in `erc-fhv/loadforecasting` `data/london_loadprofiles_50households_each.pkl` (commit c76bb45) are used as-is. | verified (file read) |
| 2 | Split mirrors the authors' code: sample = day; first sample 21 days after first reading; last 58 days unused; test = 92 days before that (2013-10-01..12-31). | verified; Persistence reproduces 12.79 (1.13) exactly |
| 3 | std in the paper = population std (ddof=0) over 20 ECs. | inferred from exact match |
| 4 | Weather input = measured weather of the previous 24 h (`shift_weather_feature=True`), so no target-day weather leakage. | verified in code |
| 5 | Public holidays: authors add Dec 24-31 as holidays (not stated in the paper). | verified in `model_trainer.py` |
| 6 | Pretraining is done once per architecture, not per EC (40 s LSTM, ~128 s Transformer; xLSTM also once). | verified in run log |
| 7 | Rotating-quarter splits (Appendix B) let training days after the test quarter use test-quarter values as lag inputs. Reproduced as in the paper; purge 21 days for REWD-P. | design risk, not yet tested |
| 8 | Tolerance +/-1.0 pp on the mean (user-chosen). | adjustable |
| 9 | Our targets come from arXiv v5; the journal version (Next Energy 13, 100851) may differ. | unverified |
| 10 | KNN and deep models run on Colab with the official classes (commit c76bb45), CPU runtime, torch 2.14.1, pandas 2.2.3, numpy 2.4.6, xlstm 1.0.6, meteostat 1.6.8. Seeds derived per (EC, model, TL). | done; 160 runs, 0 errors |
| 12 | Parameter counts of our runs: LSTM 4,928; Transformer 5,911; xLSTM 6,249 (paper: ~5k). Official classes used unchanged. | observed |
| 13 | Weather download is live from Meteostat at run time, cached on Drive; later Meteostat revisions could change KNN/deep numbers slightly. | risk |
| 11 | Raw London data and REWD-P are not committed. London licence: portal says "not set"; 4TU mirror says CC BY 4.0. REWD-P: no licence stated. | partly verified |
