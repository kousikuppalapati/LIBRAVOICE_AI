"""Exercise the real ASGI app against an isolated database without provider calls."""
import os
import tempfile
import unittest
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///" + (Path(tmp.name) / "library.db").as_posix(),
                  GEMINI_API_KEY="", APP_ENV="test", CORS_ORIGINS="http://localhost:5173")
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import create_engine, text
from unittest.mock import patch
from main import app
from auth import hash_password
from database import init_db, engine


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        engine.dispose()
        tmp.cleanup()

    def test_seed_is_idempotent(self):
        init_db()
        titles = self.client.get("/api/books").json()
        self.assertEqual(len(titles), 48)
        self.assertEqual(sum(b["total_copies"] for b in titles), 193)
        self.assertEqual(len(self.client.get("/api/branches").json()), 8)

    def test_legacy_data_preserved(self):
        old = create_engine("sqlite://")
        with old.begin() as c:
            c.execute(text("create table books (title text)"))
            c.execute(text("insert into books values ('legacy record')"))
        with patch("database.engine", old), self.assertRaises(RuntimeError):
            init_db()
        with old.connect() as c:
            self.assertEqual(c.scalar(text("select title from books")), "legacy record")
        old.dispose()

    def test_admin_lifecycle(self):
        salt = os.urandom(16)
        password = os.urandom(18).hex()
        with patch.dict(os.environ, ADMIN_PASSWORD_HASH=salt.hex()+"$"+hash_password(password,salt)):
            self.assertEqual(self.client.get("/api/calls").status_code,401)
            self.assertEqual(self.client.post("/api/auth/login",json={"password":password}).status_code,403)
            origin={"origin":"http://localhost:5173"}
            self.assertEqual(self.client.post("/api/auth/login",json={"password":password},headers=origin).status_code,200)
            self.assertEqual(self.client.get("/api/calls").status_code,200)
            self.assertEqual(self.client.post("/api/auth/logout",headers=origin).status_code,200)
            self.assertEqual(self.client.get("/api/analytics/overview").status_code,401)

    def test_websocket_access(self):
        for path in ("/ws/voice","/ws/transcripts","/ws/exotel"):
            with self.subTest(path=path), self.assertRaises(WebSocketDisconnect):
                with self.client.websocket_connect(path):
                    pass

    def test_search_and_copy_details(self):
        result=self.client.get("/api/books/search",params={"q":"intelligence"}).json()
        self.assertTrue(result)
        book=self.client.get("/api/books/"+str(result[0]["id"])).json()
        self.assertEqual(book["total_copies"],len(book["copies"]))

    def test_inventory_and_authorization(self):
        import secrets, time
        from auth import sessions
        fields = {"title":"Maintenance test","author":"Test author","branch":"IT","category":"Testing"}
        origin={"origin":"http://localhost:5173"}
        self.assertEqual(self.client.post("/api/admin/books",json=fields,headers=origin).status_code,401)
        cookie=secrets.token_urlsafe()
        sessions[cookie]=time.monotonic()+60
        headers={**origin,"cookie":"lv_admin="+cookie}
        try:
            book=self.client.post("/api/admin/books",json=fields,headers=headers)
            self.assertEqual(book.status_code,201)
            title_id=book.json()["id"]
            endpoint=f"/api/admin/books/{title_id}"
            fields["author"]="Updated"
            self.assertEqual(self.client.put(endpoint,json=fields,headers=headers).json()["author"],"Updated")
            copy={"accession_number":"test-accession","availability_status":"AVAILABLE","floor":"First","shelf_number":"1","rack_number":"1","department":"IT"}
            result=self.client.post(endpoint+"/copies",json=copy,headers=headers)
            self.assertEqual(result.status_code,201)
            self.assertEqual(self.client.post(endpoint+"/copies",json=copy,headers=headers).status_code,409)
            self.assertEqual(self.client.delete(endpoint,headers=headers).status_code,409)
            copy_id=result.json()["copies"][0]["copy_id"]
            copy["availability_status"]="ISSUED"
            self.assertEqual(self.client.put(f"/api/admin/copies/{copy_id}",json=copy,headers=headers).status_code,200)
            self.assertEqual(self.client.get(f"/api/books/{title_id}").json()["available_copies"],0)
        finally:
            sessions.pop(cookie,None)
            from database import SessionLocal
            from models import Book
            with SessionLocal() as db:
                record=db.query(Book).filter_by(title="Maintenance test").one_or_none()
                if record:
                    db.delete(record)
                    db.commit()

    def test_exotel_simulated_call(self):
        import asyncio, base64
        from contextlib import asynccontextmanager
        from unittest.mock import AsyncMock, MagicMock
        from types import SimpleNamespace
        from database import SessionLocal
        from models import CallSession

        inputs=[]
        class Session:
            async def send_realtime_input(self, **kwargs):
                inputs.append(kwargs)
            async def receive(self):
                await asyncio.Event().wait()
                yield None
        @asynccontextmanager
        async def connect(**kwargs):
            yield Session()
        provider=SimpleNamespace(is_configured=True,connect_live_session=connect)
        basic=base64.b64encode(b"fixture:local-only").decode()
        with patch.dict(os.environ,EXOTEL_WS_USER="fixture",EXOTEL_WS_PASSWORD="local-only"), patch("exotel.get_gemini_service",return_value=provider):
            with self.client.websocket_connect("/ws/exotel",headers={"authorization":"Basic "+basic}) as ws:
                ws.send_json({"event":"connected"})
                ws.send_json({"event":"start","stream_sid":"S1","start":{"call_sid":"UNIT-CALL","media_format":{"sample_rate":8000}}})
                ws.send_json({"event":"media","media":{"payload":base64.b64encode(bytes(320)).decode()}})
                ws.send_json({"event":"stop"})
                # Await endpoint completion before TestClient tears down its ASGI task.
                from main import transcript_manager
                import time
                for _ in range(100):
                    with SessionLocal() as db:
                        call=db.query(CallSession).filter_by(call_id="UNIT-CALL").one_or_none()
                        if call and call.status=="COMPLETED":
                            break
                    time.sleep(.01)
                else:
                    self.fail("Call did not finalize.")
        self.assertEqual(len([x for x in inputs if "text" in x]),1)
        self.assertTrue(any("audio" in x for x in inputs))
        self.assertTrue(any(e["type"]=="call.ended" and e["call_id"]=="UNIT-CALL" for e in transcript_manager._recent))

    def test_barge_in_discards_audio_and_resumes(self):
        import asyncio, base64, time
        from types import SimpleNamespace
        from contextlib import asynccontextmanager
        from unittest.mock import AsyncMock
        from google.genai import types
        from main import transcript_manager

        class Session:
            def __init__(self):
                self.greeting = asyncio.Event()
                self.sent = False
            async def send_realtime_input(self, **data):
                if "text" in data:
                    self.greeting.set()
            async def receive(self):
                await self.greeting.wait()
                if self.sent:
                    await asyncio.Event().wait()
                self.sent = True
                for sample, interrupted in [(1800, False),(3100, True),(600, False)]:
                    audio = sample.to_bytes(2,"little",signed=True)*9600
                    content = types.LiveServerContent(
                        interrupted=interrupted, turn_complete=True,
                        model_turn=types.Content(parts=[types.Part(inline_data=types.Blob(data=audio,mime_type="audio/pcm"))]))
                    yield types.LiveServerMessage(server_content=content)

        @asynccontextmanager
        async def connect(**kwargs):
            yield Session()
        provider=SimpleNamespace(is_configured=True,connect_live_session=connect)
        basic=base64.b64encode(b"fixture:local-only").decode()
        with patch.dict(os.environ,EXOTEL_WS_USER="fixture",EXOTEL_WS_PASSWORD="local-only"), patch("exotel.get_gemini_service",return_value=provider):
            with self.client.websocket_connect("/ws/exotel",headers={"authorization":"Basic "+basic}) as ws:
                ws.send_json({"event":"start","stream_sid":"S2","start":{"call_sid":"UNIT-BARGE"}})
                seen_clear=False
                while True:
                    msg=ws.receive_json()
                    if msg["event"]=="clear":
                        seen_clear=True
                    elif msg["event"]=="media":
                        pcm=base64.b64decode(msg["media"]["payload"])
                        value=int.from_bytes(pcm[:2],"little",signed=True)
                        self.assertEqual(value,600 if seen_clear else 1800)
                        if seen_clear:
                            break
                ws.send_json({"event":"stop"})
                for _ in range(100):
                    if any(e["call_id"]=="UNIT-BARGE" and e["type"]=="call.ended" for e in transcript_manager._recent):
                        break
                    time.sleep(.01)
        timings=[e["elapsed_ms"] for e in transcript_manager._recent if e["call_id"]=="UNIT-BARGE" and e["type"]=="audio.first_sent"]
        self.assertEqual(len(timings),1)
        self.assertGreaterEqual(timings[0],0)

    def test_demo_is_reproducible_and_separate(self):
        from demo import demo_report
        from database import SessionLocal
        from models import CallSession
        with SessionLocal() as db:
            before=db.query(CallSession).count()
            report=demo_report()
            self.assertEqual(report,demo_report())
            self.assertTrue(300<=len(report["calls"])<=500)
            self.assertEqual(len({c["started"][:10] for c in report["calls"]}),30)
            self.assertTrue(all(c["id"].startswith("DEMO-") for c in report["calls"]))
            self.assertEqual(db.query(CallSession).count(),before)

    def test_stream_resampling_packet_boundaries(self):
        from audio_utils import StreamResampler
        from array import array
        data=array("h", [2000,-2000]*750).tobytes()
        for rates in [(8000,16000),(24000,8000),(24000,16000)]:
            expected=StreamResampler(*rates).convert(data)
            chunked=StreamResampler(*rates)
            self.assertEqual(expected,b"".join(chunked.convert(data[i:i+73]) for i in range(0,len(data),73)))
            self.assertEqual(len(expected),2*((len(data)//2)*rates[1]//rates[0]))

    def test_insight_review_and_percentiles(self):
        from insights import save_report
        from auth import sessions
        import time,secrets
        token=secrets.token_urlsafe()
        sessions[token]=time.monotonic()+60
        headers={"origin":"http://localhost:5173","cookie":"lv_admin="+token}
        try:
            save_report("UNIT-INSIGHT","COMPLETED",[{"tool":"get_book_availability","title":"Fixture","elapsed_ms":40,"issue":"All copies unavailable"}],350)
            self.assertEqual(self.client.get("/api/admin/insights").status_code,401)
            report=self.client.get("/api/admin/insights",headers=headers).json()
            self.assertTrue(any(i["call_id"]=="UNIT-INSIGHT" for i in report["issues"]))
            self.assertIsNone(report["tools"]["p95"])
            url="/api/admin/insights/UNIT-INSIGHT/review"
            self.assertEqual(self.client.put(url,headers=headers,json={"resolved":True,"note":"Reviewed"}).status_code,200)
            reviews=self.client.get("/api/admin/insights",headers=headers).json()["issues"]
            self.assertTrue(next(i for i in reviews if i["call_id"]=="UNIT-INSIGHT")["resolved"])
        finally:
            sessions.pop(token,None)

    def test_browser_audio_greeting_interrupt_and_input(self):
        import asyncio
        from contextlib import asynccontextmanager
        from types import SimpleNamespace
        from google.genai import types

        inputs = []
        class Session:
            async def send_realtime_input(self, **kwargs):
                inputs.append(kwargs)
            async def receive(self):
                if len(inputs) < 2:
                    await asyncio.sleep(.01)
                    return
                if len(inputs) > 2:
                    await asyncio.Event().wait()
                inputs.append({"finished": True})
                for interrupted, pcm in [(True,b"old!"), (False,b"new!")]:
                    yield types.LiveServerMessage(server_content=types.LiveServerContent(
                        interrupted=interrupted, model_turn=types.Content(parts=[
                            types.Part(inline_data=types.Blob(data=pcm,mime_type="audio/pcm"))])))
        @asynccontextmanager
        async def connect():
            yield Session()
        provider = SimpleNamespace(is_configured=True, live_model="fixture", connect_live_session=connect)
        with patch("main.get_gemini_service",return_value=provider):
            with self.client.websocket_connect("/ws/voice",headers={"origin":"http://localhost:5173"}) as ws:
                self.assertEqual(ws.receive_json()["type"], "session_started")
                ws.send_bytes(bytes(640))
                self.assertEqual(ws.receive_json()["type"], "interrupted")
                self.assertEqual(ws.receive_bytes(), b"new!")
                ws.close()
                from limits import active
                import time
                for _ in range(100):
                    if not active:
                        break
                    time.sleep(.01)
                self.assertFalse(active)
        self.assertIn("Welcome", inputs[0]["text"])
        self.assertEqual(inputs[1]["audio"].data, bytes(640))

    def test_published_catalogue_matches_website(self):
        import sqlite3, json
        root=Path(__file__).resolve().parents[2]
        from contextlib import closing
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript((root/"backend/published_catalogue.sql").read_text(encoding="utf-8"))
            titles=json.loads((root/"frontend/src/catalogue.json").read_text(encoding="utf-8"))
            published=db.execute("select books.id,title,count(book_copies.id) from books left join book_copies on books.id=book_id group by books.id").fetchall()
            self.assertEqual(sorted(published),sorted((b["id"],b["title"],b["total_copies"]) for b in titles))
            tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
            self.assertEqual(tables, {"books","book_copies","library_information"})

    def test_summary_evidence_validation(self):
        import asyncio
        from database import SessionLocal
        from insights import SummaryJob
        from models import CallSession,CallTranscript
        from summaries import process_one
        for state in ("complete","failed"):
            call_id="SUMMARY-"+state
            with SessionLocal.begin() as db:
                db.add(CallSession(call_id=call_id,status="COMPLETED"))
                db.flush()
                for speaker in ("CALLER","AI"):
                    db.add(CallTranscript(call_id=call_id,transcript_id=call_id+speaker,speaker=speaker,transcript_text="Opening hours"))
                db.add(SummaryJob(call_id=call_id))
            async def generate(source,schema):
                return schema(purpose="Hours",main_questions=["When is the library open?"],outcome="Answered",
                              languages=["English"],unresolved=[],evidence_ids=[call_id+"AI" if state=="complete" else "unknown"])
            self.assertTrue(asyncio.run(process_one(generate)))
            with SessionLocal() as db:
                self.assertEqual(db.get(SummaryJob,call_id).state,state)
                self.assertEqual(db.query(CallTranscript).filter_by(call_id=call_id).count(),2)

    def test_csv_import_preview_and_rollback(self):
        from auth import sessions
        from database import SessionLocal
        from models import Book
        import time,secrets
        token=secrets.token_urlsafe()
        sessions[token]=time.monotonic()+60
        headers={"origin":"http://localhost:5173","cookie":"lv_admin="+token}
        path="/api/admin/catalogue-import"
        csv="title,author,branch,category\nCSV fixture,Library,IT,Reference"
        try:
            body={"content":csv,"apply":False}
            self.assertEqual(self.client.post(path,json=body,headers={"origin":headers["origin"]}).status_code,401)
            self.assertEqual(len(self.client.post(path,json=body,headers=headers).json()["rows"]),1)
            body.update(apply=True, content=csv+"\nBad,Library,UNKNOWN,Reference")
            self.assertEqual(self.client.post(path,json=body,headers=headers).status_code,422)
            with SessionLocal() as db:
                self.assertFalse(db.query(Book).filter_by(title="CSV fixture").count())
            body["content"]=csv
            self.assertEqual(len(self.client.post(path,json=body,headers=headers).json()["rows"]),1)
            self.assertEqual(self.client.post(path,json=body,headers=headers).json()["skipped"],1)
        finally:
            sessions.pop(token,None)
            with SessionLocal.begin() as db:
                db.query(Book).filter_by(title="CSV fixture").delete()
