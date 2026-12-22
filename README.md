# AI Interview Practice Platform

A FastAPI + SQLite application for personalised text interviews and an optional Beyond Presence video-avatar mode.

## Setup

1. Install Python 3.11 or newer.
2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and add a Groq API key. Keep `.env` out of source control.
4. Start the application:

   ```bash
   uvicorn app.main:app --reload
   ```

5. Open `http://127.0.0.1:8000/landing` for the public landing page.
   The interview application at `/` requires login or a demo session.
   Create an account at `/signup`, log in at `/login`, or use **Try Demo**
   to open the complete application without an account.

## Configuration

- `GROQ_API_KEY`: required for resume analysis, questions, and evaluation.
- `GROQ_MODEL`: available Groq model name. The default is `allam-2-7b`.
- `DATABASE_URL`: SQLite URL or another SQLAlchemy database URL.
- `MAX_RESUME_SIZE_MB`: upload limit, default 5 MB.
- `INTERVIEW_QUESTION_COUNT`: interview length, default 8.
- `GROQ_TIMEOUT_SECONDS`: provider request timeout.
- `BEYOND_PRESENCE_API_KEY` and `BEYOND_PRESENCE_API_URL`: optional avatar provider configuration.
- `BEYOND_PRESENCE_AVATAR_ID`: public or private Beyond Presence avatar ID used for video mode.
- `AUTH_SECRET_KEY`: long random secret used to sign authentication cookies.
- `AUTH_COOKIE_SECURE`: set to `true` when the application is served over HTTPS.
- `AUTH_COOKIE_MAX_AGE`: authentication cookie lifetime in seconds.

## API

The app exposes `/api/health`, session creation, resume upload/retrieval, interview start/answer/next-question/end, evaluation/report, and session deletion endpoints. Interactive API documentation is available at `/docs`.

`/landing` serves the marketing page. `/login` and `/signup` provide
authentication, `/demo` starts a signed demo session, and `/` serves the
interview application only to authenticated or demo users.

## Tests

```bash
pytest
```

## Deploy

GitHub Pages only hosts static files and cannot run this FastAPI + SQLite backend. Use a Python hosting provider such as Vercel, Render, Railway, or any Docker host:

### Vercel

1. Import this GitHub repository in Vercel (Vercel auto-detects FastAPI via `app/main.py`).
2. Add environment variables in **Project Settings → Environment Variables**:
   - `GROQ_API_KEY` (required)
   - `AUTH_SECRET_KEY` (a long random string)
   - `BEYOND_PRESENCE_API_KEY` (optional)
   - `DATABASE_URL` (optional; without it, Vercel uses `/tmp/interview_app.db`, which resets on cold starts)
3. Deploy and open `/landing` on your `.vercel.app` URL.

### Render (Blueprint)

1. Connect this GitHub repository in Render using **New → Blueprint** (`render.yaml` is included).
2. Set `GROQ_API_KEY` (and optionally `BEYOND_PRESENCE_API_KEY`) when prompted. `AUTH_SECRET_KEY` and `AUTH_COOKIE_SECURE=true` are configured automatically.
3. Open `/landing` on your `.onrender.com` URL.

### Railway / Procfile hosts

1. Connect this GitHub repository in Railway (`Procfile` starts `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`).
2. Add environment variables: `GROQ_API_KEY`, a long random `AUTH_SECRET_KEY`, and `AUTH_COOKIE_SECURE=true`.

### Docker

```bash
docker build -t ai-interview .
docker run -p 8000:8000 --env-file .env ai-interview
```

## Privacy and limitations

Resume text and answers are sent to Groq when the API key is configured. The app stores session data in SQLite and does not publish uploaded files. Use synthetic resumes for demonstrations. Results are AI-generated practice feedback, not a hiring decision.

Video mode is a provider adapter. If Beyond Presence API access is unavailable, the app explicitly offers text mode. Browser speech recognition is optional and may not be available on every browser.
