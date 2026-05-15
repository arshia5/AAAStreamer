# AAA Streamer

AAA Streamer has a FastAPI backend and a Vite React frontend.

## Requirements

- Python 3.12 or compatible Python 3
- Node.js and npm
- PostgreSQL running locally

## Backend Setup

From the project root:

```bash
cd backend
```

Create or update `backend/.env`. A local example is:

```env
DATABASE_URL=postgresql://arshia:Arshia55@localhost:5432/stream_db
SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30
CORS_ALLOW_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
SENTIMENT_MODEL_DIR=ml/sentiment/best_model
SENTIMENT_MAX_LENGTH=128
```

Install Python dependencies if needed:

```bash
./venv/bin/pip install -r requirements.txt
```

Run database migrations:

```bash
./venv/bin/alembic upgrade head
```

Start the backend:

```bash
./venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

## Frontend Setup

Open a second terminal from the project root:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

The local frontend API URL is configured in `frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

The frontend will usually be available at:

```text
http://localhost:5173
```

## Local Connection

For the current same-device setup:

- Backend runs on `http://127.0.0.1:8000`
- Frontend runs on `http://localhost:5173`
- Frontend requests go to `VITE_API_URL=http://127.0.0.1:8000`
- Backend allows the frontend through `CORS_ALLOW_ORIGINS`

If you change the backend port, update `frontend/.env.local` to match.

## Common Issues

If `npm run dev` fails with `vite: command not found`, install frontend dependencies:

```bash
cd frontend
npm install
npm run dev
```

If the frontend cannot reach the backend, confirm the backend is running on port `8000` and that `frontend/.env.local` contains:

```env
VITE_API_URL=http://127.0.0.1:8000
```

If the backend cannot connect to PostgreSQL, check `DATABASE_URL` in `backend/.env` and make sure the database exists.
