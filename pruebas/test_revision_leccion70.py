"""Pruebas unitarias para las validaciones automáticas de la Lección 70 en revision.py."""

import unittest

from tpi_videos.guion import Guion, Paso, Resultado
from tpi_videos.revision import revisar


def _guion_base(red: str = "instagram", **cambios) -> Guion:
    datos = {
        "titulo": "Cálculo de cateto",
        "red": red,
        "materia": "matematica",
        "gancho": {
            "texto": "¿El 80% falla aquí?",
            "voz": "El ochenta por ciento suma los dos lados y pierde el punto.",
        },
        "enunciado": {
            "texto": "Hipotenusa 13 cm y cateto 5 cm.",
            "voz": "Tenemos una hipotenusa de trece centímetros y un cateto de cinco centímetros.",
        },
        "pasos": [
            Paso(
                nota="Restar cuadrados",
                tex=r"b = \sqrt{13^2 - 5^2}",
                voz="Restamos trece al cuadrado menos cinco al cuadrado bajo la raíz.",
            )
        ],
        "resultado": Resultado(
            tex=r"b = 12\,\mathrm{cm}",
            voz="El cateto restante mide doce centímetros exactos.",
        ),
    }
    datos.update(cambios)
    return Guion(**datos)


class RevisionLeccion70Test(unittest.TestCase):
    def test_ig_no_puede_mencionar_tiktok(self):
        g = _guion_base(
            red="instagram",
            pasos=[
                Paso(
                    nota="Redondeo",
                    tex=r"x = 35",
                    voz="Redondeamos a treinta y cinco grados, como en TikTok.",
                )
            ],
        )
        rev = revisar(g, "Guárdalo para tu examen.")
        cruces = [a for a in rev.avisos if "Cero cruces de red" in a.mensaje]
        self.assertTrue(cruces)
        self.assertEqual(cruces[0].nivel, "advertencia")

    def test_tiktok_no_puede_mencionar_reel_ni_instagram(self):
        g = _guion_base(
            red="tiktok",
            portada={"titular": "CATETO", "pie": "Mira la explicación en el reel"},
        )
        rev = revisar(g, "Guárdalo para tu examen.")
        cruces = [a for a in rev.avisos if "Cero cruces de red" in a.mensaje]
        self.assertTrue(cruces)
        self.assertEqual(cruces[0].nivel, "advertencia")

    def test_avisa_bloque_telegrafico_menor_a_dos_segundos(self):
        g = _guion_base(
            enunciado={"texto": "Ejemplo", "voz": "Un ejemplo."},
        )
        rev = revisar(g, "Guárdalo para tu examen.")
        rapidos = [a for a in rev.avisos if "< 2,0 s" in a.mensaje]
        self.assertTrue(rapidos)
        self.assertEqual(rapidos[0].donde, "enunciado")

    def test_avisa_decimales_largos_para_whisper(self):
        g = _guion_base(
            pasos=[
                Paso(
                    nota="Reemplazo",
                    tex=r"\sin(2\theta) \approx 0{,}93576",
                    voz="El seno queda en cero coma nueve tres cinco siete seis aproximadamente.",
                )
            ]
        )
        rev = revisar(g, "Guárdalo para tu examen.")
        decimales = [a for a in rev.avisos if "Whisper" in a.mensaje]
        self.assertTrue(decimales)

    def test_guion_limpio_no_dispara_alertas_leccion_70(self):
        g = _guion_base(red="instagram")
        rev = revisar(g, "Guárdalo para tu examen.")
        leccion70 = [
            a for a in rev.avisos
            if "Cero cruces de red" in a.mensaje or "< 2,0 s" in a.mensaje or "Whisper" in a.mensaje
        ]
        self.assertEqual(leccion70, [])


if __name__ == "__main__":
    unittest.main()
