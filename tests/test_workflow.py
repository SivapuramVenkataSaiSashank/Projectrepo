import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from demo import experiences, feedback
from intelligence import Memory, Recommendation, ServiceError, impact, issue_metrics, parse_upload, recommend
from storage import Store


class FakeHindsight:
    def __init__(self):
        self.documents = {}
        self.recall_count = 0
        self.fail = False

    def retain(self, *, bank_id, content, document_id, **options):
        if self.fail:
            raise RuntimeError("Temporary test outage")
        self.documents[bank_id, document_id] = json.loads(content)

    def recall(self, *, bank_id, query, **options):
        self.recall_count += 1
        return SimpleNamespace(results=[
            SimpleNamespace(id=key, document_id=key, text=row.get("observation", "release"))
            for (bank, key), row in self.documents.items() if bank == bank_id
        ])


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.sqlite3"
        self.store = Store(self.path, "test-bank")
        self.client = FakeHindsight()
        self.memory = Memory("test-bank", self.client)

    def test_import_validates_before_ingestion(self):
        valid = b"id,text,date,rating\nx1,Checkout timed out,2026-10-02,\n"
        rows = parse_upload(valid, "reviews.csv")
        self.assertIsNone(rows[0].rating)
        with self.assertRaises(ValueError):
            parse_upload(valid + b"x1,Checkout failed,2026-10-02,1\n", "reviews.csv")
        with self.assertRaises(ValueError):
            parse_upload(b'[{"id":"x","text":"Payment failed","date":"2026-10-02","rating":7}]',
                         "reviews.json")

    def test_seed_is_idempotent_and_contains_a_payment_spike(self):
        seed = feedback()
        self.assertEqual(self.store.add("feedback", seed, experiences()), 360)
        self.assertEqual(self.store.add("feedback", seed, experiences()), 0)
        rows = self.store.rows("feedback")
        alerts = issue_metrics(rows, date(2026, 10, 4))
        self.assertTrue(next(item for item in alerts if item["category"] == "Payment")["emerging"])
        self.assertIsNone(impact(rows, date(2025, 1, 1))["14 days before"]["complaint_rate"])
        self.assertFalse(Store(self.path, "different-bank").rows("feedback"))

    def test_verified_outcome_survives_restart_and_retries(self):
        day = date(2026, 10, 1)
        ticket = self.store.draft({"action": "Review gateway timeouts", "team": "Payments"},
                                  "Payment", day)
        with self.assertRaises(ValueError):
            self.store.transition(ticket["id"], "Verified")
        self.store.transition(ticket["id"], "Approved")
        self.store.transition(ticket["id"], "Implemented")
        self.store.transition(ticket["id"], "Verified", {
            "result": "Successful", "observation": "Gateway failures declined.",
            "confirmed_cause": "Gateway timeout", "metrics": {},
        })
        reopened = Store(self.path, "test-bank")
        self.client.fail = True
        with self.assertRaises(ServiceError):
            reopened.sync(self.memory)
        self.assertFalse(reopened.memory_status()[0]["synced"])
        self.client.fail = False
        self.assertEqual(reopened.sync(self.memory), 1)
        self.assertEqual(reopened.sync(self.memory), 0)
        self.assertIn("Gateway failures declined", self.memory.recall("payment")[0]["text"])
        self.assertFalse(Memory("other", self.client).recall("payment"))

    def test_ablation_uses_same_input_and_memory_off_never_recalls(self):
        result = Recommendation(title="Triage", action="Inspect timeouts", rationale="Complaints",
                                hypothesis="Gateway latency", verification="Check traces",
                                team="Payments", acceptance_criteria="Review failures", avoid=[],
                                feedback_ids=["held-out"], memory_ids=[])
        rows = [{"id": "held-out", "text": "Checkout stalled."}]
        self.store.add("feedback", [], experiences())
        self.store.sync(self.memory)
        with patch("intelligence.structured", return_value=result) as ai:
            recommend("What happened?", rows)
            self.assertEqual(self.client.recall_count, 0)
            recommend("What happened?", rows, self.memory)
        off, on = [call.args for call in ai.call_args_list]
        self.assertEqual(off[:2], on[:2])
        self.assertEqual(off[2]["question"], on[2]["question"])
        self.assertEqual(off[2]["feedback"], on[2]["feedback"])
        self.assertEqual(off[2]["historical_memory"], [])
        self.assertTrue(on[2]["historical_memory"])

    def test_unknown_citations_are_rejected(self):
        response = Recommendation(title="Triage", action="Inspect errors", rationale="Review",
                                  hypothesis="Timeout", verification="Check traces", team="Payments",
                                  acceptance_criteria="Review reports", avoid=[], feedback_ids=["invented"],
                                  memory_ids=[])
        with patch("intelligence.structured", return_value=response), self.assertRaises(ServiceError):
            recommend("Investigate", [{"id": "actual", "text": "Checkout stalled."}])
