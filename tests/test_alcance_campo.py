import unittest

from simulator.alcance_campo import validar_seleccion


class TestAlcanceCampo(unittest.TestCase):

    def setUp(self):
        self.subred = "192.168.1.0/24"

        self.equipos = [
            {"ip": "192.168.1.6"},
            {"ip": "192.168.1.8"}
        ]

    def test_individual(self):
        resultado = validar_seleccion(
            ["192.168.1.6"],
            self.equipos,
            self.subred
        )

        self.assertEqual(
            resultado, ["192.168.1.6"]
        )

    def test_multiple(self):
        resultado = validar_seleccion(
            ["192.168.1.8", "192.168.1.6"],
            self.equipos,
            self.subred
        )

        self.assertEqual(
            resultado,
            ["192.168.1.6", "192.168.1.8"]
        )

    def test_fuera_de_subred(self):
        with self.assertRaises(ValueError):
            validar_seleccion(
                ["192.168.2.10"],
                self.equipos,
                self.subred
            )

    def test_no_inventariado(self):
        with self.assertRaises(ValueError):
            validar_seleccion(
                ["192.168.1.99"],
                self.equipos,
                self.subred
            )

    def test_seleccion_vacia(self):
        with self.assertRaises(ValueError):
            validar_seleccion(
                [],
                self.equipos,
                self.subred
            )

    def test_duplicados(self):
        resultado = validar_seleccion(
            ["192.168.1.6", "192.168.1.6"],
            self.equipos,
            self.subred
        )

        self.assertEqual(
            resultado, ["192.168.1.6"]
        )


if __name__ == "__main__":
    unittest.main()
