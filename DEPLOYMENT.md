# Deployment

The public frontend is at https://libravoice.vercel.app. The private GitHub repository is invalid-52/libravoice. Vercel builds the frontend directory with the Vite preset and SPA rewrites. In snapshot mode the catalogue works independently and the assistant reports the missing live connection.

## API and PostgreSQL

Use a dedicated long-running container service with WSS support and a persistent PostgreSQL database. Set the build context to backend and use the included Dockerfile. The entrypoint starts one Uvicorn worker and honors PORT. Configure TLS termination at the host and turn off header, audio and body logging. A sleeping host can miss the beginning of incoming calls.

Use APP_ENV=production and configure DATABASE_URL with the postgresql+psycopg driver, exact HTTPS CORS_ORIGINS, ADMIN_PASSWORD_HASH, GEMINI_API_KEY, GEMINI_MODEL, GEMINI_LIVE_MODEL, EXOTEL_WS_USER and EXOTEL_WS_PASSWORD. Use a freshly rotated Gemini key. Set the duration, concurrency, retention and chat limits in the backend environment example. Generate the administrator hash using the prompt in backend/auth.py. Keep server secrets in the hosting dashboard.

First startup creates missing tables and seeds empty collections. Back up any existing database before migration. Legacy layouts that require an offline migration stop startup and preserve existing records. The supplied SQLite catalogue has zero call records. Verify title and copy counts and verify edited inventory after a service restart. Use the backend /health endpoint. Configure VITE_API_BASE_URL on Vercel, rebuild and repeat the login, catalogue and browser voice tests. Prefer API and frontend under the same parent domain for browsers that block third-party cookies.

## Exotel acceptance

Record the old applet flow and endpoint for rollback. Create a separate test flow. Configure its Voicebot Applet with the HTTPS backend hostname using WSS and path /ws/exotel. Use Exotel Basic authentication with the dedicated server credentials. Exotel transmits the authorization header during the handshake. Verify the applet against the test flow before switching an existing phone line. [Exotel Voicebot documentation](https://docs.exotel.com/exotel-agentstream/voicebot-applet)

From the authorized test number, call the test line. Wait for the greeting and transcription disclosure without speaking. Ask whether *Artificial Intelligence: A Modern Approach* is available, then ask for the rack. Compare both answers with current inventory. Interrupt the response, ask a follow-up and hang up. In the staff application verify the call ended, the caller is masked and the transcript persisted. Repeat after a service restart to verify persistence. A production backend hostname and verified Exotel endpoint are pending.

## Render deployment

The dedicated LibraVoice Docker service is on the free Singapore instance in My Workspace. In provisioning mode only /health is available. The response reports awaiting_configuration. Render can spin down idle free services, so initial requests can incur a cold start. Free PostgreSQL expires after 30 days. A database choice is pending with the project owner. [Render free instance limits](https://render.com/docs/free)

After database approval, stop application writers and make a consistent SQLite backup. Supply the dedicated empty PostgreSQL connection through MIGRATION_DATABASE_URL, then run python migrate_sqlite.py PATH_TO_SNAPSHOT from backend before application seeding. The migration reads the source in read-only mode, rejects unknown schemas and nonempty destinations, preserves IDs and checks table counts within one transaction. Keep its source backup. Rehearse and compare destination contents before switching the service to production.

Enter backend secrets in the service Environment page. Switch APP_ENV from provisioning to production after the database is migrated. Verify health, origin restrictions, staff authorization and Exotel Basic authentication over TLS before setting VITE_API_BASE_URL on Vercel. The intended WSS address is wss://libravoice-api.onrender.com/ws/exotel. It is inactive in provisioning mode. Avoid configuring the production Exotel line until the test flow succeeds.

## Browser voice before persistent storage

The provisioning service exposes browser voice at /ws/voice to the production frontend origin. The container includes a read-only export of books, copies and published library information. The website identifies these as snapshot values. This mode accepts no staff writes, serves no telephone calls and stores no browser transcripts in the database. Audio is sent to Gemini for processing. Browser voice becomes available after a fresh GEMINI_API_KEY is saved in Render and the service restarts. Use a key from a free-tier project if billing has not been approved. A configured key must still pass a real audio test.
