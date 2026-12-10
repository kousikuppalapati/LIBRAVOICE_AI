# Test report

Seven backend tests passed on the isolated local Python environment. They cover repeat initialization, catalogue search and physical-copy counts, legacy schema preservation, administrator login and logout, protected endpoint and WebSocket rejection, transactional inventory updates, duplicate-copy rejection and a simulated Exotel call with a mocked Gemini session. The simulation delivered one greeting, passed inbound PCM to the provider fixture and finalized the database session.

The local staff browser workflow passed in Edge. It exercised a protected-route redirect, login, book and physical-copy creation, student lookup of the new copy, authenticated live WebSocket connection and logout. Frontend lint, strict TypeScript and the Vite production build passed.

The Vercel public catalogue release was tested in headless Edge at 1440 and 390 pixels wide. Ten direct routes at each width passed page rendering, horizontal overflow and browser error checks. Search found the expected title at both sizes. Screenshots are in docs/screenshots.

Run from the indicated directories on Windows.

~~~powershell
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ../frontend
npm run lint
npm run build
cd ..
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe tests/browser_workflow.py
~~~

The browser workflow needs Edge installed, Node and frontend dependencies. Local backend tests used Python 3.13. GitHub Actions uses Python 3.12. A physical call, real Gemini responses, production admin access, provider failure coverage and PostgreSQL persistence have not been verified.

## Advanced voice release checks

Eleven backend tests passed locally, including a simulated interruption carrying stale PCM in the same Gemini frame. The test verified that Exotel received a clear event and only the new response audio after it. Stream conversion produced identical samples across uneven packet boundaries at the tested rates. A separate test verified deterministic demo generation and unchanged live call counts.

The staff browser workflow exercised the authenticated command centre, persisted agent preferences, desktop and mobile navigation and a complete simulated demo call. Production bundle checks use tests/public_release.py. Screenshots of the landing page, isolated demo and authenticated command centre are in docs/screenshots. The source SQLite snapshot was copied into an empty in-memory database during a migration rehearsal. The counts were 48 titles, 193 copies, seven policy records and zero calls or transcripts. A second import correctly refused the nonempty destination. The PostgreSQL migration itself awaits database selection.

The Render readiness endpoint returned HTTP 200 over public HTTPS with voice disabled and database disconnected. The advanced audio tests use a deterministic provider fixture. English, Telugu, Hindi, mixed-language speech, real caller playback, provider usage and sustained PSTN latency require live verification.

## Website voice and staff tools

The deterministic browser WebSocket test checks the greeting request, inbound microphone PCM and removal of stale audio after an interruption. The published-catalogue test compares all title IDs, names and copy counts against the public website and checks the export contains only library tables. Additional tests cover CSV authorization, preview, validation, duplicate handling and post-call summary evidence IDs. Browser release checks exercise the desktop and mobile title-to-assistant flow. Captured screenshots are in docs/screenshots. These checks do not exercise a live Gemini account or a telephone line.
