"""«optimizacion_en_vivo» como tipo de dibujo del motor: la puerta del guion y del panel.

Lo que se prueba acá es lo que hace que la mecánica sirva para muchos videos y no solo para la pareja 1:
que un guion pueda pedirla con sus cuatro datos, que el panel la ofrezca, que los avisos digan el campo
con el nombre que se ve en pantalla, y que el recorrido que se anima dure lo que dicen sus intentos.
"""

import unittest

from tpi_videos.guion import Visual
from tpi_videos.revision import _duracion_de_movimiento
from tpi_videos.visuales import CAMPOS, SEGUNDOS_VISUAL, VISUALES, opciones_select

try:
    from .test_busqueda_de_angulo import BLANCO, VELOCIDAD
except ImportError:
    from test_busqueda_de_angulo import BLANCO, VELOCIDAD

TIPO = "optimizacion_en_vivo"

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


def guion(**extra) -> dict:
    datos = {"tipo": TIPO, "velocidad": VELOCIDAD, "blanco": BLANCO, "primer_angulo": 12}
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
    def test_un_paso_puede_pedir_la_busqueda_y_sale_resuelta(self):
        visual = Visual.model_validate(guion())
        busqueda = visual.busqueda()
        self.assertAlmostEqual(busqueda.solucion.angulo, 35.0)
        self.assertEqual(len(busqueda.intentos), 24)

    def test_el_paso_de_un_grado_es_el_default(self):
        con_paso = Visual.model_validate(guion(paso_grados=0.5)).busqueda()
        sin_paso = Visual.model_validate(guion()).busqueda()
        self.assertEqual(len(con_paso.intentos), 2 * len(sin_paso.intentos) - 1)
        self.assertAlmostEqual(sin_paso.intentos[1].angulo, 13.0)

    def test_sin_blanco_el_aviso_dice_blanco(self):
        datos = guion()
        del datos["blanco"]
        with self.assertRaisesRegex(Exception, "blanco"):
            Visual.model_validate(datos)

    def test_sin_velocidad_el_aviso_dice_velocidad(self):
        datos = guion()
        del datos["velocidad"]
        with self.assertRaisesRegex(Exception, "velocidad"):
            Visual.model_validate(datos)

    def test_sin_primer_angulo_el_aviso_dice_primer_angulo(self):
        datos = guion()
        del datos["primer_angulo"]
        with self.assertRaisesRegex(Exception, "primer_angulo"):
            Visual.model_validate(datos)

    def test_el_blanco_es_un_numero_sin_unidad(self):
        """La unidad la fija el motor (los metros del tiro): en el guion va el número nomás."""
        with self.assertRaises(Exception):
            Visual.model_validate(guion(blanco="55 m"))

    def test_un_arranque_fuera_de_grados_dice_el_rango(self):
        for angulo in (0, 95, -12, 60):
            with self.subTest(angulo=angulo), self.assertRaisesRegex(Exception, "entre 0 y 45"):
                Visual.model_validate(guion(primer_angulo=angulo))

    def test_el_visual_guardado_en_yaml_vuelve_a_leerse(self):
        """El panel y el redactor guardan el guion con _visual_yaml: si pierde campos, reabrir revienta."""
        import yaml

        from tpi_videos.guion import _visual_yaml

        datos = Visual.model_validate(guion()).model_dump(exclude_none=True)
        bloque = yaml.safe_load("\n".join(_visual_yaml(datos, "")))
        self.assertEqual(bloque["tipo"], TIPO)
        self.assertEqual(bloque["velocidad"], "24 m/s")
        self.assertEqual(bloque["blanco"], 55)
        self.assertEqual(bloque["primer_angulo"], 12)
        self.assertNotIn("resistencias", bloque)
        Visual.model_validate(bloque)

    def test_un_paso_de_cero_grados_no_es_un_paso(self):
        with self.assertRaisesRegex(Exception, "paso_grados"):
            Visual.model_validate(guion(paso_grados=0))

    def test_un_blanco_inalcanzable_se_lee_en_el_guion(self):
        """El error tiene que decir el techo real: si no, el que escribe el guion no sabe qué subir."""
        with self.assertRaisesRegex(Exception, "58,8"):
            Visual.model_validate(guion(blanco=70))


