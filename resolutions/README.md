# Resolved

A personal app for working on the seventy resolutions of Jonathan Edwards, one each day. It is separate from the church
website: nothing in `frontend/` or `backend/` uses it, and it has its own Vercel project with `resolutions/` as the root directory.

Plain HTML, CSS and JavaScript, with no build step. Run it locally with `python3 -m http.server -d resolutions 8080`.

- `data.js`: the resolutions, with a title, plain summary, practice and Bible reference for each
- `app.js`: every screen, storage, backup and calendar reminders
- `sw.js`: offline copy (bump `CACHE` if the file list changes)

Entries are kept in the browser's `localStorage` only. No account, server or tracking.
