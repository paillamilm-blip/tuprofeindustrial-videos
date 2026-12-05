"""Óptica y máquinas simples: refracción, péndulo, resorte y polea."""

import unittest

from pydantic import ValidationError
from yaml import safe_load

from tpi_videos.guion import Visual, _visual_yaml
from tpi_videos.redactor import PasoIA, _visual
from tpi_videos.temas import ColoresTema
from tpi_videos.visuales import (
    analizar_optica,
    analizar_pendulo,
    analizar_polea,
    analizar_resorte,
)

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    from manim import Text

    from tpi_videos.dibujos import ALTO_DIBUJO, optica, pendulo, polea, resorte

ANCHO_HOJA = 7.0  # el ancho útil de la hoja cuadriculada (componentes.ANCHO_UTIL)


class OpticaTest(unittest.TestCase):
    def test_el_raye_se_refracta_hacia_la_normal(self):
        figura = analizar_optica(1.0, 1.33, 30)
        self.assertAlmostEqual(figura.refraccion, 22.08, places=1)

    def test_de_vidrio_al_aire_a_60_no_sale_raye(self):
        figura = analizar_optica(1.5, 1.0, 60)
        self.assertIsNone(figura.refraccion)
        self.assertAlmostEqual(figura.critico, 41.8, places=1)

    def test_la_incidencia_pasa_rasando_no_vale(self):
        with self.assertRaises(ValueError) as error:
            analizar_optica(1.0, 1.33, 95)
        self.assertIn("90", str(error.exception))

    def test_un_indice_negativo_se_rechaza(self):
        with self.assertRaises(ValueError) as error:
            analizar_optica(0, 1.33, 30)
        self.assertIn("positiv", str(error.exception))


class MaquinasTest(unittest.TestCase):
    def test_el_pendulo_saca_su_periodo(self):
        figura = analizar_pendulo("1 m", 20)
        self.assertAlmostEqual(figura.periodo, 2.006, places=2)

    def test_el_pendulo_no_confunde_centimetros_con_metros(self):
        figura = analizar_pendulo("80 cm", 24)
        self.assertAlmostEqual(figura.periodo, 1.795, places=3)
        self.assertEqual((figura.longitud, figura.unidad), (80.0, "cm"))

    def test_el_pendulo_rechaza_angulo_plano(self):
        with self.assertRaises(ValueError) as error:
            analizar_pendulo("1 m", 0)
        self.assertIn("90", str(error.exception))

    def test_la_longitud_del_pendulo_necesita_numero(self):
        with self.assertRaises(ValueError) as error:
            analizar_pendulo("largo", 20)
        self.assertIn("número", str(error.exception))

    def test_el_resorte_convierte_centimetros_a_metros(self):
        figura = analizar_resorte("200 N/m", "10 cm")
        self.assertAlmostEqual(figura.fuerza, 20.0, places=6)

    def test_la_polea_saca_aceleracion_y_tension(self):
        figura = analizar_polea("3 kg", "2 kg")
        self.assertAlmostEqual(figura.aceleracion, 1.96, places=2)
        self.assertAlmostEqual(figura.tension, 23.52, places=2)

    def test_masas_iguales_no_mueven_la_polea(self):
        with self.assertRaises(ValueError) as error:
            analizar_polea("2 kg", "2 kg")
        self.assertIn("iguales", str(error.exception))


class ResorteLimiteTest(unittest.TestCase):
    def test_guardar_el_visual_no_pierde_el_limite_ni_el_tiempo(self):
        datos = dict(
            tipo="resorte", constante="200 N/m", extension="15 cm",
            limite_elastico="10 cm", duracion=12.0, anotar=["fuerza"],
        )
        guardado = safe_load("\n".join(_visual_yaml(datos)))
        self.assertEqual(guardado.get("limite_elastico"), "10 cm")
        self.assertEqual(guardado.get("duracion"), 12.0)
        self.assertEqual(Visual(**guardado).model_dump(), Visual(**datos).model_dump())

    def test_la_fuerza_no_extrapola_hooke_despues_de_fluencia(self):
        figura = analizar_resorte("200 N/m", "15 cm", limite_elastico="10 cm")
        self.assertAlmostEqual(figura.fuerza, 20.0)
        self.assertAlmostEqual(figura.permanente, 0.05)

    def test_descargar_conserva_cinco_centimetros_sin_fuerza(self):
        figura = analizar_resorte("200 N/m", "15 cm", limite_elastico="10 cm")
        for p, esperado in (
            (0.0, (0.0, 0.0, 0.0)),
            (0.25, (0.075, 15.0, 0.0)),
            (0.5, (0.15, 20.0, 0.05)),
            (0.675, (0.10, 10.0, 0.05)),
            (1.0, (0.05, 0.0, 0.05)),
        ):
            with self.subTest(progreso=p):
                for real, valor in zip(figura.estado(p), esperado, strict=True):
                    self.assertAlmostEqual(real, valor)

    def test_llegar_al_limite_o_quedarse_debajo_no_deforma(self):
        for extension, fuerza in (("5 cm", 10.0), ("10 cm", 20.0)):
            with self.subTest(extension=extension):
                figura = analizar_resorte("200 N/m", extension, limite_elastico="10 cm")
                self.assertAlmostEqual(figura.fuerza, fuerza)
                self.assertEqual(figura.permanente, 0.0)
                self.assertEqual(figura.estado(1.0), (0.0, 0.0, 0.0))

    def test_el_limite_se_convierte_a_metros(self):
        for limite in ("100 mm", "10 cm", "1 dm", "0,1 m"):
            with self.subTest(limite=limite):
                figura = analizar_resorte("200 N/m", "15 cm", limite_elastico=limite)
                self.assertAlmostEqual(figura.permanente, 0.05)

    def test_rechaza_limites_sin_longitud_y_tiempos_invalidos(self):
        for limite in ("0 cm", "-1 cm", "10 N", "10", ""):
            with self.subTest(limite=limite), self.assertRaises(ValueError):
                analizar_resorte("200 N/m", "15 cm", limite_elastico=limite)
        for duracion in (0, -1, 21, float("nan"), float("inf")):
            with self.subTest(duracion=duracion), self.assertRaises(ValueError):
                analizar_resorte("200 N/m", "15 cm", limite_elastico="10 cm", duracion=duracion)

    def test_el_modelo_con_limite_no_confunde_unidades_de_fuerza_o_velocidad(self):
        for constante, extension in (("200 N/cm", "15 cm"), ("200", "15 cm"), ("200 N/m", "15 cm/s")):
            with self.subTest(constante=constante, extension=extension), self.assertRaises(ValueError):
                analizar_resorte(constante, extension, limite_elastico="10 cm")

    def test_el_editor_ofrece_el_limite_y_el_qc_respeta_su_reloj(self):
        from tpi_videos.revision import _duracion_de_movimiento
        from tpi_videos.visuales import VISUALES

        self.assertIn("limite_elastico", VISUALES["resorte"].campos)
        self.assertIn("duracion", VISUALES["resorte"].campos)
        visual = Visual(
            tipo="resorte", constante="200 N/m", extension="15 cm",
            limite_elastico="10 cm", duracion=12.0,
        )
        self.assertEqual(_duracion_de_movimiento(visual), 12.0)

    def test_la_ia_conserva_limite_y_duracion_hasta_el_dibujo(self):
        paso = PasoIA(
            nota="Descarga el resorte", tex=r"x_p = 0{,}05\ \mathrm{m}",
            voz="Quedan cinco centímetros.", dibujo="resorte", constante="200 N/m",
            extension="15 cm", limite_elastico="10 cm", duracion=12.0,
        )
        datos = _visual(paso)
        self.assertEqual(datos.get("limite_elastico"), "10 cm")
        figura = Visual(**datos).resorte()
        self.assertEqual(figura.duracion, 12.0)
        self.assertAlmostEqual(figura.estado(1.0)[0], 0.05)


