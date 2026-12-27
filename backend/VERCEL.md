# Running the backend on Vercel

The backend runs on Vercel as a serverless Python function (`vercel.json`,
`config/wsgi.py`). The database is free Postgres on Neon (through Vercel) or
Supabase. Both give a `DATABASE_URL`.

## 1. Database
- **Neon (recommended):** Vercel project → Storage → Create → Neon. It adds
  `DATABASE_URL` (pooled) and `DATABASE_URL_UNPOOLED` (direct) to the project.
- **Supabase:** Project → Connect. Use the *Transaction pooler* URL for Vercel
  and the *Direct connection* (or Session pooler) URL for the GitHub secrets.

## 2. Vercel project
- New Project → import `bejr1833/jgm-website` → **Root Directory: `backend`**.
- Environment variables:
  - `SECRET_KEY`: a long random string
  - `DEBUG`: `False`
  - `DATABASE_URL`: the pooled URL (Neon adds it)
  - `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`: `https://jgm.church,https://www.jgm.church`
  - `ALLOWED_HOSTS`: your custom domain, e.g. `api.jgm.church` (the `*.vercel.app` addresses are added automatically)
  - Copy the rest from Render: `YOUTUBE_API_KEY`, `BREVO_*`, `PRAYER_SHEET_*`, Razorpay keys.

## 3. GitHub secrets (repo → Settings → Secrets and variables → Actions)
- `DATABASE_URL`: the new database's **direct** URL. "Migrate database" runs migrations with it on every backend change to main.
- `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_PASSWORD`, `DJANGO_SUPERUSER_EMAIL`: optional; creates the first admin.
- `OLD_DATABASE_URL`: Render database → *External Database URL*. Only for the one-off copy.
- `YOUTUBE_API_KEY`: optional; used by the "Live status" checker.

## 4. Move the data
Actions → **Copy database to new host** → Run workflow → type `COPY`. Then run
**Migrate database** once.

## 5. Point the website at it
Send the new backend address so `frontend/js/config.js` and the
Content-Security-Policy in `render.yaml` can be updated. Then retire
`jgm-backend` and `jgm-db` on Render.
