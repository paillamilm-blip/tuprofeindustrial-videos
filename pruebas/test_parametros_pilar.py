"""Los parámetros del pilar se aplican solos al preparar la pareja, y quedan trazados.

Hoy ``plantillas/pilares.yaml`` declara parámetros (cuenta atrás, zoom, visuales, horario) que el
motor no ejecuta: son datos para las pruebas y para la lectura. La Fase 2 conecta los que son campos
del guion, deja como pendiente los que son un dibujo (Fase 3) y como dato de publicación el horario,
y apunta en el propio YAML de qué pilar sale cada valor.

Lo que la persona pide a mano (``--parametro``) le gana al pilar, y lo que el guionista ya escribió
le gana a los dos.
"""

from __future__ import annotations

import unittest

import yaml

from tpi_videos.pilares import (
    aplicacion_de_parametros,
    parametros_de_guion,
    parametros_de_pieza,
)
from tpi_videos.redactor import aplicar_identidad


class ParametrosDePiezaTest(unittest.TestCase):
    def test_la_pieza_de_tiktok_del_verde_declara_su_cuenta(self):
        self.assertEqual(parametros_de_pieza("verde", "tiktok"), {"cuenta_atras_segundos": 5})

    def test_la_pieza_de_instagram_del_verde_no_declara_nada(self):
        self.assertEqual(parametros_de_pieza("verde", "instagram"), {})

    def test_el_horario_vive_en_instagram_y_no_en_tiktok(self):
        self.assertEqual(parametros_de_pieza("ambar", "instagram"), {"horario_sugerido": "21:00"})
        self.assertEqual(parametros_de_pieza("ambar", "tiktok"), {})

    def test_un_pilar_sin_parametros_no_inventa_nada(self):
        self.assertEqual(parametros_de_pieza("rojo", "instagram"), {})

    def test_un_pilar_desconocido_avisa_en_vez_de_devolver_vacio(self):
        from tpi_videos.errores import ErrorMotor

        with self.assertRaises(ErrorMotor):
            parametros_de_pieza("rosa", "tiktok")


class QueHaceCadaParametroTest(unittest.TestCase):
    def test_molde_y_red_devuelven_la_misma_auditoria_que_el_pilar(self):
        self.assertEqual(
            [a.pilar for a in aplicacion_de_parametros(molde="reto")],
            ["verde"],
        )

    def test_un_molde_desconocido_no_tiene_auditoria(self):
        from tpi_videos.errores import ErrorMotor

        with self.assertRaises(ErrorMotor):
            aplicacion_de_parametros(molde="no_existe")

    def test_la_cuenta_es_un_campo_del_guion_y_las_mechas_un_dibujo(self):
        aplicaciones = {a.clave: a.hace for a in aplicacion_de_parametros(pilar="verde")}
        self.assertEqual(aplicaciones, {"cuenta_atras_segundos": "guion"})
        aplicaciones = {a.clave: a.hace for a in aplicacion_de_parametros(pilar="cian")}
        self.assertEqual(aplicaciones, {"optimizacion_en_vivo": "visual"})
        aplicaciones = {a.clave: a.hace for a in aplicacion_de_parametros(pilar="azul")}
        self.assertEqual(aplicaciones, {"zoom_continuo": "guion"})

    def test_el_pilar_morado_deja_las_dos_piezas_a_la_vista(self):
        piezas = {(a.pilar, a.red): a.hace for a in aplicacion_de_parametros(pilar="morado")}
        self.assertEqual(piezas, {("morado", "tiktok"): "visual"})

    def test_el_horario_es_un_dato_de_publicacion(self):
        aplicaciones = {a.clave: a.hace for a in aplicacion_de_parametros(pilar="ambar")}
        self.assertEqual(aplicaciones, {"horario_sugerido": "publicacion"})

    def test_cada_aplicacion_saca_su_valor_del_archivo_del_pilar(self):
        verde = [a for a in aplicacion_de_parametros(molde="reto") if a.clave == "cuenta_atras_segundos"]
        self.assertEqual([(a.valor, a.red) for a in verde], [(5, "tiktok")])


class ParametrosALaOrdenTest(unittest.TestCase):
    def test_el_pilar_verde_le_pide_cuenta_al_guion_de_tiktok(self):
        self.assertEqual(
            parametros_de_guion("reto", "tiktok"),
            {"cuenta_atras": (5, "del pilar verde")},
        )

    def test_la_mitad_de_instagram_no_recibe_nada(self):
        self.assertEqual(parametros_de_guion("reto", "instagram"), {})

    def test_los_visuales_no_son_campos_del_guion(self):
        """La cian pide un dibujo, no un ajuste del guion: eso lo cablea la Fase 3."""
        self.assertEqual(parametros_de_guion("pov", "tiktok"), {})

    def test_el_zoom_del_pilar_azul_no_se_activa_sin_pedido_explicito(self):
        self.assertEqual(parametros_de_guion("nadie_te_enseno", "tiktok"), {})

    def test_ningun_pilar_propaga_zoom_como_dato_suelto(self):
        from tpi_videos.pilares import listar_pilares

        for pilar in listar_pilares():
            for red in ("instagram", "tiktok"):
                self.assertNotIn("zoom_continuo", parametros_de_guion(pilar.molde, red))


