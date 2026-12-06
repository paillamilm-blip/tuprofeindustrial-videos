"""Perfiles por red: hashtags, llamado y caption; y su uso real en el kit de publicación."""

from __future__ import annotations

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from pruebas.datos_didacticos import datos_base
from tpi_videos import publicar
from tpi_videos.guion import Guion, a_yaml, cargar_guion
from tpi_videos.revision import revisar


def _con(redes: dict | None = None, llamado: str | None = "Llamado global 👇", confianza: dict | None = None):
    datos = deepcopy(datos_base())
    datos["llamado"] = llamado
    if redes is not None:
        datos["redes"] = redes
    if confianza is not None:
        datos["confianza"] = confianza
    return datos


def _redes_completas():
    return {
        "instagram": {
            "llamado": "IG 👇",
            "hashtags": ["#ig1", "#ig2"],
            "caption": "Caption propio de Instagram.",
        },
        "tiktok": {"llamado": "TT 👇", "hashtags": ["#tt1"]},
        "youtube": {"llamado": "YT 👇", "hashtags": ["#yt1", "#yt2", "#yt3"]},
    }


class EsquemaRedesTest(unittest.TestCase):
    def test_las_tres_redes_con_sus_limites_valen(self) -> None:
        g = Guion.model_validate(_con(_redes_completas()))
        self.assertEqual(g.redes.instagram.hashtags, ["#ig1", "#ig2"])
        self.assertEqual(g.redes.tiktok.hashtags, ["#tt1"])

    def test_instagram_acepta_cero_hashtags(self) -> None:
        Guion.model_validate(_con({"instagram": {"hashtags": []}}))

    def test_instagram_con_seis_hashtags_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"instagram": {"hashtags": [f"#i{i}" for i in range(6)]}}))

    def test_tiktok_sin_hashtags_falla_si_los_declara_vacios(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"tiktok": {"hashtags": []}}))

    def test_tiktok_con_seis_hashtags_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"tiktok": {"hashtags": [f"#t{i}" for i in range(6)]}}))

    def test_las_etiquetas_genericas_no_entran(self) -> None:
        for etiqueta in ("#fyp", "#viral", "#parati", "#FYP"):
            with self.subTest(etiqueta=etiqueta):
                with self.assertRaises(ValidationError):
                    Guion.model_validate(_con({"instagram": {"hashtags": [etiqueta]}}))

    def test_un_llamado_de_red_no_pasa_de_150(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"instagram": {"llamado": "x" * 151}}))

    def test_un_campo_desconocido_en_redes_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"instagram": {"llamado": "Hola", "extra": "no"}}))

    def test_un_caption_vacio_es_none(self) -> None:
        g = Guion.model_validate(_con({"instagram": {"caption": "   "}}))
        self.assertIsNone(g.redes.instagram.caption)


class AvisoDeCaptionTest(unittest.TestCase):
    def _avisos(self, caption: str):
        g = Guion.model_validate(_con({"instagram": {"caption": caption}}))
        return revisar(g, "Guarda este video.").avisos

    def test_un_caption_de_125_no_avisa(self) -> None:
        avisos = self._avisos("x" * 125)
        self.assertFalse(any("caption" in a.mensaje.lower() for a in avisos))

    def test_un_caption_de_126_avisa_sin_bloquear(self) -> None:
        avisos = self._avisos("x" * 126)
        self.assertTrue(any("caption" in a.mensaje.lower() and "125" in a.mensaje for a in avisos))
        self.assertTrue(all(a.nivel == "sugerencia" for a in avisos if "caption" in a.mensaje.lower()))


class SeleccionPorRedTest(unittest.TestCase):
    def _textos(self, redes=None, llamado="Llamado global 👇"):
        g = Guion.model_validate(_con(redes, llamado=llamado))
        return g, publicar.aplicar_redes(publicar.textos_de_plantilla(g), g)

    def test_sin_redes_se_conserva_el_llamado_global(self) -> None:
        g, t = self._textos()
        esperado = publicar.aplicar_llamado(publicar.textos_de_plantilla(g), g.llamado)
        for campo in ("descripcion_youtube", "texto_tiktok", "texto_instagram"):
            self.assertEqual(getattr(t, campo), getattr(esperado, campo))
        self.assertIsNone(getattr(t, "hashtags_instagram", None))

    def test_cada_red_usa_su_llamado_y_su_hashtag(self) -> None:
        _, t = self._textos(_redes_completas())
        self.assertTrue(t.texto_instagram.startswith("Caption propio de Instagram."))
        self.assertIn("IG 👇", t.texto_instagram)
        self.assertNotIn("TT 👇", t.texto_instagram)
        self.assertNotIn("Llamado global 👇", t.texto_instagram)
        self.assertIn("TT 👇", t.texto_tiktok)
        self.assertNotIn("IG 👇", t.texto_tiktok)
        self.assertIn("YT 👇", t.descripcion_youtube)
        self.assertNotIn("Llamado global 👇", t.descripcion_youtube)
        self.assertEqual(t.hashtags_instagram, ["#ig1", "#ig2"])
        self.assertEqual(t.hashtags_tiktok, ["#tt1"])
        self.assertEqual(t.hashtags_youtube, ["#yt1", "#yt2", "#yt3"])

    def test_un_perfil_parcial_cae_al_llamado_global(self) -> None:
        _, t = self._textos({"instagram": {"hashtags": ["#ig1"]}})
        self.assertIn("Llamado global 👇", t.texto_instagram)
        self.assertEqual(t.hashtags_instagram, ["#ig1"])
        self.assertIn("Llamado global 👇", t.texto_tiktok)

    def test_un_solo_llamado_por_red(self) -> None:
        _, t = self._textos(_redes_completas())
        self.assertEqual(t.texto_instagram.count("IG 👇"), 1)
        self.assertEqual(t.texto_tiktok.count("TT 👇"), 1)
        self.assertEqual(t.descripcion_youtube.count("YT 👇"), 1)

    def test_si_el_caption_ya_trae_el_llamado_no_se_repite(self) -> None:
        _, t = self._textos({"instagram": {"llamado": "IG 👇", "caption": "Mira esto. IG 👇"}})
        self.assertEqual(t.texto_instagram.count("IG 👇"), 1)

    def test_el_markdown_usa_las_etiquetas_de_cada_red(self) -> None:
        g, t = self._textos(_redes_completas())
        limpio = publicar._limpiar(t)
        documento = publicar._markdown(limpio, g)
        self.assertIn("#ig1 #ig2", documento)
        self.assertIn("#tt1", documento)
        self.assertIn("#yt1 #yt2 #yt3", documento)


