"""La tuerca hexagonal como cuerpo de verdad: sus números y su malla.

El motor 3D conocía cubo, cilindro, cono y esfera. La trilogía de la tuerca habla de un prisma hexagonal
perforado, y la maqueta aprobada (prototipo_3d/rotacion_tres_angulos.png) la muestra girando con tres cotas:
el lado de 20 mm, los 12 mm de espesor y la boca de Ø 10 mm. Para que ese cuerpo entre en un video tiene que
saber cuánto mide (el área y el volumen que la voz puede nombrar) y tiene que poder dibujarse con su agujero
abierto, no como un hexágono relleno al que le pintaron un círculo encima.
"""

import math
import unittest

from tpi_videos.visuales import SOLIDOS, analizar_solido

try:
    import manim  # noqa: F401

    MANIM = True
except ImportError:  # el panel y las pruebas corren sin Manim
    MANIM = False

if MANIM:
    import numpy as np
    from manim import Rectangle, RoundedRectangle, Text

    from tpi_videos.componentes import ANCHO_UTIL
    from tpi_videos.config import cargar_marca
    from tpi_videos.dibujos import ALTO_DIBUJO, dibujar_visual
    from tpi_videos.dibujos_3d import _piezas_vivas
    from tpi_videos.guion import Visual
    from tpi_videos.temas import cargar_tema

# La tuerca de la trilogía: lado 20, espesor 12, boca de 10 de diámetro (radio 5).
LADO, ESPESOR, BOCA = "20 mm", "12 mm", "5 mm"


class AnalizarTuercaTest(unittest.TestCase):
    def test_la_tuerca_esta_entre_los_solidos_que_el_motor_sabe_dibujar(self):
        self.assertIn("tuerca", SOLIDOS)

    def test_la_tuerca_necesita_su_lado_su_espesor_y_su_boca(self):
        for faltan in ({"lado": LADO, "altura": ESPESOR}, {"lado": LADO, "radio": BOCA},
                       {"altura": ESPESOR, "radio": BOCA}):
            with self.assertRaisesRegex(ValueError, "necesita", msg=f"el motor aceptó {faltan}"):
                analizar_solido("tuerca", **faltan)

    def test_el_volumen_es_la_seccion_anular_por_el_espesor(self):
        """La tuerca no es un prisma lleno: el agujero se resta antes de estirar la sección."""
        t = analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio=BOCA)
        seccion = (3 * math.sqrt(3) / 2) * 20**2 - math.pi * 5**2
        self.assertAlmostEqual(t.volumen, seccion * 12, places=6)

    def test_el_area_incluye_la_pared_del_agujero(self):
        """El agujero tiene superficie propia: sin ella el área mintió y la voz la va a nombrar mal."""
        t = analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio=BOCA)
        hexagono = (3 * math.sqrt(3) / 2) * 20**2
        boca = math.pi * 5**2
        esperado = 6 * 20 * 12 + 2 * (hexagono - boca) + 2 * math.pi * 5 * 12
        self.assertAlmostEqual(t.area, esperado, places=6)

    def test_la_cara_de_la_tuerca_es_el_hexagono_sin_su_boca(self):
        t = analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio=BOCA)
        self.assertAlmostEqual(t.area_base, (3 * math.sqrt(3) / 2) * 20**2 - math.pi * 5**2, places=6)

    def test_una_boca_que_se_coma_la_pared_se_rechaza(self):
        """Con el radio de la boca más largo que la apotema (17,32 mm) la tuerca deja de ser tuerca."""
        with self.assertRaisesRegex(ValueError, "pared"):
            analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio="18 mm")

    def test_sin_boca_no_hay_tuerca(self):
        """Un hexágono macizo es otra figura: el radio de la boca es obligatorio y positivo."""
        with self.assertRaisesRegex(ValueError, "radio"):
            analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio="0 mm")

    def test_la_tuerca_devuelve_sus_tres_medidas(self):
        t = analizar_solido("tuerca", lado=LADO, altura=ESPESOR, radio=BOCA)
        self.assertEqual((t.lado, t.altura, t.radio), (20.0, 12.0, 5.0))
        self.assertEqual(t.unidad, "mm")


