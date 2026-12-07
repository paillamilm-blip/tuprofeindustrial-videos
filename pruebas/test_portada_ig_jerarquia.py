"""Jerarquía y aire negativo de la portada IG: una pila centrada, medible y sin golpes entre elementos."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tpi_videos.guion import Guion
from tpi_videos.portada import (
    ANCHO_IG_LEIBLE,
    ANCHO_TITULAR_IG,
    CORTE_3A4,
    MARGEN_LATERAL_IG,
    PILAR_ALERTA_FIRMA,
    PILAR_BADGE_TITULAR,
    PILAR_PREGUNTA_ALERTA,
    PILAR_TITULAR_PREGUNTA,
    crear_portada,
    _disponer_ig,
    _glow_ig,
    _paso_de_titular,
)

GUION_TRES_LINEAS = {
    "titulo": "Continuidad: ¿cuándo se rompe una función?",
    "materia": "matematica",
    "tema": "consola_pasos",
    "red": "instagram",
    "portada": {
        "estilo": "cian",
        "badge": "FUNCIONES · CONTINUIDAD",
        "titular": "¿UN PUNTO PUEDE\nROMPER LA GRÁFICA?",
        "pregunta": "f(x) = (x² − 4)/(x − 2)",
        "alerta": "HUECO EN x = 2",
    },
    "gancho": {"texto": "¿Un solo punto puede romper una gráfica?", "voz": "Un solo punto puede romper una gráfica."},
    "enunciado": {"texto": "Continuidad en x = 2."},
    "pasos": [{"voz": "En x = 2 no hay valor.", "tex": "f(2)"}],
    "resultado": {"tex": "x \\neq 2", "voz": "El hueco está en dos."},
}


def _bandas_de_tinta(imagen: Image.Image) -> list[tuple[int, int]]:
    """Filas contiguas con contenido suficiente para ser un elemento de la pila."""
    pixeles = np.asarray(imagen.convert("RGB")).astype(np.int16)
    borde = np.concatenate([pixeles[:40].reshape(-1, 3), pixeles[-40:].reshape(-1, 3)])
    tinta = (np.abs(pixeles - np.median(borde, axis=0)).max(axis=2)) > 70
    filas = [int(x) for x in np.flatnonzero(tinta.mean(axis=1) > 0.02)]
    bandas: list[tuple[int, int]] = []
    for fila in filas:
        if bandas and fila - bandas[-1][1] <= 12:
            bandas[-1] = (bandas[-1][0], fila)
        else:
            bandas.append((fila, fila))
    return bandas


class ColumnaIGTest(unittest.TestCase):
    def test_la_columna_legible_deja_nueventa_px_a_cada_lado(self):
        self.assertEqual(MARGEN_LATERAL_IG, 90)
        self.assertEqual(ANCHO_IG_LEIBLE, 1080 - 2 * MARGEN_LATERAL_IG)
        self.assertEqual(ANCHO_TITULAR_IG, 1080 - 144)


class PilaIGTest(unittest.TestCase):
    def test_cuatro_elementos_y_firma_quedan_centados_en_el_recorte(self):
        pila = _disponer_ig(badge_h=84, titular_h=300, pregunta_h=76, alerta_h=96, firma_h=48)
        aire_arriba = pila["badge"][0] - CORTE_3A4[0]
        aire_abajo = CORTE_3A4[1] - pila["firma"][1]
        self.assertLessEqual(abs(aire_arriba - aire_abajo), 1)

    def test_los_aires_minimos_separan_cada_elemento(self):
        pila = _disponer_ig(badge_h=84, titular_h=300, pregunta_h=76, alerta_h=96, firma_h=48)
        self.assertEqual(pila["titular"][0] - pila["badge"][1], PILAR_BADGE_TITULAR)
        self.assertEqual(pila["pregunta"][0] - pila["titular"][1], PILAR_TITULAR_PREGUNTA)
        self.assertEqual(pila["alerta"][0] - pila["pregunta"][1], PILAR_PREGUNTA_ALERTA)
        self.assertEqual(pila["firma"][0] - pila["alerta"][1], PILAR_ALERTA_FIRMA)

    def test_un_titular_grande_no_empuja_la_firma_fuera_del_recorte(self):
        pila = _disponer_ig(badge_h=84, titular_h=620, pregunta_h=76, alerta_h=96, firma_h=48)
        self.assertGreaterEqual(pila["badge"][0], CORTE_3A4[0])
        self.assertLessEqual(pila["firma"][1], CORTE_3A4[1])


class RitmoTipograficoTest(unittest.TestCase):
    def test_tres_lineas_no_se_aplastan_con_el_mismo_paso_que_dos(self):
        self.assertEqual(_paso_de_titular(142), 159)
        self.assertEqual(_paso_de_titular(112), 126)
        self.assertGreater(_paso_de_titular(142), 142)

    def test_el_resplandor_sigue_al_titular_en_lugar_de_quedarse_fijo(self):
        caja = _glow_ig(800, 300)
        self.assertEqual((caja[0] + caja[2]) // 2, 540)
        self.assertEqual((caja[1] + caja[3]) // 2, 800)
        self.assertGreaterEqual(caja[3] - caja[1], 520)
        self.assertLessEqual(caja[3] - caja[1], 720)


class PortadaIGRealTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_tres_lineas_dejan_aire_antes_de_la_pregunta(self):
        crear_portada(self.carpeta, {}, Guion.model_validate(GUION_TRES_LINEAS))
        imagen = Image.open(self.carpeta / "portada.png")
        bandas = _bandas_de_tinta(imagen)
        self.assertGreaterEqual(len(bandas), 4, "la pila debe leerse como elementos separados")
        separaciones = [bandas[i + 1][0] - bandas[i][1] for i in range(4)]
        self.assertGreaterEqual(min(separaciones), 40, f"la pila quedó pegada: {separaciones}")


if __name__ == "__main__":
    unittest.main()
