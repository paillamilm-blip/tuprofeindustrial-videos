"""Guardián de marca y precios en revision.revisar() (Lección 41 y Regla #6)."""

import unittest

from tpi_videos.guion import Guion
from tpi_videos.revision import revisar


def _guion_base(**cambios) -> Guion:
    datos = {
        "titulo": "Dominio real en 30 segundos",
        "materia": "matematica",
        "gancho": {"texto": "El error en el paso uno", "voz": "¿Sabías por qué falla este dominio?"},
        "enunciado": {"texto": "Calcula el dominio de f(x) = √(x - 3)."},
        "pasos": [
            {
                "nota": "Raíz par mayor o igual a cero",
                "tex": "x - 3 \\geq 0",
                "voz": "Exigimos que lo de adentro sea mayor o igual a cero.",
                "destacar": ["x - 3"],
                "visual": {"tipo": "recta", "extremo_a": 3.0, "incluye_a": True, "derecha": True},
            }
        ],
        "resultado": {"tex": "x \\geq 3", "voz": "El dominio parte en tres cerrado."},
    }
    datos.update(cambios)
    return Guion.model_validate(datos)


def _mensajes(guion: Guion) -> list[str]:
    return [a.mensaje for a in revisar(guion, "").avisos if a.nivel == "advertencia"]


class GuardiaMarcaRevisionTest(unittest.TestCase):
    def test_detecta_precio_en_voz(self):
        g = _guion_base(
            gancho={"texto": "Dominio real", "voz": "Por solo $20.000 la hora aprendes esto."}
        )
        self.assertTrue(any("Cero precios públicos" in m for m in _mensajes(g)))

    def test_detecta_precio_en_destacar(self):
        g = _guion_base(
            pasos=[
                {
                    "nota": "Nivelación",
                    "tex": "x \\geq 3",
                    "voz": "El dominio parte en tres.",
                    "destacar": ["Pack $100k"],
                    "visual": {"tipo": "recta", "extremo_a": 3.0, "incluye_a": True, "derecha": True},
                }
            ]
        )
        self.assertTrue(any("Cero precios públicos" in m for m in _mensajes(g)))

    def test_detecta_etiqueta_valor_en_portada(self):
        g = _guion_base(portada={"pie": "Valor: 20 mil pesos"})
        self.assertTrue(any("Cero precios públicos" in m for m in _mensajes(g)))

    def test_detecta_clases_particulares(self):
        g = _guion_base(cierre={"texto": "Clases particulares de Cálculo", "voz": "Guarda este video."})
        self.assertTrue(any("clases particulares" in m.lower() for m in _mensajes(g)))

    def test_detecta_uno_a_uno(self):
        g = _guion_base(cierre={"texto": "Tutorías 1 a 1 online", "voz": "Guarda este video."})
        self.assertTrue(any("1 a 1" in m for m in _mensajes(g)))

    def test_detecta_civil_industrial(self):
        g = _guion_base(portada={"pie": "Ingeniero Civil Industrial"})
        self.assertTrue(any("civil industrial" in m.lower() for m in _mensajes(g)))

    def test_detecta_telefono_mas56(self):
        g = _guion_base(llamado="Escríbeme al +56 9 5793 6649")
        self.assertTrue(any("+56" in m for m in _mensajes(g)))

    def test_detecta_arroba_externa_y_permite_propia(self):
        g_externa = _guion_base(llamado="Sígueme también en @otra_cuenta_profe")
        self.assertTrue(any("mención externa" in m for m in _mensajes(g_externa)))

        g_propia = _guion_base(portada={"pie": "@tuprofeindustrial · Ingeniería Industrial"})
        self.assertFalse(any("mención externa" in m for m in _mensajes(g_propia)))


if __name__ == "__main__":
    unittest.main()
