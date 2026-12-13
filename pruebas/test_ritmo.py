"""El ritmo de lectura: cuánto necesita durar un guion para que sus fórmulas se puedan leer.

La voz manda en el render (manim-voiceover espera el audio), así que una fórmula dicha rápido vive
menos de dos segundos quieta. Estas pruebas fijan el modelo que estima ese tiempo y el piso que lo
garantiza, porque el panel lo muestra como valor elegible con su «cambiar».
"""

import unittest

from tpi_videos.guion import Guion
from tpi_videos.revision import espera_de_lectura, necesita_segundos, piso_adaptativo, revisar, segundos_a_esperar


def _guion(pasos, resultado_voz="Las dos soluciones son cero y cinco.", gancho_tex=None):
    datos = {
        "titulo": "El error al despejar",
        "materia": "matematica",
        "gancho": {"texto": "¿Por qué tachar la equis está mal?", "voz": "Por qué tachar la equis está mal"},
        "enunciado": {"texto": "Resuelve x² = 5x.", "voz": "Resolvamos la ecuación equis al cuadrado"},
        "pasos": pasos,
        "resultado": {"tex": "x_1 = 0, x_2 = 5", "voz": resultado_voz},
    }
    if gancho_tex:
        datos["gancho"]["tex"] = gancho_tex
    return Guion.model_validate(datos)


VOZ_LARGA = (
    "Aquí lo que hacemos es restar cinco equis a los dos lados para dejar el cero solo "
    "y poder factorizar sin perder ninguna solución del ejercicio completo."
)


class RitmoDeLecturaTest(unittest.TestCase):
    def test_una_formula_dicha_rapido_necesita_mas_pantalla(self):
        ritmo = necesita_segundos(_guion([{"voz": "Factorizo la equis.", "tex": "x (x - 5) = 0"}]), "Sígueme.")
        secciones = [s for s, _ in ritmo.estirados]
        self.assertIn("paso 1", secciones, "la fórmula se dice en ~1,4 s y no da tiempo a leerla")
        self.assertGreater(ritmo.segundos, ritmo.base)

    def test_un_bloque_sin_formula_no_pide_tiempo_de_lectura(self):
        ritmo = necesita_segundos(_guion([{"voz": "Factorizo la equis."}]), "Sígueme.")
        self.assertNotIn("paso 1", [s for s, _ in ritmo.estirados])

    def test_la_voz_larga_ya_deja_la_formula_quieta_sobra_tiempo(self):
        ritmo = necesita_segundos(_guion([{"voz": VOZ_LARGA, "tex": "x^2 - 5x = 0"}]), "Sígueme.")
        self.assertEqual(
            [s for s, _ in ritmo.estirados],
            ["resultado"],
            "un paso dicho en voz larga ya tiene su fórmula visible el tiempo suficiente",
        )
        self.assertEqual(ritmo.segundos, ritmo.base + sum(f for _, f in ritmo.estirados))

    def test_el_piso_es_un_valor_elegible(self):
        guion = _guion([{"voz": "Factorizo la equis.", "tex": "x (x - 5) = 0"}])
        sin_piso = necesita_segundos(guion, "Sígueme.", piso=0.0)
        self.assertEqual(sin_piso.estirados, [], "piso 0 es el video tal como sale hoy")
        self.assertEqual(sin_piso.segundos, sin_piso.base)
        corto = necesita_segundos(guion, "Sígueme.", piso=2.5)
        largo = necesita_segundos(guion, "Sígueme.", piso=3.5)
        self.assertGreater(largo.segundos, corto.segundos)

    def test_el_motivo_dice_cuantos_bloques_y_con_que_piso(self):
        ritmo = necesita_segundos(_guion([{"voz": "Factorizo la equis.", "tex": "x (x - 5) = 0"}]), "Sígueme.")
        self.assertIn("2 bloques", ritmo.motivo)
        self.assertIn("2,5 s", ritmo.motivo)


class CuantoEsperarTest(unittest.TestCase):
    """El render mide cuánto lleva la fórmula quieta y espera lo que falte; acá está esa resta."""

    def test_devuelve_lo_que_falta_hasta_el_piso(self):
        self.assertEqual(segundos_a_esperar(2.5, 1.0), 1.5)

    def test_si_ya_paso_el_piso_no_espera_nada(self):
        self.assertEqual(segundos_a_esperar(2.5, 3.0), 0.0)

    def test_piso_cero_es_el_video_de_hoy(self):
        self.assertEqual(segundos_a_esperar(0.0, 0.86), 0.0)


