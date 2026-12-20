import { Component } from '@angular/core';

@Component({
  selector: 'app-method',
  template: `
    <h2>Method &amp; assumptions</h2>
    <div class="card"><b>Paper.</b> Moosbrugger et al., “Load Forecasting for Households and Energy Communities: Are Deep Learning Models Worth the Effort?”, arXiv:2501.05000v5 (Next Energy 2025/2026).
      Code: <code>erc-fhv/loadforecasting</code> (MIT), used with attribution.</div>
    <div class="card"><b>Data.</b> UK Power Networks London smart-meter data, the authors' 20 virtual communities of 50 households (hourly). Raw data is not stored in this repository.</div>
    <div class="card"><b>Split.</b> Day-ahead, 24 hourly values; test = last 92 sample days before a 58-day padding (Q4 2013). Metric nMAE = MAE / mean(actual).</div>
    <div class="card"><b>Status.</b> All five models (Persistence, KNN, xLSTM, LSTM, Transformer) were run on the authors' 20 communities using the official model code, with and without transfer learning. “Pass” only means within ±1.0 pp of the paper's mean; it says nothing about production readiness. Training ran on Google Colab (CPU runtime, torch 2.14), not in this app.</div>
    <div class="card"><b>Deployment note.</b> The GitHub Pages build shows static JSON only; the Flask backend runs locally or in Docker.</div>
  `,
})
export class Method {}
