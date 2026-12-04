"""Ninguna lámina ni portada puede imprimir la cajita ``.notdef``: lo que la fuente no tiene no se pinta.

El defecto que esto cierra: el pie de la lámina 7 decía «□ GUARDA ESTE CARRUSEL PARA TU REPASO» porque
Montserrat no tiene el pin 📌, y la misma suerte corrían la ✗ y la ✓ del aviso de error. La caja mide
igual en cualquier tamaño y el lector ve un hueco cuadrado donde iba el símbolo. Aquí se mide carácter
por carácter contra la tipografía real con que se dibuja, sobre las tres salidas de Pillow del motor:
las 9 láminas, el PDF del formulario y la portada.
"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import ImageDraw, ImageFont

from tpi_videos.carrusel import (
    _fuentes,
    crear_carrusel,
    crear_formulario_pdf,
    glifo_en_fuente,
    sin_glifos_faltantes,
)
from tpi_videos.guion import Guion
from tpi_videos.portada import crear_portada

try:
    ImageFont.truetype(_fuentes()["black"], 20)
    SIN_PIL = False
except (OSError, IOError):
    SIN_PIL = True


def _guion_duro() -> Guion:
    """Un guion con todo lo que la fuente suele perderse: pin, equis, check, raíz, delta y subíndices."""
    return Guion.model_validate({
        "titulo": "El truco mental del porcentaje 📌",
        "materia": "matematica",
        "red": "instagram",
        "gancho": {"texto": "Nadie te enseñó esto ✓", "voz": "Nadie te enseñó esto."},
        "enunciado": {"texto": "¿Cuánto es 15 % de 80? ✗ si dices 120", "voz": "Quince por ciento de ochenta."},
        "pasos": [
            {"nota": "Pasar el % a decimal √", "tex": "15\\% = 0{,}15 \\quad \\Delta = 0", "voz": "Quince por ciento es cero coma quince."},
            {"nota": "Multiplicar la base", "tex": "80 \\cdot 0{,}15 = x_1 + x_2", "voz": "Ochenta por cero coma quince."},
        ],
        "resultado": {"tex": "12 ✓", "voz": "Doce."},
        "portada": {"titular": "🚨 ¿Nadie te enseñó?", "alerta": "OJO ✗", "pie": "@tuprofeindustrial"},
    })


def _dentro_de_la_sonda() -> bool:
    """True si quien llama es la propia sonda de ``glifo_en_fuente``, que pinta el carácter para medirlo."""
    import sys

    frame = sys._getframe(2)
    while frame is not None:
        if frame.f_code.co_name == "glifo_en_fuente":
            return True
        frame = frame.f_back
    return False


class _RegistroDibujos:
    """Anota cada cadena que Pillow recibe para pintar, con la tipografía con que se pinta."""

    def __init__(self) -> None:
        self.llamadas: list[tuple[str, ImageFont.FreeTypeFont]] = []
        self._original = ImageDraw.ImageDraw.text
        self._multi = ImageDraw.ImageDraw.multiline_text

    def _apunta(self, text, args, kwargs) -> None:
        if _dentro_de_la_sonda():
            return
        fuente = kwargs.get("font") if "font" in kwargs else (args[2] if len(args) > 2 else None)
        if isinstance(text, str) and isinstance(fuente, ImageFont.FreeTypeFont):
            self.llamadas.append((text, fuente))

    def __enter__(self) -> "_RegistroDibujos":
        registro = self

        def text(self, xy, text, *args, **kwargs):
            registro._apunta(text, args, kwargs)
            return registro._original(self, xy, text, *args, **kwargs)

        def multiline_text(self, xy, text, *args, **kwargs):
            registro._apunta(text, args, kwargs)
            return registro._multi(self, xy, text, *args, **kwargs)

        ImageDraw.ImageDraw.text = text
        ImageDraw.ImageDraw.multiline_text = multiline_text
        return self

    def __exit__(self, *exc) -> bool:
        ImageDraw.ImageDraw.text = self._original
        ImageDraw.ImageDraw.multiline_text = self._multi
        return False

    def sin_glifo(self) -> list[str]:
        """Cada carácter que se pidió pintar sin que la tipografía lo tenga: la cajita en bruto."""
        malos: list[str] = []
        for texto, fuente in self.llamadas:
            for ch in texto:
                if not glifo_en_fuente(fuente, ch):
                    malos.append(repr(ch)[1:2])
        return sorted(set(malos))


@unittest.skipIf(SIN_PIL, "Montserrat no disponible")
class SustitucionesTest(unittest.TestCase):
    def test_la_equis_del_error_sigue_viendose(self):
        # Sin glifo y sin sustituto, la ✗ desaparecía: el aviso quedaba en «Error típico» a secas.
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("✗ Error típico", fuente), "× Error típico")

    def test_el_check_se_ve_como_una_raiz(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("✓ Verificado", fuente), "√ Verificado")

    def test_el_pin_se_va_sin_dejar_hueco(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(
            sin_glifos_faltantes("📌  GUARDA ESTE CARRUSEL PARA TU REPASO", fuente),
            "GUARDA ESTE CARRUSEL PARA TU REPASO",
        )

    def test_el_exponente_negativo_no_se_vuelve_resta(self):
        # ² y ³ sí tienen glifo, pero ⁻ no: sustituirlo por «-» pintaba «2-3», que es otra operación.
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("¿Por qué 2⁻³ = 1/8?", fuente), "¿Por qué 2^-3 = 1/8?")

    def test_la_inversa_no_se_lee_ef_menos_uno(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("la inversa f⁻¹(x)", fuente), "la inversa f^-1(x)")

    def test_el_subindice_de_la_sucesion_se_marca_con_guion_bajo(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("el término aₙ crece", fuente), "el término a_n crece")

    def test_la_letra_modificativa_tambien_cae_en_el_acento_circunflejo(self):
        # La ˣ de «2ˣ» (nocturno 01) es una letra modificativa: Montserrat no la tiene y no era un dígito.
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("la curva 2ˣ sube", fuente), "la curva 2^x sube")

    def test_la_sigma_y_la_tau_del_mohr_se_leen_como_palabra(self):
        # Mesmo criterio que θ → «theta»: si no hay glifo, se escribe el nombre de la letra.
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(
            sin_glifos_faltantes("σx = 90 MPa, τxy = 40 MPa", fuente),
            "sigmax = 90 MPa, tauxy = 40 MPa",
        )

    def test_la_zeta_del_amortiguamiento_no_deja_un_igual_suelto(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("ζ = 0,2 < 1", fuente), "zeta = 0,2 < 1")

    def test_la_union_y_la_interseccion_se_leen(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(
            sin_glifos_faltantes("n(A ∪ B) = n(A) + n(B) - n(A ∩ B)", fuente),
            "n(A unión B) = n(A) + n(B) - n(A intersección B)",
        )

    def test_la_doble_flecha_es_la_unica_flecha_que_hay(self):
        fuente = ImageFont.truetype(_fuentes()["extra"], 24)
        self.assertEqual(sin_glifos_faltantes("x₁ = 2 ⟹ k = 6", fuente), "x₁ = 2 → k = 6")

    def test_lo_que_la_fuente_si_tiene_no_se_toca(self):
        fuente = ImageFont.truetype(_fuentes()["black"], 24)
        self.assertEqual(sin_glifos_faltantes("Δ = b² − 4ac · x₁", fuente), "Δ = b² − 4ac · x₁")


@unittest.skipIf(SIN_PIL, "Montserrat no disponible")
class NadaSeImprimeSinGlifoTest(unittest.TestCase):
    def test_las_nueve_laminas_no_dejan_un_solo_hueco(self):
        with TemporaryDirectory() as tmp, _RegistroDibujos() as r:
            crear_carrusel(Path(tmp), _guion_duro())
        self.assertGreater(len(r.llamadas), 60, "el registro no llegó a cubrir las láminas")
        self.assertEqual(r.sin_glifo(), [], "alguna lámina pintó un carácter sin glifo")

    def test_el_pie_de_la_lamina_siete_ya_no_lleva_pin(self):
        with TemporaryDirectory() as tmp, _RegistroDibujos() as r:
            crear_carrusel(Path(tmp), _guion_duro())
        pie = [t for t, _ in r.llamadas if "GUARDA ESTE CARRUSEL" in t]
        self.assertTrue(pie, "el pie de guardado no se dibujó")
        self.assertNotIn("📌", pie[0])

    def test_el_pdf_del_formulario_no_deja_huecos(self):
        with TemporaryDirectory() as tmp, _RegistroDibujos() as r:
            crear_formulario_pdf(Path(tmp), _guion_duro())
        self.assertGreater(len(r.llamadas), 20, "el registro no llegó a cubrir el PDF")
        self.assertEqual(r.sin_glifo(), [])

    def test_la_portada_tampoco_pinta_cajitas(self):
        # La portada dibujaba con ImageDraw pelado: un 🚨 en el titular salía como hueco cuadrado.
        with TemporaryDirectory() as tmp, _RegistroDibujos() as r:
            crear_portada(Path(tmp), {}, _guion_duro())
        self.assertGreater(len(r.llamadas), 5, "la portada no dejó cadenas registradas")
        self.assertEqual(r.sin_glifo(), [], "la portada pintó un carácter sin glifo")


if __name__ == "__main__":
    unittest.main()
