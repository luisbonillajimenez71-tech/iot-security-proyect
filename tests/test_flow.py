import unittest

from core.normalizer import normalize


class FlowTest(unittest.TestCase):
    def test_usa_hora_de_inicio(self):
        event = normalize({"event_type": "flow", "timestamp": "2026-11-27T10:05:00-0400",
                           "flow": {"start": "2026-11-27T10:00:00-0400"}})
        self.assertEqual(event["timestamp"], "2026-11-27T14:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