class EsperaDeLecturaTest(unittest.TestCase):
    """De dónde a dónde se mide la lectura en el render.

    El defecto que estas pruebas cierran: el piso se contaba desde el último movimiento y en mitad
    de la frase, así el bloque se estiraba con silencio mientras la voz todavía hablaba. Cumplía la
    cuenta de segundos y el video se quedaba pegado.
    """

    def test_la_voz_que_sigue_hablando_cuenta_como_lectura(self):
        # la fórmula quedó completa al segundo 2,0 y la voz termina al 4,8: llevó 2,8 s a la vista
        self.assertEqual(espera_de_lectura(2.5, completa_desde=2.0, fin_de_bloque=4.8), 0.0)

    def test_el_reloj_arranca_con_la_formula_y_no_con_el_enfasis(self):
        # completa al 0,5; encima salen el recuadro, la ✗ y el temblor hasta el 3,0: sigue siendo lectura
        self.assertEqual(espera_de_lectura(2.5, completa_desde=0.5, fin_de_bloque=3.0), 0.0)
        # contándolo desde el énfasis (como se hacía) el mismo bloque pedía 2,5 s de cuadro muerto
        self.assertEqual(espera_de_lectura(2.5, completa_desde=3.0, fin_de_bloque=3.0), 2.5)

    def test_piso_cero_sigue_sin_agregar_nada(self):
        self.assertEqual(espera_de_lectura(0.0, completa_desde=1.0, fin_de_bloque=1.2), 0.0)

    def test_un_bloque_corto_espera_lo_que_falta(self):
        # la voz termina al 1,4 y la fórmula estaba completa desde el 0,4: sólo llevó 1,0 s a la vista
        self.assertAlmostEqual(espera_de_lectura(2.5, completa_desde=0.4, fin_de_bloque=1.4), 1.5)


class EsperaEnEscenaTest(unittest.TestCase):
    """El render espera el piso completo; no lo recorta a 1,2 s por bloque."""

    def test_el_bloque_espera_todo_lo_que_falta_para_el_piso(self):
        from types import SimpleNamespace

        from tpi_videos import escena

        class _Reloj:
            time = 1.0

        video = SimpleNamespace(
            op=SimpleNamespace(piso_lectura=2.5),
            renderer=_Reloj(),
            silencio_de_lectura=0.0,
            esperas=[],
        )
        video.wait = lambda segundos: video.esperas.append(segundos)
        tracker = SimpleNamespace(start_t=0.0, duration=1.0)

        escena.VideoEjercicio._da_lectura(video, tracker, completa_desde=0.0, tex=None)

        self.assertEqual(len(video.esperas), 1)
        self.assertAlmostEqual(video.esperas[0], 1.5, msg="el piso de 2,5 s exige 1,5 s de espera")
        self.assertAlmostEqual(video.silencio_de_lectura, 1.5)


class RevisionConLecturaTest(unittest.TestCase):
    """La revisión del guion avisa las fórmulas que van a quedar cortas de lectura.

    Sale por el mismo camino del `tpi revisar` y de «La hoja» del panel, así el número no es un
    secreto del render: se ve antes de crear el video.
    """

    def test_la_revision_dice_cuantos_bloques_hay_que_estirar(self):
        guion = _guion([{"voz": "Factorizo la equis.", "tex": "x (x - 5) = 0"}])
        rev = revisar(guion, "Sígueme.")
        self.assertEqual([s for s, _ in rev.estirados], ["paso 1", "resultado"])
        aviso = next(a for a in rev.avisos if a.donde == "lectura")
        self.assertIn("2 bloques", aviso.mensaje)
        self.assertEqual(aviso.nivel, "sugerencia", "estirar la lectura no es un error del guion")

    def test_un_guion_que_ya_se_puede_leer_no_avisa_nada(self):
        rev = revisar(_guion([{"voz": VOZ_LARGA, "tex": "x^2 - 5x = 0"}], resultado_voz=VOZ_LARGA), "Sígueme.")
        self.assertEqual(rev.estirados, [])
        self.assertFalse(any(a.donde == "lectura" for a in rev.avisos))

    def test_la_revision_y_el_calculo_del_panel_usan_el_mismo_numero(self):
        guion = _guion([{"voz": "Factorizo la equis.", "tex": "x (x - 5) = 0"}])
        ritmo = necesita_segundos(guion, "Sígueme.")
        self.assertEqual(revisar(guion, "Sígueme.").estirados, ritmo.estirados)


class PisoAdaptativoTest(unittest.TestCase):
    def test_formula_simple_tiene_piso_agil(self):
        self.assertEqual(piso_adaptativo("x = 2", 2.5), 1.8)

    def test_formula_compleja_con_fraccion_o_raiz_tiene_piso_extendido(self):
        self.assertEqual(piso_adaptativo(r"V = \frac{1}{3}\pi r^2 h", 2.5), 3.1)
        self.assertEqual(piso_adaptativo(r"g = \sqrt{r^2 + h^2}", 2.5), 3.1)

    def test_piso_cero_o_vacio_se_respeta(self):
        self.assertEqual(piso_adaptativo("x = 2", 0.0), 0.0)
        self.assertEqual(piso_adaptativo("", 2.5), 2.5)


