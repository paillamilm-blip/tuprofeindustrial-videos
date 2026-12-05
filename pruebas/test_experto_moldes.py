"""El experto en moldes: dos opiniones, rastro y criterio IG/TikTok antes de escribir."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tpi_videos.errores import ErrorMotor
from tpi_videos.historial_moldes import huella_contenido, leer_rastro, registrar_pareja
from tpi_videos.pareja import (
    CandidatoMolde,
    FormaPareja,
    PropuestaMoldes,
    clasificar_contenido,
)

CONTENIDO = "Soltamos dos cuerpos de distinta masa desde veinte metros y medimos cuál llega primero."


def _forma(**cambios):
    datos = dict(
        molde="reto",
        materia="matematica",
        nivel="3° medio",
        titulo="El reto de la caída",
        idea_central="La masa no cambia el tiempo de caída",
        por_que="El contenido ya trae un ejercicio y un desafío natural.",
    )
    datos.update(cambios)
    return FormaPareja(**datos)


def _propuesta():
    return PropuestaMoldes(
        candidatos=[
            CandidatoMolde(
                molde="reto",
                evidencia="Soltamos dos cuerpos y medimos cuál llega primero.",
                gancho_ig="Entiende por qué la masa no apura la caída.",
                gancho_tt="Dos cuerpos, misma altura: ¿cuál llega antes?",
                riesgo="El reto final puede sentirse añadido si no hay datos para variar.",
            ),
            CandidatoMolde(
                molde="mito_realidad",
                evidencia="La intuición dice que el más pesado llega primero.",
                gancho_ig="El mito del cuerpo pesado, explicado paso a paso.",
                gancho_tt="El más pesado NO llega primero.",
                riesgo="Necesita que el mito sea creíble para el público.",
            ),
        ],
        materia="fisica",
        nivel="1° medio",
        titulo="Caen igual",
        idea_central="Sin aire, la masa no cambia el tiempo de caída",
    )


class HuellaTest(unittest.TestCase):
    def test_el_mismo_texto_con_espacios_distintos_es_la_misma_huella(self):
        self.assertEqual(huella_contenido("Hola   mundo"), huella_contenido("hola mundo"))
        self.assertNotEqual(huella_contenido("Hola mundo"), huella_contenido("Adiós mundo"))


class RastroTest(unittest.TestCase):
    def test_lee_el_historial_y_los_videos_para_no_repetir_moldes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            historial = base / "historial.json"
            historial.write_text(
                json.dumps(
                    {
                        "parejas": [
                            {"molde": "reto", "titulo": "Reto viejo", "huella": "aaa"},
                            {"molde": "mito_realidad", "titulo": "Mito viejo", "huella": "bbb"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            salida = base / "salida"
            carpeta = salida / "pareja-x"
            carpeta.mkdir(parents=True)
            (carpeta / "linea_de_tiempo.json").write_text(
                json.dumps({"molde": "pov", "titulo": "POV reciente"}), encoding="utf-8"
            )

            rastro = leer_rastro(ruta=historial, salida=salida, limite=5)

            self.assertEqual(rastro.moldes, ("mito_realidad", "reto", "pov"))
            self.assertEqual(rastro.titulos[0], "Mito viejo")
            self.assertIn("bbb", rastro.huellas)

    def test_registrar_deja_el_rastro_legible_y_los_dos_guiones(self):
        with tempfile.TemporaryDirectory() as tmp:
            historial = Path(tmp) / "historial.json"
            forma = _forma(confianza=88, candidatos=["reto", "mito_realidad"])
            guiones = [
                SimpleNamespace(ruta=Path("guiones/reto IG.yaml")),
                SimpleNamespace(ruta=Path("guiones/reto TikTok.yaml")),
            ]

            registrar_pareja(forma, guiones, CONTENIDO, ruta=historial)

            datos = json.loads(historial.read_text(encoding="utf-8"))
            entrada = datos["parejas"][-1]
            self.assertEqual(entrada["molde"], "reto")
            self.assertEqual(entrada["confianza"], 88)
            self.assertEqual(entrada["candidatos"], ["reto", "mito_realidad"])
            self.assertEqual(len(entrada["guiones"]), 2)
            self.assertEqual(entrada["huella"], huella_contenido(CONTENIDO))


class ClasificarConExpertoTest(unittest.TestCase):
    def _rastro(self, base: Path):
        historial = base / "historial.json"
        historial.write_text(
            json.dumps(
                {
                    "parejas": [
                        {
                            "molde": "reto",
                            "titulo": "Reto anterior",
                            "huella": huella_contenido(CONTENIDO),
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        return leer_rastro(ruta=historial, salida=base / "salida", limite=5)

    def test_hace_dos_llamadas_y_el_experto_decide_con_el_rastro(self):
        llamadas = []

        def pedir(_cliente, _modelo, _sistema, base, esquema, _pensar, avisar=None):
            llamadas.append((esquema, str(base)))
            if esquema is PropuestaMoldes:
                return _propuesta()
            return _forma(
                confianza=88,
                alternativa="mito_realidad",
                por_que_alternativa="El mito es más claro para Instagram.",
                gancho_ig="Entiende el mito y la forma correcta.",
                gancho_tt="El más pesado NO llega primero.",
                riesgo="El reto necesita un dato nuevo para no repetir el ejemplo.",
            )

        with tempfile.TemporaryDirectory() as tmp:
            forma = clasificar_contenido(
                CONTENIDO,
                cliente=object(),
                pedir_json_fn=pedir,
                rastro=self._rastro(Path(tmp)),
            )

        self.assertEqual([e for e, _ in llamadas], [PropuestaMoldes, FormaPareja])
        self.assertEqual(forma.molde, "reto")
        self.assertEqual(forma.confianza, 88)
        self.assertEqual(forma.candidatos, ["reto", "mito_realidad"])
        self.assertTrue(forma.repite_contenido)
        self.assertIn("reto", llamadas[0][1])
        self.assertIn("mismo contenido", llamadas[1][1].lower())

    def test_si_el_experto_falla_usa_el_primer_candidato_y_avisa(self):
        def pedir(_cliente, _modelo, _sistema, _base, esquema, _pensar, avisar=None):
            if esquema is PropuestaMoldes:
                return _propuesta()
            raise ErrorMotor("El experto no respondió.")

        with tempfile.TemporaryDirectory() as tmp:
            forma = clasificar_contenido(
                CONTENIDO,
                cliente=object(),
                pedir_json_fn=pedir,
                rastro=leer_rastro(ruta=Path(tmp) / "no-existe.json", salida=Path(tmp) / "salida"),
            )

        self.assertEqual(forma.molde, "reto")
        self.assertEqual(forma.confianza, 0)
        self.assertEqual(forma.alternativa, "mito_realidad")
        self.assertIn("segunda opinión", forma.alerta.lower())

    def test_un_molde_forzado_salta_al_cazador_y_queda_marcado(self):
        llamadas = []

        def pedir(_cliente, _modelo, _sistema, _base, esquema, _pensar, avisar=None):
            llamadas.append(esquema)
            return _forma(molde="mito_realidad", confianza=75)

        with tempfile.TemporaryDirectory() as tmp:
            forma = clasificar_contenido(
                CONTENIDO,
                molde_forzado="mito_realidad",
                cliente=object(),
                pedir_json_fn=pedir,
                rastro=leer_rastro(ruta=Path(tmp) / "no-existe.json", salida=Path(tmp) / "salida"),
            )

        self.assertEqual(llamadas, [FormaPareja])
        self.assertEqual(forma.molde, "mito_realidad")
        self.assertTrue(forma.forzado)


if __name__ == "__main__":
    unittest.main()
