# BriefReady

From unclear requests to approved project requirements.

BriefReady runs entirely on your own computer. The website, the database and the server all live in this folder. Nothing is hosted online.

Works on Windows, macOS and Linux. Read the guide for your system:

- Windows: **HOW-TO-RUN-WINDOWS.txt**. Double-click `start.bat`.
- macOS: **HOW-TO-RUN-MAC-LINUX.txt**. Double-click `start.command`.
- Linux: **HOW-TO-RUN-MAC-LINUX.txt**. Run `./start.sh`.

## Technology

| Part | Technology |
|---|---|
| Website | React, TypeScript, Tailwind CSS, Vite (built into `frontend/dist`) |
| Server | Python, FastAPI, served by uvicorn on port 8000 |
| Database | SQLite, stored in `backend/briefready.db` |
| Analysis | Rules engine (works offline). Optional AI via `LLM_API_KEY` |
| PDF | ReportLab |

The server listens on `0.0.0.0:8000`. It serves both the API and the website, so you only start one thing.

## Commands

| Task | Windows | macOS (double-click) | Linux / Terminal |
|---|---|---|---|
| Start | `start.bat` | `start.command` | `./start.sh` |
| Stop | `stop.bat` | `stop.command` | `./stop.sh` |
| Test | `test.bat` | `test.command` | `./test.sh` |
| Phone access (once) | `allow-mobile-access.bat` | allow Python in the firewall prompt | open the port in your firewall |

Any system with Python 3.10+ can also run `python run.py`, `python run.py stop`, or `python run.py test` (use `python3` on Mac and Linux).

## Developer mode (optional)

For live editing of the website, start the backend as above and, in a second window:

    cd frontend
    npm install
    npm run dev

Then open http://localhost:5173. Changes appear instantly. The dev server forwards `/api` to the backend on port 8000.

To rebuild the website after changing its code, run `npm run build` in `frontend/`. The start scripts build it automatically if `frontend/dist` is missing and Node.js is installed.

## Where things are stored

- `backend/briefready.db`: all accounts, projects, briefs and client feedback. Back up this file to keep your data.
- `backend/.env`: the private sign-in key, created on first start. Do not share it.
- `backend/.venv`: the Python packages, created on first start.

## Project layout

    run.py                     launcher used by every start/stop/test script
    start.bat, stop.bat, test.bat, allow-mobile-access.bat    Windows
    start.sh, stop.sh, test.sh                                macOS and Linux (Terminal)
    start.command, stop.command, test.command                 macOS (double-click)
    HOW-TO-RUN-WINDOWS.txt, HOW-TO-RUN-MAC-LINUX.txt          plain-language guides
    backend/
      app/                     FastAPI app, database models, business rules, AI engine
      tests/                   automated tests (pytest)
      requirements.txt         runtime packages
    frontend/
      src/                     React source code
      dist/                    built website (served by the backend)
    scripts/
      smoke_test.py            end-to-end check over HTTP (used by the test scripts)
      browser_test.py          optional: clicks through the site in headless Chrome

## Security notes

- Passwords are hashed with bcrypt. Sign-in uses signed tokens.
- Every project, requirement, question, brief and share is checked against the signed-in owner.
- Client review links are random, expire, and can be revoked. Client pages never show owner details.
- Uploads are limited to PDF and TXT files of up to 5 MB.
- Phone access is only possible on your local network. Keep your Wi-Fi set to a private network.

## Known limits

- Conflict detection is a heuristic. It flags two different deadlines or quantities, and a person decides whether they really clash.
- Scanned PDFs need OCR before upload.
- Password reset links are shown on screen, because there is no email service.
- There is no rate limiting or migration tool. The database tables are created automatically on first start.
