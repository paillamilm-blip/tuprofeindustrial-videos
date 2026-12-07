"""La lupa continua de la pareja 6: acerca el dibujo, jamás la cámara (Lección 42).

Tres cosas que hay que asegurar aquí y no en el render: que la bandera exista y no se pierda al guardar,
que el agrandamiento se calcule contra la banda de lectura del tema (si el dibujo ya la llena, no se
agranda), y que el QC permita el movimiento continuo solo cuando la bandera está encendida.
"""

import unittest

import yaml

from tpi_videos.guion import SEGUNDOS_ZOOM, Guion, a_yaml
from tpi_videos.revision import revisar

try:
    from manim import Animation, Group, Rectangle, RIGHT

    from tpi_videos import escena
except ModuleNotFoundError:  # pragma: no cover - sin manim instalado
    escena = None


DIBUJO = {
    "tipo": "grafico_funcion",
    "funcion": "x^2",
    "eje_x": "x",
    "eje_y": "y",
    "rango": [-3.0, 3.0],
}


def base(**extra):
    datos = {
        "titulo": "32 por 11 sin lápiz",
        "materia": "matematica",
        "red": "tiktok",
        "tema": "pizarra_acrilica",
        "gancho": {"texto": "Nadie te enseñó este atajo", "voz": "Nadie te enseñó este atajo."},
        "enunciado": {"texto": "32 por 11.", "voz": "Treinta y dos por once."},
        "pasos": [
            {
                "nota": "Se separa el número",
                "tex": "32 \\to 3 \\_ 2",
                "voz": "Separa las dos cifras del treinta y dos, déjalas con un hueco en el medio y baja la suma al centro.",
                "visual": dict(DIBUJO),
            }
        ],
        "resultado": {"tex": "352", "voz": "Trescientos cincuenta y dos."},
    }
    datos.update(extra)
    return datos


def aplicar(anim, alpha: float = 1.0) -> None:
    """Lo que hace el motor con cada animación: ``begin``, interpolar y, al llegar, ``finish``.

    ``finish`` se copia el estado final sobre el mobject, así que a mitad del tramo no se llama: medir
    el cuadro intermedio es justamente comprobar que el acercamiento es continuo.
    """
    anim.begin()
    anim.interpolate(alpha)
    if alpha >= 1.0:
        anim.finish()


class BanderaDeGuionTest(unittest.TestCase):
    def test_por_defecto_no_hay_zoom_continuo(self):
        self.assertFalse(Guion.model_validate(base()).zoom_continuo)

    def test_la_bandera_se_puede_encender(self):
        self.assertTrue(Guion.model_validate(base(zoom_continuo=True)).zoom_continuo)

    def test_el_yaml_no_pierde_la_bandera_al_guardar(self):
        texto = a_yaml(base(zoom_continuo=True))
        self.assertIn("zoom_continuo: true", texto)
        self.assertTrue(Guion.model_validate(yaml.safe_load(texto)).zoom_continuo)

    def test_apagada_no_se_escribe(self):
        self.assertNotIn("zoom_continuo", a_yaml(base()))


@unittest.skipUnless(escena is not None, "manim no está instalado")
class EscalaDeZoomTest(unittest.TestCase):
    """Cuánto se puede agrandar un dibujo sobre su centro sin salirse de la banda de lectura."""

    def test_un_dibujo_pequeno_llega_al_tope(self):
        self.assertEqual(escena.escala_de_zoom(centro=3.0, alto=2.0, piso=1.5, techo=7.0), escena.ZOOM_MAX)

    def test_un_dibujo_que_llena_la_banda_no_se_agrandece(self):
        self.assertEqual(escena.escala_de_zoom(centro=4.0, alto=6.0, piso=1.0, techo=7.0), 1.0)

    def test_un_dibujo_pegado_al_piso_no_baja_la_forma_al_subtitulo(self):
        # Centro 2, alto 2: la mitad de 1,0 cabe abajo antes de tocar el subtítulo → no llega a 1,2.
        self.assertLess(escena.escala_de_zoom(centro=2.0, alto=2.0, piso=1.5, techo=7.0), 1.2)

    def test_el_agrandamiento_cabe_justo_en_la_banda(self):
        centro, alto, piso, techo = 3.0, 2.4, 1.5, 4.5
        k = escena.escala_de_zoom(centro=centro, alto=alto, piso=piso, techo=techo)
        self.assertLess(k, escena.ZOOM_MAX)  # la banda manda, no el tope
        self.assertAlmostEqual(k, 1.25)
        self.assertAlmostEqual(centro - (k * alto) / 2, piso)
        self.assertAlmostEqual(centro + (k * alto) / 2, techo)

    def test_sin_dibujo_no_hay_lupa(self):
        self.assertEqual(escena.escala_de_zoom(centro=3.0, alto=0.0, piso=1.5, techo=7.0), 1.0)


