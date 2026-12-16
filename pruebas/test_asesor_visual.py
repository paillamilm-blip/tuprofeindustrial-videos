"""Pruebas del Asesor Visual IA (diagnóstico narrativo, mutación de gráficas y medición espacial 9:16)."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tpi_videos.asesor_visual import (
    DecisionEscenaIA,
    VisualSugeridoIA,
    aplicar_decisiones,
    aplicar_decisiones_en_dict,
    asesorar_guion,
    depurar_visuales_por_relato,
    medir_ocupacion_cuadro,
)


class AsesorVisualTest(unittest.TestCase):
    def test_detecta_grafico_forzado_en_gancho_y_pasos_algebraicos_y_cambia_comparacion(self):
        guion = {
            "titulo": "Mito de raíces",
            "materia": "matematica",
            "nivel": "Cálculo 1",
            "gancho": {
                "texto": "¿Cuidado con esta igualdad?",
                "tex": r"\sqrt{x^2} = x",
                "voz": "Si simplificas raíz de equis cuadrado como equis, caes en una trampa clásica.",
                "visual": {"tipo": "grafico_funcion", "funcion": "abs(x)", "rango": [-4.0, 4.0]},
            },
            "enunciado": {
                "texto": "Evalúa √(x²) cuando x = -3.",
                "voz": "Probemos cuando equis vale menos tres.",
            },
            "pasos": [
                {
                    "nota": "El mito",
                    "tex": r"\sqrt{x^2} = x",
                    "voz": "El mito dice que raíz y cuadrado se tachan directo.",
                    "error": True,
                    "visual": {"tipo": "grafico_funcion", "funcion": "abs(x)", "rango": [-4.0, 4.0]},
                },
                {
                    "nota": "La identidad exacta",
                    "tex": r"\sqrt{x^2} = |x|",
                    "voz": "La identidad es valor absoluto, formando una uve en el eje.",
                    "visual": {"tipo": "grafico_funcion", "funcion": "abs(x)", "rango": [-4.0, 4.0]},
                },
                {
                    "nota": "Compara con (√x)²",
                    "tex": r"(\sqrt{x})^2 = x \quad \text{solo si } x \ge 0",
                    "voz": "Distinto es tener el cuadrado afuera: solo vale para equis mayor o igual que cero.",
                    "visual": {"tipo": "grafico_funcion", "funcion": "abs(x)", "rango": [-4.0, 4.0]},
                },
            ],
            "resultado": {"tex": r"\sqrt{x^2} = |x|", "voz": "Siempre usa valor absoluto."},
        }
        decs = depurar_visuales_por_relato(guion)
        por_escena = {d.escena: d for d in decs}

        self.assertEqual(por_escena["gancho"].accion, "quitar_visual")
        self.assertEqual(por_escena["enunciado"].accion, "pasar_a_tex")
        self.assertEqual(por_escena["paso 1"].accion, "quitar_visual")
        self.assertNotIn("paso 2", por_escena)  # aquí la voz SÍ nombra la uve/eje -> se mantiene
        self.assertEqual(por_escena["paso 3"].accion, "cambiar_visual")
        self.assertEqual(por_escena["paso 3"].visual.funcion, "sqrt(x)**2")
        self.assertEqual(por_escena["paso 3"].visual.rango, [-4.0, 4.0])
        self.assertEqual(por_escena["paso 3"].visual.movimiento, "area")
        self.assertEqual(por_escena["paso 3"].visual.desde, 0.0)
        self.assertEqual(por_escena["paso 3"].visual.hasta, 4.0)
        self.assertEqual(por_escena["paso 3"].visual.enfocar, [0.0, 0.0])

        cambios = aplicar_decisiones_en_dict(guion, decs)
        self.assertGreaterEqual(cambios, 3)
        self.assertNotIn("visual", guion["gancho"])
        self.assertNotIn("visual", guion["pasos"][0])
        self.assertEqual(guion["pasos"][1]["visual"]["funcion"], "abs(x)")
        self.assertEqual(guion["pasos"][2]["visual"]["funcion"], "sqrt(x)**2")
        self.assertEqual(guion["pasos"][2]["visual"]["rango"], [-4.0, 4.0])
        self.assertEqual(guion["pasos"][2]["visual"]["movimiento"], "area")
        self.assertEqual(guion["pasos"][2]["visual"]["enfocar"], [0.0, 0.0])

    def test_medir_ocupacion_detecta_contenido_comprimido_arriba(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Cuadro 1080x1920 con fondo oscuro y texto solo en la franja superior (y=300..520)
            arr_mal = np.full((1920, 1080, 3), 18, dtype=np.uint8)
            arr_mal[310:500, 180:900] = 240
            p_mal = Path(tmp) / "comprimido.jpg"
            Image.fromarray(arr_mal).save(p_mal)

            m_mal = medir_ocupacion_cuadro(p_mal)
            self.assertTrue(m_mal.desaprovechado, m_mal)
            self.assertGreater(m_mal.vacio_inferior, 0.56)

            # Cuadro bien distribuido verticalmente en el centro de la escena (y=650..1150)
            arr_bien = np.full((1920, 1080, 3), 18, dtype=np.uint8)
            arr_bien[650:1150, 180:900] = 240
            p_bien = Path(tmp) / "centrado.jpg"
            Image.fromarray(arr_bien).save(p_bien)

            m_bien = medir_ocupacion_cuadro(p_bien)
            self.assertFalse(m_bien.desaprovechado, m_bien)

    def test_aplicar_decisiones_escribe_yaml_validado(self):
        yaml_inicial = """titulo: Prueba asesor
