"""Una pareja es el mismo contenido en dos formas: Instagram explicativo y TikTok de impacto.

La pareja no comparte render: comparte la idea, el molde y el color de serie; cada mitad tiene su
propio guion, su propio tema y su propio video.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from tpi_videos.pareja import FormaPareja, plan_de_pareja, producir_pareja
from tpi_videos.redactor import aplicar_identidad


class PlanDeParejaTest(unittest.TestCase):
    def test_el_molde_elige_el_tema_oscuro_de_ig_y_el_claro_de_tiktok(self):
        plan = plan_de_pareja("tres_errores")
        self.assertEqual(plan.ig.tema, "consola_error")
        self.assertEqual(plan.tiktok.tema, "pizarra_acrilica")
        self.assertEqual(plan.familia, "rojo")
        self.assertEqual(plan.ig.red, "instagram")
        self.assertEqual(plan.tiktok.red, "tiktok")
        self.assertEqual((plan.ig.portada_estilo, plan.tiktok.portada_estilo), ("rojo", "rojo"))

    def test_un_paso_a_paso_hereda_el_cian_de_la_serie(self):
        plan = plan_de_pareja("pov")
        self.assertEqual(plan.ig.tema, "consola_pasos")
        self.assertEqual(plan.familia, "cian")
        self.assertEqual(plan.tiktok.tema, "pizarra_acrilica")

    def test_un_molde_desconocido_no_inventa_pareja(self):
        from tpi_videos.errores import ErrorMotor

        with self.assertRaises(ErrorMotor):
            plan_de_pareja("no_existe")


class IdentidadDelGuionTest(unittest.TestCase):
    def test_la_pareja_deja_red_tema_y_color_de_portada_en_el_yaml(self):
        datos = {"titulo": "Reto", "portada": {"badge": "MATEMÁTICA"}}
        aplicar_identidad(
            datos, red="tiktok", tema="pizarra_acrilica", portada_estilo="verde"
        )
        self.assertEqual(datos["red"], "tiktok")
        self.assertEqual(datos["tema"], "pizarra_acrilica")
        self.assertEqual(datos["portada"], {"badge": "MATEMÁTICA", "estilo": "verde"})

    def test_si_el_guion_no_trae_portada_la_crea_solo_para_el_color(self):
        datos = {"titulo": "Dato"}
        aplicar_identidad(datos, red="instagram", tema="consola_noche", portada_estilo="ambar")
        self.assertEqual(datos["portada"], {"estilo": "ambar"})


class ProducirParejaTest(unittest.TestCase):
    def test_un_contenido_produce_dos_guiones_y_dos_videos_distintos(self):
        llamadas: list[dict] = []
        videos: list[Path] = []

        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde="reto",
                materia="matematica",
                nivel="3° medio",
                titulo="Suma de raíces",
                idea_central="No se pueden sumar raíces de distinto índice",
                por_que="Es un reto corto y comprobable",
            )

        def redactar(_contenido, **kwargs):
            llamadas.append(kwargs)
            return SimpleNamespace(ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"), guion=None)

        def crear_video(ruta, **_kwargs):
            videos.append(Path(ruta))
            return SimpleNamespace(video=Path(ruta).with_suffix(".mp4"))

        resultado = producir_pareja(
            "¿Se pueden sumar raíces de distinto índice?",
            render=True,
            clasificar=clasificar,
            redactar_fn=redactar,
            crear_video_fn=crear_video,
        )

        self.assertEqual(len(llamadas), 2)
        self.assertEqual(llamadas[0]["red"], "instagram")
        self.assertEqual(llamadas[0]["tema"], "consola_reto")
        self.assertEqual(llamadas[1]["red"], "tiktok")
        self.assertEqual(llamadas[1]["tema"], "pizarra_acrilica")
        self.assertEqual(llamadas[0]["portada_estilo"], "verde")
        self.assertEqual(llamadas[1]["portada_estilo"], "verde")
        self.assertEqual(llamadas[0]["molde"], "reto")
        self.assertEqual(llamadas[1]["molde"], "reto")
        self.assertNotEqual(llamadas[0]["pistas"], llamadas[1]["pistas"])
        self.assertEqual(len(videos), 2)
        self.assertNotEqual(videos[0], videos[1])
        self.assertEqual(len(resultado.videos), 2)

    def test_lo_que_pide_la_persona_manda_sobre_lo_que_deduce_la_ia(self):
        llamadas: list[dict] = []

        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde="pov",
                materia="fisica",
                nivel="1° medio",
                titulo="Caída libre",
                idea_central="Dos cuerpos caen igual",
                por_que="Es un paso a paso",
            )

        def redactar(_contenido, **kwargs):
            llamadas.append(kwargs)
            return SimpleNamespace(ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"), guion=None)

        producir_pareja(
            "Dos cuerpos caen igual",
            materia="matematica",
            nivel="3° medio",
            render=False,
            clasificar=clasificar,
            redactar_fn=redactar,
        )

        for llamada in llamadas:
            self.assertEqual(llamada["materia"], "matematica")
            self.assertEqual(llamada["nivel"], "3° medio")

    def test_sin_render_deja_los_guiones_pero_no_llama_al_motor_de_video(self):
        videos: list[Path] = []

        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde="pov",
                materia="fisica",
                nivel="1° medio",
                titulo="Caída libre",
                idea_central="Dos cuerpos caen igual",
                por_que="Es un paso a paso",
            )

        def redactar(_contenido, **kwargs):
            return SimpleNamespace(ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"), guion=None)

        def crear_video(ruta, **_kwargs):
            videos.append(Path(ruta))
            return SimpleNamespace(video=Path(ruta).with_suffix(".mp4"))

        resultado = producir_pareja(
            "Dos cuerpos caen igual",
            render=False,
            clasificar=clasificar,
            redactar_fn=redactar,
            crear_video_fn=crear_video,
        )

        self.assertEqual(videos, [])
        self.assertEqual(len(resultado.videos), 0)
        self.assertEqual(len(resultado.guiones), 2)


if __name__ == "__main__":
    unittest.main()
