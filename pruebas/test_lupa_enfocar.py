"""La lupa de objeto ``enfocar`` y el aviso de Lección 73 cuando el movimiento no pinta signos.

Dos cosas que el video de monotonía dejó a la vista: un punto marcado con ``enfocar`` tiene que
entrar con la voz que lo nombra (no antes, pegado a los ejes), y una tangente que barre toda la
curva no explica dónde la función es positiva o negativa: para eso el área pintada por tramos.
"""

import unittest
from pathlib import Path

import yaml

from tpi_videos.guion import Guion, Visual
from tpi_videos.revision import revisar

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # las pruebas de revisión corren sin Manim
    MANIM = False

if MANIM:
    from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual
    from tpi_videos.temas import ColoresTema

ANCHO_PIZARRA = 7.6


def _visual(**extra) -> Visual:
    datos = {
        "tipo": "grafico_funcion",
        "funcion": "-x**3 + 3*x",
        "eje_x": "x",
        "eje_y": "y",
        "rango": [-2.2, 2.2],
    }
    datos.update(extra)
    return Visual.model_validate(datos)


def _guion_base() -> dict:
    ruta = Path("src/tpi_videos/plantillas/vista_previa.yaml")
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


@unittest.skipUnless(MANIM, "hace falta Manim para dibujar")
class LupaEnfocarTest(unittest.TestCase):
    def setUp(self):
        from tpi_videos.entorno import registrar_fuentes

        registrar_fuentes()

    def _dib(self, **extra):
        return dibujar_visual(_visual(**extra), ColoresTema(), ANCHO_PIZARRA, ALTO_DIBUJO)

    def _entra_con_la_voz(self, dib, clave: str) -> bool:
        objetivo = dib.partes[clave]
        return any(objetivo is m for mob in dib.aparece for m in mob.get_family())

    def test_registra_la_lupa_en_las_claves_que_usa_la_escena(self):
        dib = self._dib(enfocar=[1.0, 2.0])
        for clave in ("enfocar", "foco", "punto clave"):
            self.assertIn(clave, dib.partes)

    def test_sin_enfocar_no_hay_lupa(self):
        dib = self._dib()
        self.assertNotIn("enfocar", dib.partes)

    def test_la_lupa_entra_con_la_voz_sin_movimiento(self):
        dib = self._dib(enfocar=[1.0, 2.0])
        self.assertTrue(self._entra_con_la_voz(dib, "enfocar"))

    def test_la_lupa_entra_con_la_voz_cuando_hay_movimiento(self):
        dib = self._dib(enfocar=[1.0, 2.0], movimiento="area", desde=-2.2, hasta=-1.2)
        self.assertIn("enfocar", dib.partes)
        self.assertTrue(self._entra_con_la_voz(dib, "enfocar"))


class RevisionMovimientoSignosTest(unittest.TestCase):
    def _avisos(self, movimiento: str | None, voz: str):
        datos = _guion_base()
        visual = {
            "tipo": "grafico_funcion",
            "funcion": "-x**3 + 3*x",
            "rango": [-2.2, 2.2],
            "marcar": [0.0],
        }
        if movimiento is not None:
            visual["movimiento"] = movimiento
        datos["pasos"] = [
            {"nota": "Paso 1", "tex": "m > 0", "voz": voz, "visual": visual}
        ]
        rev = revisar(Guion.model_validate(datos), "Guarda este ejercicio.")
        return [a.mensaje for a in rev.avisos]

    def test_avisa_cuando_tangente_no_pinta_los_signos_de_la_funcion(self):
        mensajes = self._avisos("tangente", "En el centro la curva es negativa y va bajo el eje.")
        self.assertTrue(any("Lección 73 (Áreas marcadas)" in m for m in mensajes), mensajes)

    def test_no_avisa_cuando_el_area_ya_pinta_los_signos(self):
        mensajes = self._avisos("area", "En el centro la curva es negativa y va bajo el eje.")
        self.assertFalse(any("Lección 73 (Áreas marcadas)" in m for m in mensajes), mensajes)

    def test_no_avisa_cuando_el_signo_es_de_la_pendiente(self):
        """Monotonía: el signo es de m, no de f; la tangente en vivo es el dibujo correcto."""
        mensajes = self._avisos(
            "tangente", "Entre menos uno y uno la pendiente se vuelve positiva y la curva sube."
        )
        self.assertFalse(any("Lección 73 (Áreas marcadas)" in m for m in mensajes), mensajes)


if __name__ == "__main__":
    unittest.main()