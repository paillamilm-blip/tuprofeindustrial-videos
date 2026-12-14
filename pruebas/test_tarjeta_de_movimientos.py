"""La tarjeta de movimientos: fichas en fila, el pegue sin operador y la sincronía con la voz."""

import unittest
from pathlib import Path

import yaml
from manim import RoundedRectangle

from tpi_videos.componentes import ANCHO_UTIL
from tpi_videos.config import cargar_marca
from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual
from tpi_videos.guion import Visual
from tpi_videos.temas import cargar_tema

T = cargar_tema("consola_reto", cargar_marca())
C = T.colores
RAIZ = Path(__file__).resolve().parents[1]


def tarjeta(fichas: list[list[str]]):
    return dibujar_visual(
        Visual.model_validate({"tipo": "tarjeta_de_movimientos", "fichas": fichas}),
        C,
        ANCHO_UTIL,
        ALTO_DIBUJO,
        C.panel,
    )


class TarjetaDeMovimientosTest(unittest.TestCase):
    def test_el_guion_acepta_la_tarjeta(self) -> None:
        v = Visual.model_validate({"tipo": "tarjeta_de_movimientos", "fichas": [["3", "\\times", "4"]]})
        self.assertEqual(v.fichas, [["3", "\\times", "4"]])

    def test_una_ficha_por_cada_texto(self) -> None:
        d = tarjeta([["3", "\\times", "4", "=", "12", "25", "=", "1225"]])
        cajas = [m for m in d.mobs.get_family() if isinstance(m, RoundedRectangle)]
        self.assertEqual(len(cajas), 8)

    def test_cabe_en_su_caja(self) -> None:
        d = tarjeta([["(10n + 5)^2", "=", "100n^2 + 100n + 25"], ["3 \\times 4", "=", "12"]])
        self.assertLessEqual(float(d.mobs.width), ANCHO_UTIL + 0.05)
        self.assertLessEqual(float(d.mobs.height), ALTO_DIBUJO + 0.05)

    def test_el_pegue_sin_operador_queda_junto(self) -> None:
        pegado = tarjeta([["12", "25"]])
        con_signo = tarjeta([["12", "=", "25"]])
        gap_pegado = float(pegado.partes["25"].get_left()[0] - pegado.partes["12"].get_right()[0])
        gap_signo = float(con_signo.partes["25"].get_left()[0] - con_signo.partes["12"].get_right()[0])
        self.assertLess(gap_pegado, gap_signo - 0.2)

    def test_la_sincronia_registra_digitos_y_palabras(self) -> None:
        d = tarjeta([["3", "\\times", "4", "=", "12", "25", "=", "1225"]])
        for clave in ("3", "4", "12", "25", "1225", "tres", "cuatro", "doce"):
            self.assertIn(clave, d.partes)

    def test_cada_ficha_se_traza_y_su_texto_aparece(self) -> None:
        d = tarjeta([["3", "\\times", "4", "=", "12"], ["12", "25"]])
        fichas = [f for fila in d.mobs for f in fila]
        self.assertEqual(len(fichas), 7)
        for ficha in fichas:
            caja, contenido = ficha[0], ficha[1]
            self.assertIn(caja, d.trazo)
            self.assertIn(contenido, d.aparece)

    def test_la_fila_deja_aire_dentro_del_panel(self) -> None:
        d = tarjeta([["(10n + 5)^2", "=", "100n^2 + 100n + 25"], ["3 \\times 4", "=", "12", "25", "=", "1225"]])
        self.assertLessEqual(float(d.mobs.width), ANCHO_UTIL * 0.82 + 0.05)

    def test_el_texto_de_la_ficha_usa_la_tinta_del_tema(self) -> None:
        claro = cargar_tema("cuaderno_del_profe", cargar_marca())
        d = dibujar_visual(
            Visual.model_validate({"tipo": "tarjeta_de_movimientos", "fichas": [["3", "\\times", "4"]]}),
            claro.colores,
            ANCHO_UTIL,
            ALTO_DIBUJO,
            claro.colores.panel,
        )
        for fila in d.mobs:
            for ficha in fila:
                self.assertEqual(ficha[1].get_color().to_hex().lower(), claro.colores.formulas.lower())

    def test_todo_tipo_del_guion_tiene_su_segundo_de_lectura(self) -> None:
        from typing import get_args

        from tpi_videos.visuales import SEGUNDOS_VISUAL

        tipos = get_args(Visual.model_fields["tipo"].annotation)
        faltan = [t for t in tipos if t not in SEGUNDOS_VISUAL]
        self.assertEqual(faltan, [])

    def test_los_guiones_del_truco_no_llevan_barras(self) -> None:
        for nombre in ("lun14_2100_ig_cuadrado_5.yaml", "lun14_1830_tiktok_cuadrado_5.yaml"):
            guion = yaml.safe_load((RAIZ / "guiones" / nombre).read_text(encoding="utf-8"))
            for paso in guion["pasos"]:
                visual = paso.get("visual") or {}
                self.assertEqual(visual.get("tipo"), "tarjeta_de_movimientos", nombre)
                self.assertTrue(visual.get("fichas"), nombre)


if __name__ == "__main__":
    unittest.main()