"""La portada de TikTok se ve chica en la grilla: el remate tiene que mandar y nada esencial fuera del 3:4."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont

from tpi_videos import portada as p
from tpi_videos.guion import Guion
from tpi_videos.portada import ANCHO_LEIBLE, CORTE_3A4, crear_portada

FUENTE_NEGRA = p._fuentes()["black"]
FRASE_LARGA = "UNA FRASE LARGUISIMA QUE NO CABE EN EL CUADRO"

GUION = {
    "titulo": "¿El recorrido de (x−2)² + 3 baja de cero?",
    "materia": "matematica",
    "tema": "pizarra_acrilica",
    "portada": {
        "estilo": "morado",
        "alerta": "¿SABÍAS QUE...?",
        "pregunta": "f(x) = (x − 2)² + 3",
        "pie": "NO TIENE NEGATIVOS",
    },
    "gancho": {"texto": "¿Baja alguna vez?", "voz": "¿Baja alguna vez de cero?"},
    "enunciado": {"texto": "Mira el recorrido completo de f."},
    "pasos": [
        {
            "voz": "La parábola toca su piso justo en dos.",
            "tex": "f(2) = 3",
            "visual": {"tipo": "grafico_funcion", "funcion": "(x-2)^2 + 3", "rango": [0, 4]},
        }
    ],
    "resultado": {"tex": "f(x) \\geq 3", "voz": "Nunca baja de tres."},
}


def _negra(tamano: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FUENTE_NEGRA, tamano)


def _tinta(imagen: Image.Image) -> np.ndarray:
    """Píxeles que se distinguen del fondo, medido del borde del propio cuadro."""
    a = np.asarray(imagen.convert("RGB")).astype(np.int16)
    borde = np.concatenate([a[:40].reshape(-1, 3), a[-40:].reshape(-1, 3)])
    return (np.abs(a - np.median(borde, axis=0)).max(axis=2)) > 60


class FuenteQueCabeTest(unittest.TestCase):
    """`_fuente_adaptada` partía de un tamaño chico y solo lo bajaba: el remate nunca crecía."""

    def test_el_remate_llena_el_ancho_leible(self):
        fuente = p._fuente_que_cabe("NO TIENE NEGATIVOS", _negra, ANCHO_LEIBLE, 190)
        self.assertGreaterEqual(fuente.getbbox("NO TIENE NEGATIVOS")[2], 0.85 * ANCHO_LEIBLE)

    def test_una_linea_desbordante_se_achica_hasta_caber(self):
        fuente = p._fuente_que_cabe(FRASE_LARGA, _negra, ANCHO_LEIBLE, 190)
        self.assertLess(fuente.size, 190)
        self.assertLessEqual(fuente.getbbox(FRASE_LARGA)[2], ANCHO_LEIBLE)

    def test_en_varias_lineas_manda_la_mas_ancha(self):
        fuente = p._fuente_que_cabe("NO\nTIENE NEGATIVOS", _negra, ANCHO_LEIBLE, 190)
        self.assertLessEqual(fuente.getbbox("TIENE NEGATIVOS")[2], ANCHO_LEIBLE)
        self.assertGreaterEqual(fuente.getbbox("TIENE NEGATIVOS")[2], 0.85 * ANCHO_LEIBLE)


class PortadaTikTokTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _portada(self, guion: dict) -> Image.Image:
        crear_portada(self.carpeta, {}, Guion.model_validate(guion))
        return Image.open(self.carpeta / "portada.png")

    def test_la_franja_segura_va_llena_de_tinta(self):
        dentro = _tinta(self._portada(GUION))[CORTE_3A4[0] : CORTE_3A4[1]].mean()
        self.assertGreaterEqual(dentro, 0.10, f"en la grilla de TikTok se ve {dentro:.1%} de tinta")

    def test_nada_esencial_sobre_el_recorte(self):
        arriba = _tinta(self._portada(GUION))[: CORTE_3A4[0]].mean()
        self.assertLess(arriba, 0.005, "el gancho queda cortado en la miniatura 3:4")

    def test_la_funcion_del_guion_se_aprovecha(self):
        funcion = p._funcion_del_guion(Guion.model_validate(GUION))
        self.assertIsNotNone(funcion)
        self.assertAlmostEqual(funcion.y(2.0), 3.0, places=6)

    def test_sin_funcion_graficada_no_inventa_una_curva(self):
        sin_dibujo = {**GUION, "pasos": [{"voz": "Solo palabras.", "tex": "f(2) = 3"}]}
        self.assertIsNone(p._funcion_del_guion(Guion.model_validate(sin_dibujo)))
        dentro = _tinta(self._portada(sin_dibujo))[CORTE_3A4[0] : CORTE_3A4[1]].mean()
        self.assertGreaterEqual(dentro, 0.06, "sin curva, la letra sola tiene que llenar la franja")

    def test_corte_3a4_y_ancho_leible_respetan_el_marco(self):
        y0, y1 = CORTE_3A4
        self.assertEqual((y0, y1), (240, 1680))
        self.assertEqual(y1 - y0, p.ANCHO * 4 // 3)
        self.assertGreater(ANCHO_LEIBLE, 0)
        self.assertLess(ANCHO_LEIBLE, p.ANCHO)
        self.assertGreaterEqual(p.ANCHO - ANCHO_LEIBLE, 80)


class PortadaLimpiaPorPapelTest(unittest.TestCase):
    """§7.A dice «TikTok con fondo limpio», no «TikTok cuyo estilo se llame pizarra»: lo que manda es el
    papel real del video. Un estilo claro fuera de la lista de nombres no puede salir con volante oscuro."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _brillo(self, guion: dict) -> float:
        crear_portada(self.carpeta, {}, Guion.model_validate(guion))
        return float(np.asarray(Image.open(self.carpeta / "portada.png").convert("L")).mean())

    def _retrato(self, tema: str, estilo: str) -> dict:
        return {
            **GUION,
            "tema": tema,
            "red": "tiktok",
            "portada": {**GUION["portada"], "estilo": estilo},
        }

    def test_un_papel_claro_fuera_de_la_lista_sale_con_portada_limpia(self):
        # «hoja_de_desarrollo» dibuja sobre papel #FFFFFF y ningún nombre del motor lo conoce.
        brillo = self._brillo(self._retrato("hoja_de_desarrollo", "ambar"))
        self.assertGreater(brillo, 150, f"el video es sobre papel blanco y la portada salió en {brillo:.0f}/255")

    def test_un_papel_oscuro_sigue_con_su_volado_oscuro(self):
        # La serie nocturna es oscura adrede: la regla nueva no puede limpiarla también a ella.
        brillo = self._brillo(self._retrato("consola_noche", "noche"))
        self.assertLess(brillo, 120, f"el dato nocturno perdió su fondo de noche ({brillo:.0f}/255)")


if __name__ == "__main__":
    unittest.main()
