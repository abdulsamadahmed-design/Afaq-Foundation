# Afaq Foundation

Afaq Foundation is a community-impact platform prototype for presenting charitable projects, recording donation entries, publishing events and coordinating volunteers.

> **Release status: staging prototype — not ready for real donations or production personal data.** The current code provides a Flask API and React/Vite frontend, but does not yet implement server-authenticated sessions, role-based API authorization, or a live payment-provider integration. A recorded donation row is not proof that money was received.

## Technology

- Frontend: React, React Router, Vite, Lucide React
- Backend: Python, Flask, Flask-CORS, Gunicorn
- Local development database: SQLite
- Password hashing: bcrypt
- Automated backend tests: pytest

## Repository structure

```text
Backend/
  app.py
  auth.py
  database.py
  main.py
  repository.py
  seed.py
  models/
  tests/
  requirements.txt
Frontend/
  src/
    components/
    data/
    pages/
    services/
    App.jsx
    main.jsx
    styles.css
  package.json
  package-lock.json
  index.html
```

## Run locally

### Backend

From the repository root:

```bash
cd Backend
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python database.py
python seed.py
python app.py
```

The API listens at `http://127.0.0.1:5000`.

Check the API:

```bash
curl http://127.0.0.1:5000/api
```

### Frontend

Open another terminal from the repository root:

```bash
cd Frontend
npm ci
npm run dev
```

Vite normally serves the app at `http://localhost:5173`.

The frontend defaults to the local API. To override it, copy `Frontend/.env.example` to `Frontend/.env.local` and set the API origin (do not append `/api`):

```env
VITE_API_BASE_URL=http://127.0.0.1:5000
```

### Test and build

Backend:

```bash
cd Backend
source venv/bin/activate
python -m pytest -q
```

Frontend production build:

```bash
cd Frontend
npm ci
npm run build
npm run preview
```

GitHub Actions runs the backend tests and frontend production build on pushes and pull requests to `main`.

## API endpoints currently implemented

| Method | Endpoint | Current purpose |
|---|---|---|
| GET | `/api` | API health response |
| POST | `/api/auth/register` | Register a member; public signup always assigns the member role |
| POST | `/api/auth/login` | Verify email/password and return public user data |
| GET | `/api/projects` | List projects |
| GET | `/api/projects/:id` | Retrieve project details |
| POST | `/api/projects` | Create a project |
| PATCH | `/api/projects/:id/status` | Change project status |
| POST | `/api/donations` | Record a donation entry and increase project totals; does not process payment |
| GET | `/api/projects/:id/donations` | List project donation entries |
| GET | `/api/events` | List events |
| POST | `/api/events` | Create an event |
| POST | `/api/events/:id/volunteers` | Register a volunteer |
| GET | `/api/events/:id/volunteers` | List volunteers for an event |

## Deployment plan

The repository is a monorepo with two applications. Deploy the backend API and frontend separately.

### Backend: Render

A `render.yaml` Blueprint is provided for the Flask service. It uses a paid web-service plan and a persistent disk because the current application uses SQLite. Render documents that free web services have ephemeral filesystems and do not support persistent disks; a free service would lose user and donation records on restarts or redeploys.

1. Push the `main` branch after the production-readiness pull request has passed CI and been merged.
2. In Render, choose **New → Blueprint** and connect this GitHub repository.
3. Review the service configuration in `render.yaml`. The blueprint creates the API service and a 1 GB persistent disk mounted at `/var/data`.
4. Set the `CORS_ORIGINS` environment variable to the exact Vercel frontend origin after the frontend has been deployed (for example, `https://your-project.vercel.app`).
5. Wait for the service deploy to complete. Verify `https://YOUR-API.onrender.com/api` returns the API health message.

The current SQLite setup is intended for a small single-instance prototype. For a production multi-user service, migrate the data layer to managed PostgreSQL before scaling.

### Frontend: Vercel

1. In Vercel, import this GitHub repository.
2. Set **Root Directory** to `Frontend`.
3. Use the Vite framework preset, build command `npm run build`, and output directory `dist`.
4. Add `VITE_API_BASE_URL` with the deployed Render API origin, without `/api`.
5. Deploy. The included `Frontend/vercel.json` rewrite sends client-side React Router paths back to `index.html`.
6. Copy the deployed Vercel origin into the Render `CORS_ORIGINS` value and redeploy the backend.

Deployment requires access to the hosting accounts and their environment settings. No live hosting URL is committed in this repository.

## Launch blockers before real users or real money

- [ ] Implement a server-issued secure session or signed access tokens, session expiry and logout.
- [ ] Add server-side role checks for project creation/status changes, event administration, volunteer administration and reports.
- [ ] Derive donor/member identity from verified authentication, never from a browser-supplied user ID.
- [ ] Add user-scoped donation and volunteer history endpoints and connect the dashboard to real records. The current dashboard still contains demonstration values.
- [ ] Build the donation form, then integrate a payment provider such as M-Pesa Daraja in sandbox. Verify provider callbacks server-side, prevent duplicate callback processing, and only mark contributions paid after provider confirmation.
- [ ] Add public event-listing/detail and member volunteer-registration pages.
- [ ] Add request validation, rate limiting, HTTPS-only cookies/tokens, security headers, backups, monitoring and privacy/retention policies.
- [ ] Migrate to managed PostgreSQL before scaling or handling production records.
- [ ] Complete end-to-end tests against a staging deployment.

## Data and security notes

- Run `python seed.py` from `Backend/` to add the sample projects. The seed script skips projects with titles that already exist.
- SQLite is used for local development. On Render, the Blueprint sets `DATABASE_PATH=/var/data/afaq.db` on the attached persistent disk.
- The database file is intentionally excluded from version control. Seed data is recreated using `seed.py`.
- Public registration can create members only. Never expose privileged role selection to unauthenticated users.
- The present authentication endpoints verify passwords but do not create an authenticated server session. The frontend's localStorage user object is not an authorization mechanism.
- No live payment collection is enabled in this version.