class DuracionTest(unittest.TestCase):
    def test_el_recorrido_pide_medio_segundo_por_intento(self):
        """Veinticuántos intentos son doce segundos de dibujo: la voz del paso tiene que darles."""
        visual = Visual.model_validate(guion())
        self.assertAlmostEqual(_duracion_de_movimiento(visual), 12.0, places=6)

    def test_una_busqueda_corta_pide_menos_tiempo(self):
        visual = Visual.model_validate(guion(primer_angulo=34))
        self.assertLess(_duracion_de_movimiento(visual), 2.0)

    def test_un_dibujo_quieto_no_tiene_recorrido(self):
        quieto = {"tipo": "torta", **VISUALES["torta"].ejemplo}
        self.assertIsNone(_duracion_de_movimiento(Visual.model_validate(quieto)))


@unittest.skipUnless(MANIM, "sin Manim no hay rótulos que medir")
class RotulosTest(unittest.TestCase):
    """Cómo se ven los números: el piso de legibilidad, sin pisarse y dentro de la franja."""

    LO_QUE_SE_LEE = 0.17  # el piso del panel (test_pareja_uno_legibilidad): abajo de eso es una mancha
    HOLGURA = 0.04  # dos rótulos tocándose ya se leen como uno
    ROTULOS = ("contador", "error", "lectura", "falta", "remate", "rotulo_blanco")
    ESTILOS = ("pizarra_acrilica", "consola_noche", "consola_reto", "cuaderno_del_profe")

    def setUp(self):
        from tpi_videos.entorno import registrar_fuentes

        registrar_fuentes()  # sin Montserrat, Pango sustituye la letra y las medidas mintieron

    def _dib(self, estilo: str | None = None):
        visual = Visual.model_validate(guion())
        if estilo is None:
            return dibujar_visual(visual, ColoresTema(), ANCHO_PIZARRA, ALTO_DIBUJO)
        from tpi_videos import componentes as c
        from tpi_videos.temas import cargar_tema
        from tpi_videos.config import Marca

        tema = cargar_tema(estilo, Marca())
        token = c.usar_estilo(tema)
        try:
            return dibujar_visual(visual, tema.colores, ANCHO_PIZARRA, ALTO_DIBUJO, tema.colores.panel)
        finally:
            c.restablecer_estilo(token)

    def _encendido(self, dib, clave: str) -> bool:
        mob = dib.partes[clave]
        return self._relleno(mob) > 0.05 and self._caja(mob) is not None

    def _relleno(self, mob) -> float:
        return max((getattr(m, "fill_opacity", 0.0) or 0.0 for m in mob.get_family()), default=0.0)

    def _caja(self, mob):
        """La caja de las letras (sin el parche): lo que de verdad se superpone en pantalla."""
        letras = [m for m in mob.get_family() if isinstance(m, Text) and m.width > 0]
        if not letras:
            return None
        return (
            min(m.get_left()[0] for m in letras),
            max(m.get_right()[0] for m in letras),
            min(m.get_bottom()[1] for m in letras),
            max(m.get_top()[1] for m in letras),
        )

    def test_cada_rotulo_se_lee_en_un_celular(self):
        for estilo in self.ESTILOS:
            dib = self._dib(estilo)
            for p in (0.0, 0.5):
                dib.vivo(p)
                for clave in ("contador", "error", "lectura", "falta"):
                    with self.subTest(estilo=estilo, pose=p, rotulo=clave):
                        self.assertTrue(self._encendido(dib, clave), f"{clave} apagado o sin letras")
                        self.assertGreater(self._alto(dib, clave), self.LO_QUE_SE_LEE)

    def test_los_rotulos_encendidos_no_se_pisan(self):
        """La hilera de arriba tiene tres cosas en 7,6: el conteo, el error y su barra."""
        for estilo in self.ESTILOS:
            dib = self._dib(estilo)
            for p in (0.0, 0.5, 1.0):
                dib.vivo(p)
                cajas = {k: self._caja(dib.partes[k]) for k in self.ROTULOS if self._encendido(dib, k)}
                for a in sorted(cajas):
                    for b in sorted(cajas):
                        if a < b:
                            with self.subTest(estilo=estilo, pose=p, rotulos=f"{a}×{b}"):
                                ax0, ax1, ay0, ay1 = cajas[a]
                                bx0, bx1, by0, by1 = cajas[b]
                                se_pisan = ax0 < bx1 - self.HOLGURA and bx0 < ax1 - self.HOLGURA
                                se_pisan &= ay0 < by1 - self.HOLGURA and by0 < ay1 - self.HOLGURA
                                self.assertFalse(se_pisan, f"«{a}» y «{b}» comparten pantalla")

    def test_el_dibujo_completo_cabe_en_su_franja(self):
        """El encaje no puede mirar sólo la geometría: los rótulos también salen del marco."""
        for estilo in self.ESTILOS:
            dib = self._dib(estilo)
            for p in (0.0, 0.5, 1.0):
                dib.vivo(p)
                with self.subTest(estilo=estilo, pose=p):
                    self.assertLessEqual(dib.mobs.width, ANCHO_PIZARRA + 1e-6)
                    self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)

    def test_el_remate_esta_apagado_hasta_el_intento_que_dio(self):
        """«¡EN EL BLANCO!» en el arranque arruina los doce segundos de búsqueda."""
        dib = self._dib()
        for p in (0.0, 0.5, 0.95):
            dib.vivo(p)
            self.assertAlmostEqual(self._relleno(dib.partes["remate"]), 0.0, msg=f"pose {p}")
        dib.vivo(1.0)
        self.assertGreater(self._relleno(dib.partes["remate"]), 0.5)

    def test_el_que_se_paso_del_blanco_no_dice_cuanto_le_falta(self):
        """Con el tiro pasado, «le falta» sería un número negativo en pantalla: se apaga."""
        visual = Visual.model_validate(guion(primer_angulo=34))
        dib = dibujar_visual(visual, ColoresTema(), ANCHO_PIZARRA, ALTO_DIBUJO)
        dib.vivo(1.0)
        self.assertAlmostEqual(self._relleno(dib.partes["falta"]), 0.0)

    def _alto(self, dib, clave: str) -> float:
        return min((m.height for m in dib.partes[clave].get_family() if isinstance(m, Text)), default=0.0)


