import unittest

from core.detection import classify
from core.normalizer import normalize


def events(kind):
    return classify([normalize({
        "event_type": kind, "timestamp": f"2026-11-28T20:00:{i:02d}-0400",
        "src_ip": "192.0.2.1", "src_port": 53, "dest_ip": "192.0.2.2",
        "dest_port": 50000 + i, "proto": "UDP"}) for i in range(12)])


class ScanTest(unittest.TestCase):
    def test_respuestas_dns_no_son_escaneo(self):
        self.assertTrue(all(e["severity"] == "info" for e in events("dns")))

    def test_conexiones_a_muchos_puertos_si(self):
        self.assertTrue(all(e["severity"] == "media" for e in events("flow")))


if __name__ == "__main__":
    unittest.main()
