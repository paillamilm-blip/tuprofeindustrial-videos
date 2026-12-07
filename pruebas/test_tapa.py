import unittest

from tpi_videos.escena import (
    AIRE_TAPA,
    CAIDA_CAJA,
    COLA_DE_VOZ,
    momento_del_destape,
    tono_de_tapa,
)


def _rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def _distancia(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def _luminosidad(color: str) -> float:
    return sum(_rgb(color)) / (3 * 255)


class MomentoDelDestapeTest(unittest.TestCase):
    def test_el_numero_queda_tapado_despues_de_que_la_caja_se_arma(self):
        """El bloque del hexágono dura 2,712 s: la tapa aguanta un rato más que la caída de la caja."""
        destape = momento_del_destape(2.712)
        self.assertGreaterEqual(destape, CAIDA_CAJA + AIRE_TAPA)
        self.assertLess(destape, 2.712)

    def test_una_frase_larga_no_guarda_el_numero_hasta_el_final(self):
        destape = momento_del_destape(8.0)
        self.assertLess(destape, 8.0 - COLA_DE_VOZ)

    def test_un_bloque_breve_no_se_levanta_antes_de_tapar(self):
        """Con el 55 % a secas, un bloque de dos segundos destapaba antes de que cayera la caja."""
        self.assertGreaterEqual(momento_del_destape(1.0), CAIDA_CAJA)
        self.assertGreaterEqual(momento_del_destape(2.0), CAIDA_CAJA)

    def test_a_frase_mas_larga_destape_mas_tarde(self):
        self.assertGreaterEqual(momento_del_destape(5.0), momento_del_destape(3.0))

    def test_el_destape_cae_dentro_de_la_voz(self):
        for duracion in (1.8, 2.712, 3.744, 6.0):
            self.assertLessEqual(momento_del_destape(duracion), duracion)


class TonoDeTapaTest(unittest.TestCase):
    """La tapa del resultado: en el tema de papel era un rectángulo blanco que borraba la rejilla.

    Tiene que parecer una nota pegada encima, no un hueco recortado en la hoja.
    """

    def test_se_aparta_del_papel_lo_suficiente_para_ver_el_borde(self):
        self.assertGreater(_distancia(tono_de_tapa("#FFFFFF", "#1F6FEB", 0.2), "#FFFFFF"), 8.0)

    def test_sigue_siendo_papel_y_no_el_acento_del_recuadro(self):
        tapa = tono_de_tapa("#FFFFFF", "#1F6FEB", 0.2)
        self.assertLess(_distancia(tapa, "#FFFFFF"), _distancia(tapa, "#1F6FEB"))

    def test_un_papel_oscuro_no_se_enciende(self):
        """El neón sobre azul noche: si la tapa tirara del cian se volvería un cartel, no una tapa."""
        tapa = tono_de_tapa("#0E1B26", "#22D3EE", 0.2)
        self.assertLess(_luminosidad(tapa), _luminosidad("#22D3EE"))
        self.assertLess(_luminosidad(tapa), 0.35)

    def test_mecharla_con_negro_la_oscurece(self):
        """La esquina doblada se saca de aquí: un pliegue es la misma nota más sombra."""
        self.assertLess(_luminosidad(tono_de_tapa("#FFFFFF", "#000000", 0.3)), _luminosidad("#FFFFFF"))

    def test_sin_mecla_es_el_papel_exacto(self):
        self.assertEqual(tono_de_tapa("#FFFFFF", "#1F6FEB", 0.0), "#FFFFFF")


class CuentaAtrasTikTokTest(unittest.TestCase):
    def ejecutar_reto(self, red="tiktok", texto="Catetos 6 y 8 cm: ¿hipotenusa?", **perilla):
        from contextlib import contextmanager
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from unittest.mock import patch

        from manim import Rectangle, VGroup, tempconfig
        from manim.scene.scene_file_writer import SceneFileWriter
        from tpi_videos import componentes as c
        from tpi_videos.config import cargar_marca
        from tpi_videos.escena import OpcionesEscena, VideoEjercicio
        from tpi_videos.guion import Guion
        from tpi_videos.temas import cargar_tema, heredar_acento
        from pruebas.test_guion_moldes import base

        reto = {"texto": texto, "voz": "Tu turno."}
        if red == "tiktok":
            reto.update({
                "visual": {"tipo": "triangulo_rectangulo", "cateto_a": "6 cm", "cateto_b": "8 cm", "hipotenusa": "?"},
                "respuesta": {"texto": "10 cm", "voz": "Diez centímetros."},
            })
        g = Guion.model_validate(base(red=red, molde="reto", reto=reto, portada={"estilo": "verde"}, **perilla))
        marca = cargar_marca()
        tema = heredar_acento(cargar_tema("cuaderno_del_profe", marca), g, "cuaderno_del_profe")

        class Medida(VideoEjercicio):
            @contextmanager
            def hablar(self, voz, seccion):
                inicio = self.renderer.time
                self.voces.append((seccion, inicio))
                yield SimpleNamespace(start_t=inicio, duration=1.0)
                if self.renderer.time < inicio + 1:
                    self.wait(inicio + 1 - self.renderer.time)

            def play(self, *animaciones, **kwargs):
                inicio = self.renderer.time
                super().play(*animaciones, **kwargs)
                self.jugadas.append((inicio, self.renderer.time, animaciones))

            def update_mobjects(self, dt):
                super().update_mobjects(dt)
                familia = self.get_mobject_family_members()
                barras = [m for m in familia if isinstance(m, Rectangle) and abs(m.height - 0.16) < 0.001]
                objetos = [m for m in self.mobjects if m not in (self.fondo, self.cabecera)]
                piezas = getattr(self, "reto_simple", None) or {}
                signo, respuesta = piezas.get("signo"), piezas.get("respuesta")
                self.muestras.append({
                    "tiempo": self.renderer.time,
                    "textos": [m.text for m in familia if hasattr(m, "text")]
                    + [" ".join(m.lineas_texto) for m in familia if hasattr(m, "lineas_texto")],
                    "barras": [(m.width, float(m.get_left()[0])) for m in barras if m.get_fill_opacity() == 1],
                    "pistas": [m for m in barras],
                    "signo": (_opacidad_de_letras(signo) if signo is not None and signo in familia else 0.0),
                    "respuesta": (
                        _opacidad_de_letras(respuesta)
                        if respuesta is not None and respuesta in self.mobjects else 0.0
                    ),
                    "piso": min((m.get_bottom()[1] for m in objetos), default=9),
                })

        with TemporaryDirectory() as tmp, tempconfig({
            "dry_run": True, "write_to_movie": False, "frame_rate": 10,
            "pixel_width": 90, "pixel_height": 160, "frame_width": 9, "frame_height": 16,
            "media_dir": tmp, "disable_caching": True, "verbosity": "ERROR",
        }), patch.object(SceneFileWriter, "open_partial_movie_stream", side_effect=AssertionError("No MP4 en pruebas")):
            token = c.usar_estilo(tema)
            try:
                s = Medida(g, marca, tema, OpcionesEscena("silencio", "", "+0%", Path(tmp) / "timeline.json"))
                s.voces, s.jugadas, s.muestras = [], [], []
                s.fondo, s.cabecera = VGroup(), VGroup()
                s.add(s.fondo, s.cabecera, Rectangle(width=1, height=1).move_to([0, 2, 0]))
                s._reto()
                return s
            finally:
                c.restablecer_estilo(token)

    def test_la_barra_dura_cinco_segundos_y_revela_solo_al_terminar(self):
        s = self.ejecutar_reto(cuenta_atras=5)
        cuentas = [(a, b) for a, b, _ in s.jugadas if abs((b - a) - 5) < 0.001]
        self.assertEqual(len(cuentas), 1, "Debe existir una única cuenta de cinco segundos reales")
        inicio, fin = cuentas[0]
        self.assertAlmostEqual(dict(s.voces)["respuesta del reto"], fin)
        antes = [m for m in s.muestras if inicio <= m["tiempo"] < fin - 0.01]
        self.assertTrue(antes)
        self.assertFalse(any("10cm" in "".join(m["textos"]).replace(" ", "") for m in antes))
        self.assertTrue(any("?" in m["textos"] for m in antes))
        barras = [m["barras"][0] for m in antes if m["barras"]]
        self.assertGreater(len(barras), 20)
        self.assertGreater(barras[0][0], barras[-1][0] * 5)
        self.assertLess(max(x for _, x in barras) - min(x for _, x in barras), 0.001)
        centro = min(antes, key=lambda m: abs(m["tiempo"] - (inicio + 2.5)))
        self.assertAlmostEqual(centro["barras"][0][0] / barras[0][0], 0.5, delta=0.03)
        self.assertTrue(any("10cm" in "".join(m["textos"]).replace(" ", "") for m in s.muestras if m["tiempo"] >= fin))
        self.assertAlmostEqual(s.camera.frame.width, 9.0)
        self.assertEqual(tuple(s.camera.frame.get_center()), (0, 0, 0))

    def test_tarjeta_diagrama_y_barra_respetan_la_banda_de_subtitulos(self):
        from tpi_videos.escena import Y_SOBRE_SUBTITULOS

        for texto in ("Catetos 6 y 8 cm: ¿hipotenusa?", "Observa el triángulo rectángulo con catetos de seis y ocho centímetros. ¿Cuánto mide su hipotenusa?"):
            with self.subTest(texto=texto):
                s = self.ejecutar_reto(texto=texto, cuenta_atras=5)
                self.assertGreaterEqual(min(m["piso"] for m in s.muestras), Y_SOBRE_SUBTITULOS)

    def test_un_tiktok_sin_la_perilla_no_gasta_cuenta_atras(self):
        """Opt-in: sin ``cuenta_atras`` declarada la respuesta se revela igual, pero sin barra."""
        s = self.ejecutar_reto()
        self.assertEqual([(a, b) for a, b, _ in s.jugadas if abs((b - a) - 5) < 0.001], [])
        self.assertNotIn("barra", s.reto_simple)
        self.assertNotIn("reloj", s.reto_simple)
        self.assertTrue(any("10cm" in "".join(m["textos"]).replace(" ", "") for m in s.muestras))

    def test_la_barra_dura_lo_que_declara_la_perilla(self):
        for segundos in (3, 5):
            with self.subTest(segundos=segundos):
                s = self.ejecutar_reto(cuenta_atras=segundos)
                cuentas = [(a, b) for a, b, _ in s.jugadas if abs((b - a) - segundos) < 0.001]
                self.assertEqual(len(cuentas), 1, "la barra debe durar lo declarado, no 5 s fijos")
                inicio, fin = cuentas[0]
                self.assertAlmostEqual(dict(s.voces)["respuesta del reto"], fin)
                leibles = {
                    "".join(t.split())
                    for m in s.muestras
                    if inicio <= m["tiempo"] < inicio + 0.3
                    for t in m["textos"]
                }
                self.assertIn(f"{segundos}s", leibles, "el contador arranca en otro número")

    def test_instagram_y_guiones_anteriores_siguen_sin_cuenta(self):
        for red in (None, "instagram"):
            with self.subTest(red=red):
                s = self.ejecutar_reto(red)
                self.assertEqual([nombre for nombre, _ in s.voces], ["reto"])
                self.assertLess(s.renderer.time, 2)

    def test_al_revelar_el_interrogante_se_apaga_antes_de_que_entre_la_respuesta(self):
        """La tapa y su respuesta ocupan el mismo hueco: si se cruzan, se leen los dos textos encima."""
        s = self.ejecutar_reto(cuenta_atras=5)
        montados = [m for m in s.muestras if m["signo"] > 0.05 and m["respuesta"] > 0.05]
        self.assertEqual(montados, [], "el ? de la tapa y «10 cm» comparten el cuadro a la vez")

    def test_al_revelar_se_van_la_pista_y_su_contador(self):
        """Cuenta cumplida: la pista vacía y el «0 s» no se quedan plantados bajo la respuesta."""
        s = self.ejecutar_reto(cuenta_atras=5)
        familia = s.get_mobject_family_members()
        self.assertNotIn(s.reto_simple["barra"], familia, "la pista de la cuenta sigue en escena")
        self.assertNotIn(s.reto_simple["reloj"], familia, "el reloj se queda plantado en 0 s")


def _color_de_letras(mob) -> str:
    """El color real de un texto escrito: Paragraph lo guarda en sus letras, no en el grupo."""
    cuentos: dict[str, int] = {}
    for letra in mob.family_members_with_points():
        hexes = letra.get_fill_color().to_hex().lower()
        cuentos[hexes] = cuentos.get(hexes, 0) + 1
    return max(cuentos, key=cuentos.get)


def _opacidad_de_letras(mob) -> float:
    """Qué tan visible está un texto escrito: el promedio del relleno de sus letras."""
    letras = mob.family_members_with_points()
    if not letras:
        return 0.0
    return sum(float(l.get_fill_opacity()) for l in letras) / len(letras)


class MitoEnElRetoTest(unittest.TestCase):
    """El acertijo de TikTok cuenta el mito antes de la cuenta atrás y lo tacha al revelar."""

    MITO = {"texto": "c = 6 + 8 = 14", "voz": "El mito: seis más ocho, catorce."}
    RESPUESTA = {"texto": "10 cm", "voz": "Diez centímetros."}

    def guion(self, red="tiktok", mito=MITO, respuesta=RESPUESTA, cuenta_atras=5):
        from tpi_videos.guion import Guion
        from pruebas.test_guion_moldes import base

        reto = {"texto": "Catetos 6 y 8 cm: ¿hipotenusa?", "voz": "Tu turno."}
        if red == "tiktok":
            reto["visual"] = {
                "tipo": "triangulo_rectangulo", "cateto_a": "6 cm", "cateto_b": "8 cm", "hipotenusa": "?",
            }
        if mito is not None:
            reto["mito"] = mito
        if respuesta is not None:
            reto["respuesta"] = respuesta
        return Guion.model_validate(
            base(red=red, molde="reto", reto=reto, portada={"estilo": "verde"}, cuenta_atras=cuenta_atras)
        )

    def ejecutar(self, tema_clave="cuaderno_del_profe", **extra):
        from contextlib import contextmanager
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from unittest.mock import patch

        from manim import Line, Rectangle, VGroup, tempconfig
        from manim.scene.scene_file_writer import SceneFileWriter
        from tpi_videos import componentes as c
        from tpi_videos.config import cargar_marca
        from tpi_videos.escena import OpcionesEscena, VideoEjercicio
        from tpi_videos.temas import cargar_tema, heredar_acento

        g = self.guion(**extra)
        marca = cargar_marca()
        tema = heredar_acento(cargar_tema(tema_clave, marca), g, tema_clave)

        class Medida(VideoEjercicio):
            @contextmanager
            def hablar(self, voz, seccion):
                inicio = self.renderer.time
                self.voces.append((seccion, inicio))
                yield SimpleNamespace(start_t=inicio, duration=1.0)
                if self.renderer.time < inicio + 1:
                    self.wait(inicio + 1 - self.renderer.time)

            def play(self, *animaciones, **kwargs):
                inicio = self.renderer.time
                super().play(*animaciones, **kwargs)
                self.jugadas.append((inicio, self.renderer.time, animaciones))

            def update_mobjects(self, dt):
                super().update_mobjects(dt)
                familia = self.get_mobject_family_members()
                casilleros = getattr(self, "mito_realidad", None) or {}
                tacha = casilleros.get("tacha")
                signo = casilleros.get("signo")
                respuesta = casilleros.get("respuesta")
                objetos = [m for m in self.mobjects if m not in (self.fondo, self.cabecera)]
                self.muestras.append({
                    "tiempo": self.renderer.time,
                    "textos": [m.text for m in familia if hasattr(m, "text")]
                    + [" ".join(m.lineas_texto) for m in familia if hasattr(m, "lineas_texto")],
                    "tachas": int(tacha is not None and any(m is tacha for m in familia)),
                    "lineas": sum(isinstance(m, Line) for m in familia),
                    "barras": [(m.width, float(m.get_left()[0])) for m in familia
                               if isinstance(m, Rectangle) and abs(m.height - 0.16) < 0.001
                               and m.get_fill_opacity() == 1],
                    "pistas": [m for m in familia
                               if isinstance(m, Rectangle) and abs(m.height - 0.16) < 0.001],
                    "signo": (_opacidad_de_letras(signo) if signo is not None and signo in familia else 0.0),
                    "respuesta": (
                        _opacidad_de_letras(respuesta)
                        if respuesta is not None and respuesta in self.mobjects else 0.0
                    ),
                    "piso": min((m.get_bottom()[1] for m in objetos), default=9),
                })

        with TemporaryDirectory() as tmp, tempconfig({
            "dry_run": True, "write_to_movie": False, "frame_rate": 10,
            "pixel_width": 90, "pixel_height": 160, "frame_width": 9, "frame_height": 16,
            "media_dir": tmp, "disable_caching": True, "verbosity": "ERROR",
        }), patch.object(SceneFileWriter, "open_partial_movie_stream", side_effect=AssertionError("No MP4 en pruebas")):
            token = c.usar_estilo(tema)
            try:
                s = Medida(g, marca, tema, OpcionesEscena("silencio", "", "+0%", Path(tmp) / "timeline.json"))
                s.voces, s.jugadas, s.muestras = [], [], []
                s.fondo, s.cabecera = VGroup(), VGroup()
                s.add(s.fondo, s.cabecera, Rectangle(width=1, height=1).move_to([0, 2, 0]))
                s._reto()
                return s, tema
            finally:
                c.restablecer_estilo(token)

    def sin_espacios(self, muestra) -> str:
        return "".join(muestra["textos"]).replace(" ", "").replace("\n", "")

    def test_la_cuenta_del_mito_mide_lo_que_declara_la_perilla(self):
        for segundos in (3, 5):
            with self.subTest(segundos=segundos):
                s, _ = self.ejecutar(cuenta_atras=segundos)
                duracion = s.cuenta_atras["fin"] - s.cuenta_atras["inicio"]
                self.assertAlmostEqual(duracion, segundos, delta=0.001)

    def test_sin_la_perilla_el_mito_se_revela_sin_contar(self):
        s, _ = self.ejecutar(cuenta_atras=None)
        self.assertEqual([(a, b) for a, b, _ in s.jugadas if abs((b - a) - 5) < 0.001], [])
        self.assertTrue(any("10cm" in self.sin_espacios(m) for m in s.muestras))

    def test_el_reto_de_tiktok_trae_su_mito_y_se_dice_antes_de_contar(self):
        g = self.guion()
        self.assertEqual(g.reto.mito.texto, "c = 6 + 8 = 14")
        nombres = [n for n, _ in g.textos_de_voz("Guárdalo para practicar")]
        self.assertEqual(nombres[nombres.index("reto") + 1], "mito del reto")
        self.assertEqual(nombres[nombres.index("mito del reto") + 1], "respuesta del reto")

    def test_el_mito_fuera_de_tiktok_no_se_acepta(self):
        from pydantic import ValidationError

        with self.assertRaises(ValidationError) as ctx:
            self.guion(red="instagram")
        self.assertIn("mito", str(ctx.exception).lower())

    def test_los_dos_casilleros_estan_puestos_antes_de_la_cuenta(self):
        s, _ = self.ejecutar()
        inicio, fin = s.cuenta_atras["inicio"], s.cuenta_atras["fin"]
        antes = [m for m in s.muestras if inicio <= m["tiempo"] < fin - 0.01]
        self.assertTrue(antes)
        for muestra in antes:
            planos = self.sin_espacios(muestra)
            self.assertIn("MITO", planos)
            self.assertIn("REALIDAD", planos)
            self.assertIn("c=6+8=14", planos)
            self.assertGreaterEqual(planos.count("?"), 2, "la realidad espera con su ? hasta el cero")
            self.assertNotIn("10cm", planos)
            self.assertEqual(muestra["tachas"], 0)

    def test_al_llegar_a_cero_el_mito_se_tacha_y_la_realidad_se_escribe(self):
        s, _ = self.ejecutar()
        fin = s.cuenta_atras["fin"]
        despues = [m for m in s.muestras if m["tiempo"] >= fin]
        self.assertTrue(any(m["tachas"] for m in despues))
        self.assertTrue(any("10cm" in self.sin_espacios(m) for m in despues))
        self.assertEqual(sum(m["tachas"] for m in s.muestras if m["tiempo"] < fin - 0.05), 0)
        self.assertLess(dict(s.voces)["mito del reto"], s.cuenta_atras["inicio"])

    def test_el_mito_es_del_color_del_error_y_la_realidad_del_exito(self):
        s, tema = self.ejecutar()
        casilleros = s.mito_realidad
        self.assertEqual(_color_de_letras(casilleros["etiqueta_mito"]), tema.colores.error.lower())
        self.assertEqual(_color_de_letras(casilleros["etiqueta_real"]), tema.colores.exito.lower())
        self.assertEqual(_color_de_letras(casilleros["mito"][1][1]), tema.colores.error.lower())
        self.assertEqual(_color_de_letras(casilleros["respuesta"]), tema.colores.exito.lower())
        self.assertEqual(casilleros["tacha"].get_stroke_color().to_hex().lower(),
                         tema.colores.error.lower())

    def test_un_casillero_debajo_del_otro_y_la_barra_sin_tapar(self):
        from tpi_videos.escena import Y_SOBRE_SUBTITULOS

        s, _ = self.ejecutar()
        mr = s.mito_realidad
        self.assertGreater(mr["mito"].get_bottom()[1], mr["realidad"].get_top()[1])
        self.assertGreaterEqual(mr["realidad"].get_bottom()[1], mr["barra"].get_top()[1])
        self.assertLess(mr["mito"].get_top()[1], mr["pregunta"].get_bottom()[1])
        self.assertGreaterEqual(min(m["piso"] for m in s.muestras), Y_SOBRE_SUBTITULOS)

    def test_un_reto_sin_mito_sigue_como_hasta_ahora(self):
        """El acertijo ya renderizado no cambia: una caja con su tapa y el ? hasta el cero."""
        s, _ = self.ejecutar(mito=None)
        self.assertFalse(hasattr(s, "mito_realidad"))
        planos = self.sin_espacios(s.muestras[-1])
        self.assertIn("10cm", planos)

    def test_al_revelar_la_interrogacion_se_apaga_antes_de_que_entre_la_respuesta(self):
        """El casillero de la realidad muestra un texto a la vez: los dos juntos se leen como error."""
        s, _ = self.ejecutar(tema_clave="pizarra_acrilica")
        montados = [m for m in s.muestras if m["signo"] > 0.05 and m["respuesta"] > 0.05]
        self.assertEqual(montados, [], "el ? y la respuesta comparten el casillero a la vez")

    def test_la_barra_y_el_cero_desaparecen_con_el_revelado(self):
        """Cuenta atrás cumplida: la pista vacía y el «0 s» no se quedan bajo la respuesta."""
        s, _ = self.ejecutar(tema_clave="pizarra_acrilica")
        familia = s.get_mobject_family_members()
        self.assertNotIn(s.mito_realidad["barra"], familia, "la pista de la cuenta sigue en escena")
        self.assertNotIn(s.mito_realidad["reloj"], familia, "el reloj se queda plantado en 0 s")


class RetoInstagramTest(unittest.TestCase):
    """En el reel de Instagram el reto plantea con su diagrama y cierra con la tarjeta «AHORA TÚ»."""

    PREGUNTA = "Catetos de 5 y 8: ¿hipotenusa?"
    VISUAL = {
        "tipo": "triangulo_rectangulo",
        "cateto_a": "5 cm",
        "cateto_b": "8 cm",
        "hipotenusa": "c = ?",
    }

    def ejecutar(self, emoji=None, tamano=None, tema="consola_reto"):
        from contextlib import contextmanager
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from unittest.mock import patch

        from manim import Rectangle, VGroup, tempconfig
        from manim.scene.scene_file_writer import SceneFileWriter
        from tpi_videos import componentes as c
        from tpi_videos.config import cargar_marca
        from tpi_videos.escena import OpcionesEscena, VideoEjercicio
        from tpi_videos.guion import Guion
        from tpi_videos.temas import cargar_tema
        from pruebas.test_guion_moldes import base

        reto = {"texto": self.PREGUNTA, "voz": "Tu turno.", "visual": dict(self.VISUAL)}
        if tamano is not None:
            reto["visual"]["tamano"] = tamano
        if emoji is not None:
            reto["emoji"] = emoji
        g = Guion.model_validate(
            base(red="instagram", molde="reto", camara="quieta", reto=reto, portada={"estilo": "verde"})
        )
        marca = cargar_marca()
        tema = cargar_tema(tema, marca)

        class Medida(VideoEjercicio):
            @contextmanager
            def hablar(self, voz, seccion):
                inicio = self.renderer.time
                self.voces.append((seccion, inicio))
                yield SimpleNamespace(start_t=inicio, duration=1.0)
                if self.renderer.time < inicio + 1:
                    self.wait(inicio + 1 - self.renderer.time)

            def update_mobjects(self, dt):
                super().update_mobjects(dt)
                familia = self.get_mobject_family_members()
                objetos = [m for m in self.mobjects if m not in (self.fondo, self.cabecera)]
                self.muestras.append({
                    "tiempo": self.renderer.time,
                    "planos": "".join(
                        [m.text for m in familia if hasattr(m, "text")]
                        + [" ".join(m.lineas_texto) for m in familia if hasattr(m, "lineas_texto")]
                    ).replace(" ", "").replace("\n", ""),
                    "piso": min((m.get_bottom()[1] for m in objetos), default=9),
                })

        with TemporaryDirectory() as tmp, tempconfig({
            "dry_run": True, "write_to_movie": False, "frame_rate": 10,
            "pixel_width": 90, "pixel_height": 160, "frame_width": 9, "frame_height": 16,
            "media_dir": tmp, "disable_caching": True, "verbosity": "ERROR",
        }), patch.object(SceneFileWriter, "open_partial_movie_stream", side_effect=AssertionError("No MP4 en pruebas")):
            token = c.usar_estilo(tema)
            try:
                s = Medida(g, marca, tema, OpcionesEscena("silencio", "", "+0%", Path(tmp) / "timeline.json"))
                s.voces, s.muestras = [], []
                s.fondo, s.cabecera = VGroup(), VGroup()
                s.add(s.fondo, s.cabecera, Rectangle(width=1, height=1).move_to([0, 2, 0]))
                s._reto()
                return s
            finally:
                c.restablecer_estilo(token)

    def test_el_diagrama_y_la_pregunta_antes_de_la_tarjeta(self):
        s = self.ejecutar()
        planteado = next((m for m in s.muestras if "¿hipotenusa?" in m["planos"] and "8cm" in m["planos"]), None)
        self.assertIsNotNone(planteado, "nunca se ven juntos la pregunta y su diagrama")
        cierre = next((m for m in s.muestras if "AHORATÚ" in m["planos"]), None)
        self.assertIsNotNone(cierre, "el reto no cierra con su tarjeta AHORA TÚ")
        self.assertLess(planteado["tiempo"], cierre["tiempo"])
        self.assertNotIn("AHORATÚ", planteado["planos"], "la tarjeta llega antes que el planteamiento")

    def test_nada_del_reto_invade_la_banda_de_subtitulos(self):
        """La banda protegida es la del tema instalado, no la constante genérica del motor.

        ``consola_reto`` quema sus subtítulos más abajo de lo que fija Y_SOBRE_SUBTITULOS: medir ahí
        es lo que el celular ve. La constante vieja deja una franja muerta que nadie pidió."""
        from tpi_videos.didactica import piso_de_lectura

        s = self.ejecutar()
        self.assertTrue(s.muestras)
        piso = piso_de_lectura(s.tema)
        peor = min(m["piso"] for m in s.muestras)
        self.assertGreaterEqual(peor, piso, f"el reto baja a {peor:.2f} y el subtítulo empieza en {piso:.2f}")

    def test_la_camara_no_se_mueve(self):
        s = self.ejecutar()
        self.assertAlmostEqual(s.camera.frame.width, 9.0)
        self.assertEqual(tuple(s.camera.frame.get_center()), (0, 0, 0))

    def test_sin_sticker_configurado_no_ha_aparecer_ninguno(self):
        s = self.ejecutar()
        self.assertFalse(any("👇" in m["planos"] for m in s.muestras))

    def test_la_tarjeta_cierra_pegada_al_piso_de_lectura(self):
        """El cierre del reto usa la banda hasta el subtítulo: ni lo invade ni deja franja muerta.

        El piso de lectura del tema (no la constante genérica) es lo que el celular ve ocupado."""
        from tpi_videos.didactica import piso_de_lectura

        s = self.ejecutar()
        piso = piso_de_lectura(s.tema)
        abajo = s.reto_ig["tarjeta"].get_bottom()[1]
        self.assertGreaterEqual(abajo, piso, "la tarjeta «AHORA TÚ» invade la banda del subtítulo")
        self.assertLessEqual(
            abajo, piso + 0.6, f"quedan {abajo - piso:.2f} unidades de pantalla muerta sobre el subtítulo"
        )

    def test_el_diagrama_grande_llena_la_banda_sin_tocar_nada(self):
        from manim import Text

        s = self.ejecutar(tamano="grande")
        pregunta, dibujo, tarjeta = s.reto_ig["pregunta"], s.reto_ig["dibujo"], s.reto_ig["tarjeta"]
        hueco = pregunta.get_bottom()[1] - tarjeta.get_top()[1]
        self.assertGreaterEqual(dibujo.height, 0.75 * hueco, f"el diagrama mide {dibujo.height:.2f} de un hueco de {hueco:.2f}")
        self.assertLess(dibujo.get_top()[1], pregunta.get_bottom()[1] - 0.05, "el diagrama pisa la pregunta")
        self.assertGreater(dibujo.get_bottom()[1], tarjeta.get_top()[1] + 0.05, "el diagrama pisa la tarjeta")
        # Agrandar el dibujo no puede volver sus etiquetas más gritonas que la línea de la pregunta.
        por_linea = pregunta.height / max(len(getattr(pregunta, "lineas_texto", [""])) , 1)
        letras = [e for e in dibujo.get_family() if isinstance(e, Text) and e.text]
        self.assertTrue(letras, "el triángulo llegó sin etiquetas")
        for etiqueta in letras:
            self.assertLess(etiqueta.height, por_linea, f"la etiqueta {etiqueta.text!r} mide {etiqueta.height:.2f} frente a una línea de {por_linea:.2f}")

    def test_el_sticker_configurado_sale_con_la_tarjeta_y_no_baja_del_piso(self):
        from manim import ImageMobject
        from tpi_videos.didactica import piso_de_lectura

        # Solo los temas con emojis admiten calcomanía: cuaderno_del_profe es el oficial que los tiene.
        s = self.ejecutar(emoji="💡", tamano="grande", tema="cuaderno_del_profe")
        sticker = s.reto_ig["sticker"]
        self.assertIsInstance(sticker, ImageMobject, "el emoji del reto no llega como sticker")
        self.assertGreater(
            sticker.get_bottom()[1], piso_de_lectura(s.tema), "el sticker invade la banda del subtítulo"
        )
        seen = next((m for m in s.muestras if "AHORATÚ" in m["planos"]), None)
        self.assertIsNotNone(seen, "el reto con sticker no muestra su tarjeta")

    def test_en_un_tema_sobrio_el_sticker_configurado_no_aparece(self):
        """Los consola_* y las pizarras son sobrias: aunque el guion pida emoji, la pantalla no lo ve."""
        s = self.ejecutar(emoji="💡", tema="consola_reto")
        self.assertIsNone(s.reto_ig["sticker"], "un tema sobrio soltó una calcomanía")
        self.assertFalse(any("💡" in m["planos"] for m in s.muestras))


if __name__ == "__main__":
    unittest.main()