class PuertaIATest(unittest.TestCase):
    """La IA tiene que poder pedir la búsqueda: sin esto el tipo sólo existe para el panel."""

    def _paso(self, **extra):
        from tpi_videos.redactor import PasoIA

        datos = {
            "nota": "Buscar el ángulo",
            "voz": "Probamos ángulos hasta dar en el blanco.",
            "dibujo": TIPO,
            "velocidad": "24 m/s",
            "blanco": 55,
            "primer_angulo": 12,
        }
        datos.update(extra)
        return PasoIA(**datos)

    def test_el_catalogo_de_la_ia_conoce_el_dibujo(self):
        from tpi_videos.redactor import _DIBUJOS

        self.assertEqual(_DIBUJOS.get(TIPO), TIPO)

    def test_el_manual_de_la_ia_lo_explica(self):
        from tpi_videos.entorno import PLANTILLAS_DIR

        manual = (PLANTILLAS_DIR / "ia" / "sistema.md").read_text(encoding="utf-8")
        self.assertIn(f'dibujo = "{TIPO}"', manual)

    def test_lo_que_escribe_la_ia_llega_al_motor(self):
        from tpi_videos.redactor import _visual

        datos = _visual(self._paso())
        self.assertEqual(datos["tipo"], TIPO)
        self.assertEqual(datos["velocidad"], "24 m/s")
        self.assertEqual(datos["blanco"], 55)
        self.assertEqual(datos["primer_angulo"], 12)
        Visual.model_validate(datos)

    def test_el_paso_grados_viaja_solo_si_la_ia_lo_pide(self):
        from tpi_videos.redactor import _visual

        self.assertEqual(_visual(self._paso(paso_grados=0.5))["paso_grados"], 0.5)
        self.assertNotIn("paso_grados", _visual(self._paso()))

    def test_la_guia_de_guiones_lo_lista(self):
        from pathlib import Path

        guia = Path(__file__).resolve().parents[1] / "docs" / "GUIA_GUIONES.md"
        self.assertIn(f"`{TIPO}`", guia.read_text(encoding="utf-8"))

    def test_el_prompt_de_ideas_ofrece_la_busqueda(self):
        """ideas.md es lo que la IA lee para proponer temas: si no nombra la búsqueda, nunca la pide."""
        from tpi_videos.entorno import PLANTILLAS_DIR

        ideas = (PLANTILLAS_DIR / "ia" / "ideas.md").read_text(encoding="utf-8").casefold()
        self.assertIn("optimización en vivo", ideas)


