"""Synthetic demonstration database, rebuilt deterministically without provider access."""
import json
import random
import sqlite3
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from seed import SEED_BOOKS

ANCHOR = date(2026, 12, 9)


def demo_report():
    rng = random.Random(7241)
    calls = []
    for day in range(30):
        date_ = ANCHOR - timedelta(days=29-day)
        volume = rng.randrange(4,10) if date_.weekday() >= 5 else rng.randrange(13,19)
        for index in range(volume):
            title, author, _, branch, subject, _, _, _, statuses = rng.choice(SEED_BOOKS)
            language = rng.choices(["English","Telugu","Hindi","Telugu-English","Hindi-English"], [40,16,12,20,12])[0]
            status = rng.choices(["COMPLETED","DISCONNECTED","FAILED"],[85,11,4])[0]
            start = datetime.combine(date_, time(3),timezone.utc) + timedelta(minutes=int(rng.triangular(0,650,210)))
            duration = rng.randrange(1,9) if status == "FAILED" else int(rng.triangular(15,250,75))
            calls.append({"id":f"DEMO-{day:02}-{index:02}", "started":start.isoformat(),"title":title,"author":author,
                          "branch":branch,"subject":subject,"language":language,"status":status,"duration":duration,
                          "available":statuses.count("AVAILABLE"),"latency":None if status=="FAILED" else int(rng.triangular(260,1800,650))})
    db = sqlite3.connect(":memory:")
    try:
        db.execute("create table demo_calls(id text primary key, started text, status text, duration integer, payload text)")
        db.executemany("insert into demo_calls values(?,?,?,?,?)", [(c["id"],c["started"],c["status"],c["duration"],json.dumps(c)) for c in calls])
        return {"mode":"synthetic","through":ANCHOR.isoformat(),
                "calls":[json.loads(row[0]) for row in db.execute("select payload from demo_calls order by started desc, id")]}
    finally:
        db.close()


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1]/"frontend/public/demo-report.json"
    target.write_text(json.dumps(demo_report(),separators=(",",":"),ensure_ascii=False),encoding="utf-8")
