import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tpi_videos import auditoria, cli


class AuditoriaVisualTest(unittest.TestCase):
    def test_revisar_bordes_detecta_desborde_y_aprueba_margen_limpio(self):
        with tempfile.TemporaryDirectory() as tmp:
            limpia = Path(tmp) / "limpia.jpg"
            im = Image.new("RGB", (1080, 1920), (15, 20, 30))
            d = ImageDraw.Draw(im)
            d.rectangle([150, 400, 930, 1100], fill=(240, 245, 255))
            im.save(limpia)
            self.assertEqual(auditoria.revisar_bordes_imagen(limpia), [])

            desbordada = Path(tmp) / "desbordada.jpg"
            im2 = Image.new("RGB", (1080, 1920), (15, 20, 30))
            d2 = ImageDraw.Draw(im2)
            d2.rectangle([0, 700, 1080, 950], fill=(255, 255, 255))
            im2.save(desbordada)
            alertas = auditoria.revisar_bordes_imagen(desbordada)
            self.assertEqual(len(alertas), 2)

    def test_auditar_video_real_demo_funciones_y_cli(self):
        raiz = Path(__file__).resolve().parent.parent
        mp4 = raiz / "salida" / "demo-funciones-leccion72" / "demo-funciones-leccion72.mp4"
        if not mp4.exists():
            self.skipTest("Requiere salida/demo-funciones-leccion72/demo-funciones-leccion72.mp4")
        res = auditoria.auditar_video(mp4, muestras=6)
        self.assertTrue(res.ok)
        self.assertEqual(res.resolucion, (1080, 1920))
        self.assertGreaterEqual(res.cuadros_revisados, 6)
        self.assertEqual(cli.main(["auditar", str(mp4), "--cuadros", "4"]), 0)


if __name__ == "__main__":
    unittest.main()
