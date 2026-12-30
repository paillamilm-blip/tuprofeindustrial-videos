import unittest

from tpi_videos import dibujos, guion, niveles, redactor


class _EntradaFalsa:
    def partes(self):
        return ["Ejercicio de prueba"]


class InnovacionesEtapa4Test(unittest.TestCase):
    def test_campos_opt_in_en_guion_y_paso_tienen_default_false(self):
        base = {
            "titulo": "Prueba opt-in",
            "materia": "matematica",
            "gancho": {"texto": "¿Cuánto vale?", "voz": "¿Cuánto vale?"},
            "enunciado": {"texto": "Calcula 2 + 2.", "voz": "Calcula dos más dos."},
            "pasos": [{"voz": "Dos más dos son cuatro.", "tex": "2 + 2 = 4"}],
            "resultado": {"tex": "4", "texto": "Da 4.", "voz": "Da cuatro."},
        }
        g = guion.Guion.model_validate(base)
        self.assertFalse(g.bucle)
        self.assertFalse(g.preentrenar)
        self.assertFalse(g.pasos[0].preentrenar)

        g_opt = guion.Guion.model_validate(
            {
                **base,
                "bucle": True,
                "preentrenar": True,
                "pasos": [{"voz": "Dos más dos.", "tex": "2 + 2 = 4", "preentrenar": True}],
            }
        )
        self.assertTrue(g_opt.bucle)
        self.assertTrue(g_opt.preentrenar)
        self.assertTrue(g_opt.pasos[0].preentrenar)

    def test_elementos_senalizables_prioriza_etiquetas(self):
        class _Dibujo:
            etiquetas = ["eje_x", "eje_y", "F", "v", "extra"]
            trazo = ["t1", "t2"]

        self.assertEqual(dibujos.elementos_senalizables(_Dibujo()), ["eje_x", "eje_y", "F", "v"])

        class _SoloTrazo:
            etiquetas = []
            trazo = ["t1", "t2", "t3"]

        self.assertEqual(dibujos.elementos_senalizables(_SoloTrazo()), ["t1", "t2"])

    def test_andamiaje_adaptativo_por_nivel_y_prompt(self):
        self.assertEqual(niveles.modo_andamiaje("1° medio"), "guiado")
        self.assertEqual(niveles.modo_andamiaje("4° medio"), "guiado")
        self.assertEqual(niveles.modo_andamiaje("2° año ingeniería"), "sintetico")
        self.assertEqual(niveles.modo_andamiaje(None), "estandar")

        partes_media = redactor._contenido_base(_EntradaFalsa(), "matematica", "1° medio")
        self.assertIn("Andamiaje guiado", partes_media[1])

        partes_uni = redactor._contenido_base(_EntradaFalsa(), "fisica", "2° año ingeniería")
        self.assertIn("Andamiaje sintético", partes_uni[1])

    def test_contexto_diseno_visual_leccion_72_en_redactor(self):
        ctx = redactor.contexto_diseno_visual(
            disciplina="fisica",
            plataforma="YouTube Shorts",
            tema_visual="pizarra_cuadriculada",
            formato="mito_realidad",
            color_acento="#A855F7",
            regla_camara="quieta",
        )
        self.assertIn("Disciplina: fisica", ctx)
        self.assertIn("Plataforma: YouTube Shorts", ctx)
        self.assertIn("Color de acento principal: #A855F7", ctx)
        self.assertIn("Cero decoración", ctx)
        self.assertIn("sin descripciones vagas", ctx)


if __name__ == "__main__":
    unittest.main()