class MecanicaTikTokTest(unittest.TestCase):
    def test_solo_tiktok_con_tema_efectivo_claro_recibe_mecanica(self):
        from types import SimpleNamespace
        from tpi_videos import pilares

        resolver = getattr(pilares, "mecanica_tiktok", lambda *_: None)
        for molde, color in (("pov", "cian"), ("tres_errores", "rojo"),
                             ("mito_realidad", "morado"), ("reto", "verde"),
                             ("dato_nocturno", "ambar"), ("nadie_te_enseno", "azul")):
            guion = SimpleNamespace(red="tiktok", molde=molde)
            self.assertEqual(resolver(guion, "pizarra_acrilica"), color)
            self.assertIsNone(resolver(guion, "pizarra_cuadriculada"))
            self.assertIsNone(resolver(SimpleNamespace(red="instagram", molde=molde), "pizarra_acrilica"))


    def test_parejas_heredadas_sin_molde_usan_su_familia_de_portada(self):
        from types import SimpleNamespace
        from tpi_videos.pilares import mecanica_tiktok

        for color in ("cian", "rojo"):
            g = SimpleNamespace(red="tiktok", molde=None, portada=SimpleNamespace(estilo=color))
            self.assertEqual(mecanica_tiktok(g, "pizarra_acrilica"), color)

    def test_guiones_p1_y_p2_declaran_red_y_respuesta_sin_cambiar_su_rodaje(self):
        from pathlib import Path
        from tpi_videos.guion import cargar_guion
        from tpi_videos.pilares import mecanica_tiktok

        carpeta = Path(__file__).resolve().parents[1] / "guiones"
        for nombre, color in (("pareja1_tiktok_angulo", "cian"), ("pareja2_tiktok_resorte", "rojo")):
            g = cargar_guion(carpeta / f"{nombre}.yaml")
            self.assertEqual(g.red, "tiktok")
            self.assertIsNotNone(g.reto.respuesta)
            self.assertIsNone(g.molde)  # no fuerza tres errores ni reestructura los pasos
            self.assertEqual(mecanica_tiktok(g, "pizarra_acrilica"), color)


class HoraDePublicarTest(unittest.TestCase):
    """El horario del pilar ámbar es un parámetro de publicación: se anota, no se programa."""

    def datos(self, **extra) -> dict:
        base = {
            "titulo": "Dato nocturno", "materia": "ingenieria", "red": "instagram",
            "molde": "dato_nocturno", "gancho": "¿Sabías qué?", "enunciado": "A las 21:00.",
            "pasos": [{"voz": "Mira.", "tex": "x=2"}], "resultado": {"tex": "x=2", "voz": "Dos."},
        }
        base.update(extra)
        return base

    def textos(self):
        from tpi_videos.publicar import TextosPublicacion

        return TextosPublicacion(
            titulo_youtube="Dato", descripcion_youtube="Un dato de la industria.",
            texto_tiktok="¿Sabías qué?", texto_instagram="Dato nocturno.",
            hashtags=["#matematica", "#fisica", "#ingenieria"],
        )

    def test_la_hora_del_pilar_llega_al_guion_de_instagram(self):
        self.assertEqual(
            parametros_de_guion("dato_nocturno", "instagram"),
            {"publicar_a_las": ("21:00", "del pilar ambar")},
        )

    def test_tiktok_no_recibe_la_hora(self):
        self.assertEqual(parametros_de_guion("dato_nocturno", "tiktok"), {})

    def test_el_guion_guarda_la_hora_como_la_escribio_el_pilar(self):
        from tpi_videos.guion import Guion, a_yaml

        guion = Guion.model_validate(self.datos(publicar_a_las="21:00"))
        self.assertEqual(guion.publicar_a_las, "21:00")
        texto = a_yaml(guion.model_dump(exclude_none=True))
        self.assertIn('publicar_a_las: "21:00"', texto)
        self.assertEqual(Guion.model_validate(yaml.safe_load(texto)).publicar_a_las, "21:00")

    def test_un_guion_sin_hora_no_escribe_nada(self):
        from tpi_videos.guion import Guion, a_yaml

        self.assertIsNone(Guion.model_validate(self.datos()).publicar_a_las)
        sin_hora = Guion.model_validate(self.datos()).model_dump(exclude_none=True)
        self.assertNotIn("publicar_a_las", a_yaml(sin_hora))

    def test_una_hora_imposible_no_se_acepta(self):
        from pydantic import ValidationError

        from tpi_videos.guion import Guion

        for hora in ("25:00", "21 horas"):
            with self.subTest(hora=hora):
                with self.assertRaises(ValidationError):
                    Guion.model_validate(self.datos(publicar_a_las=hora))

    def test_el_kit_dice_la_hora_y_de_que_no_es_una_automatizacion(self):
        from tpi_videos.guion import Guion
        from tpi_videos.publicar import _markdown

        markdown = _markdown(self.textos(), Guion.model_validate(self.datos(publicar_a_las="21:00")))
        self.assertIn("21:00", markdown)
        self.assertIn("no es una automatización", markdown)

    def test_un_kit_sin_hora_no_inventa_un_horario(self):
        from tpi_videos.guion import Guion
        from tpi_videos.publicar import _markdown

        self.assertNotIn("publicar a las", _markdown(self.textos(), Guion.model_validate(self.datos())))


