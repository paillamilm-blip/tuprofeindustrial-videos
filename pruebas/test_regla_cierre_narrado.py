"""La regla única del cierre narrado.

La voz nunca pide comentarios, likes, seguir ni compartir: esos llamados viven en el texto del pie y
en el primer comentario fijado. Guardar sí se puede pedir en la voz. Estas pruebas congelan la regla
en la plantilla, en la marca por defecto, en la documentación que copia ejemplos y en todos los
guiones activos, para que un guion nuevo no vuelva a nacer con un cierre que la regla prohíbe.
"""

import re
import unittest

import yaml

from tpi_videos.config import cargar_marca
from tpi_videos.entorno import PLANTILLAS_DIR, raiz_proyecto
from tpi_videos.guion import Guion, cargar_guion
from tpi_videos.revision import revisar

# Pedir guardar no es un llamado vetado; comentar, dar like, seguir o compartir sí.
LLAMADO_NARRADO = re.compile(
    r"\bcoment(?:a|ar|ario|arios|en)\b"
    r"|\bdeja(?:lo|la|tu|me)?\s+(?:tu\s+)?(?:respuesta|comentario)\b"
    r"|\blike\b"
    r"|me gusta"
    r"|\bs[ií]gueme\b|\bs[ií]ganme\b"
    r"|suscr[ií]b"
    r"|compart(?:e|elo|ela|ir|amos)\b"
    r"|compártelo|compártela",
    re.IGNORECASE,
)


def _guion_con_reto(voz: str) -> Guion:
    return Guion.model_validate(
        {
            "titulo": "Prueba de cierre",
            "materia": "matematica",
            "gancho": {"texto": "¿Cuánto da?", "voz": "¿Cuánto da?"},
            "enunciado": {"texto": "Resuelve x = 1.", "voz": "Resuelve la ecuación."},
            "pasos": [{"voz": "Factorizo la equis.", "tex": "x = 1"}],
            "resultado": {"tex": "x = 1", "voz": "La solución es uno."},
            "reto": {"texto": "¿Cuánto da 2 + 2?", "voz": voz},
        }
    )


def _avisos_de_llamado(guion: Guion) -> list[str]:
    return [
        aviso.mensaje
        for aviso in revisar(guion, "Guarda este video para tu examen.").avisos
        if "Optimización Algorítmica" in aviso.mensaje
    ]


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

    def test_la_voz_avisa_cuando_pide_comentar_like_seguir_o_compartir(self):
        for frase in (
            "Comenta tu respuesta.",
            "Deja tu respuesta abajo.",
            "Dale like a este video.",
            "Sígueme para más.",
            "Compártelo con tu compañero.",
            "Comparte este video con tu compañero.",
            "Suscríbete al canal.",
        ):
            with self.subTest(frase=frase):
                self.assertTrue(
                    _avisos_de_llamado(_guion_con_reto(frase)),
                    f"la revisión debería avisar que la voz pide algo vetado: «{frase}»",
                )

    def test_no_confunde_verbos_narrativos_con_un_llamado(self):
        for frase in (
            "El resorte sigue sano después del ensayo.",
            "La altura sigue una parábola.",
            "El eje comparte la misma escala.",
        ):
            with self.subTest(frase=frase):
                self.assertFalse(
                    _avisos_de_llamado(_guion_con_reto(frase)),
                    f"«{frase}» describe, no pide nada",
                )

    def test_ningun_guion_activo_narra_un_llamado(self):
        raiz = raiz_proyecto()
        cierre = cargar_marca().cierre.voz
        activos = [p for p in (raiz / "guiones").rglob("*.yaml") if "archivados" not in p.parts]
        self.assertTrue(activos, "debería haber guiones activos para revisar")
        for ruta in sorted(activos):
            guion = cargar_guion(ruta)
            avisos = [
                aviso.mensaje
                for aviso in revisar(guion, cierre).avisos
                if "Optimización Algorítmica" in aviso.mensaje
            ]
            with self.subTest(guion=str(ruta.relative_to(raiz))):
                self.assertEqual(avisos, [], f"{ruta.relative_to(raiz)} narra un llamado vetado")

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