class AvisoDeIATest(unittest.TestCase):
    def test_sin_bloque_ia_no_hay_etiqueta_propia(self) -> None:
        g = Guion.model_validate(_con())
        self.assertIsNone(publicar.aviso_de_ia(g))

    def test_charon_estandar_no_agrega_la_frase_automatica(self) -> None:
        g = Guion.model_validate(_con(confianza={"ia": {"sintetica": True, "tipo": "estandar"}}))
        self.assertIsNone(publicar.aviso_de_ia(g))
        t = publicar._limpiar(publicar.textos_de_plantilla(g), aviso=publicar.aviso_de_ia(g))
        for campo in ("descripcion_youtube", "texto_tiktok", "texto_instagram"):
            self.assertNotIn("Creado con IA.", getattr(t, campo))

    def test_una_clonacion_usa_su_etiqueta_en_las_tres_redes(self) -> None:
        g = Guion.model_validate(
            _con(
                confianza={
                    "ia": {
                        "sintetica": True,
                        "tipo": "clonacion",
                        "consentimiento": True,
                        "etiqueta": "Voz clonada con permiso",
                    }
                }
            )
        )
        t = publicar._limpiar(publicar.textos_de_plantilla(g), aviso=publicar.aviso_de_ia(g))
        for campo in ("descripcion_youtube", "texto_tiktok", "texto_instagram"):
            self.assertIn("Voz clonada con permiso", getattr(t, campo))
            self.assertNotIn("Creado con IA.", getattr(t, campo))

    def test_el_kit_usa_los_perfiles_y_la_etiqueta_de_clonacion(self) -> None:
        datos = _con(
            _redes_completas(),
            confianza={
                "ia": {
                    "sintetica": True,
                    "tipo": "clonacion",
                    "consentimiento": True,
                    "etiqueta": "Voz clonada con permiso",
                }
            },
        )
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            guion = raiz / "guion.yaml"
            guion.write_text(a_yaml(Guion.model_validate(datos).model_dump(exclude_none=True)), encoding="utf-8")
            carpeta = raiz / "salida" / "video"
            carpeta.mkdir(parents=True)
            (carpeta / "linea_de_tiempo.json").write_text(
                json.dumps({"guion": str(guion), "calidad": "final"}), encoding="utf-8"
            )
            portada = carpeta / "portada.png"
            portada.write_bytes(b"x")
            with (
                patch("tpi_videos.publicar.crear_portada", return_value=portada),
                patch("tpi_videos.historias.crear_historias", return_value={}),
                patch("tpi_videos.ia.obtener_clave", return_value=None),
            ):
                publicar.crear_kit(carpeta, con_ia=False)
            datos_kit = json.loads((carpeta / "publicacion.json").read_text(encoding="utf-8"))
            self.assertTrue(datos_kit["texto_instagram"].startswith("Caption propio de Instagram."))
            self.assertIn("IG 👇", datos_kit["texto_instagram"])
            self.assertEqual(datos_kit["hashtags_tiktok"], ["#tt1"])
            self.assertIn("Voz clonada con permiso", datos_kit["texto_tiktok"])
            self.assertNotIn("Creado con IA.", datos_kit["texto_tiktok"])


class EscrituraRedesTest(unittest.TestCase):
    def test_redes_sobreviven_a_guardar_y_leer(self) -> None:
        g = Guion.model_validate(_con(_redes_completas()))
        leido = Guion.model_validate(
            __import__("yaml").safe_load(a_yaml(g.model_dump(exclude_none=True)))
        )
        self.assertEqual(g, leido)


if __name__ == "__main__":
    unittest.main()