class CamaraQuietaTest(unittest.TestCase):
    """La Fase 2 cablea parámetros; la cámara de las parejas sigue siendo quieta por defecto."""

    def test_los_campos_que_escribe_el_motor_no_incluyen_la_camara(self):
        from tpi_videos.pilares import CAMPOS_DE_PUBLICACION, CAMPOS_DEL_GUION

        campos = set(CAMPOS_DEL_GUION.values()) | set(CAMPOS_DE_PUBLICACION.values())
        self.assertEqual(campos, {"cuenta_atras", "zoom_continuo", "publicar_a_las"})

    def test_ningun_parametro_de_pilar_pide_mover_la_camara(self):
        from tpi_videos.pilares import listar_pilares

        for pieza in listar_pilares():
            for red in ("instagram", "tiktok"):
                with self.subTest(pilar=pieza.id, red=red):
                    self.assertNotIn("camara", parametros_de_pieza(pieza.id, red))


class TrazaDelGanchoTest(unittest.TestCase):
    def datos(self, **extra) -> dict:
        return {"titulo": "Reto", "materia": "matematica", "red": "tiktok", **extra}

    def test_lo_que_trae_el_guion_le_gana_al_pilar(self):
        lineas = aplicar_identidad(self.datos(cuenta_atras=8), parametros={"cuenta_atras": (5, "del pilar verde")})
        self.assertEqual(lineas, ["cuenta_atras: 8 — se queda lo del guion (del pilar verde pedía 5)"])

    def test_lo_que_pide_la_persona_manda_y_deja_rastro(self):
        datos = self.datos()
        lineas = aplicar_identidad(datos, parametros={"cuenta_atras": (7, "a mano; el pilar verde pedía 5")})
        self.assertEqual(datos["cuenta_atras"], 7)
        self.assertEqual(lineas, ["cuenta_atras: 7 — a mano; el pilar verde pedía 5"])

    def test_un_guion_sin_la_perilla_recibe_la_del_pilar(self):
        datos = self.datos()
        lineas = aplicar_identidad(datos, parametros={"cuenta_atras": (5, "del pilar verde")})
        self.assertEqual(datos["cuenta_atras"], 5)
        self.assertEqual(lineas, ["cuenta_atras: 5 — del pilar verde"])

    def test_sin_parametros_no_deja_nada_escrito(self):
        datos = self.datos()
        self.assertEqual(aplicar_identidad(datos, red="tiktok", tema="pizarra_acrilica"), [])
        self.assertNotIn("cuenta_atras", datos)


class ParametrosDeLaLineaTest(unittest.TestCase):
    """``--parametro tiktok.cuenta_atras=8``: la forma texto del pedido a mano."""

    def args(self, valores):
        from tpi_videos.cli import _parametros_de_args

        return _parametros_de_args(valores)

    def test_un_par_ambo_lo_deja_como_pedido_a_mano(self):
        self.assertEqual(self.args(["tiktok.cuenta_atras=8"]), {"tiktok": {"cuenta_atras": 8}})

    def test_el_numero_se_vuelve_numero_y_el_true_booleano(self):
        self.assertEqual(self.args(["cuenta_atras=8"]), {"cuenta_atras": 8})
        self.assertEqual(self.args(["tiktok.zoom_continuo=true"]), {"tiktok": {"zoom_continuo": True}})
        self.assertEqual(self.args(["instagram.publicar_a_las=21:00"]), {"instagram": {"publicar_a_las": "21:00"}})

    def test_varios_par_ametros_se_acumulan(self):
        self.assertEqual(
            self.args(["tiktok.cuenta_atras=8", "tiktok.zoom_continuo=true"]),
            {"tiktok": {"cuenta_atras": 8, "zoom_continuo": True}},
        )

    def test_sin_el_iguales_avisa_como_se_escribe(self):
        from tpi_videos.errores import ErrorMotor

        for forma in ("tiktok.cuenta_atras", "cuenta_atras=", "=5"):
            with self.subTest(forma=forma):
                with self.assertRaises(ErrorMotor) as sube:
                    self.args([forma])
                self.assertIn("RED.CLAVE=VALOR", str(sube.exception))

    def test_sin_nada_no_inventa_parametros(self):
        self.assertEqual(self.args([]), {})


if __name__ == "__main__":
    unittest.main()