@unittest.skipUnless(escena is not None, "manim no está instalado")
class LupaVivaTest(unittest.TestCase):
    """La lupa se reparte en las pausas que la voz ya deja, así que no agrega silencio al video."""

    def test_la_curva_empieza_y_termina_en_uno(self):
        self.assertEqual(escena.escala_de_lupa(0.0, 1.3), 1.0)
        self.assertEqual(escena.escala_de_lupa(SEGUNDOS_ZOOM, 1.3), 1.0)

    def test_la_curva_llega_al_tope_a_mitad_del_barrido(self):
        self.assertAlmostEqual(escena.escala_de_lupa(SEGUNDOS_ZOOM / 2, 1.3), 1.3)

    def test_la_curva_nunca_achica_ni_pasa_del_tope(self):
        t = 0.0
        while t <= SEGUNDOS_ZOOM + 0.001:
            k = escena.escala_de_lupa(t, 1.3)
            self.assertGreaterEqual(k, 1.0, t)
            self.assertLessEqual(k, 1.3, t)
            t += 0.1

    def test_la_curva_sube_hasta_la_mitad_y_baja_despues(self):
        mitad = SEGUNDOS_ZOOM / 2
        self.assertLess(escena.escala_de_lupa(0.4, 1.3), escena.escala_de_lupa(mitad, 1.3))
        self.assertGreater(escena.escala_de_lupa(mitad, 1.3), escena.escala_de_lupa(mitad + 0.6, 1.3))

    def test_el_barrido_completo_no_deja_el_dibujo_agrandado(self):
        """Sumados de a pausas, los incrementos devuelven el dibujo a su escala original."""
        foco = Rectangle(width=2.0, height=1.0)
        base = (foco.width, foco.height)
        anterior = 1.0
        t = 0.0
        while t < SEGUNDOS_ZOOM - 1e-6:
            siguiente = min(SEGUNDOS_ZOOM, t + 0.6)
            k = escena.escala_de_lupa(siguiente, 1.3)
            foco.scale(k / anterior)
            anterior = k
            t = siguiente
        self.assertAlmostEqual(foco.width, base[0], places=6)
        self.assertAlmostEqual(foco.height, base[1], places=6)

    def test_el_tramo_se_interpola_sin_dar_un_salto(self):
        # A mitad del tramo el dibujo está a mitad del acercamiento: la lupa se desliza, no pega.
        foco = Group(Rectangle(width=2.0, height=1.0))
        aplicar(escena._lupa_de(foco, 1.2, 0.6)[0], 0.5)
        self.assertAlmostEqual(foco.height, 1.1, places=5)
        self.assertAlmostEqual(foco.width, 2.2, places=5)

    def test_sin_dibujo_armado_no_hay_animacion(self):
        self.assertEqual(escena._lupa_de(None, 1.0, 0.6), [])

    def test_la_animacion_actua_sobre_el_dibujo_y_no_sobre_la_camara(self):
        foco = Group(Rectangle(), Rectangle()).arrange(RIGHT)
        anims = escena._lupa_de(foco, 1.2, 0.6)
        self.assertEqual(len(anims), 1)
        self.assertIsInstance(anims[0], Animation)
        self.assertIs(anims[0].mobject, foco)  # la cámara (Camera.frame) no entra en la jugada

    def test_la_salida_de_la_lupa_tambien_es_una_animacion(self):
        # Volver de 1,2 a 1,0 es encogimiento: si se filtrara, el dibujo quedaría agrandado.
        foco = Group(Rectangle(), Rectangle()).arrange(RIGHT)
        self.assertEqual(len(escena._lupa_de(foco, 1 / 1.2, 0.6)), 1)

    def test_un_factor_de_uno_no_mueve_nada(self):
        foco = Group(Rectangle(), Rectangle()).arrange(RIGHT)
        self.assertEqual(escena._lupa_de(foco, 1.0, 0.6), [])
        self.assertEqual(escena._lupa_de(foco, 1.2, 0.0), [])


