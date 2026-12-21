"""Pruebas de las 3 innovaciones: Test A/B de ganchos, Director de Escena y puente métricas."""

import json
import tempfile
import unittest
from pathlib import Path

from tpi_videos import cli, director_escena, gancho_ab, metricas, redactor
from tpi_videos.render import CALIDADES


class InnovacionesTest(unittest.TestCase):
    def test_gancho_ab_plan_y_tiempo_corte(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp)
            (carpeta / "linea_de_tiempo.json").write_text(
                json.dumps({"bloques": [{"tipo": "gancho", "inicio": 0.0, "fin": 2.85}]}),
                encoding="utf-8",
            )
            self.assertAlmostEqual(gancho_ab.tiempo_corte_gancho(carpeta), 2.85)

            base = carpeta / "base.mp4"
            clip_b = carpeta / "broll.png"
            base.write_bytes(b"a")
            clip_b.write_bytes(b"b")
            cmd = gancho_ab.construir_plan_ab(
                video_base=base,
                clip_gancho_b=clip_b,
                t_corte=2.85,
                salida_b=carpeta / "out_b.mp4",
                calidad=CALIDADES["final"],
                ffmpeg="ffmpeg",
                broll_mudo=True,
            )
            self.assertIn("-filter_complex", cmd)
            joined = " ".join(cmd)
            self.assertIn("trim=duration=2.850", joined)
            self.assertIn("trim=start=2.850", joined)

        parser = cli.construir_parser()
        args = parser.parse_args(["ab-gancho", "guiones/ejemplo.yaml", "--angulo", "contraste"])
        self.assertEqual(args.angulo, "contraste")

    def test_director_escena_enriquece_derivada_determinante_y_fisica(self):
        d_deriv = director_escena.enriquecer_escena_dinamica(
            {
                "titulo": "Derivada y recta tangente",
                "materia": "matematica",
                "gancho": {"texto": "Pendiente", "voz": "Mira la pendiente"},
                "pasos": [{"nota": "1", "voz": "La derivada f'(x) cambia."}],
            }
        )
        self.assertEqual(d_deriv["pasos"][0]["visual"]["modulo"], "velocimetro_derivada")
        self.assertEqual(d_deriv["arranque"], "accion_inmediata")

        d_det = director_escena.enriquecer_escena_dinamica(
            {
                "titulo": "Determinante de matriz 2x2",
                "materia": "matematica",
                "gancho": {"texto": "Área", "voz": "Colapsa la cuadrícula"},
                "pasos": [{"nota": "1", "voz": "Determinante cero."}],
            }
        )
        self.assertEqual(d_det["pasos"][0]["visual"]["modulo"], "determinante_cuadricula")

        d_fis = director_escena.enriquecer_escena_dinamica(
            {
                "titulo": "Bloque en plano inclinado con fricción",
                "materia": "fisica",
                "gancho": {"texto": "Plano inclinado", "voz": "Cae con fricción"},
                "pasos": [{"nota": "1", "voz": "Desliza el bloque."}],
            }
        )
        self.assertEqual(d_fis["pasos"][0]["visual"]["tipo"], "simulacion_fisica")
        self.assertIn("DIRECTOR DE ESCENA HÍBRIDO", redactor._sistema())

    def test_importar_metricas_desde_json_puente_web(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            ruta_json = tmp_dir / "grilla_export.json"
            ruta_csv = tmp_dir / "bitacora.csv"
            ruta_json.write_text(
                json.dumps(
                    [
                        {
                            "pareja": "P1",
                            "tema": "Integral 1/x²",
                            "gancho": "golpe_tachado",
                            "retencion_inicial": 78.5,
                            "skip_rate": 21.5,
                            "guardados": 42,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            n = metricas.importar_metricas_desde_json(ruta_json, ruta_bitacora=ruta_csv)
            self.assertEqual(n, 1)
            leidas = metricas.leer_metricas(ruta_csv)
            self.assertEqual(len(leidas), 1)
            self.assertEqual(leidas[0].gancho, "golpe_tachado")
            self.assertEqual(leidas[0].retencion_inicial, 78.5)

    def test_degradado_exterior_pareado_y_resaltar_cambio(self):
        from tpi_videos.config import cargar_marca
        from tpi_videos.guion import Guion
        from tpi_videos.temas import cargar_tema, heredar_acento

        base = cargar_tema("cuaderno_del_profe", cargar_marca())
        g = Guion.model_validate(
            {
                "titulo": "Reto",
                "materia": "matematica",
                "red": "tiktok",
                "molde": "reto",
                "tema": "cuaderno_del_profe",
                "portada": {"estilo": "verde", "badge": "B", "titular": "T", "pregunta": "P", "pie": "Pie"},
                "gancho": {"texto": "G", "voz": "Gancho corto de prueba"},
                "enunciado": {"texto": "E", "voz": "Enunciado corto de prueba"},
                "pasos": [{"nota": "1", "tex": "x = 2", "voz": "Paso uno"}],
                "resultado": {"tex": "x = 2", "texto": "R", "voz": "Resultado"},
            }
        )
        t_verde = heredar_acento(base, g, "cuaderno_del_profe")
        self.assertEqual(t_verde.fondo.degradado, ["#0B3B24", "#041F12"])
        self.assertEqual(t_verde.colores.acento, "#15803D")

        d = director_escena.enriquecer_escena_dinamica({"pasos": [{"tex": "x + 1 = 3"}]})
        self.assertTrue(d["pasos"][0]["resaltar_cambio"])