class GuionOpticaMaquinasTest(unittest.TestCase):
    def test_la_optica_pide_sus_tres_datos(self):
        visual = Visual(tipo="optica", n1=1.0, n2=1.33, angulo_incidence=30)
        self.assertAlmostEqual(visual.optica().refraccion, 22.08, places=1)

    def test_el_pendulo_reusa_el_angulo(self):
        visual = Visual(tipo="pendulo", longitud="1 m", angulo=20, anotar=["periodo"])
        self.assertAlmostEqual(visual.pendulo().periodo, 2.006, places=2)

    def test_la_velocidad_es_una_marca_opcional_del_pendulo(self):
        visual = Visual(tipo="pendulo", longitud="1 m", angulo=20, anotar=["velocidad"])
        self.assertEqual(visual.anotar, ["velocidad"])

    def test_el_resorte_pide_constante_y_extension(self):
        visual = Visual(tipo="resorte", constante="200 N/m", extension="10 cm")
        self.assertAlmostEqual(visual.resorte().fuerza, 20.0, places=6)

    def test_sin_segunda_masa_no_hay_polea(self):
        with self.assertRaises(ValidationError) as error:
            Visual(tipo="polea", masa_a="3 kg")
        self.assertIn("masa_b", str(error.exception))

    def test_el_yaml_guarda_el_pendulo(self):
        texto = "\n".join(_visual_yaml({"tipo": "pendulo", "longitud": "1 m", "angulo": 20}))
        self.assertIn("tipo: pendulo", texto)
        self.assertIn("longitud", texto)

    def test_la_ia_puede_pedir_la_polea(self):
        paso = PasoIA(
            nota="Suelta las masas",
            tex=r"a = 1{,}96\ \text{m/s}^2",
            voz="Mira la polea.",
            dibujo="polea",
            masa_a="3 kg",
            masa_b="2 kg",
        )
        visual = Visual(**_visual(paso))
        self.assertEqual(visual.tipo, "polea")


@unittest.skipUnless(MANIM, "manim no está instalado")
class DibujoOpticaMaquinasTest(unittest.TestCase):
    def _textos(self, dib) -> str:
        return " | ".join(m.original_text for m in dib.mobs.get_family() if isinstance(m, Text))

    def test_la_optica_escribe_los_dos_angulos(self):
        dib = optica(analizar_optica(1.0, 1.33, 30), [], ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO)
        self.assertLessEqual(dib.mobs.width, ANCHO_HOJA + 1e-6)
        self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)
        textos = self._textos(dib)
        self.assertIn("30°", textos)
        self.assertIn("22", textos)

    def test_el_pendulo_anota_su_periodo(self):
        dib = pendulo(analizar_pendulo("1 m", 20), ["periodo"], ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO)
        self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)
        self.assertIn("2,0", self._textos(dib))

    def test_el_resorte_escribe_su_fuerza(self):
        dib = resorte(
            analizar_resorte("200 N/m", "10 cm"), ["fuerza"], ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO
        )
        self.assertLessEqual(dib.mobs.width, ANCHO_HOJA + 1e-6)
        self.assertTrue(dib.trazo)
        self.assertIn("20 N", self._textos(dib))

    def test_la_polea_escribe_su_aceleracion(self):
        dib = polea(analizar_polea("3 kg", "2 kg"), ["aceleracion"], ColoresTema(), ANCHO_HOJA, ALTO_DIBUJO)
        self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)
        self.assertIn("1,96", self._textos(dib))


if __name__ == "__main__":
    unittest.main()
