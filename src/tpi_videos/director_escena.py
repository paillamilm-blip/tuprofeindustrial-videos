"""Director de Escena IA: inyecta simulaciones Pymunk y sistemas acoplados en `./tpi redactar`."""

from __future__ import annotations

import re
from typing import Any

RE_DERIVADA = re.compile(r"\b(derivad[ao]s?|tangente|raz[oó]n de cambio|velocidad instant[aá]nea)\b|f['′]\(x\)", re.I)
RE_DETERMINANTE = re.compile(r"\b(determinante|transformaci[oó]n lineal|colapsa|matriz 2\s*[×x]\s*2)\b", re.I)
RE_ALCANTARILLA = re.compile(r"\b(alcantarilla|di[aá]metro constante|tapa cuadrada)\b", re.I)
RE_FISICA_RIGIDA = re.compile(
    r"\b(plano inclinado|fricci[oó]n|rebote|colisi[oó]n|choque|vuelco|ca[ií]da libre)\b", re.I
)

INSTRUCCIONES_DIRECTOR_PROMPT = (
    "\n\nDIRECTOR DE ESCENA HÍBRIDO:\n"
    "- Puedes usar `arranque`: `'golpe_tachado'`, `'pantalla_dividida'` o `'accion_inmediata'`.\n"
    "- Si el ejercicio trata de derivadas/tangentes en vivo, usa `visual.tipo: 'escena_custom'` con `modulo: 'velocimetro_derivada'`.\n"
    "- Si trata de determinantes o transformaciones lineales 2D, usa `modulo: 'determinante_cuadricula'`.\n"
    "- Si trata de cuerpos rígidos, caídas, rebotes o planos inclinados, usa `visual.tipo: 'simulacion_fisica'`."
)


def _texto_completo(datos: dict[str, Any]) -> str:
    partes = [
        str(datos.get("titulo") or ""),
        str(datos.get("nivel") or ""),
        str((datos.get("enunciado") or {}).get("texto") or ""),
        str((datos.get("gancho") or {}).get("texto") or ""),
    ]
    for p in datos.get("pasos") or []:
        partes.append(str(p.get("nota") or ""))
        partes.append(str(p.get("voz") or ""))
    return " ".join(partes)


def _ya_tiene_visual_avanzado(datos: dict[str, Any]) -> bool:
    for bloque in [datos.get("gancho") or {}, *(datos.get("pasos") or [])]:
        vis = bloque.get("visual") or {}
        if vis.get("tipo") in ("escena_custom", "simulacion_fisica"):
            return True
    return False


def sugerir_visual_director(datos: dict[str, Any]) -> dict[str, Any] | None:
    """Detecta si el ejercicio amerita una escena acoplada en vivo o simulación física Pymunk."""
    texto = _texto_completo(datos)
    if RE_ALCANTARILLA.search(texto):
        return {"tipo": "escena_custom", "modulo": "tapa_alcantarilla", "params": {}}
    if RE_DETERMINANTE.search(texto):
        return {"tipo": "escena_custom", "modulo": "determinante_cuadricula", "params": {}}
    if RE_DERIVADA.search(texto):
        return {
            "tipo": "escena_custom",
            "modulo": "velocimetro_derivada",
            "params": {"x_inicio": -1.4, "x_fin": 1.6},
        }
    if RE_FISICA_RIGIDA.search(texto) or str(datos.get("materia", "")).lower() == "fisica":
        en_plano = "plano inclinado" in texto.lower()
        p1 = [-2.5, -1.2] if en_plano else [-2.5, -1.0]
        p2 = [2.5, 0.2] if en_plano else [2.5, -1.0]
        return {
            "tipo": "simulacion_fisica",
            "params": {
                "fps": 30,
                "duracion": 2.5,
                "gravedad": [0.0, -9.81],
                "planos": [{"p1": p1, "p2": p2, "friccion": 0.35, "restitucion": 0.65}],
                "cuerpos": [
                    {
                        "nombre": "cuerpo",
                        "forma": "caja" if en_plano else "circulo",
                        "masa": 1.5,
                        "posicion": [0.8 if en_plano else 0.0, 1.4],
                        "radio": 0.35,
                        "ancho": 0.7,
                        "alto": 0.45,
                        "restitucion": 0.65,
                    }
                ],
            },
        }
    return None


def enriquecer_escena_dinamica(datos: dict[str, Any]) -> dict[str, Any]:
    """Inyecta visual avanzado, `arranque` y resaltado de cambios en guiones redactados."""
    pasos = datos.get("pasos") or []
    for p in pasos:
        tex = str(p.get("tex") or "")
        if tex and not p.get("error") and "resaltar_cambio" not in p and ("=" in tex or r"\implies" in tex):
            p["resaltar_cambio"] = True

    if _ya_tiene_visual_avanzado(datos):
        return datos
    sugerido = sugerir_visual_director(datos)
    if sugerido is None:
        return datos

    sin_visual = all(not p.get("visual") for p in pasos)
    if sin_visual and pasos:
        pasos[0]["visual"] = sugerido
        if not datos.get("arranque"):
            datos["arranque"] = "accion_inmediata"
    elif not datos.get("arranque"):
        datos["arranque"] = "golpe_tachado" if datos.get("molde") in ("tres_errores", "mito_realidad") else "accion_inmediata"
    return datos
