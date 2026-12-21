"""Pruebas de regresión de la Fase 4: compositor híbrido FFmpeg, B-roll, avatar y etiqueta IA."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tpi_videos import compositor
from tpi_videos.guion import Guion, a_yaml
from tpi_videos.publicar import requiere_etiqueta_ia
from tpi_videos.render import CALIDADES


def _datos_hibridos(con_broll: bool = True, broll_sintetico: bool = False, con_avatar: bool = False) -> dict:
    datos: dict = {
        "titulo": "Movimiento parabólico híbrido",
        "materia": "fisica",
        "red": "tiktok",
        "perfil_duracion": "corto",
        "tema": "consola_pasos",
        "gancho": {
            "texto": "¿Qué ángulo da el alcance máximo?",
            "voz": "Mira qué ángulo logra el alcance máximo.",
        },
        "enunciado": {"texto": "Lanzamiento con rapidez inicial.", "voz": "Lanzamiento con rapidez inicial."},
        "pasos": [
            {
                "nota": "Paso 1",
                "tex": r"R = \frac{v_0^2 \sin(2\theta)}{g}",
                "voz": "El alcance depende del seno del doble del ángulo.",
            }
        ],
        "resultado": {"tex": r"\theta = 45^\circ", "texto": "Ángulo óptimo.", "voz": "Cuarenta y cinco grados."},
        "cierre": {"texto": "Guárdalo", "voz": "Guárdalo para física."},
    }
    if con_broll:
        datos["broll"] = {
            "archivo": "puente.mp4",
            "modo": "gancho",
            "duracion": 2.0,
            "sintetico": broll_sintetico,
        }
    if con_avatar:
        datos["avatar"] = {
            "archivo": "profe_alpha.mov",
            "posicion": "esquina_sup_der",
            "escala": 0.25,
            "sintetico": True,
        }
    return datos


class Fase4CompositorTest(unittest.TestCase):
    def test_guion_broll_y_avatar_serializan_y_marcan_requiere_etiqueta_ia(self):
        g_real = Guion.model_validate(_datos_hibridos(con_broll=True, broll_sintetico=False, con_avatar=False))
        self.assertFalse(requiere_etiqueta_ia(g_real))

        g_sint = Guion.model_validate(_datos_hibridos(con_broll=True, broll_sintetico=True, con_avatar=True))
        self.assertTrue(requiere_etiqueta_ia(g_sint))
        texto_yaml = a_yaml(g_sint.model_dump(exclude_none=True))
        self.assertIn("broll:", texto_yaml)
        self.assertIn("avatar:", texto_yaml)
        self.assertIn("sintetico: true", texto_yaml)

    def test_coordenadas_avatar_respetan_zonas_seguras(self):
        w, x, y = compositor.coordenadas_avatar("esquina_sup_der", ancho=1080, alto=1920, escala=0.25)
        self.assertGreaterEqual(y, int(1920 * 0.15))
        self.assertLessEqual(y + w, int(1920 * 0.75))
        self.assertLessEqual(x + w, 1080)

    def test_plan_composicion_arma_filtro_broll_y_avatar(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            video_manim = tmp_dir / "animacion.mp4"
            broll_img = tmp_dir / "fondo.png"
            avatar_mov = tmp_dir / "avatar.mov"
            ass = tmp_dir / "subtitulos.ass"
            salida = tmp_dir / "final.mp4"
            for f in (video_manim, broll_img, avatar_mov, ass):
                f.write_bytes(b"test")

            g = Guion.model_validate(
                {
                    **_datos_hibridos(con_broll=True, broll_sintetico=True, con_avatar=True),
                    "broll": {"archivo": str(broll_img), "modo": "fondo", "sintetico": True},
                    "avatar": {"archivo": str(avatar_mov), "posicion": "esquina_sup_izq", "escala": 0.25},
                }
            )
            plan = compositor.construir_plan_composicion(
                video_manim=video_manim,
                salida=salida,
                calidad=CALIDADES["final"],
                ffmpeg="ffmpeg",
                broll=g.broll,
                avatar=g.avatar,
                ass=ass,
            )
            self.assertIn("-filter_complex", plan.comando)
            self.assertIn("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1", plan.filtro_complejo)
            self.assertIn("overlay=0:0:shortest=1", plan.filtro_complejo)
            self.assertIn("ass=subtitulos.ass", plan.filtro_complejo)