class QcZoomTest(unittest.TestCase):
    def _avisos(self, **extra):
        revision = revisar(Guion.model_validate(base(**extra)), "Sígueme.")
        return [a for a in revision.avisos if "zoom" in a.donde]

    def test_sin_la_bandera_no_se_avis_del_zoom(self):
        self.assertEqual(self._avisos(), [])

    def test_la_bandera_sin_dibujos_no_tiene_que_acercar(self):
        sin_dibujos = [dict(p, visual=None) for p in base()["pasos"]]
        avisos = self._avisos(zoom_continuo=True, pasos=sin_dibujos)
        self.assertTrue(any("ningún dibujo" in a.mensaje for a in avisos), avisos)

    def test_la_bandera_choca_con_una_camara_que_ya_se_acerca(self):
        avisos = self._avisos(zoom_continuo=True, camara="fuerte")
        self.assertTrue(any("camara" in a.mensaje for a in avisos), avisos)

    def test_un_paso_corto_no_da_tiempo_de_leer_con_la_lupa_encendida(self):
        avisos = self._avisos(
            zoom_continuo=True,
            pasos=[{"nota": "Chica", "tex": "x = 2", "voz": "Dos.", "visual": dict(DIBUJO)}],
        )
        self.assertTrue(any("paso 1" in a.donde for a in avisos), avisos)

    def test_un_paso_largo_deja_leer_y_no_avis(self):
        self.assertEqual(self._avisos(zoom_continuo=True), [])

    def test_la_lupa_alarga_lo_que_el_paso_necesita_estar_en_pantalla(self):
        # Una voz que sin lupa alcanzaba, con lupa se queda corta: el aviso debe nombrar el paso.
        voz = "Se separan las cifras del treinta y dos."
        paso = {"nota": "Chica", "tex": "x = 2", "voz": voz, "visual": dict(DIBUJO)}
        sin_lupa = self._avisos(pasos=[paso])
        con_lupa = self._avisos(zoom_continuo=True, pasos=[paso])
        self.assertEqual(sin_lupa, [])
        self.assertTrue(any("paso 1" in a.donde for a in con_lupa), con_lupa)


