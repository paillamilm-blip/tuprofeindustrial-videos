"""El video no puede imprimir la cajita ``.notdef``: Manim sustituye la tipografía, Pillow no.

Lo que se midió el 04-12 (Lección 68): los caracteres que Montserrat no tiene (σ τ ζ ∪ ∩ ⟹ ˣ ⁻) salen en
la lámina con un hueco cuadrado —por eso ``carrusel.sin_glifos_faltantes`` los rescribe—, pero en el video
Pango busca la letra en otra tipografía instalada y la dibuja. La prueba deja constancia de esa diferencia:
si una actualización de Manim o del sistema pasa a dibujar la cajita, este módulo se pone rojo y el tema de
los glifos vuelve a la mesa. Se escribe el SVG en un ``media`` propio: la caché por hash de Manim reutiliza
etiquetas sin mirar su contenido (Lección 67, punto 12).
"""

import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from manim import Text, tempconfig

from tpi_videos.entorno import registrar_fuentes

# Caracteres que la Montserrat de las láminas no tiene y que aparecen en guiones reales.
SIN_GIFO_EN_LAMINAS = ["σ", "τ", "ζ", "∪", "∩", "⟹", "ˣ", "⁻", "ₙ"]
SONDA_CAJITA = "\ue123"  # área de uso privado: ninguna fuente la tiene, siempre cae en ``.notdef``


def _trazo_y_ancho(texto: str) -> tuple[str, float]:
    """El contorno que Manim le pasa a Cairo, leído del SVG que escribió en un directorio limpio."""
    registrar_fuentes()  # sin las fuentes registradas, Pango sustituye hasta el latín y la medida miente
    with TemporaryDirectory() as carpeta, tempconfig({"media_dir": carpeta, "disable_caching": True}):
        ancho = Text(texto, font="Montserrat").width
        svg = max(Path(carpeta).rglob("*.svg"), key=lambda p: p.stat().st_mtime_ns)
        trazos = "".join(re.findall(r'\sd="([^"]+)"', svg.read_text(encoding="utf-8")))
    return trazos.strip(), ancho


class CajitaEnElVideoTest(unittest.TestCase):
    def test_la_sonda_de_la_cajita_deja_un_contorno(self):
        """Sin esta referencia la comparación de abajo no probaría nada."""
        contorno, ancho = _trazo_y_ancho(SONDA_CAJITA)
        self.assertTrue(contorno, "la sonda no dejó contorno: no se está leyendo el SVG")
        self.assertGreater(ancho, 0)

    def test_ningun_simbolo_sale_con_el_contorno_de_la_cajita(self):
        cajita, _ = _trazo_y_ancho(SONDA_CAJITA)
        for ch in SIN_GIFO_EN_LAMINAS:
            contorno, ancho = _trazo_y_ancho(ch)
            with self.subTest(caracter=ch):
                self.assertNotEqual(contorno, cajita, "Manim dibujó la cajita en lugar de sustituir la letra")
                self.assertGreater(ancho, 0, "el carácter no ocupó nada: salió vacío")


if __name__ == "__main__":
    unittest.main()
