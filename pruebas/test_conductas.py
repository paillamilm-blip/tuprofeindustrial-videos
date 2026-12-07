"""La guarda de conducta: avisa si el guion nuevo no cumple el pilar, sin bloquearlo ni reescribirlo."""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from tpi_videos.conductas import (
    avisos_de_conducta,
    evaluar_conducta,
    pista_de_conducta,
)
from tpi_videos.guion import Guion
from tpi_videos.pareja import FormaPareja, producir_pareja
from pruebas.datos_didacticos import datos_base


def _guion(**extra) -> Guion:
    datos = datos_base()
    datos.update(extra)
    return Guion.model_validate(datos)


def _con_visual(visual: dict, **extra) -> Guion:
    datos = datos_base()
    datos["pasos"][1]["visual"] = visual
    datos.update(extra)
    return Guion.model_validate(datos)


class CianTest(unittest.TestCase):
    def test_tiktok_con_optimizacion_en_vivo_queda_activa(self):
        guion = _con_visual(
            {
                "tipo": "optimizacion_en_vivo",
                "velocidad": "24 m/s",
                "blanco": 55,
                "primer_angulo": 12,
            },
            red="tiktok",
        )
        evaluacion = evaluar_conducta(guion, "cian", "tiktok")
        self.assertIsNotNone(evaluacion)
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("optimización en vivo", evaluacion.mensaje())
        self.assertIn("blanco 55 m", evaluacion.mensaje())

    def test_sin_optimizacion_avisa_pero_no_bloquea(self):
        evaluacion = evaluar_conducta(_guion(red="tiktok"), "cian", "tiktok")
        self.assertEqual(evaluacion.estado, "no_activada")
        self.assertIn("no quedó en el guion", evaluacion.mensaje())
        self.assertTrue(avisos_de_conducta(_guion(red="tiktok"), "cian", "tiktok"))

    def test_instagram_es_paso_a_paso_sin_errores(self):
        evaluacion = evaluar_conducta(_guion(red="instagram"), "cian", "instagram")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("sin errores", evaluacion.mensaje())

    def test_instagram_con_un_error_marcado_queda_a_medias(self):
        datos = datos_base()
        datos["red"] = "instagram"
        datos["pasos"][0]["error"] = True
        datos["pasos"][0]["tex"] = "a = 3"
        evaluacion = evaluar_conducta(Guion.model_validate(datos), "cian", "instagram")
        self.assertEqual(evaluacion.estado, "parcial")


class RojoTest(unittest.TestCase):
    def test_tres_errores_activan_el_formato(self):
        datos = datos_base()
        for n in range(3):
            datos["pasos"].append({"voz": f"Error {n + 1}.", "tex": f"a = {n + 3}", "error": True})
        guion = Guion.model_validate(datos)
        evaluacion = evaluar_conducta(guion, "rojo", "tiktok")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("pasos 3, 4 y 5", evaluacion.mensaje())

    def test_un_solo_error_queda_a_medias_y_no_inventa(self):
        datos = datos_base()
        datos["pasos"][1]["error"] = True
        datos["pasos"][1]["tex"] = "a = 2"
        evaluacion = evaluar_conducta(Guion.model_validate(datos), "rojo", "instagram")
        self.assertEqual(evaluacion.estado, "parcial")
        self.assertIn("no los inventes", evaluacion.mensaje())


class MoradoTest(unittest.TestCase):
    def test_carrera_ab_activa_tiktok(self):
        guion = _con_visual(
            {"tipo": "carrera_ab", "altura": "20 m", "rivales": ["5 kg", "2 kg"]},
            red="tiktok",
            contenido={"intenciones": ["mito"], "objetivo": "Probar la creencia de la caída."},
        )
        evaluacion = evaluar_conducta(guion, "morado", "tiktok")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("carrera de 5 kg y 2 kg", evaluacion.mensaje())

    def test_instagram_sin_intencion_mito_se_revisa(self):
        evaluacion = evaluar_conducta(_guion(red="instagram"), "morado", "instagram")
        self.assertEqual(evaluacion.estado, "revisar")
        self.assertIn("no declara la intención", evaluacion.mensaje())

    def test_instagram_con_intencion_mito_queda_activa(self):
        guion = _guion(
            red="instagram",
            contenido={"intenciones": ["mito"], "objetivo": "Romper la intuición equivocada."},
        )
        evaluacion = evaluar_conducta(guion, "morado", "instagram")
        self.assertEqual(evaluacion.estado, "activada")


class VerdeTest(unittest.TestCase):
    def test_reto_con_la_perilla_activa_la_cuenta(self):
        guion = _guion(
            red="tiktok",
            reto={"texto": "¿Cuánto vale el volumen?", "respuesta": {"texto": "Ocho."}},
            cuenta_atras=5,
        )
        evaluacion = evaluar_conducta(guion, "verde", "tiktok")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("5 s", evaluacion.mensaje())

    def test_un_reto_tiktok_sin_la_perilla_no_activa_la_cuenta(self):
        """Opt-in: la respuesta basta para el formato, pero la barra solo corre si está declarada."""
        guion = _guion(
            red="tiktok",
            reto={"texto": "¿Cuánto vale el volumen?", "respuesta": {"texto": "Ocho."}},
        )
        evaluacion = evaluar_conducta(guion, "verde", "tiktok")
        self.assertEqual(evaluacion.estado, "revisar")
        self.assertIn("cuenta_atras", evaluacion.mensaje())

    def test_la_pista_del_pilar_nombra_la_perilla_que_hace_falta(self):
        self.assertIn("cuenta_atras", pista_de_conducta("verde", "tiktok"))

    def test_instagram_usa_el_reto_sin_revelar_la_respuesta(self):
        guion = _guion(red="instagram", reto={"texto": "¿Cuánto vale el volumen?"})
        evaluacion = evaluar_conducta(guion, "verde", "instagram")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("sin respuesta", evaluacion.mensaje())


