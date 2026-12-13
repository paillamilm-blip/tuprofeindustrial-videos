import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from tpi_videos import auditoria, cli


class AuditoriaVisualTest(unittest.TestCase):
    def test_revisar_bordes_detecta_4_lados_y_aprueba_zona_segura(self):
        with tempfile.TemporaryDirectory() as tmp:
            limpia = Path(tmp) / "limpia.jpg"
            im = Image.new("RGB", (1080, 1920), (15, 20, 30))
            d = ImageDraw.Draw(im)
            d.rectangle([150, 300, 930, 1500], fill=(240, 245, 255))
            im.save(limpia)
            self.assertEqual(auditoria.revisar_bordes_imagen(limpia), [])

            desbordada = Path(tmp) / "desbordada.jpg"
            im2 = Image.new("RGB", (1080, 1920), (15, 20, 30))
            d2 = ImageDraw.Draw(im2)
            d2.rectangle([0, 0, 1080, 1920], fill=(255, 255, 255))
            # Esquinas oscuras para simular fondo oscuro invadido en los 4 bordes
            d2.rectangle([0, 0, 20, 20], fill=(15, 20, 30))
            d2.rectangle([1060, 0, 1080, 20], fill=(15, 20, 30))
            d2.rectangle([0, 1900, 20, 1920], fill=(15, 20, 30))
            d2.rectangle([1060, 1900, 1080, 1920], fill=(15, 20, 30))
            im2.save(desbordada)
            alertas = auditoria.revisar_bordes_imagen(desbordada)
            self.assertEqual(len(alertas), 4)

    def test_detecta_cuadro_negro_o_vacio(self):
        with tempfile.TemporaryDirectory() as tmp:
            negro = Path(tmp) / "negro.jpg"
            Image.new("RGB", (1080, 1920), (0, 0, 0)).save(negro)
            self.assertTrue(auditoria.es_cuadro_vacio_o_negro(negro))

            con_contenido = Path(tmp) / "ok.jpg"
            im = Image.new("RGB", (1080, 1920), (15, 20, 30))
            ImageDraw.Draw(im).rectangle([200, 500, 880, 900], fill=(255, 255, 255))
            im.save(con_contenido)
            self.assertFalse(auditoria.es_cuadro_vacio_o_negro(con_contenido))

    def test_auditar_video_real_demo_funciones_y_cli(self):
        raiz = Path(__file__).resolve().parent.parent
        mp4 = raiz / "salida" / "demo-funciones-leccion72" / "demo-funciones-leccion72.mp4"
        if not mp4.exists():
            self.skipTest("Requiere salida/demo-funciones-leccion72/demo-funciones-leccion72.mp4")
        res = auditoria.auditar_video(mp4, muestras=6)
        self.assertTrue(res.ok)
        self.assertEqual(res.resolucion, (1080, 1920))
        self.assertGreaterEqual(res.cuadros_revisados, 7)  # cuadro 0 + 6 muestras
        self.assertEqual(cli.main(["auditar", str(mp4), "--cuadros", "4"]), 0)

    def test_portada_cuadriculada_no_marca_grilla_sutil_pero_si_desborde_real(self):
        import tempfile
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "portada.jpg"
            im = Image.new("RGB", (1080, 1920), (250, 246, 234))
            px = im.load()
            # Líneas de cuadrícula sutiles (diferencia <= 54) en los bordes: no deben disparar alerta con umbral 64
            for x in range(0, 1080, 36):
                for y in range(1920):
                    px[x, y] = (205, 200, 190)
            im.save(ruta)
            self.assertEqual(auditoria.revisar_bordes_imagen(ruta, franja_inf=48, umbral_diff=64.0), [])
            # Tinta oscura invadiendo el borde izquierdo: sí debe detectarse
            for y in range(400, 900):
                for x in range(0, 20):
                    px[x, y] = (20, 25, 35)
            im.save(ruta)
            alertas = auditoria.revisar_bordes_imagen(ruta, franja_inf=48, umbral_diff=64.0)
            self.assertTrue(any("izquierdo" in a for a in alertas))


if __name__ == "__main__":
    unittest.main()