class DuracionTikTokTest(unittest.TestCase):
    def test_tolerancia_veinte_por_ciento_segun_red(self):
        # TikTok: 18–36 s (incluye trucos mentales 18–25 s); Instagram / sin red: 40–108 s.
        for red, largo, espera_corto, espera_largo in (
            ("tiktok", 30, True, False),   # ~14.0 s < 18 s
            ("tiktok", 55, False, False),  # ~23.5 s (en 18–36 s)
            ("tiktok", 110, False, True),  # ~40.5 s > 36 s
            ("instagram", 85, True, False),    # ~32.5 s < 40 s
            ("instagram", 130, False, False),  # ~47.0 s (en 40–108 s)
            ("instagram", 330, False, True),   # ~117.0 s > 108 s
            (None, 85, True, False),           # sin red usa rango IG (< 40 s)
        ):
            with self.subTest(red=red, caracteres=largo):
                voz = "a" * largo
                g = Guion.model_validate({
                    "titulo": "Reto", "materia": "matematica", "red": red,
                    "gancho": {"texto": "Reto", "voz": voz},
                    "enunciado": {"texto": "Calcula", "voz": voz},
                    "pasos": [{"voz": voz, "tex": "x=2"}],
                    "resultado": {"tex": "x=2", "voz": voz},
                    "cierre": {"texto": "Guárdalo", "voz": voz},
                })
                rev = revisar(g, "Guárdalo")
                corto = any("muy corto" in a.mensaje for a in rev.avisos)
                largo_aviso = any("supera la tolerancia" in a.mensaje for a in rev.avisos)
                self.assertEqual(corto, espera_corto)
                self.assertEqual(largo_aviso, espera_largo)

    def test_el_qc_suma_la_cuenta_declarada(self):
        base = {
            "titulo": "Reto", "materia": "matematica", "red": "tiktok",
            "gancho": "Piensa.", "enunciado": "Calcula.",
            "pasos": [{"voz": "Mira.", "tex": "x=2"}],
            "resultado": {"tex": "x=2", "voz": "Dos."},
            "reto": {"texto": "¿Otro?", "respuesta": "Tres."}, "cierre": "Guárdalo.",
        }
        for segundos, total in ((5, 14.0), (3, 12.0), (None, 9.0)):
            with self.subTest(segundos=segundos):
                datos = dict(base)
                if segundos:
                    datos["cuenta_atras"] = segundos
                self.assertEqual(revisar(Guion.model_validate(datos), "").segundos, total)

    def test_la_respuesta_visible_tambien_se_revisa(self):
        g = Guion.model_validate({
            "titulo": "Reto", "materia": "matematica", "red": "tiktok",
            "gancho": "Piensa.", "enunciado": "Calcula.",
            "pasos": [{"voz": "Mira.", "tex": "x=2"}],
            "resultado": {"tex": "x=2", "voz": "Dos."},
            "reto": {"texto": "¿Otro?", "respuesta": {"texto": "Valor: $20.000", "voz": "Tres."}},
        })
        self.assertTrue(any(a.donde == "respuesta del reto" for a in revisar(g, "Guárdalo.").avisos))

    def test_fraccion_con_slash_y_chequeos_preventivos_de_encuadre(self):
        g = Guion.model_validate({
            "titulo": "Fracciones y cámara",
            "materia": "matematica",
            "red": "tiktok",
            "camara": "fuerte",
            "gancho": {
                "texto": "Esta pregunta es demasiado larga para convivir con fórmula y dibujo",
                "voz": "Esta pregunta es larga.",
                "tex": "f(x) = x^2",
                "visual": {"tipo": "grafico_funcion", "funcion": "x**2", "variable": "x", "rango": [-2, 2]},
            },
            "enunciado": {"texto": "Evaluamos la expresión.", "tex": "1/2 + x", "voz": "Evaluamos."},
            "pasos": [{"voz": "Paso.", "tex": r"a + b + c + d + e + f + g + h + i + j + k + l = 0"}],
            "resultado": {"tex": r"v = 5\,\mathrm{m/s}", "voz": "Cinco metros por segundo."},
        })
        avisos = revisar(g, "Guárdalo.").avisos
        self.assertTrue(any(a.nivel == "advertencia" and "fracción con '/'" in a.mensaje for a in avisos))
        self.assertFalse(any(a.donde == "resultado" and "fracción con '/'" in a.mensaje for a in avisos))
        self.assertTrue(any(a.donde == "cámara" and "camara: fuerte" in a.mensaje for a in avisos))
        self.assertTrue(any(a.donde == "gancho" and "sin espacio al gráfico" in a.mensaje for a in avisos))


if __name__ == "__main__":
    unittest.main()
