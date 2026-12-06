"""Capa de confianza P0: afirmaciones, prueba social, urgencia, público e IA.

Todo es opcional: un guion sin bloque ``confianza`` se lee y se escribe igual que antes.
"""

from __future__ import annotations

import datetime as dt
import unittest
from copy import deepcopy

import yaml
from pydantic import ValidationError

from pruebas.datos_didacticos import datos_base
from tpi_videos.guion import Guion, a_yaml


def _con(confianza: dict | None = None) -> dict:
    datos = deepcopy(datos_base())
    if confianza is not None:
        datos["confianza"] = confianza
    return datos


def _manana() -> str:
    return (dt.date.today() + dt.timedelta(days=1)).isoformat()


def _ayer() -> str:
    return (dt.date.today() - dt.timedelta(days=1)).isoformat()


class RetrocompatibilidadTest(unittest.TestCase):
    def test_sin_bloque_confianza_el_guion_sigue_valido(self) -> None:
        g = Guion.model_validate(_con())
        self.assertIsNone(g.confianza)

    def test_el_yaml_viejo_no_gana_un_bloque_nuevo(self) -> None:
        texto = a_yaml(Guion.model_validate(_con()).model_dump(exclude_none=True))
        self.assertNotIn("\nconfianza:", texto)


class AfirmacionesTest(unittest.TestCase):
    def test_una_afirmacion_con_fuente_vale(self) -> None:
        g = Guion.model_validate(
            _con({"afirmaciones": [{"texto": "El agua hierve a 100 °C al nivel del mar.", "fuente": "NIST"}]})
        )
        self.assertEqual(g.confianza.afirmaciones[0].fuente, "NIST")

    def test_una_afirmacion_sin_fuente_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"afirmaciones": [{"texto": "Un dato sin respaldo."}]}))

    def test_una_afirmacion_sin_texto_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"afirmaciones": [{"texto": "   ", "fuente": "Libro"}]}))


class PruebaSocialTest(unittest.TestCase):
    def _una(self, **cambios):
        datos = {
            "tipo": "testimonio",
            "autor": "Ana",
            "consentimiento": True,
            "verificable": True,
            "evidencia": "captura fechada 2026-11-01",
        }
        datos.update(cambios)
        return _con({"prueba_social": [datos]})

    def test_una_prueba_social_completa_vale(self) -> None:
        g = Guion.model_validate(self._una())
        self.assertTrue(g.confianza.prueba_social[0].consentimiento)

    def test_sin_consentimiento_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(self._una(consentimiento=False))

    def test_sin_verificabilidad_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(self._una(verificable=False))

    def test_sin_evidencia_falla(self) -> None:
        datos = self._una()
        datos["confianza"]["prueba_social"][0].pop("evidencia")
        with self.assertRaises(ValidationError):
            Guion.model_validate(datos)

    def test_sin_autor_falla(self) -> None:
        datos = self._una()
        datos["confianza"]["prueba_social"][0].pop("autor")
        with self.assertRaises(ValidationError):
            Guion.model_validate(datos)


class UrgenciaTest(unittest.TestCase):
    def test_una_urgencia_futura_con_motivo_vale(self) -> None:
        g = Guion.model_validate(_con({"urgencia": {"fecha": _manana(), "motivo": "Cierre de inscripción"}}))
        self.assertEqual(g.confianza.urgencia.motivo, "Cierre de inscripción")

    def test_una_fecha_pasada_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"urgencia": {"fecha": _ayer(), "motivo": "Cierre"}}))

    def test_la_fecha_de_hoy_no_es_futura(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"urgencia": {"fecha": dt.date.today().isoformat(), "motivo": "Hoy"}}))

    def test_una_urgencia_sin_motivo_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"urgencia": {"fecha": _manana()}}))


class PublicoTest(unittest.TestCase):
    def _menores(self, **extra):
        datos = {"publico": "menores", "aprobacion": {"por": "Coordinación", "fecha": _ayer()}}
        datos.update(extra)
        return _con(datos)

    def test_por_defecto_es_general(self) -> None:
        self.assertEqual(Guion.model_validate(_con({"afirmaciones": []})).confianza.publico, "general")

    def test_menores_sin_aprobacion_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"publico": "menores"}))

    def test_menores_con_aprobacion_explicita_vale(self) -> None:
        g = Guion.model_validate(self._menores())
        self.assertEqual(g.confianza.aprobacion.por, "Coordinación")

    def test_menores_bloquea_la_urgencia(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(self._menores(urgencia={"fecha": _manana(), "motivo": "Cierre"}))

    def test_un_publico_desconocido_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"publico": "adultos"}))

    def test_no_se_puede_segmentar_por_vulnerabilidad(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(self._menores(segmentacion="adolescentes en riesgo"))


class IATest(unittest.TestCase):
    def test_charon_estandar_pasa_sin_consentimiento_ni_etiqueta(self) -> None:
        g = Guion.model_validate(_con({"ia": {"sintetica": True, "tipo": "estandar"}}))
        self.assertTrue(g.confianza.ia.sintetica)
        self.assertIsNone(g.confianza.ia.consentimiento)

    def test_clonacion_con_consentimiento_y_etiqueta_vale(self) -> None:
        g = Guion.model_validate(
            _con(
                {
                    "ia": {
                        "sintetica": True,
                        "tipo": "clonacion",
                        "consentimiento": True,
                        "etiqueta": "Voz clonada con permiso",
                    }
                }
            )
        )
        self.assertEqual(g.confianza.ia.tipo, "clonacion")

    def test_clonacion_sin_consentimiento_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(
                _con(
                    {
                        "ia": {
                            "sintetica": True,
                            "tipo": "clonacion",
                            "consentimiento": False,
                            "etiqueta": "Voz clonada",
                        }
                    }
                )
            )

    def test_clonacion_sin_etiqueta_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(
                _con({"ia": {"sintetica": True, "tipo": "clonacion", "consentimiento": True}})
            )

    def test_deepfake_sin_consentimiento_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(
                _con(
                    {
                        "ia": {
                            "sintetica": True,
                            "tipo": "deepfake",
                            "etiqueta": "Persona sintética",
                        }
                    }
                )
            )

    def test_deepfake_sin_etiqueta_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(
                _con({"ia": {"sintetica": True, "tipo": "deepfake", "consentimiento": True}})
            )

    def test_ia_no_sintetica_no_exige_nada(self) -> None:
        self.assertFalse(Guion.model_validate(_con({"ia": {"sintetica": False}})).confianza.ia.sintetica)

    def test_un_tipo_desconocido_falla(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"ia": {"sintetica": True, "tipo": "avatar"}}))

    def test_sin_sintetica_no_se_puede_declarar_clonacion(self) -> None:
        with self.assertRaises(ValidationError):
            Guion.model_validate(_con({"ia": {"sintetica": False, "tipo": "clonacion"}}))


class EscrituraTest(unittest.TestCase):
    def test_confianza_sobrevive_a_guardar_y_leer(self) -> None:
        datos = _con(
            {
                "afirmaciones": [{"texto": "Dato con fuente.", "fuente": "Manual"}],
                "urgencia": {"fecha": _manana(), "motivo": "Inscripción"},
                "ia": {
                    "sintetica": True,
                    "tipo": "clonacion",
                    "consentimiento": True,
                    "etiqueta": "Voz clonada con permiso",
                },
            }
        )
        g = Guion.model_validate(datos)
        leido = Guion.model_validate(yaml.safe_load(a_yaml(g.model_dump(exclude_none=True))))
        self.assertEqual(g, leido)


if __name__ == "__main__":
    unittest.main()
