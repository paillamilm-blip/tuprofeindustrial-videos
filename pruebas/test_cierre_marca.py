"""El cierre lleva el sticker de la marca (el logo subido) salvo que el guion pida otro."""

import tempfile
import unittest
from pathlib import Path
from types import MethodType, SimpleNamespace

from tpi_videos.config import Cierre, Marca, cargar_marca
from tpi_videos.errores import ErrorMotor

try:
    from tpi_videos import escena
except ModuleNotFoundError:  # Manim no está instalado en este equipo: esa parte se prueba en CI
    escena = None


class CierreDeLaMarcaTest(unittest.TestCase):
    def test_la_marca_puede_guardar_su_sticker_de_cierre(self):
        """El logo se sube a mis_ajustes/stickers/logo.png; la marca tiene que poder nombrarlo."""
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "marca.yaml"
            ruta.write_text("cierre:\n  emoji: logo\n", encoding="utf-8")
            self.assertEqual(cargar_marca(ruta).cierre.emoji, "logo")

    def test_sin_sticker_el_cierre_queda_como_siempre(self):
        # El valor por defecto, no el de mis_ajustes: cada uno tiene su logo en su Mac.
        self.assertEqual(Cierre().emoji, "")

    def test_el_guion_manda_sobre_la_marca(self):
        marca = Marca.model_validate({"cierre": {"emoji": "logo"}})
        self.assertEqual(marca.sticker_del_cierre("🤯"), "🤯")
        self.assertEqual(marca.sticker_del_cierre(None), "logo")

    def test_sin_sticker_en_la_marca_ni_en_el_guion_no_hay_sticker(self):
        """Sin sticker el cierre dibuja el engranaje, que es como estaba antes de subir el logo."""
        self.assertIsNone(Marca().sticker_del_cierre(None))


@unittest.skipUnless(escena is not None, "manim no está instalado")
class StickerAusenteTest(unittest.TestCase):
    def test_si_el_sticker_del_cierre_no_existe_lo_dice(self):
        """Un nombre mal escrito o un PNG borrado no puede terminar en un engranaje sin avisar."""
        falso = SimpleNamespace(
            guion=SimpleNamespace(cierre=None),
            marca=Marca.model_validate({"cierre": {"emoji": "noexiste"}}),
            tema=SimpleNamespace(emojis=True),
        )
        falso._emoji = MethodType(escena.VideoEjercicio._emoji, falso)
        with self.assertRaises(ErrorMotor) as sube:
            escena.VideoEjercicio._cierre(falso)
        texto = str(sube.exception)
        self.assertIn("«noexiste»", texto)
        self.assertIn("mis_ajustes/stickers/noexiste.png", texto)


@unittest.skipUnless(escena is not None, "manim no está instalado")
class StickerEnTemasSobriosTest(unittest.TestCase):
    def test_el_logo_de_la_marca_va_tambien_en_los_sobrios(self):
        """`plano_azul`, `vineta_cine` y compañía apagan emojis, pero tu logo es identidad."""
        self.assertTrue(escena.dibuja_el_sticker("logo", de_la_marca=True, tema_emojis=False))

    def test_los_stickers_comicos_siguen_apagados_en_los_sobrios(self):
        self.assertFalse(escena.dibuja_el_sticker("explota", de_la_marca=False, tema_emojis=False))

    def test_en_un_tema_con_emojis_se_dibuja_igual(self):
        self.assertTrue(escena.dibuja_el_sticker("explota", de_la_marca=False, tema_emojis=True))

    def test_sin_sticker_no_hay_nada_que_dibujar(self):
        self.assertFalse(escena.dibuja_el_sticker(None, de_la_marca=True, tema_emojis=True))


