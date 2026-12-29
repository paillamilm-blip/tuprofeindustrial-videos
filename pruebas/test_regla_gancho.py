"""Pruebas unitarias para la regla estricta del gancho visual (3–7 palabras, nunca > 10)."""

import tempfile
import unittest
from pathlib import Path

from tpi_videos.blindaje import auditar_guion_blindaje
from tpi_videos.errores import ErrorMotor
from tpi_videos.regla_gancho import (
    MAX_PALABRAS_GANCHO,
    MIN_LECTURA_GANCHO_S,
    MIN_PALABRAS_GANCHO,
    contar_palabras_gancho,
    recortar_gancho,
    validar_gancho_visual,
)
from tpi_videos.render import crear_video


class TestReglaGancho(unittest.TestCase):
    def test_validos_entre_3_y_7_palabras(self):
        for txt in (
            "¿Logaritmo natural? ¡Error!",
            "¿Duplicar sin agregar nada?",
            "Si divides por x, pierdes una raíz",
        ):
            res = validar_gancho_visual(txt)
            self.assertTrue(res.ok, f"Debió pasar: {txt}")
            self.assertEqual(res.nivel, "ok")
            self.assertIsNone(res.propuesta)

    def test_muy_corto_falla(self):
        for txt in ("", "Error", "Dos palabras"):
            res = validar_gancho_visual(txt)
            self.assertFalse(res.ok)
            self.assertEqual(res.nivel, "error")

    def test_mayor_a_7_y_10_falla_con_propuesta_recortada(self):
        largo_8 = "Por qué una llave más larga afloja fácil"
        r8 = validar_gancho_visual(largo_8)
        self.assertFalse(r8.ok)
        self.assertIsNotNone(r8.propuesta)
        self.assertTrue(MIN_PALABRAS_GANCHO <= contar_palabras_gancho(r8.propuesta or "") <= MAX_PALABRAS_GANCHO)

        largo_11 = "Si duplicas tu velocidad, ¿frenas en el doble de distancia? ¡Falso!"
        r11 = validar_gancho_visual(largo_11)
        self.assertFalse(r11.ok)
        self.assertIn("límite absoluto de 10", r11.motivo)
        self.assertIsNotNone(r11.propuesta)
        self.assertTrue(MIN_PALABRAS_GANCHO <= contar_palabras_gancho(r11.propuesta or "") <= MAX_PALABRAS_GANCHO)

    def test_recortar_mantiene_signos(self):
        p = recortar_gancho("¿Cómo realmente factorizar una ecuación cuadrática muy difícil sin fallar nunca?")
        self.assertTrue(p.startswith("¿") and p.endswith("?"))
        self.assertTrue(MIN_PALABRAS_GANCHO <= contar_palabras_gancho(p) <= MAX_PALABRAS_GANCHO)

    def test_tiempo_lectura_en_rango_1_a_2_s(self):
        self.assertGreaterEqual(MIN_LECTURA_GANCHO_S, 1.0)
        self.assertLessEqual(MIN_LECTURA_GANCHO_S, 2.0)

    def test_crear_video_y_blindaje_detienen_gancho_largo(self):
        contenido = (
            'titulo: "Prueba gancho largo"\n'
            "materia: matematica\n"
            "gancho:\n"
            '  texto: "Si duplicas tu velocidad, ¿frenas en el doble de distancia? ¡Falso!"\n'
            '  voz: "Prueba"\n'
            "enunciado:\n"
            '  texto: "Calcula:"\n'
            '  tex: "x = 2"\n'
            '  voz: "Calcula x"\n'
            "pasos:\n"
            '  - nota: "Paso"\n'
            '    tex: "x = 2"\n'
            '    voz: "Listo"\n'
            "resultado:\n"
            '  texto: "Resultado"\n'
            '  tex: "x = 2"\n'
            '  voz: "Dos"\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "gancho_largo.yaml"
            ruta.write_text(contenido, encoding="utf-8")

            b = auditar_guion_blindaje(ruta)
            self.assertFalse(b.ok)
            self.assertTrue(any("Propuesta" in e for e in b.errores))

            with self.assertRaises(ErrorMotor) as ctx:
                crear_video(ruta, calidad="borrador")
            self.assertIn("Propuesta recortada", ctx.exception.ayuda)


if __name__ == "__main__":
    unittest.main()
