"""Qué se oyen y qué se ven: el inventario de cifras entre la voz y la figura.

La voz afirma cantidades («un agujero de diez, a doce del centro») y la figura es el lugar donde esas
cantidades se pueden comprobar con la mirada. Cuando el número se dice y no aparece en el dibujo ni en la
fórmula, el espectador lo tiene que creer de memoria; cuando el dibujo anota un valor que nadie nombra, la
marca es adorno. La regla es informativa: nunca bloquea un render, porque hay cifras que se dicen sin
dibujar a propósito (el radio de una boca, el doble de una arista).
"""

import unittest

from tpi_videos.guion import Guion, Visual
from tpi_videos.revision import cantidades_de_la_voz, cantidades_del_dibujo, revisar

PLACA = {
    "tipo": "poligono_regular",
    "lados": 6,
    "lado": "20 mm",
    "agujero": "10 mm",
    "agujero_en": [12, 0],
    "anotar": ["distancia_agujero", "radio_boca", "centroide"],
}


def _paso(**cambios) -> dict:
    paso = {"voz": "Sin agujero el centroide cae en el centro.", "tex": "", "visual": dict(PLACA)}
    paso.update(cambios)
    return paso


def _guion(pasos: list[dict]) -> Guion:
    from pruebas.datos_didacticos import datos_base

    datos = datos_base()
    datos["pasos"] = pasos
    return Guion.model_validate(datos)


def _inventario(guion: Guion) -> list:
    """Los avisos que aporta esta regla: los que hablan de cifras, en cualquier bloque."""
    from tpi_videos.revision import _avisos_de_cantidades

    return _avisos_de_cantidades(guion)


class CuantasCifrasOyeLaVozTest(unittest.TestCase):
    def test_los_numeros_escritos_en_palabra_tambien_son_cifras(self):
        """El guion dicta «veinte milímetros» y el TTS lo lee: la regla tiene que oír el veinte."""
        self.assertIn(20.0, cantidades_de_la_voz("La placa hexagonal mide veinte milímetros de lado."))

    def test_una_cifra_con_coma_es_un_decimal(self):
        self.assertIn(9.8, cantidades_de_la_voz("nueve coma ocho metros por segundo"))

    def test_los_ordinales_no_se_confunden_con_cantidades(self):
        self.assertEqual(cantidades_de_la_voz("la primera vez, el segundo intento"), [])

    def test_un_numero_en_cifra_se_lee_como_esta(self):
        self.assertIn(17.32, cantidades_de_la_voz("la apotema es 17,32 mm"))

    def test_el_articulo_no_vale_como_uno(self):
        """«un milímetro» es la cantidad; «un agujero» es una cosa. Solo la primera cuenta."""
        self.assertIn(1.0, cantidades_de_la_voz("se corre un milímetro"))
        self.assertNotIn(1.0, cantidades_de_la_voz("le perforamos un agujero de diez"))


class QueAnotaLaFiguraTest(unittest.TestCase):
    def test_el_poligono_aporta_sus_datos_y_sus_marcas(self):
        cifras = cantidades_del_dibujo(Visual.model_validate(PLACA))
        self.assertIn(20.0, cifras, "el lado declarado no entró en el inventario")
        self.assertIn(12.0, cifras, "la distancia del agujero no entró")
        self.assertIn(5.0, cifras, "el radio de la boca no entró")

    def test_el_baricentro_de_la_placa_perforada_esta_en_la_figura(self):
        """La voz dice «un milímetro» y el dibujo anota −0,98: es la misma cifra redondeada."""
        self.assertTrue(
            any(abs(abs(c) - 1.0) / 1.0 <= 0.02 for c in cantidades_del_dibujo(Visual.model_validate(PLACA))),
            "el centroide compuesto no se calculó para el inventario",
        )

    def test_un_tipo_que_la_regla_no_sabe_leer_no_aporta_cifras(self):
        """Sin lectura del dibujo no hay inventario: la regla prefiere callar a inventar valores."""
        self.assertEqual(cantidades_del_dibujo(Visual.model_validate({"tipo": "copo_koch"})), [])


