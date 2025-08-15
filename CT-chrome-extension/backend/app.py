from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3, time, os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI(title="FocusTrack Backend")
if not os.path.exists('static'):
    os.makedirs('static', exist_ok=True)
app.mount("/", StaticFiles(directory="static", html=True), name="static")

DB='focus.db'
def db():
    return sqlite3.connect(DB)

def init():
    con=db(); cur=con.cursor()
    cur.executescript('''
    CREATE TABLE IF NOT EXISTS sessions(
      id INTEGER PRIMARY KEY,
      domain TEXT NOT NULL,
      started_at INTEGER NOT NULL,
      duration_sec INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS overrides(
      domain TEXT PRIMARY KEY,
      score INTEGER NOT NULL
    );
    ''')
    con.commit(); con.close()
init()

class Event(BaseModel):
    domain: str
    started_at: int
    duration_sec: int

class Queue(BaseModel):
    events: list[Event]

@app.post('/api/heartbeat')
def heartbeat(q: Queue):
    con=db(); cur=con.cursor()
    cur.executemany("INSERT INTO sessions(domain,started_at,duration_sec) VALUES(?,?,?)",
                    [(e.domain, e.started_at, e.duration_sec) for e in q.events])
    con.commit(); con.close()
    return {'stored': len(q.events)}

@app.get('/api/summary')
def summary(range: str = 'day'):
    now=int(time.time())
    window = 86400 if range=='day' else 7*86400
    start = now - window
    con=db(); cur=con.cursor()
    cur.execute("SELECT domain, SUM(duration_sec) as t FROM sessions WHERE started_at>=? GROUP BY domain ORDER BY t DESC", (start,))
    rows = cur.fetchall()
    cur.execute("SELECT domain, score FROM overrides"); ov = dict(cur.fetchall())
    total = sum(t for _,t in rows) or 1
    prod = sum(t for d,t in rows if ov.get(d,0)==1)
    unprod = sum(t for d,t in rows if ov.get(d,0)==-1)
    score = (prod - unprod) / total
    data = [{"domain":d, "seconds":int(t), "category":ov.get(d,0)} for d,t in rows][:25]
    con.close()
    return {"range": range, "total_seconds": int(total), "productive_seconds": int(prod),
            "unproductive_seconds": int(unprod), "productivity_score": round(score,3),
            "top": data}

@app.post('/api/overrides')
def set_override(payload: dict):
    con=db(); cur=con.cursor()
    for d,s in payload.items():
        cur.execute("REPLACE INTO overrides(domain, score) VALUES(?,?)",(d,s))
    con.commit(); con.close()
    return {"updated": len(payload)}

@app.get('/api/export.csv')
def export_csv():
    con=db(); cur=con.cursor()
    cur.execute("SELECT domain, started_at, duration_sec FROM sessions ORDER BY started_at DESC")
    rows = cur.fetchall(); con.close()
    path="static/export.csv"
    with open(path,"w",newline="") as f:
        import csv
        w=csv.writer(f); w.writerow(["domain","started_at","duration_sec"]); w.writerows(rows)
    return FileResponse(path, media_type="text/csv", filename="focus_export.csv")
