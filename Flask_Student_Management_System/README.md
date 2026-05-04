# Student Record Management System (Green Campus)

A tiny, beginner-friendly Student Record Management System built with Flask and SQLite.

Features
- Admin login (default: `admin` / `admin123`)
- Add, edit, delete student records (admin)
- Search students in admin dashboard
- Student lookup by class (4th–8th) + roll number
- Marks for Maths, Science, and English (0–100)
- Tailwind-based green UI (CDN)

Quickstart

1. Create a Python virtual environment (recommended):

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python app.py
```

4. Open in browser: `http://127.0.0.1:5000`

Default admin credentials can be changed via env vars: `ADMIN_USERNAME` and `ADMIN_PASSWORD`.

Files of interest
- `app.py` — Flask app and routes
- `templates/` — HTML templates using Tailwind CDN
- `students.db` — SQLite DB (auto-created)
- `plan.md` — Implementation plan

Notes
- This app ships as a development server; for production, use a WSGI server.
- Student roll numbers are unique per school (global unique constraint).

License
- Use freely for learning and demos.
