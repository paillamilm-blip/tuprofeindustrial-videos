"""Blindaje multicapa (Lección 40): 3 capas de temas, glifos limpios en carrusel y cruce Grilla ↔ Motor."""

import unittest

from tpi_videos.carrusel import _limpiar_tex
from tpi_videos.config import cargar_marca
from tpi_videos.doctor import _chequear_estilos, _chequear_grilla_web
from tpi_videos.temas import ARCHIVO_DIR, TEMAS_DIR, cargar_tema, temas_usuario_dir


class BlindajeMulticapaTest(unittest.TestCase):
    def test_las_tres_capas_de_temas_cargan_sin_errores(self):
        marca = cargar_marca()
        for carpeta in (TEMAS_DIR, temas_usuario_dir(), ARCHIVO_DIR):
            if not carpeta.exists():
                continue
            for ruta in carpeta.glob("*.yaml"):
                tema = cargar_tema(ruta.stem, marca)
                self.assertTrue(tema.nombre, ruta.name)

    def test_doctor_reporta_las_tres_capas_en_verde(self):
        chequeo = _chequear_estilos()
        self.assertEqual(chequeo.estado, "ok", chequeo.detalle)
        self.assertIn("oficiales", chequeo.detalle)
        self.assertIn("propios", chequeo.detalle)
        self.assertIn("archivados", chequeo.detalle)

    def test_grilla_web_sincronizada_con_el_motor(self):
        chequeo = _chequear_grilla_web()
        if chequeo is not None:
            self.assertEqual(chequeo.estado, "ok", chequeo.detalle)
            self.assertIn("0 precios públicos", chequeo.detalle)

    def test_cero_precios_publicos_en_generadores_y_cierre_organico(self):
        import re
        from tpi_videos import entorno

        marca = cargar_marca()
        cierre_txt = f"{marca.cierre.texto} {marca.cierre.voz}".lower()
        for vetada in ("$", "valor", "whatsapp", "enlace", "link", "escríbeme", "escribeme"):
            self.assertNotIn(vetada, cierre_txt)

        for mod in ("carrusel.py", "historias.py"):
            codigo = (entorno.PAQUETE / mod).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\$\s*\d{1,3}(?:\.\d{3}|k\b)", codigo, re.IGNORECASE), f"tarifa en {mod}")
            self.assertNotIn("Valor:", codigo, f"Valor: en {mod}")

    def test_carrusel_limpia_latex_de_funciones_sin_dejar_comandos_crudos(self):
        from PIL import ImageFont
        from tpi_videos.entorno import raiz_proyecto

        fuente = ImageFont.truetype(
            str(raiz_proyecto() / "src" / "tpi_videos" / "assets" / "fuentes" / "Montserrat-Black.ttf"), 36
        )
        tofu = bytes(fuente.getmask("\ufffd"))

        casos = [
            (r"f(x) = \frac{\sqrt{x - 3}}{x - 5}", "f(x) = √(x - 3) / (x - 5)"),
            (r"x - 3 \geq 0 \implies x \geq 3", "x - 3 ≥ 0 → x ≥ 3"),
            (r"\operatorname{Dom}(f) = [3, +\infty[ \setminus \{5\}", "Dom(f) = [3, +∞[ − {5}"),
            (r"x \leq -2 \cup x \neq 0", "x ≤ -2 U x ≠ 0"),
        ]
        for crudo, esperado in casos:
            limpio = _limpiar_tex(crudo)
            self.assertEqual(limpio, esperado)
            for prohibido in ("geq", "leq", "infty", "setminus", "implies", "frac", "operatorname", "\\"):
                self.assertNotIn(prohibido, limpio)
            for ch in limpio:
                if ch.strip():
                    self.assertNotEqual(bytes(fuente.getmask(ch)), tofu, f"glifo tofu '{ch}' en '{limpio}'")


if __name__ == "__main__":
    unittest.main()
