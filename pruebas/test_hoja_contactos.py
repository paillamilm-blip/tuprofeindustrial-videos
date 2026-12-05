"""Hoja de contactos 3×3 automática para auditar la Prueba del Mudo (#7)."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from tpi_videos.postproduccion import crear_hoja_contactos


class HojaContactosTest(unittest.TestCase):
    def test_genera_mosaico_3x3_con_dimensiones_exactas(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            video_falso = carpeta / "demo.mp4"
            video_falso.write_bytes(b"fake")
            destino = carpeta / "hoja-contactos.jpg"
            tiempos_pedidos: list[float] = []

            def _extraer_falso(_video, seg, dest, ancho=None):
                tiempos_pedidos.append(seg)
                w = ancho or 360
                h = round(w * 16 / 9)
                Image.new("RGB", (w, h), (20, 40, 80)).save(dest, quality=85)
                return dest

            with patch("tpi_videos.postproduccion.extraer_cuadro", side_effect=_extraer_falso):
                res = crear_hoja_contactos(video_falso, destino, duracion_s=40.0)

            self.assertEqual(res, destino)
            self.assertTrue(destino.exists())
            self.assertEqual(len(tiempos_pedidos), 9)
            self.assertEqual(tiempos_pedidos, sorted(tiempos_pedidos))
            with Image.open(destino) as mosaico:
                self.assertEqual(mosaico.size, (1080, 1920))


if __name__ == "__main__":
    unittest.main()
