# GapFix

**AI can help you finish the homework. GapFix checks whether you actually learned it, and when you haven't, opens the right page in your own textbook.**

- Demo video (2:50): https://youtu.be/LDAU20dck7c
- Devpost: https://devpost.com/software/gapfix (Ryze Hacks 2026)

GapFix is a short loop a student runs after their homework:

1. **Upload** their own textbook chapters or notes as PDFs. GapFix keeps the real page numbers and chapters.
2. **Practice** the topics, with whatever help their course allows.
3. **PROVE IT**: a closed-book check on fresh questions. The student rates how sure they are before each answer.
4. **The reveal**: "You felt 92% sure, you got 53% right."
5. **Gap map**: each topic is Cleared (80% or more on their own) or a gap, with a plain-language reason.
6. **Fix**: the exact page in the student's own upload, with the passage highlighted. If the material doesn't cover a topic, GapFix says so instead of guessing a page.
7. **Retest** on fresh questions, then see the improvement.

Answers, scores and page numbers are worked out in code. AI never decides them.

## Run it locally

You need:

- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python 3.12 for you
- [Node.js](https://nodejs.org/) 20.9 or newer
- Internet the first time, to install packages. The first PDF upload also downloads a small search model (about 70 MB) once.

No API key, account or Docker is needed.

### 1. Start the backend

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --port 8000
```

`alembic upgrade head` creates the local database, `backend/gapfix.db`. The API docs are at http://localhost:8000/docs.

### 2. Start the frontend, in a second terminal

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

### 3. Try the loop

1. Click **Start** and pick a few topics, for example the quadratic formula and completing the square.
2. Upload a PDF. The sample chapter used in the demo is [`submission/algebra-notes-ch9.pdf`](submission/algebra-notes-ch9.pdf). Your own text-based algebra PDF works too.
3. Do the warm-up and practice (or skip them), then take PROVE IT. Answer a few questions wrong on purpose to see a gap.
4. Open a gap's **Fix this gap**, then **Retest**.

Each browser gets its own anonymous student through a cookie. There are no sign-ups.

## Optional: Gemini explanations

Gemini only rewords a short explanation of the passage GapFix already found. Without it, the fix page shows a fixed fallback sentence and everything else works the same.

To turn it on, copy `.env.example` to `.env` in the repository root:

```bash
cp .env.example .env              # macOS / Linux
Copy-Item .env.example .env       # Windows PowerShell
```

Then set **both** values. With only one of them, Gemini stays off:

```
GEMINI_API_KEY=your-key-from-google-ai-studio
GEMINI_MODEL=a-current-gemini-flash-model-id
```

Take the model ID from the model list in Google AI Studio. Restart the backend after changing `.env`, and never commit it.

On Gemini's free tier, Google may use what is sent to it. Use a paid-tier key before working with material that isn't openly licensed.

## Settings

The backend reads the environment first, then `backend/.env`, then the root `.env`. Every setting has a default that works on one computer.

| Setting | Default | What it does |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./gapfix.db` (inside `backend/`) | The SQLite database |
| `UPLOAD_DIR`, `CHROMA_PATH`, `CACHE_DIR` | `backend/uploads`, `backend/vector_store`, `backend/cache` | Uploaded PDFs, the search index, the downloaded search model |
| `MAX_UPLOAD_MB`, `MAX_PDF_PAGES` | `25`, `1500` | Upload limits |
| `APP_SECRET` | a development value | Signs the anonymous student cookie. Set a long random value anywhere other than your own computer |
| `CORS_ORIGINS` | `["http://localhost:3000"]` | Where the frontend runs, as a JSON list |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | empty | Optional; see above |

The frontend doesn't read the root `.env`. Its settings go in `frontend/.env.local`, and the defaults already fit the steps above:

| Setting | Default | What it does |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Where the backend runs |
| `NEXT_PUBLIC_MAX_UPLOAD_MB` | `25` | Upload limit shown in the browser; the backend checks it again |
| `NEXT_PUBLIC_ENABLE_HELPER` | off | The practice helper, which isn't finished |

## Tests and checks

```bash
cd backend
uv run pytest            # 324 tests, no network needed
uv run ruff check .
```

```bash
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

## Scope and limits

- One subject: algebra, with 5 topics: solving linear equations, systems of two linear equations, factoring quadratics, the quadratic formula, and completing the square. A plan for other subjects is in [`docs/ANY_SUBJECT_PLAN.md`](docs/ANY_SUBJECT_PLAN.md).
- PDFs need real text. Scanned pages are images, so GapFix can't read or cite them.
- This is a hackathon prototype. Uploads are checked for type and size, file names are cleaned, and each student only sees their own documents, but it has not been hardened or audited for production.
- The Docker setup in [`deploy/`](deploy/README.md) hasn't been built and tested yet.

## Repository

| Folder | Contents |
|---|---|
| `backend/` | FastAPI app: `documents/` (PDF intake), `retrieval/`, `questions/`, `assessment/`, `mastery/`, `remediation/`, `llm/`. More in [`backend/README.md`](backend/README.md) |
| `frontend/` | Next.js app |
| `docs/` | The pitch and its evidence ([`PITCH.md`](docs/PITCH.md)), technology choices ([`TECH_DECISIONS.md`](docs/TECH_DECISIONS.md)) and how the work was split ([`WORK_SPLIT.md`](docs/WORK_SPLIT.md)) |
| `deploy/` | Dockerfiles and Compose for hosting |
| `submission/` | The hackathon write-up, screenshots and demo video |

Built by Kazi Asef Kabir and Dibya Kundu.