@unittest.skipUnless(MANIM, "sin Manim no hay dibujo que probar")
class DibujoTest(unittest.TestCase):
    """Lo que se ve: la cámara quieta, el blanco fijo y los números que cambian con los intentos."""

    LO_QUE_SE_LEE = 0.17  # el piso del panel (test_pareja_uno_legibilidad): abajo de eso es una mancha

    def setUp(self):
        from tpi_videos.entorno import registrar_fuentes

        registrar_fuentes()  # sin Montserrat, Pango sustituye la letra y el tamaño dibujado miente

    def _dib(self, **extra):
        return dibujar_visual(Visual.model_validate(guion(**extra)), ColoresTema(), ANCHO_PIZARRA, ALTO_DIBUJO)

    def _textos(self, dib) -> str:
        return " | ".join(m.original_text for m in dib.mobs.get_family() if isinstance(m, Text))

    def _alto(self, dib, clave: str) -> float:
        return min((m.height for m in dib.partes[clave].get_family() if isinstance(m, Text)), default=0.0)

    def _relleno(self, mob) -> float:
        return max((getattr(m, "fill_opacity", 0.0) or 0.0 for m in mob.get_family()), default=0.0)

    def test_tiktok_cian_baja_error_hasta_verde_sin_alterar_paleta_original(self):
        col = ColoresTema()
        original = col.exito
        dib = dibujar_visual(Visual.model_validate(guion()), col, ANCHO_PIZARRA, ALTO_DIBUJO, mecanica="cian")
        errores = []
        for p in (0, 0.25, 0.5, 0.75, 1):
            dib.vivo(p)
            texto = next(m for m in dib.partes["error"].get_family() if isinstance(m, Text))
            errores.append(float(texto.original_text.split()[1].rstrip("%").replace(",", ".")))
        self.assertEqual(errores, sorted(errores, reverse=True))
        self.assertEqual(texto.get_color().to_hex(), "#22C55E")
        self.assertEqual(col.exito, original)

    def test_el_motor_sabe_dibujarla(self):
        dib = self._dib()
        self.assertIsNotNone(dib.vivo, "sin pose no hay búsqueda animada")
        self.assertFalse(dib.fisico, "una búsqueda no tiene reloj físico que respetar")
        self.assertAlmostEqual(dib.duracion, 12.0, places=6)

    def test_cabe_en_la_franja_del_pie(self):
        dib = self._dib()
        self.assertLessEqual(dib.mobs.width, ANCHO_PIZARRA + 1e-6)
        self.assertLessEqual(dib.mobs.height, ALTO_DIBUJO + 1e-6)

    def test_el_blanco_no_se_mueve_entre_intentos(self):
        """La escala sale del blanco, no del último tiro: si no, cada intento moviera la cámara."""
        dib = self._dib()
        blanco = dib.partes["blanco"]
        antes = blanco.get_center().copy()
        for p in (0.0, 0.5, 1.0):
            dib.vivo(p)
            self.assertTrue((blanco.get_center() == antes).all(), f"la pose {p} movió el blanco")

    def test_al_final_se_lee_el_angulo_que_dio_y_su_distancia(self):
        textos = self._textos(self._dib())
        self.assertIn("INTENTO 24 DE 24", textos)
        self.assertIn("35°", textos)
        self.assertIn("55,2 m", textos)
        self.assertIn("0,4%", textos)

    def test_en_el_arranque_no_se_lee_la_solucion(self):
        dib = self._dib()
        dib.vivo(0.0)
        textos = self._textos(dib)
        self.assertIn("INTENTO 1 DE 24", textos)
        self.assertIn("12°", textos)
        self.assertNotIn("35°", textos)

    def test_cada_angulo_queda_registrado_para_poder_señalarlo(self):
        """Con la voz diciendo «a los 35 grados», el motor tiene que saber qué arco prender."""
        dib = self._dib()
        for angulo in (12, 35):
            self.assertIn(str(angulo), dib.partes)

    def test_un_blanco_cercano_da_pocos_intentos_y_poco_tiempo(self):
        dib = self._dib(primer_angulo=34)
        self.assertAlmostEqual(dib.duracion, 1.0, places=6)
        self.assertIn("INTENTO 2 DE 2", self._textos(dib))

    def test_el_tiro_que_se_paso_tambien_se_dibuja(self):
        """Arrancar pasado el blanco es válido: el video muestra el error del otro lado."""
        dib = self._dib(primer_angulo=36)
        self.assertAlmostEqual(dib.duracion, 0.5, places=6)
        self.assertIn("INTENTO 1 DE 1", self._textos(dib))

    def test_la_escala_sale_del_blanco_no_del_ultimo_tiro(self):
        """Los arcos y la línea del blanco comparten escala: 55 m en el dibujo son 55 m en el tiro."""
        dib = self._dib()
        busqueda = Visual.model_validate(guion()).busqueda()
        primero = busqueda.intentos[0]
        arco = dib.partes[str(int(primero.angulo))]
        x_sale = arco.get_left()[0]
        escala = (arco.get_right()[0] - x_sale) / primero.alcance
        x_blanco = dib.partes["blanco"].get_center()[0]
        self.assertAlmostEqual((x_blanco - x_sale) / escala, 55.0, places=2)

    def test_un_blanco_corto_no_achica_los_rotulos(self):
        """Con blanco 5 m el tiro se pasa lejos: si la escala mira sólo el blanco, todo se encoge 4 veces."""
        dib = self._dib(blanco=5)
        dib.vivo(0.0)
        for clave in ("contador", "error", "lectura"):
            with self.subTest(rotulo=clave):
                self.assertGreater(self._alto(dib, clave), self.LO_QUE_SE_LEE)

    def test_el_intento_que_dio_no_deja_un_punto_rojo(self):
        """El corchete de «le falta» colapsa al ganar: con trazo vivo queda un punto rojo bajo el eje."""
        dib = self._dib()
        dib.vivo(1.0)
        self.assertAlmostEqual(dib.partes["corchete"].stroke_opacity, 0.0)

    def test_el_blanco_queda_registrado_para_poder_señalarlo(self):
        """La voz dice «a cincuenta y cinco metros»: el motor tiene que saber qué rótulo prender."""
        self.assertIn("55", self._dib().partes)

    def test_los_rotulos_viejos_quedan_apagados_al_cambiar_el_intento(self):
        """Manim congela al empezar la animación la lista de lo que pinta: un hijo viejo visible
        se sigue dibujando encima del nuevo y el intento se lee dos veces (letras fantasma)."""
        from manim import Text

        dib = self._dib()
        viejos = {clave: list(dib.partes[clave].submobjects) for clave in ("contador", "error", "lectura", "falta")}
        dib.vivo(0.5)
        for clave, mobs in viejos.items():
            with self.subTest(rotulo=clave):
                textos = [m for m in mobs if isinstance(m, Text)]
                self.assertTrue(textos)
                self.assertTrue(all(m.fill_opacity == 0.0 for m in textos), f"{clave} quedó prendido")
                vivos = [m for m in dib.partes[clave].get_family() if isinstance(m, Text) and m.fill_opacity > 0]
                self.assertEqual(1, len(vivos), f"{clave} tiene {len(vivos)} rótulos prendidos a la vez")


