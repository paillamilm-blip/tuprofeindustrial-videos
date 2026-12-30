import unittest
from pathlib import Path
from tempfile import mkdtemp

import yaml

from tpi_videos.errores import ErrorMotor
from tpi_videos.formatos import (
    acento_claro,
    cargar_formatos,
    familia_del_molde,
    formato,
    formato_de_guion,
    puntuar_idea,
)
from tpi_videos.moldes import MOLDES


class CatalogoTest(unittest.TestCase):
    def test_las_cinco_familias_del_autor_estan_y_son_coherentes(self):
        familias = cargar_formatos()
        self.assertEqual(set(familias), {"trampas", "paso_a_paso", "datos", "hacks", "nocturno"})
        for f in familias.values():
            self.assertTrue(f.nombre and f.que_es and f.cta)
            self.assertTrue(f.moldes, f"{f.clave} sin molde")
            for molde in f.moldes:
                self.assertIn(molde, MOLDES, f"{f.clave} apunta a un molde que no existe")
            for dibujo in f.dibujos:
                # solido_3d es una clave legítima: el nombre del tipo lleva dígito.
                self.assertRegex(dibujo, r"^[a-z][a-z0-9_]*$", f"{f.clave} con dibujo mal escrito")
            self.assertRegex(f.color, r"^#[0-9A-Fa-f]{6}$")

    def test_clave_desconocida_dice_cuales_son(self):
        with self.assertRaises(ErrorMotor) as sube:
            formato("nada_de esto")
        self.assertIn("trampas", str(sube.exception))

    def test_formato_de_guion_devuelve_la_familia_de_su_molde(self):
        from tpi_videos.guion import Guion

        ruta = Path("src/tpi_videos/plantillas/vista_previa.yaml")
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        datos["molde"] = "reto"
        guion = Guion.model_validate(datos)
        self.assertEqual(formato_de_guion(guion).clave, "trampas")

    def test_cada_familia_abre_el_tema_de_su_primer_molde(self):
        """La portada de la tarjeta y el estilo que sugiere la familia no pueden contradecirse."""
        from tpi_videos.temas import TEMA_POR_MOLDE

        for f in cargar_formatos().values():
            self.assertEqual(TEMA_POR_MOLDE[f.moldes[0]], f.tema, f.clave)

    def test_hacks_es_la_familia_azul_de_atajos(self):
        """La familia de atajos dejó de vestirse de rojo: pizarra acrílica y azul del pilar."""
        hacks = formato("hacks")
        self.assertEqual(hacks.tema, "pizarra_acrilica")
        self.assertEqual(hacks.color.upper(), "#2563EB")
        self.assertEqual(hacks.moldes[0], "nadie_te_enseno")
        self.assertIn("tres_errores", hacks.moldes)

    def test_las_dos_familias_que_no_se_alinearon_siguen_como_estaban(self):
        """El pedido de Fase 2 es ámbar y cian. Éstas siguen con su color histórico, anotado como deuda."""
        esperado = {
            "trampas": ("consola_reto", "#FF3B5C"),
            "datos": ("pizarra_acrilica", "#38BDF8"),
        }
        for clave, (tema, color) in esperado.items():
            f = formato(clave)
            self.assertEqual((f.tema, f.color.upper()), (tema, color), clave)


class AlineacionDeColorTest(unittest.TestCase):
    """Una familia habla del color de su tema: el chip y el video no pueden contradecirse."""

    def test_paso_a_paso_lleva_el_cian_de_su_tema_y_no_un_amarillo(self):
        """El amarillo era el rótulo, no la serie: el tema consola_pasos es cian."""
        f = formato("paso_a_paso")
        self.assertEqual(f.tema, "consola_pasos")
        self.assertEqual(f.color.upper(), "#38BDF8")

    def test_la_familia_ambarexiste_y_abre_la_consola_de_noche(self):
        f = formato("nocturno")
        self.assertEqual(f.moldes[0], "dato_nocturno")
        self.assertEqual(f.tema, "consola_noche")
        self.assertEqual(f.nombre.strip(), "Divulgación y cierre de jornada")
        self.assertTrue(f.cta.strip())
        self.assertTrue(f.dibujos)

    def test_el_color_de_una_familia_es_el_acento_de_su_tema(self):
        from tpi_videos.temas import listar_temas

        acentos = {ident: tema.colores.acento.upper() for ident, tema, _propio in listar_temas()}
        for clave in ("paso_a_paso", "nocturno", "hacks"):
            f = formato(clave)
            self.assertEqual(f.color.upper(), acentos[f.tema], clave)

    def test_el_cian_de_tiktok_y_el_ambar_de_papel_salen_del_catalogo(self):
        """#0369A1 y #C2410C son los ÁCENTOS CLAROS que ya usa el motor: no se copian en formatos.yaml."""
        self.assertEqual(acento_claro("paso_a_paso"), "#0369A1")
        self.assertEqual(acento_claro("nocturno"), "#C2410C")

    def test_una_familia_sin_tema_conocido_no_inventa_acento_claro(self):
        from unittest import mock

        from tpi_videos import formatos as mod

        con_parche = mod.Formato(
            clave="prueba", nombre="Prueba", que_es="Prueba", moldes=("reto",), tema="tema_inventado",
            dibujos=("barras",), color="#38BDF8", cta="pie",
        )  # fmt: skip
        with mock.patch.object(mod, "formato", lambda _c: con_parche):
            self.assertIsNone(acento_claro("prueba"))


