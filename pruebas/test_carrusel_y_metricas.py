import json
import tempfile
import unittest
from pathlib import Path

from tpi_videos import cli, metricas, publicar


class CarruselYMetricasTest(unittest.TestCase):
    def test_bitacora_metricas_registra_lee_y_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "bitacora.csv"
            r1 = metricas.RegistroMetrica(
                pareja="P3",
                tema="Caída libre",
                duracion_real=25.0,
                gancho="mito",
                retencion_inicial=72.5,
                skip_rate=27.5,
                tiempo_promedio=19.2,
                completado=64.0,
                guardados=48,
                compartidos=19,
            )
            r2 = metricas.RegistroMetrica(
                pareja="P6",
                tema="32 por 11",
                duracion_real=52.6,
                gancho="atajo",
                retencion_inicial=68.5,
                skip_rate=31.5,
                tiempo_promedio=34.0,
                completado=52.0,
                guardados=92,
                compartidos=31,
            )
            metricas.registrar_metrica(r1, csv_path)
            metricas.registrar_metrica(r2, csv_path)

            leidos = metricas.leer_metricas(csv_path)
            self.assertEqual(len(leidos), 2)
            self.assertEqual(leidos[0].pareja, "P3")
            self.assertEqual(leidos[1].guardados, 92)

            json_par = json.loads(csv_path.with_suffix(".json").read_text(encoding="utf-8"))
            self.assertEqual(len(json_par), 2)

            resumen = metricas.resumen_metricas(csv_path)
            self.assertEqual(resumen["total"], 2)
            self.assertEqual(resumen["total_guardados"], 140)
            self.assertEqual(resumen["total_compartidos"], 50)
            self.assertAlmostEqual(resumen["promedio_retencion_inicial"], 70.5)

    def test_cli_metricas_y_carrusel_parser(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "m.csv"
            rc = cli.main(
                [
                    "metricas",
                    "--pareja",
                    "P4",
                    "--tema",
                    "Cateto",
                    "--duracion",
                    "29.6",
                    "--gancho",
                    "reto",
                    "--retencion",
                    "75",
                    "--skip-rate",
                    "25",
                    "--tiempo-promedio",
                    "22",
                    "--completado",
                    "70",
                    "--guardados",
                    "40",
                    "--compartidos",
                    "12",
                    "--archivo",
                    str(csv_path),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertEqual(len(metricas.leer_metricas(csv_path)), 1)
            self.assertEqual(cli.main(["metricas", "--resumen", "--archivo", str(csv_path)]), 0)

    def test_crear_kit_con_carrusel_opcional(self):
        raiz = Path(__file__).resolve().parent.parent
        carpeta = raiz / "salida" / "pareja3-tiktok-carrera-ab"
        if not (carpeta / "linea_de_tiempo.json").exists():
            self.skipTest("Requiere salida/pareja3-tiktok-carrera-ab")
        kit = publicar.crear_kit(carpeta, con_ia=False, con_carrusel=True)
        self.assertEqual(len(kit.carrusel), 9)
        self.assertIsNotNone(kit.hoja_carrusel)
        self.assertTrue(kit.hoja_carrusel.exists())
        self.assertIsNotNone(kit.formulario_pdf)
        self.assertTrue(kit.formulario_pdf.exists())


if __name__ == "__main__":
    unittest.main()
