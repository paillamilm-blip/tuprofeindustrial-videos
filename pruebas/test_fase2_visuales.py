"""Pruebas de regresión de la Fase 2: registro modular, escena_custom, arranque 0-3s y sistemas acoplados."""

import contextvars
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from manim import tempconfig

from tpi_videos import dibujos, escena
from tpi_videos.config import Marca, cargar_marca
from tpi_videos.entorno import latex_disponible
from tpi_videos.guion import Guion, a_yaml
from tpi_videos.temas import cargar_tema

LATEX = all(latex_disponible())


def _datos_custom(modulo: str, arranque: str | None = None) -> dict:
    datos = {
        "titulo": "Sistema acoplado en vivo",
        "materia": "matematica",
        "red": "tiktok",
        "perfil_duracion": "corto",
        "tema": "consola_pasos",
        "gancho": {
            "texto": "Mira cómo cambia la derivada en vivo",
            "voz": "Mira cómo cambia la derivada en vivo sobre la curva.",
            "visual": {"tipo": "escena_custom", "modulo": modulo, "params": {"x_inicio": -1.2, "x_fin": 1.5}},
        },
        "enunciado": {"texto": "Observa la relación en tiempo real.", "voz": "Observa la relación en tiempo real."},
        "pasos": [
            {
                "nota": "Paso 1",
                "tex": r"f^\prime(x) = 2x",
                "voz": "La pendiente marca la velocidad instantánea.",
                "visual": {"tipo": "escena_custom", "modulo": modulo, "params": {}},
            }
        ],
        "resultado": {"tex": r"f^\prime(x) = 2x", "texto": "Derivada en vivo.", "voz": "Así ves la derivada en vivo."},
        "cierre": {"texto": "Guárdalo", "voz": "Guárdalo para repasar cálculo."},
    }
    if arranque:
        datos["arranque"] = arranque
    return datos


class Fase2VisualesTest(unittest.TestCase):
    def test_registro_dibujos_tiene_escena_custom_y_serializa(self):
        self.assertIn("escena_custom", dibujos.REGISTRO_DIBUJOS)
        g = Guion.model_validate(_datos_custom("velocimetro_derivada", arranque="golpe_tachado"))
        self.assertEqual(g.arranque, "golpe_tachado")
        self.assertEqual(g.gancho.visual.modulo, "velocimetro_derivada")
        texto_yaml = a_yaml(g.model_dump(exclude_none=True))
        self.assertIn("arranque: golpe_tachado", texto_yaml)
        self.assertIn("modulo: 'velocimetro_derivada'", texto_yaml)

    @unittest.skipUnless(LATEX, "LaTeX no está instalado")
    def test_tres_modulos_custom_se_construyen_y_tienen_vivo(self):
        import numpy as np

        marca = cargar_marca()
        tema = cargar_tema("consola_pasos", marca)
        for modulo in ("velocimetro_derivada", "determinante_cuadricula", "tapa_alcantarilla", "circulo_unitario_trig"):
            with self.subTest(modulo=modulo):
                g = Guion.model_validate(_datos_custom(modulo))
                dib = dibujos._dibujar_visual(g.gancho.visual, tema.colores, 6.8, 5.2, tema.colores.fondo)
                self.assertIsNotNone(dib.mobs)
                self.assertIsNotNone(dib.vivo)
                self.assertGreater(dib.duracion or 0.0, 0.0)
                dib.place(0.0, -2.5)
                dib.vivo(0.0)
                pts_0 = np.array(dib.mobs.get_all_points())
                dib.vivo(0.85)
                pts_1 = np.array(dib.mobs.get_all_points())
                self.assertGreater(len(pts_0), 0)
                self.assertFalse(
                    pts_0.shape == pts_1.shape and np.allclose(pts_0, pts_1),
                    f"{modulo} no movió su geometría entre p=0.0 y p=0.85",
                )

    @unittest.skipUnless(LATEX, "LaTeX no está instalado")
    def test_poligono_regular_con_agujero_agrega_cota_y_halo(self):
        marca = cargar_marca()
        tema = cargar_tema("consola_pasos", marca)
        g = Guion.model_validate(
            {
                **_datos_custom("tapa_alcantarilla"),
                "gancho": {
                    "texto": "Placa perforada",
                    "voz": "Placa hexagonal con perforación circular.",
                    "visual": {"tipo": "poligono_regular", "lados": 6, "lado": "20 mm", "agujero": "8 mm"},
                },
            }
        )
        dib = dibujos._dibujar_visual(g.gancho.visual, tema.colores, 6.8, 5.2, tema.colores.fondo)
        self.assertIn("agujero", dib.partes)
        self.assertIn("cota_agujero", dib.partes)

    @unittest.skipUnless(LATEX, "LaTeX no está instalado")
    def test_arranques_en_escena_no_rompen_construccion(self):
        marca = cargar_marca()
        tema = cargar_tema("consola_pasos", marca)
        cfg = {
            "frame_height": 16, "frame_width": 9, "pixel_height": 160, "pixel_width": 90,
            "frame_rate": 10, "skip_animations": True, "write_to_movie": False,
        }
        for arranque in ("golpe_tachado", "pantalla_dividida", "accion_inmediata"):
            with self.subTest(arranque=arranque), TemporaryDirectory() as tmp, tempconfig({**cfg, "media_dir": tmp}):
                g = Guion.model_validate(_datos_custom("tapa_alcantarilla", arranque=arranque))
                op = escena.OpcionesEscena("silencio", "", "+0%", Path(tmp) / "t.json")
                contextvars.copy_context().run(escena.VideoEjercicio(g, Marca(), tema, op).construct)


if __name__ == "__main__":
    unittest.main()
