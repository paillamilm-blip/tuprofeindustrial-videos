"""«carrera_ab» como tipo de dibujo del motor: dos cuerpos que caen y llegan juntos.

La mitad TikTok de la pareja 3 ES la carrera: dos cuerpos, la misma altura de partida y el mismo
instante de llegada. Lo que se prueba acá es lo que hace que el tipo sirva para otros videos y no
solo para esta pareja: que un guion la pida con dos datos (desde qué altura y quiénes corren), que
el panel y la IA la ofrezcan, y que la pose deje las dos alturas iguales en cada cuadro — porque esa
igualdad es exactamente la afirmación que el video defiende.
"""

import unittest

from tpi_videos.guion import Visual
from tpi_videos.revision import _duracion_de_movimiento
from tpi_videos.visuales import CAMPOS, SEGUNDOS_VISUAL, VISUALES, opciones_select

TIPO = "carrera_ab"

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    from manim import Text

    from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual
    from tpi_videos.temas import ColoresTema

ANCHO_PIZARRA = 7.6  # el ancho útil de la pizarra acrílica (componentes.ANCHO_UTIL)
TIEMPO_20_M = 2.0203  # s: √(2·20 / 9,8), el mismo número que dice el reel de la pareja


def guion(**extra) -> dict:
    datos = {"tipo": TIPO, "altura": "20 m", "rivales": ["5 kg", "2 kg"]}
    datos.update(extra)
    return datos


class CatalogoTest(unittest.TestCase):
    def test_la_tabla_conoce_el_tipo_con_su_tarjeta(self):
        tipo = VISUALES[TIPO]
        self.assertTrue(tipo.nombre and tipo.icono)
        self.assertEqual(tipo.materia, "fisica")
        self.assertIn(TIPO, SEGUNDOS_VISUAL)
        self.assertTrue(tipo.ejemplo, "sin ejemplo el panel no tiene miniatura")

    def test_sus_campos_estan_en_el_catalogo_del_panel(self):
        for clave in VISUALES[TIPO].campos:
            self.assertIn(clave, CAMPOS, f"{clave} no está en el catálogo de campos")
            self.assertTrue(CAMPOS[clave].etiqueta, f"{clave} se vería sin etiqueta en el panel")

    def test_el_editor_lo_ofrece_en_la_lista_de_dibujos(self):
        self.assertIn(TIPO, opciones_select())
        self.assertTrue(opciones_select()[TIPO].startswith("Física · "))


class GuionTest(unittest.TestCase):
    def test_un_paso_puede_pedir_la_carrera_y_sale_su_tiempo(self):
        """El tiempo no se escribe a mano en el guion: lo calcula el motor desde la altura."""
        carrera = Visual.model_validate(guion()).carrera()
        self.assertAlmostEqual(carrera.altura, 20.0, places=6)
        self.assertEqual(carrera.unidad, "m")
        self.assertAlmostEqual(carrera.tiempo, TIEMPO_20_M, places=2)

    def test_la_altura_mide_desde_el_suelo_y_se_acaba_ahí(self):
        carrera = Visual.model_validate(guion()).carrera()
        self.assertAlmostEqual(carrera.altura_en(0.0), 20.0, places=6)
        self.assertAlmostEqual(carrera.altura_en(carrera.tiempo), 0.0, places=6)

    def test_media_altura_no_es_medio_tiempo(self):
        """A la mitad del tiempo cayó sólo un cuarto: una pose lineal mentiría sobre la caída."""
        carrera = Visual.model_validate(guion()).carrera()
        self.assertAlmostEqual(carrera.altura_en(carrera.tiempo / 2), 15.0, places=6)

    def test_otra_altura_da_otro_tiempo(self):
        carrera = Visual.model_validate(guion(altura="5 m")).carrera()
        self.assertAlmostEqual(carrera.tiempo, 1.01, places=2)

    def test_los_dos_rivales_llevan_su_nombre_como_se_lee_en_pantalla(self):
        carrera = Visual.model_validate(guion()).carrera()
        self.assertEqual([r.etiqueta for r in carrera.rivales], ["5 kg", "2 kg"])

    def test_un_rival_sin_numero_tambien_corre(self):
        """«pluma» y «martillo» no tienen masa escrita: la carrera igual se dibuja, sin inventarla."""
        carrera = Visual.model_validate(guion(rivales=["pluma", "martillo"])).carrera()
        self.assertEqual([r.masa for r in carrera.rivales], [None, None])

    def test_sin_altura_el_aviso_dice_altura(self):
        datos = guion()
        del datos["altura"]
        with self.assertRaisesRegex(Exception, "altura"):
            Visual.model_validate(datos)

    def test_sin_rivales_el_aviso_dice_rivales(self):
        datos = guion()
        del datos["rivales"]
        with self.assertRaisesRegex(Exception, "rivales"):
            Visual.model_validate(datos)

    def test_un_solo_rival_no_es_una_carrera(self):
        with self.assertRaisesRegex(Exception, "dos"):
            Visual.model_validate(guion(rivales=["5 kg"]))

    def test_tres_rivales_tampoco(self):
        with self.assertRaisesRegex(Exception, "dos"):
            Visual.model_validate(guion(rivales=["5 kg", "2 kg", "1 kg"]))

    def test_una_altura_con_unidad_de_tiempo_no_es_altura(self):
        with self.assertRaisesRegex(Exception, "20"):
            Visual.model_validate(guion(altura="20 s"))

    def test_el_visual_guardado_en_yaml_vuelve_a_leerse(self):
        """El panel y el redactor guardan el guion con _visual_yaml: si pierde rivales, reabrir revienta."""
        import yaml

        from tpi_videos.guion import _visual_yaml

        datos = Visual.model_validate(guion()).model_dump(exclude_none=True)
        bloque = yaml.safe_load("\n".join(_visual_yaml(datos, "")))
        self.assertEqual(bloque["tipo"], TIPO)
        self.assertEqual(bloque["altura"], "20 m")
        self.assertEqual(bloque["rivales"], ["5 kg", "2 kg"])
        self.assertNotIn("resistencias", bloque)
        Visual.model_validate(bloque)