@unittest.skipUnless(escena is not None, "manim no está instalado")
class LogoEnCabeceraTest(unittest.TestCase):
    """La franja de arriba lleva tu logo, no el engranaje dibujado, cuando la marca tiene uno.

    El defecto que cierra: la cabecera llamaba siempre a ``engranaje`` con el color de acento del
    estilo, así que el logo subido en Ajustes sólo aparecía al cierre.
    """

    class _Trampa(escena.VideoEjercicio):
        """Lo mínimo que pide ``_cabecera``: marca, tema, colores y materia, sin armar la escena."""

        def __init__(self, emoji_marca: str, marco: str = "pizarra") -> None:
            self.marca = Marca.model_validate({"cierre": {"emoji": emoji_marca}})
            self.tema = SimpleNamespace(marco=marco, emojis=False)
            self.col = SimpleNamespace(acento="#FB923C", fondo="#0B1220", titulos="#F8FAFC")
            self.color_materia = "#FB923C"
            self.guion = SimpleNamespace(etiqueta_materia="FÍSICA")

    def _icono(self, emoji_marca: str):
        return self._Trampa(emoji_marca)._cabecera()[0][0]

    def test_con_logo_de_la_marca_va_la_imagen(self):
        """«💡» es un PNG real del catálogo: prueba que la cabecera mira el sticker de la marca."""
        from manim import ImageMobject

        self.assertIsInstance(self._icono("💡"), ImageMobject)

    def test_sin_logo_de_la_marca_sigue_el_engranaje_dibujado(self):
        from manim import ImageMobject

        self.assertNotIsInstance(self._icono(""), ImageMobject)

    def test_el_logo_se_apaga_junto_con_la_cabecera(self):
        """Al acercarse la cámara la cabecera se disuelve; el logo no puede quedarse solo flotando."""
        trampa = self._Trampa("💡")
        trampa.fondo = SimpleNamespace()
        trampa.cabecera = trampa._cabecera()
        trampa._cabecera_opacidades, trampa._cabecera_imagenes = [], []
        trampa._fijar_cabecera()
        self.assertIn(trampa.cabecera[0][0], trampa._cabecera_imagenes)

    def test_en_la_hoja_el_logo_va_arriba_y_se_apaga_con_la_cinta(self):
        """En la hoja la cabecera propia está vacía: el logo tiene que sumarse a «Notas»/«Fecha:»."""
        from manim import ImageMobject, Text, VGroup

        from tpi_videos import componentes as c

        trampa = self._Trampa("💡", marco="hoja")
        # la cinta de `marco_hoja` vive a la altura 6,5, fuera de la hoja
        trampa.fondo = SimpleNamespace(cinta=VGroup(Text("Notas").move_to([0, 6.5, 0])))
        trampa.cabecera = trampa._cabecera()
        trampa._cabecera_opacidades, trampa._cabecera_imagenes = [], []
        trampa._fijar_cabecera()
        logo = trampa.cabecera[0]
        self.assertIsInstance(logo, ImageMobject)
        self.assertIn(logo, trampa._cabecera_imagenes)  # viaja con la cinta al disolverse
        self.assertAlmostEqual(logo.get_center()[1], 6.5, delta=0.15)  # a la altura de la cinta
        self.assertGreater(logo.get_center()[1], c.HOJA_CENTRO_Y)  # arriba, no dentro de la hoja

    def test_sin_logo_la_hoja_queda_como_estaba(self):
        trampa = self._Trampa("", marco="hoja")
        self.assertEqual(len(trampa._cabecera()), 0)


