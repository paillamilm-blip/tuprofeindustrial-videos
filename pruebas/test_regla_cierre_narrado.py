"""La regla única del cierre narrado.

La voz nunca pide comentarios, likes, seguir ni compartir: esos llamados viven en el texto del pie y
en el primer comentario fijado. Guardar sí se puede pedir en la voz. Estas pruebas congelan la regla
en la plantilla, en la marca por defecto y en la documentación que copia ejemplos, para que un guion
nuevo no vuelva a nacer con un cierre que la propia regla de la IA prohíbe.
"""

import re
import unittest

import yaml

from tpi_videos.entorno import PLANTILLAS_DIR, raiz_proyecto

# Pedir guardar no es un llamado vetado; comentar, dar like, seguir o compartir sí.
LLAMADO_NARRADO = re.compile(
    r"comentari"
    r"|\blike\b"
    r"|me gusta"
    r"|\bs[ií]gu(?:e|eme|an)\b"
    r"|suscr[ií]b"
    r"|compart(?:e|elo|elo|ir|amos)\b"
    r"|compártelo",
    re.IGNORECASE,
)


def _voces(dato):
    """Todas las voces de un bloque YAML, en cualquier profundidad."""
    if isinstance(dato, dict):
        for clave, valor in dato.items():
            if clave == "voz" and isinstance(valor, str):
                yield valor
            else:
                yield from _voces(valor)
    elif isinstance(dato, list):
        for item in dato:
            yield from _voces(item)


class ReglaDelCierreNarradoTest(unittest.TestCase):
    def test_la_plantilla_no_nace_con_llamados_en_la_voz(self):
        base = yaml.safe_load((PLANTILLAS_DIR / "guion_base.yaml").read_text(encoding="utf-8"))
        for voz in _voces(base):
            with self.subTest(voz=voz):
                self.assertIsNone(
                    LLAMADO_NARRADO.search(voz),
                    f"la plantilla narra un llamado que la regla manda al pie: «{voz}»",
                )
        self.assertIn("Guarda", base["cierre"]["voz"], "el gatillo de guardar sí se narra")

    def test_la_marca_por_defecto_no_narra_llamados(self):
        marca = yaml.safe_load((raiz_proyecto() / "marca.yaml").read_text(encoding="utf-8"))
        voz = marca["cierre"]["voz"]
        self.assertIsNone(
            LLAMADO_NARRADO.search(voz),
            f"el cierre por defecto narra un llamado que la regla manda al pie: «{voz}»",
        )
        self.assertIn("Guarda", voz, "el gatillo de guardar sí se narra")

    def test_los_ejemplos_de_la_guia_no_narran_llamados(self):
        guia = (raiz_proyecto() / "docs" / "GUIA_GUIONES.md").read_text(encoding="utf-8")
        ejemplos = re.findall(r"^\s*voz:\s*(.+)$", guia, flags=re.MULTILINE)
        self.assertTrue(ejemplos, "la guía debería traer ejemplos de voz")
        for linea in ejemplos:
            with self.subTest(linea=linea):
                self.assertIsNone(
                    LLAMADO_NARRADO.search(linea),
                    f"la guía ejemplifica un llamado narrado: «{linea.strip()}»",
                )
        self.assertNotIn("Déjalo en los comentarios", guia)
        self.assertNotIn("Déjamelo en comentarios", guia)

    def test_la_regla_unica_esta_escrita_y_los_documentos_viejos_no_la_contradicen(self):
        sistema = (PLANTILLAS_DIR / "ia" / "sistema.md").read_text(encoding="utf-8")
        self.assertRegex(sistema, r"Ninguna voz[^\n]*comentarios[^\n]*compartir")
        self.assertIn("primer comentario fijado", sistema)

        lecciones = (raiz_proyecto() / "LECCIONES_APRENDIDAS.md").read_text(encoding="utf-8")
        self.assertNotIn("gatillos de **Guardar y Compartir**", lecciones)

        detalladas = (raiz_proyecto() / "docs" / "LECCIONES_APRENDIDAS.md").read_text(encoding="utf-8")
        self.assertNotIn("Obligatorio en el cierre del video / audio", detalladas)


if __name__ == "__main__":
    unittest.main()
