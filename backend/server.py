"""Render entry point. Bring up transport before the operator connects storage."""
import os
from fastapi import FastAPI
from fastapi.responses import JSONResponse

if os.getenv("APP_ENV") == "provisioning":
    # Only the three published catalogue tables are included in this read-only image.
    os.environ["DATABASE_URL"] = "sqlite:///file:/app/published.db?mode=ro&immutable=1&uri=true"
    from fastapi import WebSocket
    from fastapi.middleware.cors import CORSMiddleware
    from gemini import get_gemini_service
    from limits import run_voice
    from main import browser_voice_session

    public_origin = "https://libravoice.vercel.app"
    app = FastAPI(title="LibraVoice deployment readiness", docs_url=None, redoc_url=None, openapi_url=None)

    app.add_middleware(CORSMiddleware, allow_origins=[public_origin], allow_methods=["GET"])

    @app.websocket("/ws/voice")
    async def published_voice(websocket: WebSocket):
        if websocket.headers.get("origin") != public_origin:
            await websocket.close(code=1008)
            return
        await run_voice(websocket, browser_voice_session)

    @app.get("/health")
    def health():
        return {"service":"LibraVoice","status":"awaiting_configuration","database":{"connected":False},
                "voice_enabled":get_gemini_service().is_configured,"catalogue_source":"published_snapshot"}

    @app.api_route("/{path:path}",methods=["GET","POST","PUT","DELETE","PATCH"])
    def unavailable(path: str):
        return JSONResponse({"detail":"Library backend is awaiting production configuration."},status_code=503)
else:
    from main import app
