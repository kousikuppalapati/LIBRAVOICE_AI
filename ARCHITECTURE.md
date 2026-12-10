# Architecture

The React frontend reads the FastAPI catalogue and branch endpoints. With a production API address configured, all inventory is fetched from the backend. The current public release uses an explicitly labelled catalogue snapshot exported from the supplied database. Only catalogue and shelf records were exported.

SQLAlchemy stores a title separately from its physical copies. Search and availability calculations read those records. Staff writes use the same database as the Gemini tools. Staff mutations record an audit entry in the same transaction. Unique accession numbers prevent duplicate copies.

The browser voice panel sends microphone audio to /ws/voice. Exotel uses its separate /ws/exotel adapter for bidirectional PCM, sample-rate conversion and provider control messages. Gemini Live uses server-side tools for catalogue and library knowledge. Call history persists in the database. Authenticated /ws/transcripts clients receive structured call and final transcript events with identifiers, timestamps and a sequence number.

Operate a single API worker. Voice admission, session credentials and the last 250 live events are process-local. Production PostgreSQL stores the catalogue, calls, final transcripts and audit records. Restarting the worker ends sessions and clears replay history. Browser voice sessions have separate audio transport and currently lack telephone-style history.