MITO = "el de 5 kg llega antes"


class ApuestaTest(unittest.TestCase):
    """La opción perdedora del video es la creencia, no uno de los cuerpos: por eso se escribe aparte."""

    def test_la_apuesta_del_mito_llega_al_motor(self):
        carrera = Visual.model_validate(guion(mito=MITO)).carrera()
        self.assertEqual(carrera.mito, MITO)

    def test_sin_apuesta_no_hay_a_quien_atenuar(self):
        self.assertIsNone(Visual.model_validate(guion()).carrera().mito)

    def test_la_apuesta_vuelve_al_releer_el_guardado(self):
        import yaml

        from tpi_videos.guion import _visual_yaml

        datos = Visual.model_validate(guion(mito=MITO)).model_dump(exclude_none=True)
        bloque = yaml.safe_load("\n".join(_visual_yaml(datos, "")))
        self.assertEqual(bloque["mito"], MITO)
        self.assertEqual(Visual.model_validate(bloque).carrera().mito, MITO)


class DuracionTest(unittest.TestCase):
    def test_la_carrera_dura_su_tiempo_de_caida_real(self):
        """Dos segundos de caída son dos segundos de pantalla: el motor no la comprime."""
        # TIEMPO_20_M está redondeado a 4 decimales: comparar a 6 sería pelearse con la constante del test.
        self.assertAlmostEqual(_duracion_de_movimiento(Visual.model_validate(guion())), TIEMPO_20_M, places=4)

    def test_una_carrera_corta_dura_lo_que_mide(self):
        self.assertAlmostEqual(
            _duracion_de_movimiento(Visual.model_validate(guion(altura="5 m"))), 1.0102, places=3
        )


class AvisoTest(unittest.TestCase):
    def test_una_que_no_le_da_la_avisa_y_dice_que_se_corta(self):
        """Con reloj físico el recorrido no se apura: se corta, y el aviso tiene que decirlo."""
        from tpi_videos.guion import Guion
        from tpi_videos.revision import _avisos_de_visuales

        g = Guion.model_validate(
            {
                "titulo": "Caen igual",
                "materia": "fisica",
                "gancho": {"texto": "a", "voz": "a"},
                "enunciado": {"texto": "b", "voz": "b"},
                "pasos": [{"nota": "La carrera", "voz": "Cortísima.", "visual": guion()}],
                "resultado": {"voz": "fin", "tex": "t = 2{,}02"},
            }
        )
        avisos = [a for a in _avisos_de_visuales(g) if a.nivel == "advertencia"]
        self.assertTrue(avisos, "con una voz de un segundo y 2,02 s de caída tiene que avisar")
        self.assertIn("se corta", avisos[0].mensaje)


