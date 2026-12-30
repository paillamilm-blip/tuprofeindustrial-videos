"""Pruebas de regresión de la Fase 1: perfiles de duración, ángulos y zonas seguras."""

import unittest

from tpi_videos.config import cargar_marca
from tpi_videos.guion import Guion
from tpi_videos.portada import ANCHO, ANCHO_LEIBLE
from tpi_videos.revision import revisar
from tpi_videos.temas import cargar_tema


def _guion_base(**extra) -> dict:
    datos = {
        "titulo": "Ángulo óptimo en tiro parabólico",
        "red": "instagram",
        "materia": "fisica",
        "tema": "consola_noche",
        "gancho": {"texto": "¿Qué ángulo llega más lejos?", "voz": "¿Qué ángulo llega más lejos en física?"},
        "enunciado": {"texto": "Calcula el ángulo máximo.", "voz": "Calcula el ángulo máximo."},
        "pasos": [
            {
                "nota": "Paso 1",
                "tex": r"R = \frac{v_0^2 \sin(2\theta)}{g}",
                "voz": "El alcance horizontal depende directamente del seno de dos teta y alcanza su máximo en cuarenta y cinco grados.",
                "visual": {"tipo": "proyectil", "angulo": 45, "velocidad": "20 m/s"},
            }
        ],
        "resultado": {"tex": r"\theta = 30^\circ", "texto": "Ángulo de 30°.", "voz": "El ángulo es treinta grados."},
        "cierre": {"texto": "Guárdalo", "voz": "Guárdalo para repasar."},
    }
    datos.update(extra)
    return datos


class Fase1BaseTest(unittest.TestCase):
    def test_perfil_duracion_corto_tiene_prioridad_sobre_red(self):
        g = Guion.model_validate(_guion_base(red="instagram", perfil_duracion="corto"))
        rev = revisar(g, "")
        avisos_dur = [a for a in rev.avisos if a.donde == "duración"]
        self.assertEqual(avisos_dur, [])

    def test_perfil_duracion_medio_y_desarrollo_validos(self):
        g_medio = Guion.model_validate(_guion_base(red="tiktok", perfil_duracion="medio"))
        rev_medio = revisar(g_medio, "")
        avisos_medio = [a for a in rev_medio.avisos if a.donde == "duración"]
        # ~28 s es menor que 37 s mínimo de perfil medio
        self.assertTrue(any("mínimo 37 s" in a.mensaje for a in avisos_medio))

        g_des = Guion.model_validate(_guion_base(red="tiktok", perfil_duracion="desarrollo"))
        rev_des = revisar(g_des, "")
        avisos_des = [a for a in rev_des.avisos if a.donde == "duración"]
        self.assertTrue(any("mínimo 72 s" in a.mensaje for a in avisos_des))

    def test_angulos_no_disparan_aviso_falta_unidad_fisica(self):
        for tex in (r"\theta = 30^\circ", r"\theta = 45°", r"\theta = \frac{\pi}{6}\ \text{rad}"):
            with self.subTest(tex=tex):
                datos = _guion_base()
                datos["resultado"]["tex"] = tex
                rev = revisar(Guion.model_validate(datos), "")
                avisos_unidad = [a for a in rev.avisos if "unidades" in a.mensaje]
                self.assertEqual(avisos_unidad, [])

    def test_zonas_seguras_y_margen_portada(self):
        marca = cargar_marca()
        self.assertLessEqual(marca.subtitulos.posicion_y, 0.74)
        for nombre in ("pizarra_cuadriculada", "consola_noche", "cuaderno_del_profe", "pizarra_acrilica"):
            tema = cargar_tema(nombre, marca)
            self.assertLessEqual(tema.subtitulos.posicion_y, 0.74, nombre)
        self.assertGreaterEqual(ANCHO - ANCHO_LEIBLE, 160)


if __name__ == "__main__":
    unittest.main()
