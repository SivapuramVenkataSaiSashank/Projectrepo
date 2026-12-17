import os
import tempfile
import unittest
from unittest.mock import patch
from datetime import date
from streamlit.testing.v1 import AppTest
from live import Feedback, submit, process, workspace, ServiceError
from intelligence import Recommendation, recommend
import demo


class LocalFlow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, PULSEMIND_DB=os.path.join(temp.name, "test.sqlite3"),
                         HINDSIGHT_BANK="local-test")
        env.start()
        self.addCleanup(env.stop)
        self.store = workspace()

    def test_navigation(self):
        self.store.add("feedback", demo.feedback())
        app = AppTest.from_file("../app.py", default_timeout=20).run()
        pages = app.sidebar.radio[0].options
        self.assertEqual(len(pages), 8)
        for page in pages:
            app.sidebar.radio[0].set_value(page).run()
            self.assertFalse(app.exception or app.error, page)
            self.assertEqual(app.title[0].value, page)

    def test_form(self):
        app = AppTest.from_file("../customer.py").run()
        app.button[0].click().run()
        self.assertTrue(app.error)
        self.assertFalse(self.store.rows("inbox"))
        app.radio[0].set_value(1)
        app.text_area[0].set_value("Refund pending")
        app.button[0].click().run()
        self.assertTrue(app.success)
        self.assertEqual(len(self.store.rows("inbox")), 1)

    def test_retry_and_duplicate(self):
        record = Feedback(id="retry", text="Refund pending", date=date.today())
        self.assertEqual(submit(self.store, record), 1)
        self.assertEqual(submit(self.store, record), 0)
        with patch("live.analyze", side_effect=ServiceError("offline")):
            self.assertTrue(process(self.store, None))
            self.assertFalse(process(self.store, None))
        item = workspace().rows("inbox")[0]
        self.assertEqual(item["status"], "Retry scheduled")
        row = record.model_dump(mode="json") | dict(sentiment="Negative", category="Refund", severity="High")
        with patch("live.time.time", return_value=item["retry"]+1), patch("live.analyze", return_value=row), patch("live.recommend", return_value=({}, [], 0)):
            self.assertTrue(process(workspace(), None))
            self.assertFalse(process(workspace(), None))
        self.assertEqual(len(self.store.rows("action")), 1)
        with self.assertRaises(ValueError):
            self.store.transition("live-retry", "Implemented")

    def test_missing_citation_retry(self):
        fields = dict.fromkeys(Recommendation.model_fields, "test")
        fields.update(avoid=["unsupported"], memory_ids=[], feedback_ids=[])
        invalid = Recommendation(**fields)
        valid = invalid.model_copy(update={"avoid": []})
        with patch("intelligence.structured", side_effect=[invalid, valid]) as call:
            self.assertEqual(recommend("test", [])[0]["avoid"], [])
            self.assertEqual(call.call_count, 2)
