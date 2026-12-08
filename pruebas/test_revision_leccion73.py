import unittest
from pathlib import Path

import yaml

from tpi_videos.guion import Guion
from tpi_videos.revision import revisar


def _guion_base() -> dict:
    ruta = Path("src/tpi_videos/plantillas/vista_previa.yaml")
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


class RevisionLeccion73Test(unittest.TestCase):
    def test_avisa_si_desaparece_grafico_en_paso_siguiente(self):
        datos = _guion_base()
        datos["pasos"] = [
            {
                "nota": "Paso 1",
                "tex": "x^2 - 4 = 0",
                "voz": "Igualamos a cero.",
                "visual": {
                    "tipo": "grafico_funcion",
                    "funcion": "x**2 - 4",
                    "rango": [-3.5, 3.5],
                    "marcar": [-2.0, 2.0],
                },
            },
            {
                "nota": "Paso 2",
                "tex": "f(3) = 5 > 0",
                "voz": "Evaluamos en tres.",
            },
        ]
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        mensajes = [a.mensaje for a in rev.avisos]
        self.assertTrue(any("Lección 73 (Continuidad visual)" in m for m in mensajes), mensajes)

    def test_avisa_si_mezcla_recta_y_grafico_funcion(self):
        datos = _guion_base()
        datos["pasos"] = [
            {
                "nota": "Paso 1",
                "tex": "x^2 - 4 = 0",
                "voz": "Hallamos las raíces.",
                "visual": {"tipo": "recta", "extremo_a": -2.0, "extremo_b": 2.0},
            },
            {
                "nota": "Paso 2",
                "tex": "f(0) = -4",
                "voz": "Probamos en cero.",
                "visual": {
                    "tipo": "grafico_funcion",
                    "funcion": "x**2 - 4",
                    "rango": [-3.5, 3.5],
                    "marcar": [0.0],
                    "movimiento": "area",
                    "desde": -2.0,
                    "hasta": 2.0,
                },
            },
        ]
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        mensajes = [a.mensaje for a in rev.avisos]
        self.assertTrue(any("recta" in m and "grafico_funcion" in m for m in mensajes), mensajes)

    def test_sugiere_movimiento_area_cuando_voz_habla_de_signos_o_tramos(self):
        datos = _guion_base()
        datos["pasos"] = [
            {
                "nota": "Paso 1",
                "tex": "f(0) = -4 < 0",
                "voz": "En el centro la curva es negativa y va bajo el eje.",
                "visual": {
                    "tipo": "grafico_funcion",
                    "funcion": "x**2 - 4",
                    "rango": [-3.5, 3.5],
                    "marcar": [0.0],
                },
            }
        ]
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        mensajes = [a.mensaje for a in rev.avisos]
        self.assertTrue(any("Lección 73 (Áreas marcadas)" in m for m in mensajes), mensajes)


if __name__ == "__main__":
    unittest.main()
