# Shortlisted

**Get past the bots. Get shortlisted.**

Shortlisted checks how well a résumé is likely to get through an Applicant Tracking System (ATS), and tells you what to fix.

**Live app:** https://shortlisted-punxkkvd7ratpf5cyd3xiy.streamlit.app/

## Features

- **ATS score out of 100**, broken into five parts
- **Job description matching**: match percentage, matched and missing keywords, and skills gap
- **Skill validation**: checks whether listed skills show up in your projects and experience
- **Feedback by severity**, with action items
- **PDF report** and text summary downloads
- **History** of past analyses for each account
- Sign in with **email and password** or **Google**
- Works in light and dark mode

## Scoring

| Part | Points |
|---|---|
| Keywords and skills | 25 |
| Content quality | 25 |
| Formatting | 20 |
| Skill validation | 15 |
| ATS compatibility | 15 |

The score is an estimate to guide improvements. Real ATS products differ, and a high score does not guarantee an interview.

## Tech stack

| Area | Tools |
|---|---|
| Web app | Streamlit |
| Analysis | Python, spaCy, Sentence Transformers (`all-MiniLM-L6-v2`), RapidFuzz |
| Résumé parsing | Groq LLM (`openai/gpt-oss-120b`), pdfplumber, PyPDF2, python-docx |
| Reports | Jinja2, WeasyPrint |
| Auth and database | Supabase |
| Optional API | FastAPI |

## Run it locally

Requires Python, a [Supabase](https://supabase.com) project and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/ishaanisingh/ats-resume
cd ats-resume
pip install -r requirements.txt
streamlit run frontend/streamlit_app.py
```

Then open http://localhost:8501.

PDF reports need [WeasyPrint's system libraries](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html), which Windows does not include by default.

### Environment variables

Create a `.env` file in the project root. Never commit it.

```
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_ANON_KEY=<anon or publishable key>
SUPABASE_KEY=<service_role or secret key>
GROQ_API_KEY=<groq key>
AUTH_REDIRECT_URL=http://localhost:8501
# Only for projects that sign tokens with a legacy HS256 secret
SUPABASE_JWT_SECRET=<jwt secret>
```

### Database

Run this in the Supabase SQL Editor:

```sql
create table if not exists public.analyses (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  filename text,
  ats_score numeric,
  keyword_match numeric,
  missing_keywords jsonb default '[]'::jsonb,
  created_at timestamptz default now(),
  analysis_result jsonb
);

alter table public.analyses enable row level security;
```

### Google sign-in (optional)

1. In Google Auth Platform, create a **Web application** client. Set the authorized redirect URI to `https://<project-ref>.supabase.co/auth/v1/callback`.
2. In Supabase, enable the Google provider and paste in the client ID and secret.
3. In Supabase URL Configuration, add `http://localhost:8501/**` to the redirect URLs.

## Deploy on Streamlit Community Cloud

1. Create an app from this repository with main file `frontend/streamlit_app.py`.
2. Choose **Python 3.12** in advanced settings.
3. Add the variables above under **Secrets**, in TOML format (`KEY = "value"`).
4. Set `AUTH_REDIRECT_URL` to your app's address, and add that address followed by `/**` to Supabase's redirect URLs.

## Using a separate API (optional)

By default the analysis runs inside the Streamlit app. To run it as its own service:

```bash
uvicorn backend.main:app --reload
```

Then set `BACKEND_URL=http://localhost:8000` for the web app. API docs are at http://localhost:8000/docs.

## Project structure

```
backend/     Analysis services, API routes, database and report templates
frontend/    Streamlit app, pages and components
.streamlit/  Theme and upload settings
```

## Privacy

Résumé text is sent to Groq for parsing. Analysis results are saved in Supabase under your account, and you can delete them from History.

## Limits

- Résumés must be **PDF or DOCX**, up to 5 MB. Legacy `.doc` files are not supported.
- The first analysis after a restart is slower while the models load.
