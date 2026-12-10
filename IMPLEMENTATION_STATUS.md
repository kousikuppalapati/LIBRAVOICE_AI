# Implementation status

## Deployed

Private GitHub repository and Vercel frontend. Public routes include /, /catalogue, /catalogue/:id, /collections, /assistant, /about, /how-it-works and /help. The production catalogue snapshot has 48 titles, 193 copies and eight branches. Production AI and staff operations await backend connection.

## Implemented in source

Staff login, overview/analytics, live telephone events with bounded replay, paginated call history, transcript detail, title creation and editing, safe deletion of empty titles, physical copy creation and editing, branch summaries and library policy editing. Database mutations and audit records commit together. Startup preserves unsupported legacy schemas. Exotel Basic authentication, greeting trigger, transcript disclosure, redaction, session bounds and deterministic simulation are in place. The telephone and browser adapters retain the Gemini integration.

## Remaining work

- Finish CSV workflows, editable branch and agent configuration, unanswered-query tracking and extended demand analytics.
- Complete live event coverage for tool activity and partial speech, replay recovery beyond the process buffer, live session controls and remaining privacy operations.
- Complete legacy data migration tooling, role differentiation, dynamic library contact configuration and broader provider failure and accessibility coverage.
- Deploy and verify a dedicated long-running backend and persistent PostgreSQL. Configure the rotated Gemini key, production domains and Exotel test applet.
- Complete real microphone, telephone and restart-persistence acceptance. See TEST_REPORT.md for the current coverage.

## Advanced voice and design release

The public application now includes a LibraVoice-branded gradient hero, animated microphone-to-library pipeline, mobile menu, catalogue filters and grid/list views. The separate /demo route runs a reproducible 409-call synthetic dataset across 30 days. Demo records are generated in isolated in-memory SQLite from the seed catalogue and published as a synthetic JSON report. Simulation uses no microphone, telephone number, production database or Gemini session.

The authenticated call command centre receives snapshots of active calls, queued events, partial and final transcripts, tool execution events and transport timings. Post-call records include tool lookups, lookup issues and first outbound audio timing. These are deterministic observations. Audible greeting latency at the handset and real multilingual conversations require PSTN acceptance. Staff can review and resolve recorded lookup issues, inspect most-retrieved titles and filter measured median and p95 tool and first-audio timings by period. The staff agent settings page configures greetings, response style and silence reminder intervals. PCM conversion preserves phase across packets and resets queued playback state on interruption.

A free Singapore web service in Render My Workspace serves the readiness endpoint at https://libravoice-api.onrender.com/health. The owner deferred the PostgreSQL decision. No Render database was provisioned, and live call routing, provider secrets and the SQLite-to-PostgreSQL migration remain pending. Keep the existing Exotel flow active until the new backend passes acceptance. Snapshot mode remains appropriate for the deployed Vercel frontend.

Still open: verified code-switching and handset audio latency, sustained silence and farewell testing on noisy lines, richer language and unanswered-query analytics, AI-generated conversation summaries, complete accessibility and provider-failure regression coverage, CSV maintenance and editable branch records.

## Website and browser voice release

The catalogue, title profiles, assistant, guide, staff navigation and operations screens share the landing-page theme. Staff can preview and import catalogue CSV, export titles, review audit events, inspect service configuration and enable evidence-linked Gemini summaries after telephone calls. The published catalogue can support browser voice before persistent storage is selected. Real Gemini speech, multilingual quality, two physical telephone calls and production staff persistence still require operator acceptance. The complete extended brief has not passed acceptance.
