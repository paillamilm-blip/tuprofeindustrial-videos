"""Pruebas del blindaje pre-exportación (src/tpi_videos/blindaje.py)."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from tpi_videos.blindaje import auditar_guion_blindaje


_BASE_YAML = """titulo: "Prueba blindaje"
red: instagram
materia: matematica
nivel: "Cálculo 1"
tema: consola_pasos
pausa_lectura: 1.5
gancho:
  texto: "{gancho_texto}"
  voz: "{gancho_voz}"
enunciado:
  texto: '{enunciado_texto}'
  {enunciado_tex}
  voz: "Resolvamos este problema paso a paso."
pasos:
  - nota: "Paso 1"
    tex: "x = 2"
    voz: "{paso_voz}"
    {cancelar}
resultado:
  texto: "Resultado final"
  tex: "x = 2"
  voz: "El resultado es dos."
"""


class BlindajeLoteTest(unittest.TestCase):
    def _escribir(self, tmp: Path, nombre: str, **kwargs: str) -> Path:
        datos = {
            "gancho_texto": "¿Cuánto vale x?",
            "gancho_voz": "Veamos cuánto vale equis.",
            "enunciado_texto": "Resuelve la ecuación:",
            "enunciado_tex": 'tex: "2x = 4"',
            "paso_voz": "Dividimos ambos lados por dos.",
            "cancelar": "",
        }
        datos.update(kwargs)
        p = tmp / nombre
        p.write_text(_BASE_YAML.format(**datos), encoding="utf-8")
        return p

    def test_guion_limpio_pasa_sin_errores(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._escribir(Path(td), "ok.yaml")
            r = auditar_guion_blindaje(p)
            self.assertTrue(r.ok)
            self.assertEqual(r.errores, [])

    def test_latex_crudo_en_texto_bloquea(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._escribir(Path(td), "crudo.yaml", enunciado_texto=r"Calcula \frac{1}{2}")
            r = auditar_guion_blindaje(p)
            self.assertFalse(r.ok)
            self.assertTrue(any("LaTeX crudo" in e for e in r.errores))

    def test_formula_en_texto_sin_tex_avisa(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._escribir(
                Path(td),
                "sin_tex.yaml",
                enunciado_texto="Resuelve f(x) = x² + 1",
                enunciado_tex="",
            )
            r = auditar_guion_blindaje(p)
            self.assertTrue(any("sin campo tex:" in a for a in r.avisos))

    def test_voz_cancela_sin_campo_cancelar_avisa(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = self._escribir(Path(td), "cancelar.yaml", paso_voz="Aquí cancela el dos.")
            r = auditar_guion_blindaje(p)
            self.assertTrue(any("sin campo cancelar:" in a for a in r.avisos))

    def test_detecta_mp4_desactualizado(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p = self._escribir(root, "prueba_stale.yaml")
            mp4_dir = root / "salida" / "prueba-stale"
            mp4_dir.mkdir(parents=True)
            mp4 = mp4_dir / "prueba-stale.mp4"
            mp4.write_bytes(b"fake")
            viejo = time.time() - 3600
            os.utime(mp4, (viejo, viejo))
            r = auditar_guion_blindaje(p, salida_dir=root / "salida")
            self.assertTrue(r.mp4_desactualizado)


if __name__ == "__main__":
    unittest.main()
