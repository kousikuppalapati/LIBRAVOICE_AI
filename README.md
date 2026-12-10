# LibraVoice

LibraVoice helps students find academic books, check copy availability and locate shelves. Staff can maintain titles, physical inventory and library knowledge. FastAPI connects the browser and Exotel AgentStream to Gemini Live.

## Running on Windows

From the repository root, create a Python 3.12 environment and install the API dependencies.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt httpx
Copy-Item backend/.env.example backend/.env
cd backend
..\.venv\Scripts\python.exe auth.py
~~~

Put the resulting hash in ADMIN_PASSWORD_HASH in the local backend environment file. Configure the Gemini models and server-side key there. Start the API from backend so SQLite resolves relative to the correct folder.

~~~powershell
..\.venv\Scripts\python.exe -m uvicorn main:app --port 8000
~~~

In a second terminal, start the frontend.

~~~powershell
cd frontend
npm ci
npm run dev
~~~

Open the local address printed by Vite. Use the same hostname for the frontend and API so browser cookie rules permit administrator sessions. Set CORS_ORIGINS to the exact frontend origin. The default API base is http://localhost:8000 in development. Set VITE_API_BASE_URL when deploying a live API.

## Project guide

- backend contains FastAPI, ORM models, seed data, access control, library services and the Exotel and Gemini adapters.
- frontend contains the React interface, the public catalogue snapshot and Vite configuration.
- backend/tests exercises the ASGI application with an isolated database.
- tests/browser_workflow.py starts isolated local services for the staff browser test.
- docs/screenshots contains verified desktop and mobile views of the public release.

See [architecture](ARCHITECTURE.md), [deployment and phone acceptance](DEPLOYMENT.md), [security](SECURITY.md), [test results](TEST_REPORT.md) and [implementation status](IMPLEMENTATION_STATUS.md).