@unittest.skipUnless(escena is not None, "manim no está instalado")
class CierreLegibleTest(unittest.TestCase):
    """El nombre y el llamado del cierre se eligen contra la superficie que tienen realmente detrás.

    El defecto que cierra: el color se decidía con ``colores.fondo`` —la página oscura que asoma
    alrededor de la hoja— y en ``cuaderno_del_profe`` el cierre salía en #F8FAFC y #E2E8F0 sobre el
    papel #FBF6EA: contraste 1,03 y 1,14, es decir letra invisible. Los tres textos caen dentro de la
    hoja (el grupo va a y≈1,9 y el papel llega de -5,7 a 5,9), así que esa es la superficie medida.
    """

    def _fades(self, tema_clave: str):
        from contextlib import contextmanager

        from tpi_videos import componentes as comp
        from tpi_videos.temas import cargar_tema

        marca = Marca()  # sin sticker: el color del cierre se decide antes de la rama del logo
        tema = cargar_tema(tema_clave, marca)

        class Trampa(escena.VideoEjercicio):
            """Lo mínimo que pide ``_cierre``: marca, tema y colores, sin armar la escena."""

            def __init__(self) -> None:
                self.marca = marca
                self.tema = tema
                self.col = tema.colores
                self.guion = SimpleNamespace(cierre=None)
                self.animadas: list = []

            def _emoji(self, nombre, alto, forzar=False):
                return None

            @contextmanager
            def hablar(self, voz, seccion):
                yield SimpleNamespace(start_t=0.0, duration=0.0)

            def play(self, *animaciones, **kwargs):
                self.animadas.extend(animaciones)

            def wait(self, *args, **kwargs):
                pass

            def _limpiar_tablero(self):
                return []

            def _volver_al_plano(self):
                return []

            def _restante(self, tr):
                return 0.0

        trampa = Trampa()
        token = comp.usar_estilo(tema)
        try:
            trampa._cierre()
        finally:
            comp.restablecer_estilo(token)
        fades = [a.mobject for a in trampa.animadas if type(a).__name__ == "FadeIn"]
        # Sin sticker el cierre entra primero con su engranaje: los textos llegan después de ese fade.
        self.assertEqual(
            len(fades), 4, f"se esperaban engranaje + nombre + usuario + llamado, llegó {len(fades)}"
        )
        icono, nombre, usuario, llamado = fades
        return tema, {"icono": icono, "nombre": nombre, "usuario": usuario, "llamado": llamado}

    def _medir(self, textos, superficie):
        """Los tres textos del cierre contra la superficie que tienen detrás, en el orden de arriba abajo."""
        from pruebas.test_acento_heredado import _contraste
        from pruebas.test_tapa import _color_de_letras

        salida = {}
        for etiqueta in ("nombre", "usuario", "llamado"):
            color = _color_de_letras(textos[etiqueta])
            salida[etiqueta] = (color, _contraste(color, superficie))
        return salida

    def _dentro_de_la_hoja(self, textos):
        """Premisa de la medición: si los textos cayeran fuera del papel, su fondo sería otro."""
        from tpi_videos import componentes as comp

        arriba = comp.HOJA_CENTRO_Y + comp.HOJA_ALTO / 2
        abajo = comp.HOJA_CENTRO_Y - comp.HOJA_ALTO / 2
        for etiqueta in ("nombre", "usuario", "llamado"):
            mob = textos[etiqueta]
            self.assertLess(mob.get_bottom()[1], arriba, f"«{etiqueta}» se sale de la hoja por arriba")
            self.assertGreater(mob.get_top()[1], abajo, f"«{etiqueta}» se sale de la hoja por abajo")

    def test_en_el_cuaderno_el_cierre_se_escribe_con_la_tinta_del_papel(self):
        """40, 28 y 30 puntos: el piso de WCAG para texto grande es 3,0."""
        from pruebas.test_acento_heredado import _luminosidad

        tema, textos = self._fades("cuaderno_del_profe")
        papel = tema.hoja.color
        self.assertGreater(_luminosidad(papel), 0.8, "la sonda exige papel claro para tener sentido")
        self._dentro_de_la_hoja(textos)
        for etiqueta, (color, razon) in self._medir(textos, papel).items():
            self.assertGreaterEqual(razon, 3.0, f"«{etiqueta}» va en {color} sobre el papel {papel}")

    def test_en_un_tema_oscuro_el_cierre_sigue_en_claro(self):
        """El arreglo es medir la superficie, no forzar tinta clara: lo oscuro no puede cambiar de letra."""
        from pruebas.test_acento_heredado import _luminosidad

        tema, textos = self._fades("consola_noche")
        self.assertLess(_luminosidad(tema.colores.fondo), 0.1, "la sonda exige un tema realmente oscuro")
        for etiqueta, (color, razon) in self._medir(textos, tema.colores.fondo).items():
            self.assertGreaterEqual(razon, 4.5, f"«{etiqueta}» va en {color} sobre {tema.colores.fondo}")

    def test_en_la_pizarra_clara_el_cierre_usa_la_tinta_del_estilo(self):
        tema, textos = self._fades("pizarra_acrilica")
        esperado = {"nombre": tema.colores.titulos, "llamado": tema.colores.texto}
        for etiqueta, (color, razon) in self._medir(textos, tema.colores.fondo).items():
            if etiqueta in esperado:  # el @usuario va siempre en el color de acento del estilo
                self.assertEqual(
                    color.lower(), esperado[etiqueta].lower(), f"«{etiqueta}» dejó de seguir {tema.nombre}"
                )
            self.assertGreaterEqual(razon, 4.5, f"«{etiqueta}» va en {color} sobre {tema.colores.fondo}")


class StickersDelPanelTest(unittest.TestCase):
    def test_el_panel_ofrece_los_png_subidos_por_su_nombre(self):
        """Lo que se sube en Ajustes aparece en la lista del selector del cierre."""
        from tpi_videos.emojis import stickers_disponibles

        with tempfile.TemporaryDirectory() as carpeta:
            (Path(carpeta) / "logo.png").write_bytes(b"x")
            (Path(carpeta) / "mascota.png").write_bytes(b"x")
            (Path(carpeta) / "notas.txt").write_text("no es un sticker", encoding="utf-8")
            self.assertEqual(stickers_disponibles(Path(carpeta)), ["logo", "mascota"])

    def test_sin_carpeta_de_stickers_no_hay_lista(self):
        from tpi_videos.emojis import stickers_disponibles

        with tempfile.TemporaryDirectory() as carpeta:
            self.assertEqual(stickers_disponibles(Path(carpeta) / "no_existe"), [])