@unittest.skipUnless(MANIM, "manim no está instalado")
class MallaTuercaTest(unittest.TestCase):
    """La malla: prisma hexagonal con su boca abierta de lado a lado.

    Se prueba sobre los vértices de las caras, que es lo que el pintador ordena y proyecta: si ahí está el
    agujero, en pantalla también.
    """

    R, H, A = 0.65, 1.6, 2.6  # radio de la boca, espesor y lado, en unidades de dibujo

    def _piezas(self, despiece=False):
        return _piezas_vivas("tuerca", "sin_corte", despiece, self.R, self.H, self.A)

    def _caras(self, clase=None):
        todas = [cara for pieza in self._piezas() for cara in pieza.caras]
        return [c for c in todas if clase is None or c.clase == clase]

    def test_el_manto_es_de_seis_caras_y_no_de_cuarenta_y_ocho(self):
        """Lo que hace «tuerca» a un cuerpo es su hexágono: con 48 facetas el motor dibujó un cilindro."""
        laterales = [c for c in self._caras() if abs(c.normal[2]) < 1e-6 and c.clase != "interior"]
        self.assertEqual(len(laterales), 6)

    def test_las_seis_caras_planas_tocan_el_mismo_cilindro_inscrito(self):
        """Hexágono regular: si una cara queda más adentro que las otras, la tuerca sale chueca."""
        apotemas = []
        for cara in [c for c in self._caras() if abs(c.normal[2]) < 1e-6 and c.clase != "interior"]:
            normal = cara.normal[:2] / np.linalg.norm(cara.normal[:2])
            apotemas.append(float(np.dot(cara.puntos[0][:2], normal)))
        self.assertAlmostEqual(max(apotemas) - min(apotemas), 0.0, places=9)
        self.assertAlmostEqual(apotemas[0], self.A * math.sqrt(3) / 2, places=9)

    def test_la_boca_tiene_pared_hasta_el_fondo(self):
        """Sin pared interior el agujero es un dibujo sobre la tapa: la lupa no tendría a dónde entrar."""
        interior = self._caras("interior")
        self.assertTrue(interior, "la tuerca salió maciza")
        for cara in interior:
            self.assertLess(float(np.linalg.norm(cara.normal[:2])), 1.01)
            self.assertAlmostEqual(float(np.hypot(*cara.puntos[0][:2])), self.R, places=9)

    def test_la_cara_plana_se_parte_por_seis_lados_y_no_por_el_agujero(self):
        """La cara de tope de una tuerca tiene seis lados, no veinticuatro.

        La boca se abre en 24 tramos para que el círculo se redondo, pero si cada tramo además corta la
        cara plana, el pintador le dibuja sus 24 bordes y la cara sale como un abanico. Cada sector del
        hexágono es una sola cara: seis por tope, con sus cuerdas interiores pegadas a la pared.
        """
        anillos = self._caras("anillo")
        self.assertEqual(len(anillos), 12, "la cara de tope no se parte por los seis lados del hexágono")
        self.assertEqual({len(cara.puntos) for cara in anillos}, {7})
        self.assertTrue(
            all(len(cara.puntos) > 5 for cara in anillos),
            "la cara se cerró a un solo tramo: la boca dejaría de ser redonda",
        )

        def aristas_de(caras, adentro):
            """Las aristas de estas caras, como pares de vértices, del lado que se mire."""
            salida = set()
            for cara in caras:
                n = len(cara.puntos)
                for i in range(n):
                    p, q = cara.puntos[i], cara.puntos[(i + 1) % n]
                    dentro = float(np.hypot(*p[:2])) < self.A - 1e-9 and float(np.hypot(*q[:2])) < self.A - 1e-9
                    if dentro == adentro:
                        salida.add(frozenset((tuple(np.round(p, 5)), tuple(np.round(q, 5)))))
            return salida

        cuerdas = aristas_de(anillos, True)
        bordes_de_pared = aristas_de(self._caras("interior"), True)
        self.assertTrue(cuerdas, "la cara de tope no tocó la boca en ningún tramo")
        self.assertEqual(cuerdas - bordes_de_pared, set(), "la cara de tope se despegó de la pared del agujero")

    def test_las_caras_de_tope_son_anillos_y_no_tapas(self):
        """La boca está abierta: la cara de tope de una tuerca es un anillo, no una tapa maciza.

        No es un capricho de nombre. El pintador reserva el canto duro para las tapas y deja lisas las
        caras «cuerpo», «anillo» e «interior»: si el anillo se llama tapa, sus 24 facetas se estampan
        con trazo grueso y la cara plana del video sale como un sol irradiando desde el agujero.
        """
        for pieza in self._piezas():
            self.assertTrue(pieza.lisa, "la tuerca se pinta con el canto duro de un cubo")
            self.assertNotIn("tapa", {cara.clase for cara in pieza.caras})
        anillos = self._caras("anillo")
        self.assertTrue(anillos, "la tuerca no tiene caras de tope")
        for cara in anillos:
            self.assertAlmostEqual(abs(float(cara.normal[2])), 1.0, places=9)

    def test_las_caras_de_tope_no_tapan_la_boca(self):
        """Los anillos son anillos: ningún vértice de una cara de tope cae dentro del radio del agujero."""
        tapas = self._caras("anillo")
        topes = sorted({round(float(c.puntos[0][2]), 9) for c in tapas})
        self.assertEqual(topes, [round(-self.H / 2, 9), round(self.H / 2, 9)], "falta una cara de tope")
        for cara in tapas:
            radios = np.hypot(cara.puntos[:, 0], cara.puntos[:, 1])
            self.assertGreaterEqual(float(radios.min()), self.R - 1e-9)

    def test_el_cuerpo_mide_el_espesor_y_el_lado_del_guion(self):
        puntos = [p for cara in self._caras() for p in cara.puntos]
        zs = [p[2] for p in puntos]
        self.assertAlmostEqual(max(zs) - min(zs), self.H, places=9)
        self.assertAlmostEqual((max(zs) + min(zs)) / 2, 0.0, places=9)
        radios = [float(np.hypot(p[0], p[1])) for p in puntos]
        self.assertAlmostEqual(max(radios), self.A, places=9, msg="la tuerca no llega a sus esquinas")


