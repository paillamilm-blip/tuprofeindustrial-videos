"""La capa de pilares: seis, con dos formatos, mapeo real y conductas declaradas (no automáticas)."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from tpi_videos.errores import ErrorMotor
from tpi_videos.formatos import cargar_formatos
from tpi_videos.moldes import MOLDES
from tpi_videos.pareja import plan_de_pareja
from tpi_videos.pilares import (
    PILARES_POR_DEFECTO,
    cargar_pilares,
    parametros_de,
    pilar_de_molde,
    plan_de_pilar,
)
from tpi_videos.temas import FAMILIA_DE_ESTILO, TEMA_POR_MOLDE, existe_tema

ORDEN = PILARES_POR_DEFECTO
PLANTILLA = Path(__file__).resolve().parents[1] / "src/tpi_videos/plantillas/pilares.yaml"


class CatalogoTest(unittest.TestCase):
    def test_los_seis_pilares_cargan_en_su_orden(self):
        pilares = cargar_pilares()
        self.assertEqual(tuple(pilares), ORDEN)
        self.assertEqual(tuple(pilares), PILARES_POR_DEFECTO)
        self.assertEqual([p.orden for p in pilares.values()], [1, 2, 3, 4, 5, 6])

    def test_cada_pilar_tiene_color_rotulo_objetivo_kpi_y_dos_formatos(self):
        for p in cargar_pilares().values():
            self.assertEqual(p.id, p.color)
            self.assertRegex(p.hex, r"^#[0-9A-F]{6}$")
            self.assertTrue(p.rotulo.strip())
            self.assertTrue(p.objetivo.strip())
            self.assertTrue(p.kpi.strip())
            self.assertTrue(p.instagram.descripcion.strip())
            self.assertTrue(p.tiktok.descripcion.strip())

    def test_el_mapeo_a_moldes_y_temas_existe_y_es_coherente(self):
        for p in cargar_pilares().values():
            self.assertIn(p.molde, MOLDES, p.id)
            self.assertIn(p.tema, TEMA_POR_MOLDE.values(), p.id)
            self.assertEqual(TEMA_POR_MOLDE[p.molde], p.tema, p.id)
            self.assertEqual(FAMILIA_DE_ESTILO[p.tema], p.color, p.id)
            self.assertTrue(existe_tema(p.tema), p.id)

    def test_tiktok_mantiene_la_pizarra_y_toma_el_acento_del_pilar(self):
        for p in cargar_pilares().values():
            self.assertEqual(p.tiktok.pizarra, "cuaderno_del_profe", p.id)
            self.assertEqual(p.tiktok.acento, p.color, p.id)
            self.assertEqual(p.instagram.tema, p.tema, p.id)

    def test_cada_molde_conocido_encuentra_su_pilar(self):
        for molde in MOLDES:
            self.assertIsNotNone(pilar_de_molde(molde), molde)

    def test_azul_apunta_a_la_familia_hacks_y_su_mismo_tema(self):
        """«hacks» es una familia de contenido, no un molde: el pilar la declara aparte."""
        azul = cargar_pilares()["azul"]
        hacks = cargar_formatos()["hacks"]
        self.assertEqual(azul.familia, "hacks")
        self.assertEqual(azul.tema, hacks.tema)
        self.assertEqual(azul.hex, hacks.color.upper())
        self.assertIsNone(cargar_pilares()["cian"].familia)  # los demás no inventan familia


class PlanTest(unittest.TestCase):
    def test_el_plan_de_pilar_reparte_ig_por_molde_y_tiktok_por_pilar(self):
        for p in cargar_pilares().values():
            plan = plan_de_pilar(p.molde)
            self.assertEqual(plan.pilar, p.id)
            self.assertEqual(plan.familia, p.color)
            self.assertEqual(plan.tema_ig, p.tema)
            self.assertEqual(plan.tema_tiktok, "cuaderno_del_profe")

    def test_el_plan_del_azul_declara_la_familia_hacks(self):
        plan = plan_de_pilar("nadie_te_enseno")
        self.assertEqual(plan.pilar, "azul")
        self.assertEqual(plan.familia, "azul")  # familia de color
        self.assertEqual(plan.familia_contenido, "hacks")  # familia de contenido
        self.assertIsNone(plan_de_pilar("pov").familia_contenido)

    def test_la_pareja_usa_el_pilar_como_fuente_de_verdad(self):
        plan = plan_de_pareja("tres_errores")
        self.assertEqual(plan.pilar, "rojo")
        self.assertEqual(plan.familia, "rojo")
        self.assertEqual(plan.ig.tema, "consola_error")
        self.assertEqual(plan.tiktok.tema, "cuaderno_del_profe")
        self.assertEqual(plan.tiktok.portada_estilo, "rojo")

    def test_un_molde_desconocido_no_inventa_plan(self):
        with self.assertRaises(ErrorMotor):
            plan_de_pilar("no_existe")


class ParametrosTest(unittest.TestCase):
    def test_optimizacion_en_vivo_es_del_cian_en_tiktok(self):
        self.assertTrue(parametros_de("cian", "tiktok").optimizacion_en_vivo)
        self.assertFalse(parametros_de("cian", "instagram").optimizacion_en_vivo)

    def test_carrera_ab_es_del_morado_en_tiktok(self):
        self.assertTrue(parametros_de("morado", "tiktok").carrera_ab)
        self.assertFalse(parametros_de("morado", "instagram").carrera_ab)

    def test_la_cuenta_atras_del_verde_son_cinco_segundos(self):
        self.assertEqual(parametros_de("verde", "tiktok").cuenta_atras_segundos, 5)

    def test_el_zoom_continuo_es_del_azul_en_tiktok(self):
        self.assertTrue(parametros_de("azul", "tiktok").zoom_continuo)

    def test_el_horario_del_ambar_es_un_dato_editorial(self):
        self.assertEqual(parametros_de("ambar", "instagram").horario_sugerido, "21:00")
        self.assertIsNone(parametros_de("ambar", "tiktok").horario_sugerido)

    def test_el_modulo_no_programa_ni_dispara_nada(self):
        from tpi_videos import pilares

        fuente = Path(pilares.__file__).read_text(encoding="utf-8")
        for prohibido in ("launchd", "crontab", "schedule", "subprocess", "datetime.now"):
            self.assertNotIn(prohibido, fuente)


class ValidacionTest(unittest.TestCase):
    def _con(self, cambio) -> Path:
        datos = yaml.safe_load(PLANTILLA.read_text(encoding="utf-8"))
        cambio(datos["pilares"])
        temporal = Path(tempfile.mkdtemp()) / "pilares.yaml"
        temporal.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
        return temporal

    def test_un_tema_que_no_corresponde_al_molde_se_rechaza(self):
        ruta = self._con(lambda p: p["cian"].update(tema="consola_error"))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("consola_pasos", str(sube.exception))

    def test_un_acento_de_tiktok_distinto_del_pilar_se_rechaza(self):
        ruta = self._con(lambda p: p["azul"]["tiktok"].update(acento="verde"))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("acento", str(sube.exception))

    def test_un_id_que_no_coincide_con_su_clave_se_rechaza(self):
        ruta = self._con(lambda p: p["rojo"].update(id="naranja"))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("id", str(sube.exception))

    def test_dos_pilares_con_el_mismo_orden_se_rechazan(self):
        ruta = self._con(lambda p: p["verde"].update(orden=1))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("orden", str(sube.exception))

    def test_una_familia_de_contenido_que_no_existe_se_rechaza(self):
        ruta = self._con(lambda p: p["azul"].update(familia="familia_inventada"))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("familia", str(sube.exception))

    def test_una_familia_con_otro_tema_se_rechaza(self):
        ruta = self._con(lambda p: p["azul"].update(familia="trampas"))
        with self.assertRaises(ErrorMotor) as sube:
            cargar_pilares(ruta)
        self.assertIn("tema", str(sube.exception))


class CliTest(unittest.TestCase):
    def test_el_comando_pilares_lista_y_no_falla(self):
        from tpi_videos.cli import main

        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.assertEqual(main(["pilares"]), 0)
        texto = salida.getvalue()
        for clave in ORDEN:
            self.assertIn(clave, texto)
        self.assertIn("cuaderno_del_profe", texto)
        self.assertIn("familia hacks", texto)

    def test_el_comando_pilares_en_json_es_completo(self):
        from tpi_videos.cli import main

        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.assertEqual(main(["pilares", "--json"]), 0)
        datos = json.loads(salida.getvalue())
        self.assertEqual(tuple(datos), ORDEN)
        self.assertEqual(datos["azul"]["familia"], "hacks")
        self.assertTrue(datos["cian"]["tiktok"]["parametros"]["optimizacion_en_vivo"])
        self.assertEqual(datos["ambar"]["instagram"]["parametros"]["horario_sugerido"], "21:00")

    def test_el_comando_parametros_muestra_las_conductas(self):
        from tpi_videos.cli import main

        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            self.assertEqual(main(["pilares", "--parametros"]), 0)
        texto = salida.getvalue()
        for esperado in ("optimizacion_en_vivo", "carrera_ab", "cuenta_atras_segundos=5", "zoom_continuo", "21:00"):
            self.assertIn(esperado, texto)
        self.assertIn("no se convierte en cron", texto)


if __name__ == "__main__":
    unittest.main()
