import { Component, inject, signal } from '@angular/core';
import { DataService } from './data.service';

@Component({
  selector: 'app-lab',
  template: `
    <h2>Backend Connection</h2>
    <p>Lab step: the browser calls Flask at <code>http://localhost:5000/api/hello</code>.</p>
    <button (click)="getFlaskMessage()">Connect to Flask Backend</button>
    @if (flaskMessage()) {
      <div class="card response"><h3>Response from Flask:</h3><p>{{ flaskMessage() }}</p></div>
    }
  `,
})
export class Lab {
  private ds = inject(DataService);
  flaskMessage = signal('');
  getFlaskMessage() {
    this.ds.hello().subscribe({
      next: (r) => this.flaskMessage.set(r.message),
      error: (e) => { console.error('Backend connection failed:', e); this.flaskMessage.set('Unable to connect to Flask backend!'); },
    });
  }
}
