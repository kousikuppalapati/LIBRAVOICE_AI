# Security

Server secrets, SQLite data, virtual environments, build outputs and raw archives are excluded from Git. The Docker build context accepts Python source and the dependency manifest. Rotate the Gemini key supplied in the archive before public backend deployment.

Staff authentication uses a salted scrypt password hash, an HTTP-only opaque session cookie with a one-hour expiry, logout invalidation, a single-worker login limit and an origin check on staff writes. Production requires secure cookies. Protected HTTP endpoints enforce authorization server-side. Browser WebSockets validate the frontend origin. Transcript subscriptions additionally require a valid staff session. Exotel uses dedicated Basic authentication over WSS.

The API bounds voice sessions and chat use. Telephone numbers are masked and DTMF digits are excluded from logs. Completed transcript utterances redact common email and numeric patterns. Redaction cannot recognize all personal information. Audio recordings are not written by the bridge. In production, expired transcript rows are purged hourly according to TRANSCRIPT_RETENTION_DAYS. The bounded live replay buffer lasts for the process lifetime and is separately limited to the last 250 events. Staff currently share one administrator role.

The public snapshot contains only catalogue records. Keep transcripts, diagnostic exports, raw database backups and Exotel applet credentials private.
