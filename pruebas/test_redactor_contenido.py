"""La IA redacta contenido educativo (dato, mito, error, ejercicio), no solo ejercicios.

La red y LaTeX se simulan; el esquema, a_guion, la validación del Guion, el formato y el YAML son reales.
"""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tpi_videos import redactor
from tpi_videos.errores import ErrorMotor
from tpi_videos.guion import Contenido, cargar_guion


def _dato(**cambios):
    d = redactor.EJEMPLO.model_dump()
    d["es_contenido_educativo"] = True
    d["contenido"] = {"intenciones": ["dato"], "objetivo": "Explicar la gravedad sin pedir un cálculo."}
    d["resultado_tex"] = ""
    d["resultado_texto"] = "La gravedad acelera la caída."
    d.update(cambios)
    return redactor.GuionIA.model_validate(d)


APRUEBA = redactor.RevisionIA(aprobado=True, problemas=[])


def _redactar(respuestas, **kw):
    pedidos = []

    def pedir(cliente, modelo, sistema, contenido, esquema, *a, **k):
        pedidos.append(list(contenido))
        return respuestas.pop(0)

    with TemporaryDirectory() as carpeta, patch.dict(os.environ, {"TPI_RAIZ": carpeta}):
        (Path(carpeta) / "guiones").mkdir()
        with (
            patch("tpi_videos.ia.cliente", return_value=object()),
            patch.object(redactor, "pedir_json", side_effect=pedir),
            patch.object(redactor, "errores_latex", return_value=[]),
        ):
            resultado = redactor.redactar("Explica qué hace la gravedad durante una caída.", **kw)
        g = cargar_guion(resultado.ruta)
        texto = resultado.ruta.read_text(encoding="utf-8")
    return resultado, g, texto, pedidos


class TrazaDelPilarEnElArchivoTest(unittest.TestCase):
    """Lo que aplicó el pilar tiene que leerse en el guion escrito, no solo en el dict en memoria.

    Las pruebas de traza sin reto aíslan la perilla; las de reto ejercitan la respuesta y la red.
    """

    def test_el_guion_guardado_trae_el_valor_y_la_linea_de_traza(self):
        r, g, texto, _ = _redactar(
            [_dato(reto_texto=""), APRUEBA],
            red="tiktok",
            tema="pizarra_acrilica",
            parametros={"cuenta_atras": (5, "del pilar verde")},
        )
        self.assertEqual(g.cuenta_atras, 5)
        self.assertIn("Parámetros aplicados al preparar la pareja:", texto)
        self.assertIn("- cuenta_atras: 5 — del pilar verde", texto)
        self.assertIn("cuenta_atras: 5", texto)
        self.assertEqual(r.parametros, ["cuenta_atras: 5 — del pilar verde"])

    def test_el_redactor_no_puede_heredar_una_perilla_que_la_ia_no_escribe(self):
        """``GuionIA`` no tiene ``cuenta_atras``: acá siempre manda lo que pidió la pareja."""
        _, g, texto, _ = _redactar(
            [_dato(reto_texto="", cuenta_atras=8), APRUEBA],
            red="tiktok",
            tema="pizarra_acrilica",
            parametros={"cuenta_atras": (5, "del pilar verde")},
        )
        self.assertEqual(g.cuenta_atras, 5)
        self.assertNotIn("se queda lo del guion", texto)

    def test_sin_parametros_el_archivo_no_menciona_nada(self):
        _, g, texto, _ = _redactar([_dato(reto_texto=""), APRUEBA], red="tiktok", tema="pizarra_acrilica")
        self.assertIsNone(g.cuenta_atras)
        self.assertNotIn("Parámetros aplicados", texto)

    def test_esquema_ia_conserva_la_respuesta_para_convertirla(self):
        dato = _dato(reto_respuesta_texto="3 s", reto_respuesta_voz="Tres segundos.")
        self.assertEqual(dato.model_dump().get("reto_respuesta_texto"), "3 s")
        self.assertEqual(dato.model_dump().get("reto_respuesta_voz"), "Tres segundos.")

    def test_reto_tiktok_se_redacta_con_respuesta_y_sin_barra_implicita(self):
        dato = _dato(reto_respuesta_texto="3 s", reto_respuesta_voz="Tres segundos.")
        # Sin el cable de respuesta la validación vuelve a pedir correcciones y termina fallando.
        r, g, texto, pedidos = _redactar([dato, APRUEBA], red="tiktok", tema="pizarra_acrilica")
        self.assertEqual(g.reto.respuesta.texto, "3 s")
        self.assertEqual(g.reto.respuesta.voz, "Tres segundos.")
        self.assertIn("respuesta:", texto)
        self.assertIsNone(g.cuenta_atras)
        self.assertEqual(r.rondas, 0)
        self.assertTrue(any("reto_respuesta_texto" in str(p) for p in pedidos[0]))

    def test_respuesta_de_tiktok_no_se_filtra_a_instagram(self):
        dato = _dato(reto_respuesta_texto="3 s", reto_respuesta_voz="Tres segundos.")
        _, g, texto, _ = _redactar([dato, APRUEBA], red="instagram")
        self.assertIsNotNone(g.reto)
        self.assertIsNone(g.reto.respuesta)
        self.assertNotIn("respuesta:", texto)

    def test_reto_sin_respuesta_se_corrige_sin_inventar_resultado(self):
        corregido = _dato(reto_respuesta_texto="3 s", reto_respuesta_voz="Tres segundos.")
        r, g, _, _ = _redactar([_dato(), corregido, APRUEBA], red="tiktok")
        self.assertEqual(r.rondas, 1)
        self.assertEqual(g.reto.respuesta.texto, "3 s")

    def test_no_escribe_respuesta_huerfana_sin_reto(self):
        dato = _dato(reto_texto="", reto_respuesta_texto="3 s")
        _, g, texto, _ = _redactar([dato, APRUEBA], red="tiktok")
        self.assertIsNone(g.reto)
        self.assertNotIn("respuesta:", texto)


