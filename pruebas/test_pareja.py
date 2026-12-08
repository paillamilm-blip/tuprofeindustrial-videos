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
        self.assertEqual(plan.tiktok.tema, "cuaderno_del_profe")
        self.assertEqual(plan.familia, "rojo")
        self.assertEqual(plan.ig.red, "instagram")
        self.assertEqual(plan.tiktok.red, "tiktok")
        self.assertEqual((plan.ig.portada_estilo, plan.tiktok.portada_estilo), ("rojo", "rojo"))

    def test_un_paso_a_paso_hereda_el_cian_de_la_serie(self):
        plan = plan_de_pareja("pov")
        self.assertEqual(plan.ig.tema, "consola_pasos")
        self.assertEqual(plan.familia, "cian")
        self.assertEqual(plan.tiktok.tema, "cuaderno_del_profe")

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


class ParametrosDeLaParejaTest(unittest.TestCase):
    """La pareja aplica los parámetros de su pilar y deja trazado qué valor salió de dónde."""

    def producir(self, molde="reto", **extra):
        llamadas: list[dict] = []

        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde=molde, materia="matematica", nivel="3° medio", titulo="Suma de raíces",
                idea_central="No se pueden sumar raíces de distinto índice", por_que="Es un reto corto",
            )

        def redactar(_contenido, **kwargs):
            llamadas.append(kwargs)
            pedidos = kwargs.get("parametros") or {}
            return SimpleNamespace(
                ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"),
                guion=None,
                parametros=[f"{clave}: {valor[0]} — {valor[1]}" for clave, valor in pedidos.items()],
            )

        resultado = producir_pareja(
            "¿Se pueden sumar raíces de distinto índice?",
            render=False,
            clasificar=clasificar,
            redactar_fn=redactar,
            **extra,
        )
        return llamadas, resultado

    def test_el_pilar_le_pide_cuenta_a_la_mitad_de_tiktok(self):
        llamadas, _ = self.producir()
        self.assertEqual(llamadas[1]["parametros"], {"cuenta_atras": (5, "del pilar verde")})

    def test_la_mitad_de_instagram_no_recibe_lo_que_el_pilar_no_declaro(self):
        llamadas, _ = self.producir()
        self.assertEqual(llamadas[0]["parametros"], {})

    def test_cada_mitad_tiene_los_parametros_de_su_pieza(self):
        llamadas, _ = self.producir(molde="dato_nocturno")
        self.assertEqual(
            llamadas[0]["parametros"], {"publicar_a_las": ("21:00", "del pilar ambar")}
        )
        self.assertEqual(llamadas[1]["parametros"], {})

    def test_lo_que_pide_la_persona_le_gana_al_pilar_y_se_lee_en_la_traza(self):
        llamadas, resultado = self.producir(parametros={"tiktok": {"cuenta_atras": 8}})
        self.assertEqual(
            llamadas[1]["parametros"], {"cuenta_atras": (8, "a mano; el pilar verde pedía 5")}
        )
        self.assertEqual(resultado.parametros, ["cuenta_atras: 8 — a mano; el pilar verde pedía 5"])

    def test_un_parametro_sin_red_se_aplica_a_las_dos_mitades(self):
        llamadas, _ = self.producir(parametros={"cuenta_atras": 7})
        # Instagram no recibió nada del pilar, así que ahí el 7 es solo «a mano»; en TikTok pisó el 5.
        self.assertEqual(llamadas[0]["parametros"], {"cuenta_atras": (7, "a mano")})
        self.assertEqual(
            llamadas[1]["parametros"], {"cuenta_atras": (7, "a mano; el pilar verde pedía 5")}
        )

    def test_un_pilar_sin_parametros_no_le_pide_nada_al_guionista(self):
        llamadas, resultado = self.producir(molde="tres_errores")
        for mitad in llamadas:
            self.assertEqual(mitad["parametros"], {})
        self.assertEqual(resultado.parametros, [])

    def test_zoom_explicito_solo_llega_a_la_mitad_azul_de_tiktok(self):
        llamadas, _ = self.producir(
            molde="nadie_te_enseno", parametros={"tiktok": {"zoom_continuo": True}}
        )
        self.assertEqual(llamadas[0]["parametros"], {})
        self.assertEqual(llamadas[1]["parametros"], {"zoom_continuo": (True, "a mano")})

    def test_zoom_en_otra_pareja_o_sin_red_avisa_antes_de_redactar(self):
        from tpi_videos.errores import ErrorMotor

        for molde, parametros in (
            ("reto", {"tiktok": {"zoom_continuo": True}}),
            ("nadie_te_enseno", {"zoom_continuo": True}),
            ("nadie_te_enseno", {"instagram": {"zoom_continuo": True}}),
        ):
            with self.subTest(molde=molde, parametros=parametros), self.assertRaises(ErrorMotor):
                self.producir(molde=molde, parametros=parametros)

    def test_una_clave_que_el_motor_no_conoce_avisa_en_vez_de_escribirla(self):
        from tpi_videos.errores import ErrorMotor

        with self.assertRaises(ErrorMotor):
            self.producir(parametros={"tiktok": "cuenta_atras=5"})

    def test_una_hora_mal_escrita_avisa_antes_de_escribir_el_guion(self):
        from tpi_videos.errores import ErrorMotor

        with self.assertRaises(ErrorMotor):
            self.producir(molde="dato_nocturno", parametros={"instagram": {"publicar_a_las": "21.00"}})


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
        self.assertEqual(llamadas[1]["tema"], "cuaderno_del_profe")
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