class LupaAlambreTest(unittest.TestCase):
    """La lupa conectada a la escena: apunta al dibujo, consume la pausa y jamás mueve la cámara."""

    def setUp(self):
        if escena is None:
            self.skipTest("manim no instalado")
        from types import SimpleNamespace

        from tpi_videos.temas import Tema

        self.SimpleNamespace = SimpleNamespace
        self.armar = escena.VideoEjercicio._armar_lupa
        self.espera = escena.VideoEjercicio._lupa_espera
        self.desarmar = escena.VideoEjercicio._desarmar_lupa
        self.soltar = escena.VideoEjercicio._soltar_lupa
        self.video = SimpleNamespace(
            guion=Guion.model_validate(base(zoom_continuo=True)),
            tema=Tema(nombre="T"),
            tabs_gram=None,
            _con_conclusion=False,
            mecanica="azul",
            ancho_cuadro=9.0,
            camera=SimpleNamespace(frame=SimpleNamespace(width=9.0)),
            _lupa_foco=None,
            _lupa_max=1.0,
            _lupa_k=1.0,
            _lupa_t=0.0,
        )
        # ``_desarmar_lupa`` delega en ``_soltar_lupa``: el alambre también necesita ese método.
        self.video._soltar_lupa = lambda: escena.VideoEjercicio._soltar_lupa(self.video)

    def banda(self):
        from tpi_videos.didactica import SEPARACION, piso_de_lectura

        piso = piso_de_lectura(self.video.tema) + 0.1
        return piso, 8.0 - SEPARACION - 0.1

    def dibujo(self, ancho=2.0, alto=1.0, centro=1.5):
        foco = Group(Rectangle(width=ancho, height=alto))
        foco.move_to((0.0, centro, 0.0))
        return self.SimpleNamespace(mobs=foco)

    def test_sin_la_bandera_no_se_apunta_nada(self):
        self.video.guion = Guion.model_validate(base())
        foco = self.dibujo().mobs
        self.armar(self.video, self.dibujo())
        self.assertIsNone(self.video._lupa_foco)
        self.assertEqual(foco.height, 1.0)

    def test_una_bandera_suelta_fuera_de_p6_no_activa_la_lupa(self):
        for mecanica in (None, "cian", "rojo", "morado", "verde", "ambar"):
            self.video.mecanica = mecanica
            self.armar(self.video, self.dibujo())
            self.assertIsNone(self.video._lupa_foco, mecanica)

    def test_un_dibujo_ancho_no_cruza_los_bordes_al_acercarse(self):
        dibujo = self.dibujo(ancho=7.5)
        self.armar(self.video, dibujo)
        self.assertLessEqual(dibujo.mobs.width * self.video._lupa_max, 7.6)

    def test_el_cierre_no_lleva_lupa(self):
        # La lupa es del ejercicio: con la conclusión empezada no se apunta ni deja de acercar.
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        self.desarmar(self.video)
        self.video._con_conclusion = True
        self.armar(self.video, self.dibujo())
        self.assertIsNone(self.video._lupa_foco)

    def test_un_dibujo_chico_deja_la_lupa_apuntada(self):
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        self.assertIs(self.video._lupa_foco, dibujo.mobs)
        self.assertGreater(self.video._lupa_max, 1.0)
        self.assertAlmostEqual(self.video._lupa_k, 1.0)

    def test_un_dibujo_que_llena_la_banda_del_tema_no_se_agrandece(self):
        # La banda es la del tema instalado (Lección 64): si ya la ocupa, la lupa se apaga sola.
        from tpi_videos.didactica import SEPARACION, piso_de_lectura  # noqa: F401  (documenta el origen)

        piso, techo = self.banda()
        self.armar(self.video, self.dibujo(ancho=4.0, alto=techo - piso, centro=(techo + piso) / 2))
        self.assertEqual(self.video._lupa_max, 1.0)
        self.assertEqual(self.espera(self.video, 1.0), [])

    def test_la_pausa_del_dibujo_se_vuelve_animacion(self):
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        anims = self.espera(self.video, 0.8)
        self.assertEqual(len(anims), 1)
        self.assertAlmostEqual(self.video._lupa_t, 0.8)
        antes = dibujo.mobs.height
        aplicar(anims[0])
        self.assertGreater(dibujo.mobs.height, antes)

    def test_una_pausa_larga_no_se_gasta_el_barrido_entero(self):
        # Si una sola pausa se comiera los 3 s, el dibujo volvería sin haberse visto acercado.
        self.armar(self.video, self.dibujo())
        self.espera(self.video, 9.0)
        self.assertAlmostEqual(self.video._lupa_t, SEGUNDOS_ZOOM / 2)

    def test_el_barrido_completo_devuelve_el_dibujo_a_su_medida(self):
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        base = (dibujo.mobs.width, dibujo.mobs.height)
        crecio = False
        while self.video._lupa_t < SEGUNDOS_ZOOM - 1e-6:
            anims = self.espera(self.video, 0.6)
            for anim in anims:
                aplicar(anim)
            crecio = crecio or dibujo.mobs.height > base[1] + 1e-3
        self.assertTrue(crecio, "la lupa nunca llegó a agrandar el dibujo")
        self.assertAlmostEqual(dibujo.mobs.width, base[0], places=5)
        self.assertAlmostEqual(dibujo.mobs.height, base[1], places=5)
        self.assertAlmostEqual(self.video._lupa_k, 1.0)

    def test_la_camara_no_se_mueve_mientras_la_lupa_barra(self):
        cuadro = Rectangle(width=9.0, height=16.0)
        self.video.camera = self.SimpleNamespace(frame=cuadro)
        cuadro.move_to((0.0, 0.3, 0.0))
        antes = (cuadro.width, cuadro.height, tuple(cuadro.get_center()))
        self.armar(self.video, self.dibujo())
        for _ in range(8):
            for anim in self.espera(self.video, 0.6):
                aplicar(anim)
        self.assertEqual((cuadro.width, cuadro.height, tuple(cuadro.get_center())), antes)

    def test_sin_dibujo_apuntado_la_pausa_no_devuelve_nada(self):
        self.assertEqual(self.espera(self.video, 1.0), [])

    def test_desarmar_devuelve_el_dibujo_a_su_medida(self):
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        base = dibujo.mobs.height
        for anim in self.espera(self.video, 1.0):
            aplicar(anim)
        self.assertGreater(dibujo.mobs.height, base)
        self.desarmar(self.video)
        self.assertAlmostEqual(dibujo.mobs.height, base, places=5)
        self.assertIsNone(self.video._lupa_foco)
        self.assertEqual(self.espera(self.video, 1.0), [])

    def test_un_dibujo_que_se_va_no_deja_la_lupa_apuntada(self):
        # El dibujo sale de la escena con su paso: la lupa se suelta, no se devuelve (ya nadie lo ve).
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        for anim in self.espera(self.video, 1.0):
            aplicar(anim)
        alto = dibujo.mobs.height
        self.soltar(self.video)
        self.assertIsNone(self.video._lupa_foco)
        self.assertEqual(self.espera(self.video, 1.0), [])
        self.assertAlmostEqual(dibujo.mobs.height, alto)

    def test_soltar_vuelve_a_medir_desde_uno(self):
        # Si no, el siguiente dibujo nacería con la escala del que ya se fue.
        dibujo = self.dibujo()
        self.armar(self.video, dibujo)
        for anim in self.espera(self.video, 1.0):
            aplicar(anim)
        self.soltar(self.video)
        nuevo = self.dibujo()
        self.armar(self.video, nuevo)
        self.assertAlmostEqual(nuevo.mobs.height, 1.0, places=5)
        self.assertEqual(self.video._lupa_k, 1.0)
        self.assertEqual(self.video._lupa_t, 0.0)

    def test_el_paso_siguiente_hereda_la_lupa_sin_salto(self):
        primero = self.dibujo()
        self.armar(self.video, primero)
        for anim in self.espera(self.video, 1.0):
            aplicar(anim)
        k = self.video._lupa_k
        self.assertGreater(k, 1.0)
        segundo = self.dibujo()
        t_antes = self.video._lupa_t
        self.armar(self.video, segundo)
        self.assertAlmostEqual(segundo.mobs.height, 1.0 * k, places=5)
        self.assertAlmostEqual(self.video._lupa_t, t_antes, msg="el barrido se reinició a mitad de paso")


