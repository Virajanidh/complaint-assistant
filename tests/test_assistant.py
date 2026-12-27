import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from assistant import mask, validate, summarise

GOOD = {"summary": "Customer charged twice.", "recommendedAction": "Refund the duplicate.", "urgency": "high"}

class Tests(unittest.TestCase):
    def test_masks_personal_data(self):
        out = mask("kamal@example.com 0771234567 199012345678 4111 1111 1111 1111 password is abc123")
        for secret in ("kamal@", "0771234567", "199012345678", "4111", "abc123"):
            self.assertNotIn(secret, out)

    def test_accepts_good_output(self):
        self.assertEqual(validate(json.dumps(GOOD)), GOOD)

    def test_rejects_bad_and_unsafe_output(self):
        for raw in ("not json", json.dumps({**GOOD, "urgency": "now"}),
                    json.dumps({**GOOD, "recommendedAction": "Ask them to send their password."}),
                    json.dumps({**GOOD, "summary": "See http://bad.example"})):
            with self.assertRaises(ValueError):
                validate(raw)

    def test_outage_gives_fallback(self):
        def broken(_):
            raise TimeoutError
        self.assertEqual(summarise("x", broken)["summaryStatus"], "unavailable")

unittest.main()
