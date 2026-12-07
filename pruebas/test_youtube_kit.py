import unittest

from tpi_videos import guion, publicar


class YouTubeKitTest(unittest.TestCase):
    def test_guion_acepta_red_youtube_y_campos_opt_in(self):
        datos = {
            "titulo": "Atajo 32 por 11",
            "red": "youtube",
            "materia": "matematica",
            "titulos_ab": [
                "32 × 11 sin lápiz en 3 segundos",
                "El truco del 11 que no te enseñan",
                "Multiplica por 11 mentalmente",
            ],
            "video_relacionado": "Clase completa: Cálculo mental PAES",
            "gancho": {"texto": "32 × 11 sin lápiz.", "voz": "Treinta y dos por once."},
            "enunciado": {"texto": "Calcula 32 × 11.", "voz": "Calcula treinta y dos por once."},
            "pasos": [{"voz": "Tres más dos son cinco.", "tex": "3 + 2 = 5"}],
            "resultado": {"tex": "352", "texto": "Da 352.", "voz": "Trescientos cincuenta y dos."},
        }
        g = guion.Guion.model_validate(datos)
        self.assertEqual(g.red, "youtube")
        self.assertEqual(len(g.titulos_ab), 3)
        self.assertEqual(g.video_relacionado, "Clase completa: Cálculo mental PAES")

        yaml_txt = guion.a_yaml(g.model_dump())
        self.assertIn("red: youtube", yaml_txt)
        self.assertIn("titulos_ab:", yaml_txt)
        self.assertIn("video_relacionado:", yaml_txt)

        textos = publicar.textos_de_plantilla(g)
        md = publicar._markdown(textos, g)
        self.assertIn("Títulos A/B (`Test & Compare`)", md)
        self.assertIn("**Video relacionado (puente largo):** Clase completa: Cálculo mental PAES", md)


if __name__ == "__main__":
    unittest.main()
