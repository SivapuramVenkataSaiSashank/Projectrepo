"""Persistent inbox and single-worker processing for incoming feedback."""
import json
import os
import time
from datetime import date

from dotenv import load_dotenv

from intelligence import Feedback, Memory, ServiceError, analyze, recommend
from storage import Store


def workspace():
    load_dotenv()
    return Store(os.getenv("PULSEMIND_DB", "pulsemind.sqlite3"),
                 os.getenv("HINDSIGHT_BANK", "pulsemind-demo"))


def submit(store, record):
    return store.add("inbox", [record.model_dump(mode="json") | {"status": "Received"}])


def process(store, memory):
    # Lease one submission at a time. A crashed worker's lease expires automatically.
    now = time.time()
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        pending = db.execute("""
            SELECT payload FROM records WHERE bank=? AND kind='inbox'
            AND json_extract(payload,'$.status') != 'Complete'
            AND coalesce(json_extract(payload,'$.retry'),0) <= ?
            ORDER BY rowid LIMIT 1
        """, (store.bank, now)).fetchone()
        if not pending:
            return False
        item = json.loads(pending[0])
        item.update(status="Processing", retry=now + 300)
        params = (store.bank, item["id"])
        update = "UPDATE records SET payload=? WHERE bank=? AND kind='inbox' AND id=?"
        db.execute(update, (json.dumps(item), *params))
    try:
        if "analysis" not in item:
            record = Feedback.model_validate({k: item[k] for k in Feedback.model_fields})
            item["analysis"] = analyze(record)
            store.ingest([item["analysis"]])
        row = item["analysis"]
        ticket = None
        if row["sentiment"] == "Negative":
            query = f"Investigate {row['category']}: {row['text']}. Which previous fixes worked or failed?"
            proposal, evidence, seconds = recommend(query, [row], memory)
            ticket = proposal | {
                "id": "live-" + item["id"], "category": row["category"], "status": "Draft",
                "implementation_date": date.today().isoformat(), "source_id": item["id"],
                "priority": row["severity"], "evidence": evidence, "latency": seconds,
            }
        with store.connect() as db:
            if ticket:
                store.insert(db, "action", ticket)
                if evidence:
                    store.insert(db, "recall", {"id": ticket["id"], "query": query,
                                               "date": date.today().isoformat(), "evidence": evidence})
            item.update(status="Complete", error="")
            db.execute(update, (json.dumps(item), *params))
    except ServiceError as exc:
        item.update(status="Retry scheduled", error=str(exc), retry=time.time() + 60)
        with store.connect() as db:
            db.execute(update, (json.dumps(item), *params))
    return True


if __name__ == "__main__":
    store = workspace()
    memory = Memory(store.bank)
    next_sync = 0
    while True:
        busy = process(store, memory)
        if time.time() >= next_sync:
            try:
                store.sync(memory, limit=2)
            except ServiceError as exc:
                print(exc, flush=True)
            next_sync = time.time() + 30
        if not busy:
            time.sleep(2)
