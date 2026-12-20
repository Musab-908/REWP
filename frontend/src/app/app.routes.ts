import { Routes } from '@angular/router';
import { Lab } from './lab';
import { Results } from './results';
import { Forecast } from './forecast';
import { Method } from './method';

export const routes: Routes = [
  { path: '', component: Results },
  { path: 'forecast', component: Forecast },
  { path: 'method', component: Method },
  { path: 'lab', component: Lab },
  { path: '**', redirectTo: '' },
];