class RedactorContenidoTest(unittest.TestCase):
    def test_dato_educativo_se_escribe_y_se_relee(self):
        _, g, texto, _ = _redactar([_dato(), APRUEBA])
        self.assertEqual(g.contenido.intenciones, ["dato"])
        self.assertEqual(g.resultado.texto, "La gravedad acelera la caída.")
        self.assertEqual(g.resultado.tex, "")
        self.assertNotIn("  tex: ''", texto)

    def test_paso_sin_formula_no_escribe_tex_vacio(self):
        d = _dato()
        d.pasos[0].tex = ""
        d.pasos[0].mapa = []
        d.pasos[0].destacar = []
        d.pasos[0].halo = []
        d.pasos[0].resaltar_cambio = False
        _, g, texto, _ = _redactar([d, APRUEBA])
        self.assertIsNone(g.pasos[0].tex)
        self.assertNotIn("tex: ''", texto)

    def test_fuera_de_stem_se_rechaza(self):
        no = _dato(es_contenido_educativo=False, motivo="Es una receta de cocina.")
        with self.assertRaisesRegex(ErrorMotor, "No hay contenido educativo suficiente"):
            _redactar([no])

    def test_contenido_manual_manda_sobre_el_inferido_en_cada_ronda(self):
        manual = Contenido(intenciones=["mito"], objetivo="Desarmar que lo pesado cae antes.")
        rechazo = redactor.RevisionIA(aprobado=False, problemas=["paso 1: falta el porqué"])
        _, g, _, pedidos = _redactar([_dato(), rechazo, _dato(), APRUEBA], contenido=manual)
        self.assertEqual(g.contenido, manual)
        self.assertTrue(any("CONTENIDO ELEGIDO" in str(p) for p in pedidos[0]))
        self.assertEqual(len(pedidos), 4)  # la corrección vuelve a pasar por el revisor

    def test_manual_no_salta_la_clasificacion(self):
        manual = Contenido(intenciones=["dato"], objetivo="Algo.")
        with self.assertRaises(ErrorMotor):
            _redactar([_dato(es_contenido_educativo=False, motivo="No es STEM.")], contenido=manual)

    def test_ejercicio_sin_resultado_vuelve_a_corregirse(self):
        sin = _dato(contenido={"intenciones": ["ejercicio"], "objetivo": "Calcular t."}, resultado_texto="")
        con = _dato(contenido={"intenciones": ["ejercicio"], "objetivo": "Calcular t."},
                    resultado_tex="t \\approx 2{,}02\\ \\text{s}", resultado_texto="")  # fmt: skip
        r, g, _, _ = _redactar([sin, con, APRUEBA])
        self.assertEqual(r.rondas, 1)
        self.assertTrue(any("fórmula final" in h for h in r.historial))
        self.assertTrue(g.resultado.tex)

    def test_mapa_inventado_se_descarta(self):
        d = _dato()
        d.pasos[0].mapa = [redactor.MapaIA(termino="zeta_{99}", concepto="inventado")]
        _, g, _, _ = _redactar([d, APRUEBA])
        self.assertEqual(g.pasos[0].mapa, [])

    def test_ejercicio_heredado_sin_contenido_sigue_igual(self):
        e = redactor.EJEMPLO.model_copy(update={"es_contenido_educativo": True})
        _, g, texto, _ = _redactar([e, APRUEBA])
        self.assertIsNone(g.contenido)
        self.assertNotIn("contenido:", texto)
        self.assertTrue(g.resultado.tex)


if __name__ == "__main__":
    unittest.main()