class AvisoTest(unittest.TestCase):
    def test_la_busqueda_avisa_que_se_apura_no_que_se_corta(self):
        """Con fisico=False el recorrido se reparte en la voz: no se corta, se apura."""
        from tpi_videos.guion import Guion
        from tpi_videos.revision import _avisos_de_visuales

        g = Guion.model_validate(
            {
                "titulo": "El ángulo que da en el blanco",
                "materia": "fisica",
                "gancho": {"texto": "a", "voz": "a"},
                "enunciado": {"texto": "b", "voz": "b"},
                "pasos": [{"nota": "buscar", "voz": "Probamos ángulos.", "visual": guion()}],
                "resultado": {"voz": "fin", "tex": "R = 55{,}2"},
            }
        )
        avisos = [a for a in _avisos_de_visuales(g) if a.nivel == "advertencia"]
        self.assertTrue(avisos, "con una voz de un segundo y 12 s de búsqueda tiene que avisar")
        self.assertNotIn("se corta", avisos[0].mensaje)


class GuionEntregadoTest(unittest.TestCase):
    """La mitad TikTok de la pareja 1 queda vigilada: QC limpio y los números del motor, no a mano."""

    @classmethod
    def setUpClass(cls):
        from pathlib import Path

        from tpi_videos.guion import cargar_guion

        cls.ruta = Path(__file__).resolve().parents[1] / "guiones" / "pareja1_tiktok_angulo.yaml"
        cls.guion = cargar_guion(cls.ruta)

    def test_el_qc_no_deja_ningun_aviso(self):
        from tpi_videos.config import cargar_marca
        from tpi_videos.revision import revisar

        rev = revisar(self.guion, cargar_marca().cierre.voz)
        self.assertEqual([], [(a.nivel, a.donde, a.mensaje) for a in rev.avisos])

    def test_la_busqueda_del_guion_es_la_que_dibuja_el_motor(self):
        visuales = [p.visual for p in self.guion.pasos if p.visual and p.visual.tipo == TIPO]
        self.assertEqual(1, len(visuales))
        v = visuales[0]
        self.assertEqual(VELOCIDAD, v.velocidad)
        self.assertEqual(BLANCO, v.blanco)
        self.assertEqual(12, v.primer_angulo)

    def test_el_resultado_dice_el_angulo_y_el_alcance_que_calcula_el_motor(self):
        from tpi_videos.simulacion import buscar_angulo

        solucion = buscar_angulo(VELOCIDAD, BLANCO, 12).solucion
        tex = self.guion.resultado.tex
        self.assertIn(f"{solucion.angulo:.0f}", tex)
        self.assertIn(f"{solucion.alcance:.1f}".replace(".", "{,}"), tex)

    def test_sin_precios_sin_emojis_y_con_camara_quieta(self):
        from tpi_videos.guion import emojis_del_guion

        self.assertNotIn("$", self.ruta.read_text(encoding="utf-8"))
        self.assertEqual([], emojis_del_guion(self.guion))
        self.assertEqual("quieta", self.guion.camara)