@unittest.skipUnless(MANIM, "sin Manim no hay dibujo que probar")
class DibujoTest(unittest.TestCase):
    """Lo que se ve: los dos cuerpos nivelados cuadro a cuadro y el reloj contando de verdad."""

    LO_QUE_SE_LEE = 0.17  # el piso del panel (test_pareja_uno_legibilidad): abajo de eso es una mancha

    def setUp(self):
        from tpi_videos.entorno import registrar_fuentes

        registrar_fuentes()  # sin Montserrat, Pango sustituye la letra y las medidas mintieron

    def _dib(self, **extra):
        return dibujar_visual(Visual.model_validate(guion(**extra)), ColoresTema(), ANCHO_PIZARRA, ALTO_DIBUJO)

    def _textos(self, dib) -> str:
        return " | ".join(m.original_text for m in dib.mobs.get_family() if isinstance(m, Text))

    def _alto(self, dib, clave: str) -> float:
        return min((m.height for m in dib.partes[clave].get_family() if isinstance(m, Text)), default=0.0)

    def _relleno(self, mob) -> float:
        return max((getattr(m, "fill_opacity", 0.0) or 0.0 for m in mob.get_family()), default=0.0)

    def _tinta(self, mob) -> float:
        """Lo que queda pintado del grupo, con la opacidad que Manim usa al mostrarlo."""
        valores = [
            max(getattr(m, "fill_opacity", 0.0) or 0.0, getattr(m, "stroke_opacity", 0.0) or 0.0)
            for m in mob.get_family()
        ]
        return max(valores, default=0.0)

    def _altura(self, dib, clave: str) -> float:
        return float(dib.partes[clave].get_center()[1])

    def test_el_motor_sabe_dibujarla(self):
        dib = self._dib()
        self.assertIsNotNone(dib.vivo, "sin pose no hay carrera animada")
        self.assertTrue(dib.fisico, "la caída tiene un reloj físico real que respetar")
        self.assertAlmostEqual(dib.duracion, TIEMPO_20_M, places=4)

    def test_los_dos_cuerpos_quedan_a_la_misma_altura_en_cada_cuadro(self):
        """El corazón del video: si en algún cuadro uno va adelante, la carrera desmiente la voz."""
        dib = self._dib()
        for p in (0.0, 0.25, 0.5, 0.75, 1.0):
            dib.vivo(p)
            with self.subTest(pose=p):
                self.assertAlmostEqual(self._altura(dib, "cuerpo_a"), self._altura(dib, "cuerpo_b"), places=6)

    def test_las_dos_alturas_bajan_cuadro_a_cuadro(self):
        """Que no sea un dibujo quieto: a la mitad de la pose van más abajo que al empezar."""
        dib = self._dib()
        alturas = []
        for p in (0.0, 0.5, 1.0):
            dib.vivo(p)
            alturas.append(self._altura(dib, "cuerpo_a"))
        self.assertGreater(alturas[0], alturas[1] + 0.2)
        self.assertGreater(alturas[1], alturas[2] + 0.2)

    def test_al_terminar_los_dos_tocan_el_suelo(self):
        dib = self._dib()
        dib.vivo(1.0)
        suelo = float(dib.partes["suelo"].get_center()[1])
        for clave in ("cuerpo_a", "cuerpo_b"):
            with self.subTest(cuerpo=clave):
                self.assertAlmostEqual(float(dib.partes[clave].get_bottom()[1]), suelo, places=6)

    def test_en_el_arranque_los_dos_estan_arriba(self):
        dib = self._dib()
        dib.vivo(0.0)
        suelo = float(dib.partes["suelo"].get_center()[1])
        for clave in ("cuerpo_a", "cuerpo_b"):
            with self.subTest(cuerpo=clave):
                self.assertGreater(self._altura(dib, clave), suelo + 1.0)

    def test_el_remate_esta_apagado_hasta_que_llegan(self):
        """«JUNTOS» en el arranque arruina la carrera: tiene que aparecer solo al tocar."""
        dib = self._dib()
        for p in (0.0, 0.5, 0.95):
            dib.vivo(p)
            self.assertAlmostEqual(self._relleno(dib.partes["remate"]), 0.0, msg=f"pose {p}")
        dib.vivo(1.0)
        self.assertGreater(self._relleno(dib.partes["remate"]), 0.5)

    def test_el_reloj_cuenta_el_tiempo_de_caída(self):
        dib = self._dib()
        dib.vivo(0.5)
        self.assertIn("1,0", self._textos(dib))
        dib.vivo(1.0)
        self.assertIn("2,0", self._textos(dib))

    def test_el_reloj_no_deja_letras_fantasma(self):
        """Manim congela al empezar la animación lo que pinta: un rótulo viejo se ve encima del nuevo."""
        from manim import Text

        dib = self._dib()
        viejos = list(dib.partes["reloj"].get_family())
        dib.vivo(0.5)
        dib.vivo(1.0)
        for mob in viejos:
            if isinstance(mob, Text):
                self.assertEqual(0.0, mob.fill_opacity, "un tiempo viejo quedó prendido")
        vivos = [m for m in dib.partes["reloj"].get_family() if isinstance(m, Text) and m.fill_opacity > 0]
        self.assertEqual(1, len(vivos), f"el reloj tiene {len(vivos)} rótulos prendidos a la vez")

    def test_los_rivales_quedan_registrados_para_poder_señalarlos(self):
        """Con la voz diciendo «cinco kilos», el motor tiene que saber qué bola prender."""
        dib = self._dib()
        for etiqueta in ("5 kg", "2 kg"):
            self.assertIn(etiqueta, dib.partes)

    def test_la_altura_de_partida_se_lee_en_pantalla(self):
        dib = self._dib()
        self.assertIn("20 m", self._textos(dib))
        self.assertGreater(self._alto(dib, "altura"), self.LO_QUE_SE_LEE)

    def test_los_nombres_de_los_rivales_se_leen_en_un_celular(self):
        dib = self._dib()
        for etiqueta in ("5 kg", "2 kg"):
            with self.subTest(rival=etiqueta):
                self.assertGreater(self._alto(dib, etiqueta), self.LO_QUE_SE_LEE)

    def test_cabe_en_la_franja(self):
        dib = self._dib()
        for p in (0.0, 0.5, 1.0):
            dib.vivo(p)
            with self.subTest(pose=p):
                self.assertLessEqual(dib.mobs.width, ANCHO_PIZARRA + 1e-6)
                self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)

    def test_una_carrera_sin_numeros_tambien_se_dibuja(self):
        dib = self._dib(rivales=["pluma", "martillo"])
        dib.vivo(0.5)
        self.assertAlmostEqual(self._altura(dib, "cuerpo_a"), self._altura(dib, "cuerpo_b"), places=6)
        self.assertIn("pluma", dib.partes)

    def test_los_dos_carriles_estan_desde_el_primer_cuadro(self):
        """La pantalla tiene que partirse en dos desde el cuadro 0: los carriles no se trazan a plazos."""
        dib = self._dib()
        trazados = {id(m) for m in dib.trazo}
        for clave in ("carril_a", "carril_b"):
            with self.subTest(carril=clave):
                self.assertIn(clave, dib.partes, f"no existe {clave}")
                self.assertNotIn(id(dib.partes[clave]), trazados, f"{clave} entra dibujándose, no desde el 0")

    def test_las_barras_de_progreso_miden_lo_mismo_en_los_dos_carriles(self):
        """Paralelas significa iguales: si una barra adelanta a la otra, la carrera miente."""
        dib = self._dib()
        for p in (0.0, 0.25, 0.5, 0.75, 1.0):
            dib.vivo(p)
            with self.subTest(pose=p):
                self.assertAlmostEqual(
                    dib.partes["barra_a"].height, dib.partes["barra_b"].height, places=6
                )

    def test_cada_barra_mide_lo_que_ya_cayo(self):
        """Arranca en cero y le llega al cuerpo: el resto del carril es lo que falta caer."""
        dib = self._dib()
        dib.vivo(0.0)
        self.assertAlmostEqual(dib.partes["barra_a"].height, 0.0, places=3)
        altos = []
        for p in (0.25, 0.5, 0.75, 1.0):
            dib.vivo(p)
            altos.append(dib.partes["barra_a"].height)
            with self.subTest(pose=p):
                self.assertAlmostEqual(
                    float(dib.partes["barra_a"].get_bottom()[1]), self._altura(dib, "cuerpo_a"), places=6
                )
        for k in range(1, len(altos)):
            self.assertGreater(altos[k], altos[k - 1], "la barra de progreso no avanza")

    def test_al_llegar_la_apuesta_del_mito_queda_al_treinta_y_cinco_por_ciento(self):
        """Lo que pierde es la creencia, no uno de los cuerpos: por eso se atenúa el letrero del mito."""
        dib = self._dib(mito=MITO)
        dib.vivo(0.9)
        self.assertGreater(self._tinta(dib.partes["mito"]), 0.9)
        dib.vivo(1.0)
        self.assertAlmostEqual(self._tinta(dib.partes["mito"]), 0.35, places=3)

    def test_los_dos_cuerpos_y_sus_nombres_nunca_se_atenuan(self):
        from manim import Text

        dib = self._dib(mito=MITO)
        for p in (0.0, 0.5, 1.0):
            dib.vivo(p)
            for clave in ("cuerpo_a", "cuerpo_b", "5 kg", "2 kg"):
                with self.subTest(pose=p, parte=clave):
                    self.assertGreater(self._tinta(dib.partes[clave]), 0.99 - 1e-6)
            textos = [m for m in dib.partes["5 kg"].get_family() if isinstance(m, Text)]
            self.assertTrue(textos and all(m.fill_opacity > 0.99 for m in textos))

    def test_sin_apuesta_no_hay_chip_que_atenuar(self):
        self.assertNotIn("mito", self._dib().partes)

    def test_la_apuesta_se_lee_en_un_celular_y_cabe_con_el_resto(self):
        dib = self._dib(mito=MITO)
        self.assertGreater(self._alto(dib, "mito"), self.LO_QUE_SE_LEE)
        for p in (0.0, 1.0):
            dib.vivo(p)
            with self.subTest(pose=p):
                self.assertLessEqual(dib.mobs.width, ANCHO_PIZARRA + 1e-6)
                self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)

    def test_el_letrero_del_mito_no_pisa_el_reloj(self):
        """Los dos se escriben bajo la meta: si se montan, el video dice dos cosas inlegibles a la vez."""
        dib = self._dib(mito=MITO)
        for p in (0.0, 0.5, 1.0):
            dib.vivo(p)
            with self.subTest(pose=p):
                self.assertLess(
                    float(dib.partes["reloj"].get_right()[0]),
                    float(dib.partes["mito"].get_left()[0]),
                    "el reloj y la apuesta se invaden",
                )


