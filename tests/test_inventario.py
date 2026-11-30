import unittest

from unittest.mock import patch

from simulator.inventario import generar_inventario


class TestInventario(unittest.TestCase):

    @patch("simulator.inventario.process")
    def test_dispositivos_locales(self, process):
        process.return_value = ([
            {
                "src_ip": "192.168.1.6",
                "dst_ip": "192.168.1.8",
                "dst_port": 8080,
                "protocol": "TCP",
                "type": "conn"
            }
        ], [])

        resultado = generar_inventario(
            [], "192.168.1.0/24"
        )

        self.assertEqual(
            resultado["total_dispositivos"], 2
        )

        self.assertIn(
            "HTTP alternativo",
            resultado["dispositivos"][1]["servicios_posibles"]
        )

    @patch("simulator.inventario.process")
    def test_excluir_destino_externo(self, process):
        process.return_value = ([
            {
                "src_ip": "192.168.1.6",
                "dst_ip": "203.0.113.5",
                "dst_port": 443,
                "protocol": "TCP",
                "type": "conn"
            }
        ], [])

        resultado = generar_inventario(
            [], "192.168.1.0/24"
        )

        self.assertEqual(
            resultado["total_dispositivos"], 1
        )

    @patch("simulator.inventario.process")
    def test_sin_eventos(self, process):
        process.return_value = ([], [])

        resultado = generar_inventario(
            [], "192.168.1.0/24"
        )

        self.assertEqual(
            resultado["total_dispositivos"], 0
        )


if __name__ == "__main__":
    unittest.main()
