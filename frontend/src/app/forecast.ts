import { Component, computed, inject, signal } from '@angular/core';
import { DataService } from './data.service';

interface Fc { days: string[]; actual: number[][]; persistence: number[][]; unit: string }

@Component({
  selector: 'app-forecast',
  template: `
    <h2>Forecast explorer — Persistence vs. actual</h2>
    @if (f(); as v) {
      <p class="muted">Community 0 of the authors' 20 ECs ({{ v.data.unit }}). Mode: <b>{{ v.mode }}</b>.</p>
      <label>Day <select (change)="idx.set(+$any($event.target).value)">
        @for (d of v.data.days; track d; let i = $index) { <option [value]="i" [selected]="i === idx()">{{ d }}</option> }
      </select></label>
      <svg viewBox="0 0 600 240" width="100%" role="img" aria-label="Actual versus persistence forecast">
        <polyline [attr.points]="line(v.data.actual[idx()])" fill="none" stroke="var(--fg)" stroke-width="2" />
        <polyline [attr.points]="line(v.data.persistence[idx()])" fill="none" stroke="var(--accent)" stroke-width="2" stroke-dasharray="5 4" />
        <text x="10" y="232" fill="var(--muted)" font-size="12">hour 0 → 23</text>
      </svg>
      <p class="muted"><span style="color:var(--fg)">━</span> actual &nbsp; <span style="color:var(--accent)">╍</span> persistence (same day last week) &nbsp; day nMAE: {{ dayNmae() }} %</p>
    } @else { <p>Loading…</p> }
  `,
})
export class Forecast {
  f = signal<{ mode: string; data: Fc } | null>(null);
  idx = signal(0);
  constructor() { inject(DataService).get<Fc>('/api/forecast', 'forecast.json').subscribe(v => this.f.set(v)); }

  private max = computed(() => { const v = this.f(); return v ? Math.max(...v.data.actual.flat(), ...v.data.persistence.flat()) : 1; });
  line(a: number[]): string { const m = this.max(); return a.map((y, i) => `${10 + i * 25.2},${220 - (y / m) * 200}`).join(' '); }
  dayNmae = computed(() => {
    const v = this.f(); if (!v) return '';
    const a = v.data.actual[this.idx()], p = v.data.persistence[this.idx()];
    const mean = a.reduce((s, x) => s + x, 0) / a.length;
    return (a.reduce((s, x, i) => s + Math.abs(x - p[i]), 0) / a.length / mean * 100).toFixed(1);
  });
}
