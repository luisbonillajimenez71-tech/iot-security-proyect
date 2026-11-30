import unittest
from unittest.mock import patch

from simulator.correlacion import correlacionar


class TestCorrelacion(unittest.TestCase):

    def setUp(self):
        self.prueba = {
            "destino": "192.168.1.6",
            "caso": "CAM-01",
            "respuesta": True,
            "inicio_utc": "2026-11-30T21:00:00+00:00",
            "fin_utc": "2026-11-30T21:00:05+00:00"
        }

        self.evento = {
            "src_ip": "192.168.1.8",
            "dst_ip": "192.168.1.6",
            "timestamp": "2026-11-30T21:00:02+00:00",
            "protocol": "ICMP",
            "source": "zeek",
            "signature": None
        }

    @patch("simulator.correlacion.process")
    def test_evento_relacionado(self, process):
        process.return_value = ([self.evento], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_eventos"], 1)
        self.assertEqual(resultado["con_alertas"], 0)

    @patch("simulator.correlacion.process")
    def test_evento_fuera_de_intervalo(self, process):
        self.evento["timestamp"] = (
            "2026-11-30T20:00:00+00:00"
        )

        process.return_value = ([self.evento], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_eventos"], 0)

    @patch("simulator.correlacion.process")
    def test_otro_dispositivo(self, process):
        self.evento["dst_ip"] = "192.168.1.9"

        process.return_value = ([self.evento], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_eventos"], 0)

    @patch("simulator.correlacion.process")
    def test_alerta_asociada(self, process):
        self.evento["source"] = "suricata"
        self.evento["signature"] = "Evento de prueba"

        process.return_value = ([self.evento], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_alertas"], 1)

    @patch("simulator.correlacion.process")
    def test_protocolo_diferente(self, process):
        self.evento["protocol"] = "TCP"

        process.return_value = ([self.evento], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_eventos"], 0)

    @patch("simulator.correlacion.process")
    def test_sin_registros(self, process):
        process.return_value = ([], [])

        resultado = correlacionar(
            [self.prueba], [], "192.168.1.8"
        )

        self.assertEqual(resultado["con_eventos"], 0)


if __name__ == "__main__":
    unittest.main()