class FamiliaDelMoldeTest(unittest.TestCase):
    """El molde ``nadie_te_enseno`` lo reclamaban dos familias: ahora manda lo que declara el pilar."""

    def test_el_atajo_no_deja_al_azul_sin_su_familia(self):
        self.assertEqual(familia_del_molde("nadie_te_enseno").clave, "hacks")

    def test_los_demas_moldes_sigen_con_su_familia_de_siempre(self):
        self.assertEqual(familia_del_molde("reto").clave, "trampas")
        self.assertEqual(familia_del_molde("pov").clave, "paso_a_paso")
        self.assertEqual(familia_del_molde("dato_nocturno").clave, "nocturno")

    def test_cada_pilar_llega_a_alguna_familia(self):
        from tpi_videos.pilares import cargar_pilares

        for p in cargar_pilares().values():
            self.assertIsNotNone(familia_del_molde(p.molde), p.id)

    def test_los_pilares_con_familia_del_mismo_tema_son_los_alineados(self):
        """Fase 2 alinea cian, ámbar y azul (y verde ya calzaba). rojo y morado siguen sin familia
        propia en formatos.yaml: ninguna de las cinco familias abre consola_error ni pizarra_cuadriculada."""
        from tpi_videos.pilares import cargar_pilares

        coherentes = {
            p.id for p in cargar_pilares().values() if familia_del_molde(p.molde).tema == p.tema
        }
        self.assertEqual(coherentes, {"cian", "verde", "ambar", "azul"})

    def test_un_molde_que_ningun_pilar_ni_familia_sostienen_devuelve_none(self):
        self.assertIsNone(familia_del_molde("molde_inventado"))

    def test_la_familia_del_guion_sale_del_mismo_sitio(self):
        from tpi_videos.guion import Guion

        for molde, clave in (("nadie_te_enseno", "hacks"), ("dato_nocturno", "nocturno")):
            guion = Guion.model_validate(
                {
                    "titulo": "Prueba", "materia": "matematica", "red": "tiktok", "molde": molde,
                    "gancho": "¿Cuál?", "enunciado": "Mira.",
                    "pasos": [{"voz": "Uno.", "tex": "x=2"}], "resultado": {"tex": "x=2", "voz": "Dos."},
                }
            )  # fmt: skip
            self.assertEqual(formato_de_guion(guion).clave, clave, molde)


class PuntadorTest(unittest.TestCase):
    def test_cada_idea_de_ejemplo_marca_su_familia(self):
        casos = {
            "32 por 11 sin lápiz: un atajo de dos segundos": "hacks",
            "¿Encuentras el error sutil en esta división?": "trampas",
            "POV: tienes que calcular la caída antes del timbre": "paso_a_paso",
            "Una parada de bus con datos de la ciudad": "datos",
        }
        for idea, esperado in casos.items():
            self.assertEqual(puntuar_idea(idea), esperado, idea)

    def test_los_temas_de_los_chips_marcan_su_familia(self):
        """Un chip escribe dos palabras: no acumula dos coincidencias, pero nombra el tema."""
        casos = {
            "Ley de Ohm": "paso_a_paso",
            "Caída libre": "paso_a_paso",
            "Porcentajes": "datos",
            "Teorema de Pitágoras": "paso_a_paso",
            "MRU": "paso_a_paso",
            "Potencia eléctrica": "paso_a_paso",
        }
        for idea, esperado in casos.items():
            self.assertEqual(puntuar_idea(idea), esperado, idea)

    def test_un_enunciado_que_nombra_el_tema_tambien_la_marca(self):
        self.assertEqual(puntuar_idea("MRU: un bus viaja a 72 km/h, ¿cuánto tarda en 18 km?"), "paso_a_paso")

    def test_una_idea_de_noches_marca_la_familia_ambar(self):
        """Sin pistas propias, la tarjeta nueva nunca se iluminaría sola en el muro."""
        self.assertEqual(
            puntuar_idea("Un dato de la industria a las 21:00, para cerrar el día"), "nocturno"
        )

    def test_la_palabra_que_delata_la_familia_ambare_es_revisable(self):
        from tpi_videos.formatos import palabra_que_delata

        idea = "Un dato de la industria a las 21:00, para cerrar el día"
        self.assertEqual(palabra_que_delata(idea, "nocturno"), "21:00")
        self.assertIsNone(palabra_que_delata("hola", "nocturno"))

    def test_texto_vacio_o_sin_palabras_no_marca_nada(self):
        for idea in ("", "   ", "hola", "la materia es difícil"):
            self.assertIsNone(puntuar_idea(idea), idea)

    def test_no_llama_a_ningun_proveedor_de_ia(self):
        import inspect

        from tpi_videos import formatos

        fuente = inspect.getsource(formatos)
        self.assertNotIn("ideas.", fuente)
        self.assertNotIn("redactor", fuente)


class ResolucionTest(unittest.TestCase):
    def test_la_copia_del_autor_gana_sobre_la_del_motor(self):
        from unittest import mock

        from tpi_videos import formatos as mod

        propio = yaml.safe_load(mod.PLANTILLA.read_text(encoding="utf-8"))
        propio["hacks"]["nombre"] = "Trucos míos"
        texto = yaml.safe_dump(propio, allow_unicode=True)
        with mock.patch.object(mod, "_ruta_usuario", lambda: _archivo_con(texto)):
            self.assertEqual(mod.cargar_formatos()["hacks"].nombre, "Trucos míos")


def _archivo_con(texto: str) -> Path:
    ruta = Path(mkdtemp()) / "formatos.yaml"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


if __name__ == "__main__":
    unittest.main()