@unittest.skipUnless(MANIM, "manim no está instalado")
class DibujarTuercaTest(unittest.TestCase):
    """Lo que ve el video: la tuerca entra por el mismo camino que el cilindro y estampa sus tres cotas."""

    TEMA = cargar_tema("hoja_de_desarrollo", cargar_marca())

    def _dibujo(self, **datos):
        base = {"tipo": "solido_3d", "figura": "tuerca", "lado": LADO, "altura": ESPESOR, "radio": BOCA}
        visual = Visual.model_validate({**base, **datos})
        return dibujar_visual(
            visual, self.TEMA.colores, ANCHO_UTIL, ALTO_DIBUJO, self.TEMA.hoja.color
        )

    def _textos(self, dib) -> str:
        return " | ".join(
            m.original_text for m in dib.mobs.get_family() if isinstance(m, Text) and hasattr(m, "original_text")
        )

    def _rotulo(self, dib, buscado) -> Text:
        return next(
            m for m in dib.mobs.get_family()
            if isinstance(m, Text) and getattr(m, "original_text", "").find(buscado) >= 0
        )

    def test_la_tuerca_se_dibuja_viva(self):
        """Que sea «viva» es lo que permite el barrido de órbita de la maqueta aprobada."""
        self.assertIsNotNone(self._dibujo().vivo)

    def test_las_tres_cotas_quedan_escritas(self):
        textos = self._textos(self._dibujo(anotar=["lado", "altura", "radio"]))
        for buscado in ("20", "12", "10"):
            self.assertIn(buscado, textos, f"falta la cota {buscado} en «{textos}»")

    def test_el_diametro_de_la_boca_se_estampa_con_su_simbolo(self):
        """En ingeniería la boca se lee «Ø 10 mm»; un número suelto se confunde con el lado."""
        self.assertIn("Ø", self._textos(self._dibujo(anotar=["radio"])))

    def test_la_cara_plana_no_estampa_un_sol_de_rayas(self):
        """Lo que se ve en el cuadro: la cara de una tuerca es un anillo liso, no un abanico de facetas.

        La malla parte la cara en 24 trapecios para que el agujero quede abierto de lado a lado. Si cada
        trapecio sale con su canto, el video muestra un sol saliendo del centro y la pieza se lee chueca.
        """
        dib = self._dibujo()
        caras = [m for m in dib.trazo[0] if m.get_fill_opacity() > 0.05]
        self.assertGreater(len(caras), 20, "el cuerpo no se pintó por caras")
        duros = [m for m in caras if float(m.get_stroke_opacity()) > 0.9]
        self.assertEqual(len(duros), 0, f"{len(duros)} facetas de la tuerca salen con su canto completo")

    def test_la_boca_de_la_tuerca_esta_registrada_para_la_lupa(self):
        """La voz nombra «el agujero» y la escena tiene dónde meter la lupa: la boca es una parte del dibujo.

        En la placa 2D el agujero ya se registraba; el cuerpo 3D dibujaba el hueco de verdad pero no lo
        nombraba, así que la mención pasaba con el resaltado común y la lupa nunca entraba a la boca.
        """
        self.assertIn("agujero", self._dibujo().partes)

    def test_la_lupa_encuadra_la_boca_y_no_toda_la_tuerca(self):
        """Si la parte registrada es el cuerpo entero, la lupa no acerca nada: tiene que medir la boca."""
        dib = self._dibujo()
        boca = dib.partes["agujero"]
        self.assertGreater(boca.width, 0.0, "la parte «agujero» no llegó a proyectarse")
        self.assertLess(
            boca.width, 0.6 * float(dib.trazo[0].width), "la lupa encuadraría la tuerca completa"
        )

    def test_la_boca_sigue_al_hueco_cuando_el_cuerpo_orbita(self):
        """El registro no puede ser un cuadro quieto: al girar, la boca se corre con el cuerpo."""
        dib = self._dibujo()
        antes = np.array(dib.partes["agujero"].get_center()[:2])
        dib.vivo(0.35)
        despues = np.array(dib.partes["agujero"].get_center()[:2])
        self.assertGreater(float(np.linalg.norm(despues - antes)), 0.02, "la parte no viaja con la órbita")

    def test_una_cota_sin_largo_no_deja_su_numero_flotando(self):
        """Mirada desde el piso, la tuerca no tiene espesor: su raya se cierra a un punto.

        El pintador ya esconde la raya, pero el número se quedaba escrito en el aire, sin medida a la que
        apuntar. La placa del video no puede afirmar una cota que el propio dibujo no muestra.
        """
        dib = self._dibujo(vista="piso")
        numero = self._rotulo(dib, "12")
        self.assertLess(float(numero.fill_opacity), 0.05, "el espesor se mira de canto y su número quedó escrito")
        parche = next(
            m for m in dib.mobs.get_family()
            if isinstance(m, (Rectangle, RoundedRectangle))
            and abs(float(m.get_center()[0]) - float(numero.get_center()[0])) < 1e-6
            and abs(float(m.get_center()[1]) - float(numero.get_center()[1])) < 1e-6
        )
        self.assertLess(float(parche.get_fill_opacity()), 0.05, "el cartón del número quedó a la vista")

    def test_las_cotas_que_el_piso_sigue_midiendo_quedan_escritas(self):
        """El recorte es solo de la dimensión que se achica: el lado y la boca se ven de arriba igual."""
        dib = self._dibujo(vista="piso")
        for buscado in ("20", "10"):
            self.assertGreater(float(self._rotulo(dib, buscado).fill_opacity), 0.9, f"se perdió {buscado}")


if __name__ == "__main__":
    unittest.main()
