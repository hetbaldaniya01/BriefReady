# BriefReady backend

FastAPI + SQLAlchemy + SQLite. Start it with `start.bat` (or `python run.py` from the project root).

- `app/main.py`: creates the app, registers routes, serves the built website.
- `app/api/`: `auth.py`, `projects.py` (owner side), `shared.py` (client side, token-gated), `dashboard.py`.
- `app/services.py`: business rules (analysis merge, answers and history, brief generation, sharing, scope comparison).
- `app/ai/`: analysis engine. Deterministic rules, evidence verification, an optional LLM client with timeouts and retries, and clarification questions. Run it alone with `python -m app.ai.cli samples/ecommerce.txt`.
- `app/pdf.py`: branded brief PDF.
- `app/config.py`: reads settings from environment variables and `backend/.env`.
- `tests/`: automated tests. Run them with `test.bat`.
