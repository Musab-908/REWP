# Deployment report (draft) — fill the evidence rows after you run each step

**Architecture.** Browser (Angular 22 on :4200) -> HTTP/JSON -> Flask 3.1.3 (:5000) serving result JSON produced by `backend/ml`. Docker Compose runs both. GitHub Actions builds both images and runs backend tests; a separate workflow publishes the static frontend (static JSON, no Flask) to GitHub Pages.

**Deviations from the manual.** Angular created with `--ssr=false` (static Pages build); newer action majors (checkout v6, setup-node v6, configure-pages v6, upload-pages-artifact v5, deploy-pages v5); Python 3.11 in Docker/CI; backend image also copies `ml/` and `results/`; container names `rewp-*`.

**What CI proves.** A green docker-build run shows only that the configured images build. It is not evidence of model accuracy, production readiness, public deployment or continuous deployment. The Pages workflow deploys only the static frontend.

| Evidence | Where / command | Done |
|---|---|---|
| Local run (backend + frontend) | screenshot localhost_4200 | [ ] |
| Frontend-backend request/response | Backend Connection page, `/api/hello` | [ ] |
| `docker compose ps` | paste output (rewp-backend, rewp-frontend Up) | [ ] |
| GitHub repo | https://github.com/Musab-908/rewp | [ ] |
| CI result | Actions tab, green check | [ ] |
| Issues and fixes | table below | [ ] |

Issues/fixes log: (add rows as they occur)