class GuionInstagramTest(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        from tpi_videos.guion import cargar_guion

        carpeta = Path(__file__).resolve().parents[1] / "guiones"
        ruta = carpeta / "pareja1_ig_angulo.yaml"
        self.assertTrue(ruta.is_file(), "falta el guion de Instagram del lanzamiento")
        self.guion = cargar_guion(ruta)
        self.tiktok = cargar_guion(carpeta / "pareja1_tiktok_angulo.yaml")

    def test_el_qc_del_guion_de_instagram_no_tiene_advertencias(self):
        from tpi_videos.config import cargar_marca
        from tpi_videos.revision import revisar

        rev = revisar(self.guion, cargar_marca().cierre.voz)
        self.assertEqual([], [(a.donde, a.mensaje) for a in rev.avisos if a.nivel == "advertencia"])

    def test_el_calculo_y_el_redondeo_coinciden_con_el_lanzamiento_de_tiktok(self):
        from tpi_videos.visuales import analizar_proyectil

        busqueda = next(p.visual for p in self.tiktok.pasos if p.visual and p.visual.tipo == TIPO)
        visuales = [p.visual for p in self.guion.pasos if p.visual]
        self.assertGreaterEqual(len(visuales), 2)
        for visual in visuales:
            self.assertEqual(visual.velocidad, busqueda.velocidad)
        calculado, redondeado = visuales[-2:]
        self.assertAlmostEqual(
            analizar_proyectil(calculado.velocidad, calculado.angulo).alcance,
            busqueda.blanco,
            delta=0.01,
        )
        solucion = busqueda.busqueda().solucion
        self.assertEqual(redondeado.angulo, solucion.angulo)
        self.assertAlmostEqual(
            analizar_proyectil(redondeado.velocidad, redondeado.angulo).alcance,
            solucion.alcance,
        )


if __name__ == "__main__":
    unittest.main()
