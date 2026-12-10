"""Regla §7.A: el TikTok «¿Sabías que…?» mantiene el fondo blanco y hereda el color de su par de IG."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tpi_videos.config import cargar_marca
from tpi_videos.guion import Guion, cargar_guion
from tpi_videos.portada import _rgb, crear_portada
from tpi_videos.temas import ACENTO_CLARO, FAMILIA_DE_ESTILO, acento_heredado, cargar_tema, heredar_acento

RAIZ = Path(__file__).resolve().parents[1]
FONDO_CLARO = "#F8FAFC"  # el fondo de pizarra_acrilica: sobre este blanco hay que leer el color prestado


def _canal_lineal(v: int) -> float:
    """El canal de sRGB linealizado, como lo pide la fórmula de contraste WCAG 2.1."""
    c = v / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _luminosidad(color: str) -> float:
    r, g, b = _rgb(color)
    return 0.2126 * _canal_lineal(r) + 0.7152 * _canal_lineal(g) + 0.0722 * _canal_lineal(b)


def _contraste(un: str, otro: str) -> float:
    claras = sorted((_luminosidad(un), _luminosidad(otro)), reverse=True)
    return (claras[0] + 0.05) / (claras[1] + 0.05)


def _guion(**portada: str) -> Guion:
    g = cargar_guion(RAIZ / "guiones" / "miercoles_2100_tiktok_inyectividad.yaml")
    return g.model_copy(update={"portada": g.portada.model_copy(update=portada)})


class HerenciaTest(unittest.TestCase):
    def test_sin_pedido_o_con_su_propia_familia_no_se_presta_nada(self):
        self.assertIsNone(acento_heredado(_guion(), "pizarra_acrilica"))
        self.assertIsNone(acento_heredado(_guion(estilo="azul"), "pizarra_acrilica"))
        self.assertIsNone(acento_heredado(_guion(estilo="pizarra_acrilica"), "pizarra_acrilica"))
        self.assertIsNone(acento_heredado(_guion(estilo=""), "pizarra_acrilica"))

    def test_la_familia_del_par_se_pide_por_su_nombre_o_por_el_nombre_del_estilo(self):
        for pedido in ("ambar", "noche", "consola_noche", "dato_nocturno", "oro"):
            self.assertEqual(acento_heredado(_guion(estilo=pedido), "pizarra_acrilica"), "#C2410C", pedido)

    def test_un_estilo_oscuro_no_pide_prestado_su_propio_color(self):
        self.assertIsNone(acento_heredado(_guion(estilo="ambar"), "consola_noche"))
        self.assertEqual(acento_heredado(_guion(estilo="morado"), "consola_noche"), "#7E22CE")

    def test_el_prestamo_mueve_lo_que_se_lee_como_serie_y_deja_lo_demas(self):
        marca = cargar_marca()
        base = cargar_tema("pizarra_acrilica", marca)
        prestado = heredar_acento(base, _guion(estilo="ambar"), "pizarra_acrilica")
        self.assertEqual(prestado.colores.acento, "#C2410C")
        self.assertEqual(prestado.subtitulos.color_activo, "#C2410C")
        self.assertEqual(prestado.materias.matematica, "#C2410C")
        # el fondo blanco obligatorio y los colores que significan algo (✗, cuadrícula) no se tocan
        self.assertEqual(prestado.colores.fondo, base.colores.fondo)
        self.assertEqual(prestado.colores.error, base.colores.error)
        self.assertEqual(prestado.colores.cuadricula, base.colores.cuadricula)
        self.assertEqual(base.colores.acento, "#2563EB")  # el tema del archivo quedó intacto

    def test_rojo_literal_tine_el_tema_y_los_subtitulos_sin_cambiar_el_fondo(self):
        base = cargar_tema("pizarra_acrilica", cargar_marca())
        prestado = heredar_acento(base, _guion(estilo="rojo"), "pizarra_acrilica")
        self.assertEqual(prestado.colores.acento, "#B91C1C")
        self.assertEqual(prestado.subtitulos.color_activo, "#B91C1C")
        self.assertEqual(prestado.colores.fondo, base.colores.fondo)
        self.assertEqual(base.colores.acento, "#2563EB")

    def test_el_reto_tiktok_usa_tinta_verde_sin_recolorear_instagram(self):
        base = cargar_tema("cuaderno_del_profe", cargar_marca())
        g = _guion(estilo="verde").model_copy(update={"red": "tiktok", "molde": "reto"})
        prestado = heredar_acento(base, g, "cuaderno_del_profe")
        for campo in ("acento", "titulos", "texto", "formulas"):
            self.assertEqual(getattr(prestado.colores, campo), "#15803D", campo)
        self.assertTrue(prestado.hoja.cuadricula)
        self.assertEqual(prestado.hoja, base.hoja)
        ig = heredar_acento(base, g.model_copy(update={"red": "instagram"}), "cuaderno_del_profe")
        self.assertEqual(ig.colores.texto, base.colores.texto)
        self.assertEqual(ig.colores.formulas, base.colores.formulas)

    def test_sin_prestamo_devuelve_el_mismo_tema(self):
        base = cargar_tema("pizarra_acrilica", cargar_marca())
        self.assertIs(heredar_acento(base, _guion(), "pizarra_acrilica"), base)

    def test_una_materia_propia_no_se_pisa(self):
        """Un estilo claro con materias de a uno conserva sus materias: solo cambia el acento."""
        marca = cargar_marca()
        base = cargar_tema("pizarra_acrilica", marca).model_copy(deep=True)
        base.materias = base.materias.model_copy(update={"fisica": "#0D9488"})
        prestado = heredar_acento(base, _guion(estilo="ambar"), "pizarra_acrilica")
        self.assertEqual(prestado.materias.fisica, "#0D9488")
        self.assertEqual(prestado.materias.matematica, "#C2410C")


class LegibilidadTest(unittest.TestCase):
    def test_todo_color_prestado_se_lee_como_texto_normal_sobre_el_blanco(self):
        """4,5:1 es el piso de WCAG AA para texto corriente: el remate de la portada va en 90 px, pero
        el mismo color tiñe fórmulas y subtítulos, así que se exige el piso estricto."""
        for familia, color in ACENTO_CLARO.items():
            self.assertGreaterEqual(_contraste(color, FONDO_CLARO), 4.5, familia)

    def test_el_color_de_la_consola_no_serviria_sobre_blanco(self):
        self.assertLess(_contraste("#F59E0B", FONDO_CLARO), 3.0)

    def test_cada_estilo_oficial_tiene_familia(self):
        for clave in ("consola_pasos", "consola_error", "consola_mito", "consola_reto", "consola_noche"):
            self.assertIn(FAMILIA_DE_ESTILO[clave], ACENTO_CLARO, clave)


class PortadaTest(unittest.TestCase):
    def test_rojo_literal_se_ve_en_la_portada_en_lugar_del_azul(self):
        with TemporaryDirectory() as tmp:
            ruta = crear_portada(Path(tmp), {}, _guion(estilo="rojo"))
            self.assertGreater(_pixeles_de(ruta, "#B91C1C"), 2000)
            self.assertEqual(_pixeles_de(ruta, "#2563EB"), 0)

    def test_la_portada_usa_el_color_prestado(self):
        with TemporaryDirectory() as tmp:
            carpeta = Path(tmp)

            def para(nombre: str, **kw: str) -> Path:
                destino = carpeta / nombre
                destino.mkdir(parents=True)
                return crear_portada(destino, {}, _guion(**kw))

            ruta_ambar = para("ambar", estilo="ambar")
            con_ambar = _pixeles_de(ruta_ambar, "#C2410C")
            sin_pedido = _pixeles_de(para("propio"), "#2563EB")
            self.assertGreater(con_ambar, 2000, "el remate debía salir en ámbar de la serie nocturna")
            self.assertEqual(_pixeles_de(ruta_ambar, "#2563EB"), 0)
            self.assertGreater(sin_pedido, 2000, "sin pedido, la portada sigue el azul de su propio estilo")


def _pixeles_de(ruta: Path, color: str) -> int:
    """Cuántos píxeles salen en ese color (con 10 de holgura por canal)."""
    import numpy as np
    from PIL import Image

    esperado = np.array(_rgb(color))
    pixeles = np.asarray(Image.open(ruta).convert("RGB"), dtype=int)
    return int((np.abs(pixeles - esperado).max(axis=2) <= 10).sum())


if __name__ == "__main__":
    unittest.main()