@unittest.skipUnless(escena is not None, "manim no instalado")
class PausasCortasRealesTest(unittest.TestCase):
    def test_las_pausas_cortas_de_p6_acercan_sin_mover_fijos_ni_alargar(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace

        import numpy as np
        from manim import tempconfig

        from tpi_videos.config import Marca
        from tpi_videos.temas import Tema

        with TemporaryDirectory() as carpeta, tempconfig({
            "frame_width": 9, "frame_height": 16, "pixel_width": 270,
            "pixel_height": 480, "frame_rate": 30, "write_to_movie": False,
            "media_dir": carpeta, "disable_caching": True, "progress_bar": "none",
        }):
            video = escena.VideoEjercicio(
                Guion.model_validate(base(zoom_continuo=True, camara="quieta")),
                Marca(), Tema(nombre="T"),
                escena.OpcionesEscena("silencio", "", "+0%", Path(carpeta) / "t.json"),
            )
            video.mecanica = "azul"
            video.tabs_gram = None
            foco = Group(Rectangle(width=2, height=1)).move_to((0, 1.5, 0))
            fijo = Rectangle(width=1, height=0.3).move_to((0, 5, 0))
            video.add(foco)
            video._fijar_gramatica(fijo)
            fijo_antes = fijo.get_all_points().copy()
            camara_antes = video.camera.frame.get_all_points().copy()
            video._armar_lupa(SimpleNamespace(mobs=foco))
            inicio = video.renderer.time
            # Ventanas inferiores al antiguo umbral de 0,6 s; no se pide más tiempo.
            for pausa in (0.2, 0.4, 0.3):
                video.wait(pausa)
            self.assertGreater(foco.width, 2.2, "las pausas reales dejaron la lupa inmóvil")
            self.assertAlmostEqual(video.renderer.time - inicio, 0.9, delta=1 / 30)
            np.testing.assert_allclose(fijo.get_all_points(), fijo_antes)
            np.testing.assert_allclose(video.camera.frame.get_all_points(), camara_antes)
            video._desarmar_lupa()
            self.assertAlmostEqual(foco.width, 2.0)


class ConstantesTest(unittest.TestCase):
    def test_la_lupa_tiene_su_piso_de_segundos(self):
        self.assertGreaterEqual(SEGUNDOS_ZOOM, 2.0)


if __name__ == "__main__":
    unittest.main()
