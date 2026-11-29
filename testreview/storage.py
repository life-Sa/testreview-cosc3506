import json
import sqlite3
from pathlib import Path


class RunStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS reviews (report_id TEXT NOT NULL, fixture_id TEXT NOT NULL, note TEXT NOT NULL, PRIMARY KEY(report_id, fixture_id))")

    def connect(self):return sqlite3.connect(self.path)

    def save(self,data):
        with self.connect() as db:db.execute("INSERT OR REPLACE INTO reports VALUES (?,?,?)",(data["id"],data["created_at"],json.dumps(data)))

    def get(self,rid):
        with self.connect() as db:
            row=db.execute("SELECT payload FROM reports WHERE id=?",(rid,)).fetchone()
        return json.loads(row[0]) if row else None

    def recent(self):
        with self.connect() as db:return db.execute("SELECT id,created_at FROM reports ORDER BY created_at DESC LIMIT 20").fetchall()

    def review(self,rid,fid,note):
        with self.connect() as db:db.execute("INSERT OR REPLACE INTO reviews VALUES (?,?,?)",(rid,fid,note))

    def reviews(self,rid):
        with self.connect() as db:return dict(db.execute("SELECT fixture_id,note FROM reviews WHERE report_id=?",(rid,)).fetchall())
