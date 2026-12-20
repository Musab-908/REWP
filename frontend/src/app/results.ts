import { Component, inject, signal } from '@angular/core';
import { DataService } from './data.service';

interface Row { model: string; target_mean: number; target_std: number; status: string; mean?: number; std?: number; diff_pp?: number }
interface Paired { mean_diff_pp: number; ci95: number[]; n: number }
interface Summary { rows: Row[]; without_tl?: Row[]; paired_vs_persistence?: Record<string, Paired>; tolerance_pp: number; note: string }

@Component({
  selector: 'app-results',
  template: `
    <h2>Replicated vs. paper nMAE (%)</h2>
    <p class="muted">Baseline: 50 households, Q4 2013 test. Tolerance ±{{ s()?.data?.tolerance_pp }} pp.
      Data source: <b>{{ s()?.mode ?? '…' }}</b>. Values are mean (std) over communities.</p>
    @if (s(); as v) {
      <h3>With transfer learning</h3>
      <table>
        <tr><th>Model</th><th class="num">Paper</th><th class="num">Ours</th><th class="num">Δ pp</th><th>Status</th></tr>
        @for (r of v.data.rows; track r.model) {
          <tr>
            <td>{{ r.model }}</td>
            <td class="num">{{ r.target_mean }} ({{ r.target_std }})</td>
            <td class="num">{{ r.mean ?? '–' }} @if (r.std != null) { ({{ r.std }}) }</td>
            <td class="num">{{ r.diff_pp ?? '–' }}</td>
            <td><span [class]="'badge ' + r.status">{{ r.status }}</span></td>
          </tr>
        }
      </table>
      @if (v.data.without_tl?.length) {
        <h3>Without transfer learning</h3>
        <table>
          <tr><th>Model</th><th class="num">Paper</th><th class="num">Ours</th><th>Status</th></tr>
          @for (r of v.data.without_tl; track r.model) {
            <tr>
              <td>{{ r.model }}</td>
              <td class="num">{{ r.target_mean }} ({{ r.target_std }})</td>
              <td class="num">{{ r.mean ?? '–' }} @if (r.std != null) { ({{ r.std }}) }</td>
              <td><span [class]="'badge ' + r.status">{{ r.status }}</span></td>
            </tr>
          }
        </table>
      }
      @if (paired(v.data); as p) {
        <h3>Paired difference to Persistence (same 20 communities)</h3>
        <table>
          <tr><th>Model</th><th class="num">Mean diff (pp)</th><th class="num">95% CI</th></tr>
          @for (e of p; track e[0]) {
            <tr><td>{{ e[0] }}</td><td class="num">{{ e[1].mean_diff_pp }}</td><td class="num">[{{ e[1].ci95[0] }}, {{ e[1].ci95[1] }}]</td></tr>
          }
        </table>
      }
      <p class="muted">{{ v.data.note }} “partial” = fewer than 20 communities finished.</p>
    } @else { <p>Loading…</p> }
  `,
})
export class Results {
  s = signal<{ mode: string; data: Summary } | null>(null);
  constructor() { inject(DataService).get<Summary>('/api/summary', 'summary.json').subscribe(v => this.s.set(v)); }
  paired(d: Summary) { const e = Object.entries(d.paired_vs_persistence ?? {}); return e.length ? e : null; }
}