class ElInventarioTest(unittest.TestCase):
    def test_una_cifra_hablada_sin_par_en_la_figura_se_informa(self):
        voz = "El agujero va a quince milímetros del centro, no a doce."
        (aviso,) = _inventario(_guion([_paso(voz=voz)]))
        self.assertIn("15", aviso.mensaje)

    def test_una_figura_que_la_regla_no_sabe_leer_no_acusa_nada(self):
        """El proyectil declara su ángulo de 45 y lo dibuja: afirmar que «no se ve» sería mentir."""
        voz = "Lanzamos la pelota a cuarenta y cinco grados."
        visual = {"tipo": "proyectil", "velocidad": "24 m/s", "angulo": 45, "anotar": ["alcance"]}
        self.assertEqual(_inventario(_guion([_paso(voz=voz, visual=visual)])), [])

    def test_contar_lados_tambien_es_ver_el_numero(self):
        """«Seis lados» se comprueba mirando el polígono: la regla no puede pedir que además se escriba."""
        voz = "La placa es un hexágono: seis lados iguales."
        visual = {"tipo": "poligono_regular", "lados": 6, "lado": "20 mm"}
        self.assertEqual(_inventario(_guion([_paso(voz=voz, visual=visual)])), [])

    def test_un_radio_que_vale_como_el_lado_no_es_adorno(self):
        """En un hexágono el radio circunscrito ES el lado: la marca repite la entrada, no suma un dato."""
        voz = "Medimos del centro de la placa hasta una esquina."
        visual = {"tipo": "poligono_regular", "lados": 6, "lado": "20 mm", "anotar": ["radio"]}
        self.assertEqual(_inventario(_guion([_paso(voz=voz, visual=visual)])), [])

    def test_lo_que_la_formula_muestra_tambien_cuenta_como_visible(self):
        """La cifra está en el cuadro aunque no esté en el dibujo: el espectador la ve igual."""
        voz = "El área de la placa es 1039 milímetros al cuadrado."
        placa_sin_marcas = {"tipo": "poligono_regular", "lados": 6, "lado": "20 mm"}
        avisos = _inventario(
            _guion([_paso(voz=voz, tex=r"A_1 = 1039\ \text{mm}^2", visual=placa_sin_marcas)])
        )
        self.assertEqual(avisos, [])

    def test_cuando_voz_y_figura_coinciden_no_hay_inventario(self):
        voz = "Un agujero de diez, a doce milímetros del centro: el centroide se corre un milímetro."
        self.assertEqual(_inventario(_guion([_paso(voz=voz)])), [])

    def test_un_marca_que_nadie_nombra_tambien_se_informa(self):
        """El dibujo gasta sitio en una cota que la voz jamás dice: hay que nombrarla o quitarla."""
        visual = Visual.model_validate({**PLACA, "anotar": ["perimetro"]})
        (aviso,) = _inventario(_guion([_paso(voz="Mide el lado de la placa.", visual=visual)]))
        self.assertIn("120", aviso.mensaje)

    def test_el_inventario_es_sugerencia_y_nunca_bloquea(self):
        for aviso in _inventario(_guion([_paso(voz="Y además cuarenta y tres grados.")])):
            self.assertEqual(aviso.nivel, "sugerencia")

    def test_un_bloque_aporta_un_solo_inventario(self):
        avisos = _inventario(_guion([_paso(voz="Quince y cuarenta y tres, y ni una marca coincide.")]))
        self.assertEqual(len(avisos), 1)

    def test_sin_figura_no_hay_inventario(self):
        paso = {"voz": "El agujero va a quince milímetros del centro."}
        self.assertEqual(_inventario(_guion([paso])), [])

    def test_la_regla_esta_conectada_a_la_revision(self):
        """Si nadie llama a la regla desde revisar(), el inventario es código muerto."""
        guion = _guion([_paso(voz="El agujero va a quince milímetros del centro.")])
        mensajes = " | ".join(a.mensaje for a in revisar(guion, "Sígueme.").avisos)
        self.assertIn("15", mensajes)


if __name__ == "__main__":
    unittest.main()
