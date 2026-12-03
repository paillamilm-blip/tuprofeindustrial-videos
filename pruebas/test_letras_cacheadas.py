"""El caché de letras de Manim no se revisa al leerlo: un SVG vacío deja el rótulo invisible.

Manim guarda cada rótulo como SVG en ``media/texts`` y, si el archivo existe, lo reusa sin
mirarlo. Cuando ese archivo quedó vacío (Pango no encontró la letra en ese momento), el texto
sale con cero letras y el video se renderiza igual, sin ningún aviso. Acá se prueba que el
motor lo descarta, que lo vuelve a pedir y que si no puede dibujarlo avisa en vez de callarse.
"""

import unittest
from datetime import date
from pathlib import Path

from tpi_videos import componentes as c
from tpi_videos.entorno import descartar_letras_vacias, registrar_fuentes, svg_de_letra

try:
    from manim import Text, config

    MANIM = True
except ImportError:  # las pruebas del panel corren sin Manim
    MANIM = False

VACIO = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="6" viewBox="0 0 15 6"></svg>\n'
)
PAPELERA = Path.home() / ".Trash" / f"tpi-letras-cache-{date.today():%Y-%m-%d}"


@unittest.skipUnless(MANIM, "sin Manim no hay letras que cachear")
class CacheTest(unittest.TestCase):
    def setUp(self):
        registrar_fuentes()
        self.carpeta = Path(config.get_dir("text_dir"))
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.puestos: list[Path] = []

    def tearDown(self):
        for archivo in self.puestos:
            archivo.unlink(missing_ok=True)
            en_papelera = PAPELERA / archivo.name
            if en_papelera.exists():
                en_papelera.unlink()

    def _envenenar(self, mob: Text, color: str) -> Path:
        archivo = svg_de_letra(mob, color)
        self.assertIsNotNone(archivo, "el motor no sabe ubicar el caché del rótulo")
        archivo.write_text(VACIO, encoding="utf-8")
        self.puestos.append(archivo)
        return archivo

    def test_un_archivo_sin_letras_se_saca_del_cache(self):
        falso = self.carpeta / "zzz-prueba-tpi.svg"
        falso.write_text(VACIO, encoding="utf-8")
        self.puestos.append(falso)
        self.assertGreater(descartar_letras_vacias(), 0)
        self.assertFalse(falso.exists(), "el SVG vacío siguió en el caché")

    def test_un_rotulo_con_el_cache_vacio_se_ve_igual(self):
        contenido, color = "le falta 31,1 m", "#DC2626"
        sano = c.texto(contenido, 20, c.SEMIBOLD, color)
        self.assertTrue(sano.submobjects, "la letra no se dibujó ni con el caché sano")
        self._envenenar(sano, color)
        repetido = c.texto(contenido, 20, c.SEMIBOLD, color)
        self.assertTrue(repetido.submobjects, "el rótulo salió invisible: el caché vacío se reusó")
        self.assertGreater(repetido.width, 0.0)
        self.assertAlmostEqual(repetido.width, sano.width, places=6)

    def test_un_rotulo_de_solo_espacios_no_es_un_error(self):
        self.assertIsNotNone(c.texto("   ", 20, c.SEMIBOLD, "#FFFFFF"))

    def test_un_parrafo_no_deja_una_linea_invisible(self):
        """Paragraph dibuja todas las líneas en un solo Text: si ese caché está vacío, se van todas."""
        lineas, color = "le falta 31,1 m\nERROR 0,4%", "#DC2626"
        sano = c.parrafo(lineas, 20, c.SEMIBOLD, color, ancho_max=7.6)
        self.assertTrue(sano.lines_text.submobjects)
        self._envenenar(sano.lines_text, color)
        repetido = c.parrafo(lineas, 20, c.SEMIBOLD, color, ancho_max=7.6)
        for linea in repetido:
            self.assertTrue(linea.submobjects, "una línea del párrafo salió invisible")

    def test_el_cache_se_limpia_al_registrar_las_letras(self):
        """La puerta por la que entra todo render tiene que dejar el caché usable."""
        falso = self.carpeta / "zzz-prueba-tpi.svg"
        falso.write_text(VACIO, encoding="utf-8")
        self.puestos.append(falso)
        registrar_fuentes.cache_clear()
        try:
            registrar_fuentes()
        finally:
            registrar_fuentes.cache_clear()
        self.assertFalse(falso.exists(), "registrar las letras no revisó el caché")


if __name__ == "__main__":
    unittest.main()