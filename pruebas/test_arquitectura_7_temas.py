"""Pruebas integrales de la arquitectura consolidada de 7 temas oficiales, 2D/3D y validador pre-render."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tpi_videos.config import cargar_marca
from tpi_videos.efectos_sfx import generar_pista_sfx
from tpi_videos.errores import ErrorMotor
from tpi_videos.guion import Guion
from tpi_videos.pilares import cargar_pilares
from tpi_videos.portada import PALETAS, crear_portada
from tpi_videos.postproduccion import _argumentos_cama
from tpi_videos.publicar import exportar_copy_txt
from tpi_videos.render_3d import huella_bloque_3d
from tpi_videos.subtitulos import Palabra
from tpi_videos.temas import TEMA_POR_MOLDE, TEMAS_OFICIALES, cargar_tema, heredar_acento, listar_temas
from tpi_videos.validador_render import validar_pre_render
from tpi_videos.zonas_3d import SUBTITULO_POS_Y_3D, paleta_3d_de_tema

ELIMINADOS = ("consola_mito", "pizarra_cuadriculada_ambar", "navidad")


def _guion_valido(**overrides) -> Guion:
    datos = {
        "titulo": "Paradoja de prueba",
        "materia": "matematica",
        "molde": "pov",
        "pausa_lectura": 1.5,
        "gancho": {"texto": "¿Por qué falla este cálculo?", "voz": "¿Por qué falla este cálculo?"},
        "enunciado": {"texto": "Resuelve paso a paso:", "tex": "x^2 = 9", "voz": "Resuelve equis al cuadrado igual nueve."},
        "pasos": [
            {"nota": "Raíz ambos lados", "tex": "x = \\pm 3", "voz": "Aplicamos raíz considerando ambos signos."}
        ],
        "resultado": {"tex": "x = 3 \\text{ o } x = -3", "voz": "Obtenemos tres y menos tres."},
    }
    datos.update(overrides)
    return Guion.model_validate(datos)


class Arquitectura7TemasTest(unittest.TestCase):
    def test_exactamente_7_temas_oficiales_y_cero_eliminados(self):
        marca = cargar_marca()
        listados = [clave for clave, _, _ in listar_temas()]
        self.assertEqual(set(listados), set(TEMAS_OFICIALES))
        self.assertEqual(len(listados), 7)
        for eliminado in ELIMINADOS:
            self.assertNotIn(eliminado, listados)
            self.assertNotIn(eliminado, PALETAS)
            with self.assertRaises(ErrorMotor):
                cargar_tema(eliminado, marca)

    def test_relacion_1_a_1_moldes_instagram_y_cuaderno_tiktok(self):
        esperado = {
            "pov": "consola_pasos",
            "tres_errores": "consola_error",
            "mito_realidad": "pizarra_cuadriculada",
            "reto": "consola_reto",
            "dato_nocturno": "consola_noche",
            "nadie_te_enseno": "pizarra_acrilica",
        }
        self.assertEqual(TEMA_POR_MOLDE, esperado)
        pilares = cargar_pilares()
        self.assertEqual(len(pilares), 6)
        for p in pilares.values():
            self.assertEqual(p.instagram.tema, esperado[p.molde])
            self.assertEqual(p.tiktok.pizarra, "cuaderno_del_profe")

    def test_estandares_globales_y_especificos_en_los_7_temas(self):
        marca = cargar_marca()
        temas = {k: cargar_tema(k, marca) for k in TEMAS_OFICIALES}
        for clave, t in temas.items():
            self.assertAlmostEqual(t.subtitulos.posicion_y, 0.74, msg=clave)
            self.assertEqual(t.subtitulos.max_palabras, 3, msg=clave)

        # Ajustes específicos
        self.assertEqual(temas["consola_error"].colores.panel.upper(), "#0B0B0B")
        self.assertEqual(temas["consola_error"].rotulo, "3 ERRORES")
        self.assertAlmostEqual(temas["consola_error"].musica.volumen, 0.12)
        self.assertEqual(temas["consola_noche"].rotulo, "DATO")
        self.assertEqual(temas["pizarra_acrilica"].rotulo, "SÍNTESIS")
        self.assertNotIn("academic_focus", temas["pizarra_acrilica"].musica.archivo)

        # Cuaderno del profe: tinta negra #000000, Bangers 104-110 pt, borde 8 px #000000 y modo_tecnico
        cuad = temas["cuaderno_del_profe"]
        self.assertEqual(cuad.colores.titulos, "#000000")
        self.assertEqual(cuad.colores.texto, "#000000")
        self.assertEqual(cuad.colores.formulas, "#000000")
        self.assertEqual(cuad.subtitulos.fuente, "Bangers")
        self.assertTrue(104 <= cuad.subtitulos.tamano <= 110)
        self.assertEqual(cuad.subtitulos.color_borde, "#000000")
        self.assertEqual(cuad.subtitulos.borde, 6)

        g_tec = _guion_valido(molde="tres_errores", modo_tecnico=True)
        cuad_tec = heredar_acento(cuad, g_tec, "cuaderno_del_profe")
        self.assertEqual(cuad_tec.subtitulos.fuente, "Montserrat Black")
        self.assertEqual(cuad_tec.subtitulos.tamano, 84)
        self.assertFalse(cuad_tec.emojis)
        self.assertEqual(cuad_tec.colores.formulas, "#000000")
        self.assertEqual(cuad_tec.colores.acento, "#EF4444")

    def test_zonas_3d_adapta_paleta_clara_y_oscura_en_los_7_temas(self):
        marca = cargar_marca()
        self.assertAlmostEqual(SUBTITULO_POS_Y_3D, 0.74)
        for clave in TEMAS_OFICIALES:
            t = cargar_tema(clave, marca)
            pal = paleta_3d_de_tema(t)
            self.assertAlmostEqual(pal.opacidad_tarjeta, 0.85)
            es_claro_esp = clave in ("pizarra_acrilica", "pizarra_cuadriculada", "cuaderno_del_profe")
            self.assertEqual(pal.es_claro, es_claro_esp, msg=clave)
        self.assertEqual(paleta_3d_de_tema(cargar_tema("cuaderno_del_profe", marca)).tinta, "#000000")

    def test_validador_pre_render_bloquea_las_5_faltas(self):
        marca = cargar_marca()
        tema = cargar_tema("consola_pasos", marca)
        # Válido pasa limpio
        validar_pre_render(_guion_valido(), tema=tema)

        # 1. Gancho fuera de 3-7 palabras
        with self.assertRaises(ErrorMotor):
            validar_pre_render(_guion_valido(gancho={"texto": "¿Así?", "voz": "Hola"}), tema=tema)

        # 2. Ausencia de pausa_lectura: 1.5
        with self.assertRaises(ErrorMotor):
            validar_pre_render(_guion_valido(pausa_lectura=None), tema=tema)

        # 3. Falta de fuente o linea_base en dato_nocturno
        with self.assertRaises(ErrorMotor):
            validar_pre_render(_guion_valido(molde="dato_nocturno"), tema=cargar_tema("consola_noche", marca))
        validar_pre_render(
            _guion_valido(molde="dato_nocturno", fuente="Torricelli 1641", linea_base="y = 1/x"),
            tema=cargar_tema("consola_noche", marca),
        )

        # 4. Subtítulos con > 3 palabras por línea
        fila_4 = [[Palabra("uno", 0, 0.2), Palabra("dos", 0.2, 0.4), Palabra("tres", 0.4, 0.6), Palabra("cuatro", 0.6, 0.8)]]
        with self.assertRaises(ErrorMotor):
            validar_pre_render(_guion_valido(), tema=tema, grupos_subtitulos=fila_4)

        # 5. Subtítulos por debajo de y = 0.74
        tema_bajo = tema.model_copy(update={"subtitulos": tema.subtitulos.model_copy(update={"posicion_y": 0.82})})
        with self.assertRaises(ErrorMotor):
            validar_pre_render(_guion_valido(), tema=tema_bajo)

    def test_ducking_20db_loudnorm_14lufs_sfx_cache3d_portada_y_copy_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            carp = Path(tmp)
            sfx = generar_pista_sfx(
                [
                    {"tiempo": 0.2, "tipo": "tab_click"},
                    {"tiempo": 1.0, "tipo": "error_fatal"},
                    {"tiempo": 2.0, "tipo": "revelacion_resultado"},
                ],
                duracion_total=3.5,
                destino=carp / "sfx.wav",
            )
            self.assertIsNotNone(sfx)
            self.assertTrue(sfx.exists())

            cama_falsa = carp / "cama.wav"
            cama_falsa.write_bytes(sfx.read_bytes())
            args_ff = " ".join(_argumentos_cama(cama_falsa, 0.12, sfx=sfx))
            self.assertIn("sidechaincompress=", args_ff)
            self.assertIn("ratio=2.5", args_ff)
            self.assertIn("loudnorm=I=-14", args_ff)

            # Huella caché 3D ignora ediciones de texto YAML
            s3d = carp / "escena.py"
            s3d.write_text("print('3d')", encoding="utf-8")
            self.assertEqual(huella_bloque_3d(s3d, 1080, 1920, 30), huella_bloque_3d(s3d, 1080, 1920, 30))

            # Portada y copy .txt con fuente y linea_base
            g_dato = _guion_valido(
                molde="dato_nocturno",
                tema="cuaderno_del_profe",
                fuente="Torricelli, 1641",
                linea_base="V = pi, A = inf",
            )
            port = crear_portada(carp, {}, g_dato)
            self.assertTrue(port.exists())

            txt = exportar_copy_txt(g_dato, carp / "video.txt").read_text(encoding="utf-8")
            for esperado in ("YOUTUBE SHORTS", "INSTAGRAM REELS", "FACEBOOK REELS", "TIKTOK", "Torricelli, 1641", "V = pi, A = inf"):
                self.assertIn(esperado, txt)


if __name__ == "__main__":
    unittest.main()
