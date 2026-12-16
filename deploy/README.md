# Deploying GapFix with Docker

Docker is only for hosted deployment; local development runs without it (`docs/TECH_DECISIONS.md`). The images wrap the same commands used locally: `uv sync`, `alembic upgrade head`, `uvicorn`; `npm ci`, `npm run build`, `node server.js`.

## Run everything on one machine

```bash
cd deploy
APP_SECRET="$(openssl rand -hex 32)" docker compose up --build
```

PowerShell: `$env:APP_SECRET = -join ((1..64) | % { '{0:x}' -f (Get-Random -Max 16) }); docker compose up --build`

Open http://localhost:3000.

| Variable | Used by | Default |
|---|---|---|
| `APP_SECRET` | backend: signs the anonymous student cookie. **Required**; keep it stable or every student is logged out | none |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | backend: phrasing explanations only; without them the fix screen uses its fallback text | empty |
| `FRONTEND_ORIGIN` | backend CORS: the exact URL the site is opened at | `http://localhost:3000` |
| `PUBLIC_API_URL` | frontend build: the backend URL the browser calls (baked in at build time) | `http://localhost:8000` |
| `ENABLE_HELPER` | frontend build: show the practice helper (P1) | `false` |

## Data

One volume, `gapfix-data`, mounted at `/data` in the backend: the SQLite file (`/data/gapfix.db`), uploaded PDFs (`/data/uploads`) and the vector index (`/data/vector_store`). Migrations run on every start. Run **exactly one** backend container: SQLite allows one writer.

The embedding model is downloaded while building the backend image (into `/app/cache/models`), so the first upload isn't slow and the demo never waits on a download.

## Hosted deployment

1. Build both images on the host (or in CI) with `PUBLIC_API_URL` set to the backend's public `https://` URL and `FRONTEND_ORIGIN` to the frontend's.
2. Serve both over HTTPS; the student cookie is then marked `Secure` automatically.
3. Keep the `gapfix-data` volume on persistent storage and back it up.

## Demo student

After the stack is up:

```bash
docker compose exec backend python scripts/seed_demo_student.py seed
```

It prints the cookie to paste into the browser and the PROVE IT link. `cheatsheet` and `reset` work the same way.

## Verification status

Docker wasn't available on the machine these files were written on, so **the images have not been built yet**. What was checked:

- the env vars above reach the backend settings correctly, and the compose file parses;
- the frontend production build with `output: "standalone"` succeeds and `node server.js` serves every page and static asset;
- the migration chain applies cleanly to an empty SQLite file.

Not yet checked: the actual `docker build` of both images, and the embedding-model download step.
