CODTECH Task-4 Project
---------------------

Folder layout:
- extension/        (Chrome extension files)
  - manifest.json
  - background.js
  - popup.html, popup.js
  - options.html
  - icons/

- backend/          (FastAPI backend)
  - app.py
  - requirements.txt
  - static/dashboard.html  (dashboard served by backend)

Setup:
1) Backend:
   - cd backend
   - python -m venv venv && source venv/bin/activate  (or use your OS equivalent)
   - pip install -r requirements.txt
   - uvicorn app:app --reload --host 127.0.0.1 --port 8000
   - Open http://127.0.0.1:8000/dashboard.html to view dashboard

2) Extension:
   - Open Chrome -> chrome://extensions -> Developer mode -> Load unpacked
   - Select the 'extension' folder (the manifest.json is inside it)
   - The extension will queue events locally and attempt to POST to the backend at http://127.0.0.1:8000/api/heartbeat

Notes:
- This is a reference implementation; adjust IDs, security, CORS, and production deployment as needed.