class PuertaIATest(unittest.TestCase):
    """La IA tiene que poder pedir la carrera: sin esto el tipo sólo existe para el panel."""

    def _paso(self, **extra):
        from tpi_videos.redactor import PasoIA

        datos = {
            "nota": "La carrera",
            "voz": "Soltamos los dos desde veinte metros.",
            "dibujo": TIPO,
            "altura": "20 m",
            "rivales": ["5 kg", "2 kg"],
        }
        datos.update(extra)
        return PasoIA(**datos)

    def test_el_catalogo_de_la_ia_conoce_el_dibujo(self):
        from tpi_videos.redactor import _DIBUJOS

        self.assertEqual(_DIBUJOS.get(TIPO), TIPO)

    def test_lo_que_escribe_la_ia_llega_al_motor(self):
        from tpi_videos.redactor import _visual

        datos = _visual(self._paso())
        self.assertEqual(datos["tipo"], TIPO)
        self.assertEqual(datos["altura"], "20 m")
        self.assertEqual(datos["rivales"], ["5 kg", "2 kg"])
        Visual.model_validate(datos)

    def test_la_apuesta_que_escribe_la_ia_llega_al_motor(self):
        from tpi_videos.redactor import _visual

        datos = _visual(self._paso(mito=MITO))
        self.assertEqual(datos["mito"], MITO)
        Visual.model_validate(datos).carrera()

    def test_el_manual_de_la_ia_lo_explica(self):
        from tpi_videos.entorno import PLANTILLAS_DIR

        manual = (PLANTILLAS_DIR / "ia" / "sistema.md").read_text(encoding="utf-8")
        self.assertIn(f'dibujo = "{TIPO}"', manual)

    def test_la_guia_de_guiones_lo_lista(self):
        from pathlib import Path

        guia = Path(__file__).resolve().parents[1] / "docs" / "GUIA_GUIONES.md"
        self.assertIn(f"`{TIPO}`", guia.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
