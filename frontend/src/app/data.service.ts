import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, map, of } from 'rxjs';

export const API_URL = 'http://localhost:5000';   // the BROWSER calls the published host port, not the Docker service name
const live = typeof location !== 'undefined' && location.hostname === 'localhost';

export interface Wrapped<T> { mode: 'live' | 'static'; data: T }

@Injectable({ providedIn: 'root' })
export class DataService {
  private http = inject(HttpClient);

  /** Live mode (Flask) on localhost; falls back to static JSON (GitHub Pages / backend down). */
  get<T>(apiPath: string, staticFile: string): Observable<Wrapped<T>> {
    const stat$ = this.http.get<T>(`./data/${staticFile}`).pipe(map(data => ({ mode: 'static' as const, data })));
    if (!live) return stat$;
    return this.http.get<T>(API_URL + apiPath).pipe(
      map(data => ({ mode: 'live' as const, data })),
      catchError(() => stat$),
    );
  }

  hello(): Observable<{ message: string; status: string }> {
    return this.http.get<{ message: string; status: string }>(API_URL + '/api/hello');
  }
}
