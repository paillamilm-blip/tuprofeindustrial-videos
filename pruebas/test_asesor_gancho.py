"""Pruebas del Asesor de Gancho 0-3 s, Test en Mudo y ADN de gancho."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tpi_videos import asesor_gancho, cli
from tpi_videos.guion import a_yaml, cargar_guion


def _datos_base() -> dict:
    return {
        "titulo": "Error clásico en integral de x⁻²",
        "red": "tiktok",
        "perfil_duracion": "corto",
        "materia": "matematica",
        "nivel": "Cálculo 1",
        "tema": "cuaderno_del_profe",
        "molde": "tres_errores",
        "gancho": {
            "texto": "¿Logaritmo natural? ¡Error!",
            "tex": r"\int \frac{1}{x^2}\,dx = \ln(x^2)",
            "voz": "Si integras uno partido en x cuadrado como logaritmo, acabas de perder todo el puntaje.",
        },
        "enunciado": {"texto": "Solo exponente 1 usa ln.", "voz": "El logaritmo funciona solo cuando el exponente es uno."},
        "pasos": [
            {"nota": "1. Sube la potencia", "tex": r"\int x^{-2}\,dx", "voz": "Sube la x con exponente negativo.", "error": True},
            {"nota": "2. Integra", "tex": r"-\frac{1}{x} + C", "voz": "El resultado es menos uno partido en x."},
        ],
        "resultado": {"tex": r"-\frac{1}{x} + C", "texto": "Resultado correcto.", "voz": "Menos uno partido en x más constante."},
        "cierre": {"texto": "Guárdalo", "voz": "Guárdalo para Cálculo 1."},
    }


class AsesorGanchoTest(unittest.TestCase):
    def test_adn_gancho_y_asesor_local_generan_3_variantes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "g.yaml"
            ruta.write_text(a_yaml(_datos_base()), encoding="utf-8")
            g = cargar_guion(ruta)
            adn = asesor_gancho.adn_gancho(g)
            self.assertEqual(adn["molde"], "tres_errores")
            self.assertEqual(adn["arranque"], "estandar")
            self.assertTrue(adn["tiene_tex"])

            res = asesor_gancho.asesorar_gancho(ruta, usar_ia=False, renderizar_preview=False)
            self.assertEqual(len(res.variantes), 3)
            self.assertEqual([v.angulo for v in res.variantes], ["error", "contraste", "fenomeno"])
            self.assertFalse(res.test_mudo.movimiento_temprano)
            self.assertTrue(res.test_mudo.cero_spoiler)

    def test_aplicar_gancho_actualiza_yaml_y_valida(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "g.yaml"
            ruta.write_text(a_yaml(_datos_base()), encoding="utf-8")
            res = asesor_gancho.asesorar_gancho(ruta, usar_ia=False, renderizar_preview=False)
            asesor_gancho.aplicar_gancho(ruta, res.variantes[0])
            g2 = cargar_guion(ruta)
            self.assertEqual(g2.arranque, "golpe_tachado")
            self.assertEqual(g2.gancho.voz, res.variantes[0].voz)

    def test_test_mudo_con_ia_mockeada_y_cli_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "g.yaml"
            ruta.write_text(a_yaml(_datos_base()), encoding="utf-8")
            cuadro = Path(tmp) / "c.jpg"
            cuadro.write_bytes(b"jpg")

            prop_fake = asesor_gancho.RespuestaPropuestasIA(
                variantes=asesor_gancho._propuestas_locales(cargar_guion(ruta)),
                resumen="Resumen IA de prueba",
            )
            mudo_fake = asesor_gancho.RespuestaTestMudoIA(
                puntaje=92,
                se_entiende_en_mudo=True,
                movimiento_temprano=True,
                cero_spoiler=True,
                observaciones=[],
            )
            with (
                patch.object(asesor_gancho.ia, "obtener_clave", return_value="fake-key"),
                patch.object(asesor_gancho, "_llamar_gemini_propuestas", return_value=(prop_fake, "gemini-3.8-flash")),
                patch("tpi_videos.render.crear_clip_gancho", return_value=Path(tmp) / "prev.mp4"),
                patch.object(asesor_gancho, "_extraer_cuadros_preview", return_value=[cuadro]),
                patch.object(asesor_gancho, "_llamar_gemini_test_mudo", return_value=mudo_fake),
            ):
                res = asesor_gancho.asesorar_gancho(ruta, usar_ia=True, renderizar_preview=True)
                self.assertTrue(res.usado_ia)
                self.assertEqual(res.puntaje_gancho, 92)
                self.assertTrue(res.test_mudo.se_entiende_en_mudo)

        parser = cli.construir_parser()
        args = parser.parse_args(["asesorar-gancho", "guiones/ejemplo.yaml", "--sin-ia", "--sin-preview", "--aplicar"])
        self.assertEqual(args.func, cli.cmd_asesorar_gancho)
        self.assertTrue(args.aplicar)
