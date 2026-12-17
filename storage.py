import json
import sqlite3
from contextlib import contextmanager
from datetime import date
from uuid import uuid4

class Store:
    def __init__(self, path, bank):
        self.path = path
        self.bank = bank
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS records (
                    bank TEXT NOT NULL, kind TEXT NOT NULL, id TEXT NOT NULL,
                    payload TEXT NOT NULL, PRIMARY KEY (bank, kind, id)
                );
                CREATE TABLE IF NOT EXISTS memory_queue (
                    bank TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
                    synced INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (bank, id)
                );
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            with db:
                yield db
        finally:
            db.close()

    def rows(self, kind):
        with self.connect() as db:
            rows = db.execute("SELECT payload FROM records WHERE bank=? AND kind=? ORDER BY id",
                              (self.bank, kind)).fetchall()
        return [json.loads(row[0]) for row in rows]

    def insert(self, db, kind, row):
        return db.execute("INSERT OR IGNORE INTO records VALUES (?, ?, ?, ?)",
                          (self.bank, kind, row["id"], json.dumps(row))).rowcount

    def enqueue(self, db, entry):
        db.execute("INSERT OR IGNORE INTO memory_queue(bank, id, payload) VALUES (?, ?, ?)",
                   (self.bank, entry["id"], json.dumps(entry)))

    def add(self, kind, records, memory_entries=()):
        with self.connect() as db:
            count = sum(self.insert(db, kind, row) for row in records)
            for entry in memory_entries:
                self.enqueue(db, entry)
        return count

    def ingest(self, rows):
        with self.connect() as db:
            saved = 0
            for row in rows:
                if not self.insert(db, "feedback", row):
                    continue
                saved += 1
                if row["severity"] in ("High", "Critical") and row["sentiment"] == "Negative":
                    self.enqueue(db, {"id": f"feedback-{row['id']}", "kind": "complaint",
                                      "date": row["date"], "source_id": row["id"],
                                      "category": row["category"], "version": row["version"],
                                      "observation": row["text"], "verified": False})
        return saved

    def draft(self, ticket, category, implementation_date):
        ticket = ticket | {"id": uuid4().hex, "category": category, "status": "Draft",
                           "implementation_date": implementation_date.isoformat()}
        self.add("action", [ticket])
        return ticket

    def transition(self, action_id, status, changes=None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            record = db.execute("SELECT payload FROM records WHERE bank=? AND kind='action' AND id=?",
                                (self.bank, action_id)).fetchone()
            if record is None:
                raise ValueError("Unknown action.")
            action = json.loads(record[0])
            allowed = {"Draft": {"Approved", "Rejected"}, "Approved": {"Implemented"},
                       "Implemented": {"Verified"}}
            if status not in allowed.get(action["status"], set()):
                raise ValueError("This action has already changed. Refresh and try again.")
            action.update(changes or {})
            action["status"] = status
            db.execute("UPDATE records SET payload=? WHERE bank=? AND kind='action' AND id=?",
                       (json.dumps(action), self.bank, action_id))
            if status == "Verified":
                self.enqueue(db, {
                    "id": f"outcome-{action_id}", "kind": "verified_outcome",
                    "date": date.today().isoformat(), "source_id": action_id,
                    "category": action["category"], "action": action["action"],
                    "team": action["team"], "implementation_date": action["implementation_date"],
                    "result": action["result"], "observation": action["observation"],
                    "confirmed_cause": action["confirmed_cause"], "metrics": action["metrics"],
                    "verified": True,
                })

    def memory_status(self):
        with self.connect() as db:
            rows = db.execute("SELECT payload, synced FROM memory_queue WHERE bank=? ORDER BY id",
                              (self.bank,)).fetchall()
        return [json.loads(payload) | {"synced": bool(synced)} for payload, synced in rows]

    def sync(self, memory, limit=20):
        synced = 0
        for entry in [row for row in self.memory_status() if not row["synced"]][:limit]:
            memory.retain({key: value for key, value in entry.items() if key != "synced"})
            with self.connect() as db:
                db.execute("UPDATE memory_queue SET synced=1 WHERE bank=? AND id=?",
                           (self.bank, entry["id"]))
            synced += 1
        return synced

    def record_recall(self, query, evidence):
        if evidence:
            self.add("recall", [{"id": uuid4().hex, "date": date.today().isoformat(),
                                "query": query, "evidence": evidence}])
