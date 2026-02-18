# EntryBee MVP

EntryBee is a full-stack MVP for event check-ins using webcam barcode/QR scanning from a web app.

## Repo Structure

- `backend/` FastAPI + SQLite API
- `frontend/` React + TypeScript + Vite web app
- `bot/` Telegram bot (calls backend API only)

## Prerequisites

- Python 3.10+
- Node.js 18+
- npm
- Telegram bot token (for bot service)

## 1) Run Backend (Terminal 1)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

- `http://localhost:8000/health`

## 2) Run Frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev -- --host
```

Open:

- `http://localhost:5173`

## 3) Run Telegram Bot (Terminal 3)

```bash
cd bot
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python bot.py
```

## Local Scanning Test

1. Start backend + frontend.
2. Open Scanner page.
3. Enter an `event_id` (example: `orientation-2026`).
4. Click `Start camera`.
5. Show a student barcode/QR to webcam.

Expected feedback:

- `checked_in` -> first successful check-in
- `already_checked_in` -> duplicate scan with original timestamp
- `invalid_unknown` -> if roster exists and student is not in it

## Phone Testing (Same Network)

1. Run frontend with `--host` and backend on `0.0.0.0`.
2. Open frontend from phone using your laptop LAN IP: `http://<your-lan-ip>:5173`.
3. Set frontend API base URL to backend LAN address if needed.

Important:

- Camera access usually requires secure context.
- `localhost` is treated as secure in modern browsers.
- For non-localhost URLs on phone, HTTPS is often required (especially stricter mobile browser environments).

## API Summary

- `POST /api/checkin` body: `{ "event_id": "...", "student_id": "...", "device_id": "..." }`
- `GET /api/stats?event_id=...`
- `GET /api/absent?event_id=...`
- `GET /api/checkedin?event_id=...`
- `GET /api/last?event_id=...&n=10`
- `GET /health`

## Optional Roster Seed

Import roster from CSV or Excel (`.xlsx`):

```bash
cd backend
python scripts/import_roster.py --file data/roster.csv
# or
python scripts/import_roster.py --file data/roster.xlsx
```

CSV format:

```csv
event_id,student_id,name
orientation-2026,12345678,Alice Lee
orientation-2026,87654321,Bob Tan
```

## Caveats

- No authentication in MVP.
- SQLite is fine for MVP/local pilot but not intended for high-concurrency production workloads.
- Scanner performance varies by camera quality, lighting, and barcode size.
