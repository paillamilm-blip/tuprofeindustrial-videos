"""La pista de la lámina 8 tiene que hablar del acertijo que la lámina acaba de plantear.

El defecto que esto cierra: la lámina 8 armaba su «PISTA CLAVE DEL PROFE» con el resultado del ejercicio
que el video recién resolvió, así que en un carrusel de porcentajes la pista respondía la pregunta anterior
y contradecía la nueva. La pista solo puede salir de tres sitios: la pista propia del reto, el objetivo de
aprendizaje del video, o una frase genérica que enseña el método sin decir el número.
"""

import unittest

from tpi_videos.carrusel import PISTA_POR_DEFECTO, pista_del_acertijo
from tpi_videos.guion import Guion


def guion(**extra) -> Guion:
    datos = {
        "titulo": "El truco mental del porcentaje",
        "materia": "matematica",
        "red": "instagram",
        "gancho": {"texto": "Nadie te enseñó esto", "voz": "Nadie te enseñó esto."},
        "enunciado": {"texto": "¿Cuánto es 15 % de 80?", "voz": "Quince por ciento de ochenta."},
        "pasos": [{"tex": "80 \\cdot 0{,}15", "voz": "Ochenta por cero coma quince."}],
        "resultado": {"tex": "12", "texto": "12", "voz": "Doce."},
        "verificacion": {"texto": "12 es la décima parte de 120, comprobado.", "voz": "Comprobado."},
        "contenido": {"intenciones": ["ejercicio"], "objetivo": "Invertir la cuenta: 80 % de 15 da lo mismo."},
        "reto": {"texto": "¿Cuánto es el 18 % de 50, mentalmente?", "voz": "Ahora tú."},
    }
    datos.update(extra)
    return Guion.model_validate(datos)


class PistaDelAcertijoTest(unittest.TestCase):
    def test_la_pista_propia_del_reto_manda(self):
        g = guion(reto={"texto": "¿Cuánto es el 18 % de 50?", "voz": "Ahora tú.", "pista": "Invierte: 50 % de 18."})
        self.assertEqual(pista_del_acertijo(g), "Invierte: 50 % de 18.")

    def test_sin_pista_propia_no_se_filtra_el_ejercicio_anterior(self):
        # «12 es la décima parte de 120» comprueba el 15 % de 80, no el acertijo nuevo: era el spoiler viejo.
        g = guion()
        self.assertNotIn("décima parte", pista_del_acertijo(g))
        self.assertNotEqual(pista_del_acertijo(g), g.verificacion.texto)

    def test_sin_pista_propia_se_ensenia_el_objetivo_del_video(self):
        g = guion()
        self.assertEqual(pista_del_acertijo(g), "Invertir la cuenta: 80 % de 15 da lo mismo.")

    def test_sin_objetivo_toca_la_frase_generica(self):
        g = guion(contenido=None)
        self.assertEqual(pista_del_acertijo(g), PISTA_POR_DEFECTO)

    def test_el_resultado_del_video_jamas_es_la_pista(self):
        g = guion(contenido=None, verificacion=None)
        self.assertNotIn("12", pista_del_acertijo(g))

    def test_la_respuesta_del_reto_tiktok_no_se_adelanta(self):
        g = Guion.model_validate({
            "titulo": "El atajo del once", "materia": "matematica", "red": "tiktok",
            "gancho": {"texto": "46 × 11", "voz": "Cuarenta y seis por once."},
            "enunciado": {"texto": "46 × 11 de cabeza", "voz": "Cuarenta y seis por once."},
            "pasos": [{"tex": "4 + 6 = 10", "voz": "Cuatro más seis."}],
            "resultado": {"tex": "506", "voz": "Quinientos seis."},
            "reto": {
                "texto": "¿Cuánto es 37 × 11?", "voz": "Ahora tú.",
                "respuesta": {"texto": "407", "voz": "Cuatrocientos siete."},
            },
        })
        self.assertNotIn("407", pista_del_acertijo(g))


if __name__ == "__main__":
    unittest.main()
