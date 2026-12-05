import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tpi_videos import publicar

RAIZ = Path(__file__).resolve().parents[1]
GUION = RAIZ / "guiones" / "ejemplos" / "fisica_caida_libre.yaml"


class KitResistenteTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.carpeta = Path(self.tmp.name) / "salida" / "fisica-caida-libre"
        self.carpeta.mkdir(parents=True)
        (self.carpeta / "linea_de_tiempo.json").write_text(
            json.dumps({"guion": str(GUION), "calidad": "final"}), encoding="utf-8"
        )
        self.portada = self.carpeta / "portada.png"
        self.portada.write_bytes(b"x")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _kit_con(self, fallo: Exception) -> publicar.Kit:
        with (
            patch("tpi_videos.publicar.crear_portada", return_value=self.portada),
            patch("tpi_videos.ia.obtener_clave", return_value="clave"),
            patch("tpi_videos.publicar.textos_con_ia", side_effect=fallo),
        ):
            return publicar.crear_kit(self.carpeta, con_ia=True, modelo="gemini-3.8-flash")

    def test_un_error_raro_de_la_ia_no_bota_el_kit(self) -> None:
        kit = self._kit_con(ValueError("Invalid port: ':1]'"))
        self.assertFalse(kit.con_ia)
        self.assertTrue(kit.archivo.exists())
        self.assertIn("plantilla", kit.aviso)

    def test_el_error_esperado_tambien_cae_a_plantilla(self) -> None:
        from tpi_videos.errores import ErrorMotor

        kit = self._kit_con(ErrorMotor("sin cupo"))
        self.assertFalse(kit.con_ia)
        self.assertIn("sin cupo", kit.aviso)


class HistoriaCompartidaTest(unittest.TestCase):
    def test_el_kit_no_inventa_una_tasa_de_error_al_compartir(self) -> None:
        guion = publicar.cargar_guion(GUION)
        textos = publicar.textos_de_plantilla(guion)
        documento = publicar._markdown(textos, guion)
        historia = documento.split("### 2. Historia Compartir el Reel\n", 1)[1].split("### 3.", 1)[0]
        self.assertIn("reel", historia.lower())
        self.assertNotRegex(historia, r"\d+\s*%|se equivoca")

    def test_el_panel_no_inventa_una_tasa_de_error_al_compartir(self) -> None:
        from nicegui import ui
        from tpi_videos.panel.paginas.videos import _mostrar_kit

        with tempfile.TemporaryDirectory() as temporal:
            cuerpo = ui.column()
            self.addCleanup(cuerpo.delete)
            _mostrar_kit(cuerpo, {"portada": str(Path(temporal) / "portada.png")})
            guias = [
                elemento.text for elemento in cuerpo.descendants()
                if isinstance(elemento, ui.label) and "2. Comparte tu Reel" in elemento.text
            ]
            self.assertEqual(len(guias), 1)
            self.assertNotRegex(guias[0], r"\d+\s*%|se equivoca")


class HashtagsPegadosTest(unittest.TestCase):
    """La IA a veces devuelve varias etiquetas pegadas en un solo elemento de la lista."""

    def _textos(self, hashtags: list[str]) -> publicar.TextosPublicacion:
        return publicar.TextosPublicacion(
            titulo_youtube="Título",
            descripcion_youtube="Descripción.",
            texto_tiktok="Texto.",
            texto_instagram="Texto.",
            hashtags=hashtags,
        )

    def test_una_etiqueta_pegada_con_caracteres_raros_se_separa(self) -> None:
        crudo = "#tuprofeindustrial刻#fisica刻#tiroparabolico刻#lanzamientodeproyectiles"
        limpio = publicar._limpiar(self._textos(["#tuprofeindustrial", crudo]))
        self.assertEqual(
            ["#tuprofeindustrial", "#fisica", "#tiroparabolico", "#lanzamientodeproyectiles"],
            limpio.hashtags,
        )

    def test_ninguna_etiqueta_conserva_signos_ni_espacios(self) -> None:
        limpio = publicar._limpiar(self._textos(["#fisica, #paes!", "#m1 #m2", "#con espacio"]))
        for etiqueta in limpio.hashtags:
            with self.subTest(etiqueta=etiqueta):
                self.assertRegex(etiqueta, r"^#[a-z0-9]+$")


if __name__ == "__main__":
    unittest.main()
