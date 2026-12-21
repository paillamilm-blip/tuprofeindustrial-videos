"""Pruebas de regresión de la Fase 3: física 2D con Pymunk y backend 3D Blender headless."""

import ast
import unittest
from pathlib import Path
from unittest.mock import patch

from tpi_videos import dibujos, render_3d
from tpi_videos.config import cargar_marca
from tpi_videos.entorno import latex_disponible, raiz_proyecto
from tpi_videos.errores import ErrorMotor
from tpi_videos.fisica import simular_fisica
from tpi_videos.guion import Guion, a_yaml
from tpi_videos.temas import cargar_tema

LATEX = all(latex_disponible())


def _datos_fisica() -> dict:
    return {
        "titulo": "Plano inclinado con fricción",
        "materia": "fisica",
        "red": "tiktok",
        "perfil_duracion": "corto",
        "tema": "consola_pasos",
        "gancho": {
            "texto": "¿Cuándo desliza el bloque?",
            "voz": "Observa cómo cae y rebota el bloque en tiempo real.",
            "visual": {
                "tipo": "simulacion_fisica",
                "params": {
                    "fps": 30,
                    "duracion": 1.5,
                    "gravedad": [0.0, -9.81],
                    "planos": [{"p1": [-2.5, -1.0], "p2": [2.5, -1.0], "friccion": 0.4, "restitucion": 0.6}],
                    "cuerpos": [
                        {
                            "nombre": "bloque",
                            "forma": "caja",
                            "masa": 1.0,
                            "posicion": [0.0, 1.5],
                            "ancho": 0.6,
                            "alto": 0.4,
                            "restitucion": 0.6,
                        }
                    ],
                },
            },
        },
        "enunciado": {"texto": "Calcula la fuerza normal.", "voz": "Calcula la fuerza normal."},
        "pasos": [
            {
                "nota": "Paso 1",
                "tex": r"N = mg\cos\theta",
                "voz": "Descomponemos el peso en el eje perpendicular.",
                "visual": {"tipo": "simulacion_fisica", "params": {"duracion": 1.0, "cuerpos": [{"nombre": "b"}]}},
            }
        ],
        "resultado": {"tex": r"N = mg\cos\theta", "texto": "Fuerza normal.", "voz": "Esa es la fuerza normal."},
        "cierre": {"texto": "Guárdalo", "voz": "Guárdalo para física."},
    }


class Fase3MotoresTest(unittest.TestCase):
    def test_pymunk_caida_rebote_y_plano_inclinado(self):
        sim = simular_fisica(
            {
                "fps": 30,
                "duracion": 1.2,
                "gravedad": [0.0, -9.81],
                "planos": [{"p1": [-3.0, -1.2], "p2": [3.0, -0.4], "friccion": 0.2, "restitucion": 0.7}],
                "cuerpos": [
                    {
                        "nombre": "esfera",
                        "forma": "circulo",
                        "masa": 1.5,
                        "posicion": [0.8, 1.4],
                        "radio": 0.3,
                        "restitucion": 0.7,
                        "friccion": 0.2,
                    }
                ],
            }
        )
        self.assertEqual(sim.fps, 30)
        self.assertEqual(len(sim.cuadros), 36)
        x0, y0, a0 = sim.pose_en(0.0, "esfera")
        x1, y1, a1 = sim.pose_en(1.0, "esfera")
        self.assertAlmostEqual(y0, 1.4, places=3)
        self.assertLess(y1, y0)
        # En plano inclinado hacia la izquierda (p2 más alto que p1), la esfera rueda hacia x < x0
        self.assertLess(x1, x0)
        self.assertNotEqual(a1, a0)

    def test_pymunk_vuelco_rotacional(self):
        sim = simular_fisica(
            {
                "fps": 30,
                "duracion": 1.0,
                "gravedad": [0.0, -9.81],
                "planos": [{"p1": [-2.0, -1.0], "p2": [2.0, -1.0], "friccion": 0.6}],
                "cuerpos": [
                    {
                        "nombre": "caja",
                        "forma": "caja",
                        "masa": 2.0,
                        "posicion": [0.0, 0.2],
                        "ancho": 0.4,
                        "alto": 0.8,
                        "velocidad_angular": -3.5,
                    }
                ],
            }
        )
        _, _, a0 = sim.pose_en(0.0, "caja")
        _, _, a1 = sim.pose_en(1.0, "caja")
        self.assertLess(a1, a0)

    @unittest.skipUnless(LATEX, "LaTeX no está instalado")
    def test_registro_simulacion_fisica_construye_dibujo_vivo(self):
        self.assertIn("simulacion_fisica", dibujos.REGISTRO_DIBUJOS)
        marca = cargar_marca()
        tema = cargar_tema("consola_pasos", marca)
        g = Guion.model_validate(_datos_fisica())
        dib = dibujos._dibujar_visual(g.gancho.visual, tema.colores, 6.8, 5.2, tema.colores.fondo)
        self.assertIn("bloque", dib.partes)
        self.assertIsNotNone(dib.vivo)
        self.assertTrue(dib.fisico)
        dib.vivo(0.5)

    def test_blender_faltante_lanza_error_claro_y_mock_render_funciona(self):
        with patch.object(render_3d, "detectar_blender", return_value=None):
            with self.assertRaises(ErrorMotor) as ctx:
                render_3d.exigir_blender()
            self.assertIn("blender", str(ctx.exception).lower())

        fake_bin = Path("/usr/local/bin/blender")
        cmd = render_3d.construir_comando_blender(
            fake_bin,
            Path("assets/3d/tuerca_hexagonal_3d.py"),
            Path("/tmp/salida_3d.mp4"),
            ancho=1080,
            alto=1920,
            fps=30,
        )
        self.assertIn("--background", cmd)
        self.assertIn("--render-anim", cmd)
        self.assertIn("1080", cmd)
        self.assertIn("1920", cmd)
        self.assertIn("30", cmd)

        with (
            patch.object(render_3d, "detectar_blender", return_value=fake_bin),
            patch("tpi_videos.render_3d.subprocess.run") as mock_run,
        ):
            mock_run.return_value.returncode = 0
            res = render_3d.renderizar_blender("tuerca_hexagonal_3d.py", Path("/tmp/out_test_3d.mp4"))
            self.assertEqual(res.motor, "blender")
            mock_run.assert_called_once()

    def test_guion_motor_blender_y_script_3d_valido(self):
        datos = _datos_fisica()
        datos["motor"] = "blender"
        datos["escena_3d"] = "tuerca_hexagonal_3d.py"
        g = Guion.model_validate(datos)
        self.assertEqual(g.motor, "blender")
        texto_yaml = a_yaml(g.model_dump(exclude_none=True))
        self.assertIn("motor: blender", texto_yaml)
        self.assertIn("escena_3d: 'tuerca_hexagonal_3d.py'", texto_yaml)

        script = raiz_proyecto() / "assets" / "3d" / "tuerca_hexagonal_3d.py"
        self.assertTrue(script.exists())
        ast.parse(script.read_text(encoding="utf-8"))