class AmbarTest(unittest.TestCase):
    def test_el_horario_es_un_dato_y_no_una_automatizacion(self):
        guion = _guion(
            red="instagram",
            contenido={"intenciones": ["dato"], "objetivo": "Conectar el concepto con la industria."},
        )
        evaluacion = evaluar_conducta(guion, "ambar", "instagram")
        self.assertEqual(evaluacion.estado, "dato")
        self.assertIn("21:00", evaluacion.mensaje())
        self.assertIn("no automatización", evaluacion.mensaje())


class AzulTest(unittest.TestCase):
    def test_un_dibujo_sin_zoom_se_recomienda(self):
        guion = _con_visual(
            {"tipo": "circuito", "fuente": "12 V", "resistencias": ["4 Ω", "6 Ω"]},
            red="tiktok",
        )
        evaluacion = evaluar_conducta(guion, "azul", "tiktok")
        self.assertEqual(evaluacion.estado, "recomendada")
        self.assertIn("Puedes activarlo", evaluacion.mensaje())

    def test_zoom_mas_dibujo_queda_activo(self):
        guion = _con_visual(
            {"tipo": "circuito", "fuente": "12 V", "resistencias": ["4 Ω", "6 Ω"]},
            red="tiktok",
            zoom_continuo=True,
        )
        evaluacion = evaluar_conducta(guion, "azul", "tiktok")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("zoom sobre el dibujo", evaluacion.mensaje())

    def test_instagram_cierra_con_una_ficha_guardable(self):
        guion = _guion(
            red="instagram",
            resumen={"tarjetas": [{"tex": "V = a^3"}]},
        )
        evaluacion = evaluar_conducta(guion, "azul", "instagram")
        self.assertEqual(evaluacion.estado, "activada")
        self.assertIn("1 tarjeta", evaluacion.mensaje())


class PistaTest(unittest.TestCase):
    def test_la_pista_de_cian_tiktok_pide_el_visual_y_protege_los_datos(self):
        pista = pista_de_conducta("cian", "tiktok")
        self.assertIn("optimizacion_en_vivo", pista)
        self.assertIn("No inventes", pista)

    def test_sin_pilar_no_hay_pista_ni_evaluacion(self):
        self.assertEqual(pista_de_conducta("", "tiktok"), "")
        self.assertIsNone(evaluar_conducta(_guion(red="tiktok"), "", "tiktok"))

    def test_un_objeto_que_no_es_guion_no_rompe_la_pareja(self):
        self.assertIsNone(evaluar_conducta(SimpleNamespace(), "cian", "tiktok"))
        self.assertEqual(avisos_de_conducta(SimpleNamespace(), "cian", "tiktok"), [])


class ParejaTest(unittest.TestCase):
    def test_producir_pareja_agrega_los_avisos_de_las_dos_redes(self):
        pistas: list[list[str]] = []

        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde="reto",
                materia="matematica",
                nivel="3° medio",
                titulo="Reto de volumen",
                idea_central="Duplicar la arista multiplica por ocho",
                por_que="Es un reto comprobable",
            )

        def redactar(_contenido, **kwargs):
            pistas.append(kwargs["pistas"])
            datos = datos_base()
            datos["red"] = kwargs["red"]
            datos["reto"] = {"texto": "¿Cuánto vale el volumen?"}
            if kwargs["red"] == "tiktok":
                datos["reto"]["respuesta"] = {"texto": "Ocho."}
                datos["cuenta_atras"] = 5  # lo que la pareja verde escribe hoy en el guion
            return SimpleNamespace(
                ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"),
                guion=Guion.model_validate(datos),
            )

        resultado = producir_pareja(
            "Duplicar la arista multiplica por ocho",
            render=False,
            clasificar=clasificar,
            redactar_fn=redactar,
        )

        self.assertEqual(len(resultado.avisos), 2)
        self.assertTrue(any("reto para comentarios" in aviso for aviso in resultado.avisos))
        self.assertTrue(any("reto con cuenta atrás" in aviso for aviso in resultado.avisos))
        self.assertTrue(all(aviso.startswith("✓") for aviso in resultado.avisos))
        self.assertTrue(any("reto práctico" in pista for pista in pistas[0]))
        self.assertTrue(any("cuenta atrás" in pista for pista in pistas[1]))

    def test_si_el_redactor_no_devuelve_guion_la_pareja_sigue(self):
        def clasificar(_contenido, **_kwargs):
            return FormaPareja(
                molde="reto",
                materia="matematica",
                nivel="3° medio",
                titulo="Reto",
                idea_central="Una idea",
            )

        def redactar(_contenido, **kwargs):
            return SimpleNamespace(ruta=Path(f"/tmp/{kwargs['nombre']}.yaml"), guion=None)

        resultado = producir_pareja(
            "Una idea",
            render=False,
            clasificar=clasificar,
            redactar_fn=redactar,
        )
        self.assertEqual(resultado.avisos, [])
        self.assertEqual(len(resultado.guiones), 2)


if __name__ == "__main__":
    unittest.main()