materia: matematica
nivel: "Cálculo 1"
gancho:
  texto: "¿Cuidado?"
  tex: 'x^2 = 9'
  voz: "Cuidado al despejar esta ecuación."
  visual:
    tipo: grafico_funcion
    funcion: "x**2 - 9"
    eje_x: "x"
    eje_y: "f(x)"
    rango: [-4.0, 4.0]
enunciado:
  texto: "Resuelve la ecuación:"
  tex: 'x^2 = 9'
  voz: "Resuelve equis al cuadrado igual nueve."
pasos:
  - nota: "Dos raíces"
    tex: 'x = \\pm 3'
    voz: "Existen dos soluciones reales: más tres y menos tres."
resultado:
  tex: 'x = \\pm 3'
  voz: "Más o menos tres."
"""
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "prueba.yaml"
            ruta.write_text(yaml_inicial, encoding="utf-8")
            res = asesorar_guion(ruta, usar_ia=False)
            self.assertTrue(any(d.escena == "gancho" and d.accion == "quitar_visual" for d in res.decisiones))
            n = aplicar_decisiones(ruta, res.decisiones)
            self.assertEqual(n, 1)
            res2 = asesorar_guion(ruta, usar_ia=False)
            self.assertEqual(res2.decisiones, [])

    def test_dominio_real_preservado_en_sqrt_al_cuadrado(self):
        from tpi_videos.visuales import analizar_funcion

        f = analizar_funcion("sqrt(x)**2", rango=[-4.0, 4.0])
        self.assertIsNone(f.y(-2.0))
        self.assertIsNone(f.y(-0.1))
        self.assertAlmostEqual(f.y(0.0), 0.0)
        self.assertAlmostEqual(f.y(3.0), 3.0)

    def test_repara_neq_roto_y_quita_barras_relleno_en_las_6_familias(self):
        guion = {
            "titulo": "3 errores de álgebra",
            "materia": "matematica",
            "molde": "tres_errores",
            "gancho": {
                "texto": "3 errores clásicos",
                "voz": "Evita estos tres errores.",
                "visual": {"tipo": "barras", "categorias": ["Binomio 1", "Fracción 2", "Signo 3"]},
            },
            "enunciado": {"texto": "Corrige cada error.", "voz": "Revisa cada regla."},
            "pasos": [
                {
                    "nota": "1. Binomio",
                    "tex": "(a + b)^2 eq a^2 + b^2",
                    "voz": "Falta el doble producto.",
                    "error": True,
                    "visual": {"tipo": "barras", "categorias": ["Error 1", "Falta2ab 2"]},
                },
                {
                    "nota": "2. Correcto",
                    "tex": "(a + b)^2 = a^2 + 2ab + b^2",
                    "voz": "Así queda correcto.",
                    "visual": {"tipo": "barras", "categorias": ["Binomio 1", "Correcto 2"]},
                },
            ],
            "resultado": {"tex": "a^2 + 2ab + b^2", "voz": "Listo."},
        }
        decs = depurar_visuales_por_relato(guion)
        aplicar_decisiones_en_dict(guion, decs)
        self.assertNotIn("visual", guion["gancho"])
        self.assertNotIn("visual", guion["pasos"][0])
        self.assertNotIn("visual", guion["pasos"][1])
        self.assertIn(r"\neq", guion["pasos"][0]["tex"])

    def test_sinergia_fisica_derivada_y_preserva_campos_existentes(self):
        guion = {
            "titulo": "Plano inclinado y derivada",
            "materia": "fisica",
            "gancho": {"texto": "Física real", "voz": "Analicemos el movimiento."},
            "enunciado": {"texto": "Calcula:", "tex": "a = g\\sin\\theta", "voz": "Calcula la aceleración."},
            "pasos": [
                {
                    "nota": "1. Descompone el peso",
                    "tex": "P_x = m g \\operatorname{sen}(30^\\circ)",
                    "voz": "Descomponemos el peso en sus componentes con seno y coseno.",
                    "visual": {
                        "tipo": "diagrama_fuerzas",
                        "cuerpo": "bloque",
                        "vectores": ["P", "N"],
                        "angulo": 30,
                    },
                },
                {
                    "nota": "2. Pendiente de velocidad",
                    "tex": "v(t) = 4.9 t",
                    "voz": "La derivada nos da la pendiente instantánea en cada punto.",
                    "visual": {
                        "tipo": "grafico_funcion",
                        "funcion": "2.45*x**2",
                        "eje_x": "t (s)",
                        "eje_y": "x (m)",
                        "rango": [0.0, 4.0],
                    },
                },
            ],
            "resultado": {"tex": "a = 4{,}9\\ \\text{m/s}^2", "voz": "Cuatro coma nueve."},
        }
        decs = depurar_visuales_por_relato(guion)
        aplicar_decisiones_en_dict(guion, decs)
        self.assertTrue(guion["pasos"][0]["visual"]["descomponer"])
        self.assertEqual(guion["pasos"][0]["visual"]["angulo"], 30)
        self.assertEqual(guion["pasos"][0]["visual"]["cuerpo"], "bloque")
        self.assertEqual(guion["pasos"][1]["visual"]["movimiento"], "tangente")
        self.assertEqual(guion["pasos"][1]["visual"]["anotar"], ["pendiente"])

    def test_extraer_cuadros_por_escena_devuelve_escenas_reales_si_existe_render(self):
        from tpi_videos.asesor_visual import extraer_cuadros_por_escena

        carpeta = Path(__file__).resolve().parents[1] / "salida" / "mar15-1230-ig-raiz-valor-absoluto"
        if (carpeta / "linea_de_tiempo.json").exists() and (carpeta / f"{carpeta.name}.mp4").exists():
            cuadros = extraer_cuadros_por_escena(carpeta)
            self.assertGreaterEqual(len(cuadros), 4)
            etiquetas = [et for et, _ in cuadros]
            self.assertTrue(any(e.startswith("paso 1") for e in etiquetas))

    def test_tachas_de_cancelacion_separa_raiz_y_cuadrado_y_soporta_cancelar_en_guion(self):
        from types import SimpleNamespace

        from tpi_videos import componentes as c
        from tpi_videos.escena import _color_cancelacion, _tachas_de_cancelacion
        from tpi_videos.guion import Guion

        eq_raiz = c.ecuacion(r"\sqrt{x^2} = x", 84, "#FFFFFF")
        grupos_raiz = _tachas_de_cancelacion(eq_raiz, "#A855F7")
        self.assertEqual([k for k, _ in grupos_raiz], ["raíz", "cuadrado"])

        eq_frac = c.ecuacion(r"\frac{3x^2}{2x^2} = \frac{3}{2}", 84, "#FFFFFF", aislar=["x^2"])
        grupos_frac = _tachas_de_cancelacion(eq_frac, "#38BDF8", cancelar=["x^2"])
        self.assertEqual(len(grupos_frac), 1)
        self.assertGreaterEqual(len(grupos_frac[0][1]), 2)

        # Si acento == error, usa ámbar para no confundir '/' de cancelación con '✗' de error
        self.assertEqual(_color_cancelacion(SimpleNamespace(acento="#EF4444", error="#EF4444")), "#F59E0B")
        self.assertEqual(_color_cancelacion(SimpleNamespace(acento="#38BDF8", error="#EF4444")), "#38BDF8")

        g = Guion.model_validate(
            {
                "titulo": "Simplificación",
                "materia": "matematica",
                "gancho": {"texto": "Atajo", "tex": r"\frac{3x^2}{2x^2}", "cancelar": ["x^2"], "voz": "Simplifica."},
                "enunciado": {"texto": "Calcula:", "tex": r"\frac{3x^2}{2x^2}", "voz": "Calcula."},
                "pasos": [
                    {
                        "nota": "Simplifica",
                        "tex": r"\frac{3x^2}{2x^2} = \frac{3}{2}",
                        "cancelar": ["x^2"],
                        "voz": "Simplificas equis cuadrado.",
                    }
                ],
                "resultado": {"tex": r"\frac{3}{2}", "voz": "Tres medios."},
            }
        )
        self.assertEqual(g.gancho.cancelar, ["x^2"])
        self.assertEqual(g.pasos[0].cancelar, ["x^2"])


if __name__ == "__main__":
    unittest.main()
