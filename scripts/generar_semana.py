"""Generador automático de semanas para @tuprofeindustrial.

Crea en un solo comando:
1. Las 7 carpetas del día en ``~/Documents/tuprofeindustrial/Publicar/<Dia> <DD>-<MM>/``.
2. Los 7 guiones base YAML en ``guiones/`` (1 pieza diaria unificada rotando las 6 familias),
   ya validados con ``blindaje.auditar_guion_blindaje`` (0 errores).
3. Opcionalmente archiva los guiones de la semana anterior en ``guiones/archivados/`` (``--archivar-previos``).

Uso:
  .venv/bin/python3 scripts/generar_semana.py --lunes 2026-12-28
  .venv/bin/python3 scripts/generar_semana.py                  # calcula el próximo lunes solo
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

PUBLICAR_DIR = Path.home() / "Documents" / "tuprofeindustrial" / "Publicar"
GUIONES_DIR = ROOT / "guiones"

DIAS_INFO = [
    ("lun", "Lunes", "consola_pasos", "pov", "cian", "matematica", "PAES 2027"),
    ("mar", "Martes", "consola_error", "tres_errores", "rojo", "matematica", "Cálculo 1"),
    ("mie", "Miercoles", "consola_mito", "mito_realidad", "morado", "fisica", "Física 1"),
    ("jue", "Jueves", "pizarra_acrilica", "nadie_te_enseno", "azul", "ingenieria", "Ingeniería"),
    ("vie", "Viernes", "consola_reto", "reto", "verde", "matematica", "PAES 2027"),
    ("sab", "Sabado", "consola_noche", "dato_nocturno", "ambar", "matematica", "Nivelación 2027"),
    ("dom", "Domingo", "consola_pasos", "pov", "cian", "matematica", "Admisión PAES 2027"),
]


def proximo_lunes(hoy: date) -> date:
    """Devuelve hoy si es lunes; si no, el próximo lunes."""
    dias_hasta = (7 - hoy.weekday()) % 7
    return hoy if dias_hasta == 0 else hoy + timedelta(days=dias_hasta)


def construir_yaml_base(
    prefijo: str,
    fecha: date,
    nombre_dia: str,
    tema: str,
    molde: str,
    estilo: str,
    materia: str,
    nivel: str,
) -> dict:
    es_fin_anio = fecha.month == 12 and fecha.day == 31
    es_anio_nuevo = fecha.month == 1 and fecha.day == 1
    etiqueta_fecha = f"{fecha.day:02d}-{fecha.month:02d}"

    if es_fin_anio:
        titulo = "Balance de Año Nuevo:\n3 errores que NO repetir en 2027"
        gancho_txt = "Antes de cerrar el año, revisa estos 3 errores"
        gancho_voz = "Antes de que termine el año, evita repetir estos tres errores en tu estudio del dos mil veintisiete."
        badge = f"AÑO NUEVO · {nivel.upper()}"
    elif es_anio_nuevo:
        titulo = "Arranca el 2027 con método:\n1% diario"
        gancho_txt = "Hoy empieza tu mejor año de estudio"
        gancho_voz = "Hoy uno de enero parte tu año: avanzar solo uno por ciento diario cambia todo en doce meses."
        badge = f"FELIZ 2027 · {nivel.upper()}"
    else:
        titulo = f"Tema pendiente ({nombre_dia} {etiqueta_fecha}):\n{nivel}"
        gancho_txt = "Pregunta gancho corta aquí"
        gancho_voz = "Pregunta directa en menos de diez palabras para frenar el scroll."
        badge = f"{nivel.upper()} · {molde.upper()}"

    return {
        "titulo": titulo,
        "red": "instagram",
        "materia": materia,
        "nivel": nivel,
        "tema": tema,
        "molde": molde,
        "camara": "quieta",
        "portada": {
            "estilo": estilo,
            "badge": badge,
            "titular": titulo.upper(),
            "pregunta": "Completa la pregunta clave",
            "alerta": "BORRADOR SEMANAL",
            "detalle": f"Publicar {nombre_dia} {etiqueta_fecha} · 13:00",
            "pie": "Guárdalo para tu Admisión PAES 2027",
        },
        "gancho": {
            "texto": gancho_txt,
            "voz": gancho_voz,
        },
        "enunciado": {
            "texto": "Resuelve o analiza la siguiente expresión:",
            "tex": r"f(x) = x^2 - 4" if not (es_fin_anio or es_anio_nuevo) else r"1{,}01^{365} \approx 37{,}8",
            "voz": "Observa la expresión principal en pantalla antes de resolver.",
        },
        "pasos": [
            {
                "nota": "1. Identifica el dato clave",
                "tex": r"\text{Dato} \implies \text{Regla}" if not (es_fin_anio or es_anio_nuevo) else r"20\% \implies 80\%",
                "voz": "Paso uno: identifica la regla que resuelve el problema sin memorizar de más.",
            }
        ],
        "resultado": {
            "texto": "Conclusión clara en una línea",
            "tex": r"x = \pm 2" if not (es_fin_anio or es_anio_nuevo) else r"1{,}01^{365} \approx 37{,}8",
            "voz": "Con este método, la respuesta sale limpia y sin errores.",
            "destello": True,
        },
        "cierre": {
            "texto": "Guarda este video para tu 2027",
            "voz": "Guarda este video para volver a revisarlo antes de tu próxima prueba.",
        },
    }


def archivar_guiones_viejos(prefijos_actuales: set[str]) -> int:
    arch = GUIONES_DIR / "archivados"
    arch.mkdir(parents=True, exist_ok=True)
    movidos = 0
    for ruta in sorted(GUIONES_DIR.glob("*.yaml")):
        nombre = ruta.name
        if nombre.startswith(("demo_", "extra_", "prueba_3d_", "navidad_")):
            continue
        if any(nombre.startswith(p) for p in prefijos_actuales):
            continue
        shutil.move(str(ruta), str(arch / nombre))
        movidos += 1
    return movidos


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera carpetas y guiones YAML base para una semana")
    parser.add_argument("--lunes", help="Fecha del lunes en formato YYYY-MM-DD (por defecto: próximo lunes)")
    parser.add_argument("--archivar-previos", action="store_true", help="Mueve guiones diarios previos a archivados/")
    parser.add_argument("--sin-sobrescribir", action="store_true", default=True, help="No pisa YAMLs ya existentes")
    args = parser.parse_args()

    lunes = date.fromisoformat(args.lunes) if args.lunes else proximo_lunes(date.today())
    if lunes.weekday() != 0:
        raise ValueError(f"La fecha {lunes} no es lunes.")

    prefijos_semana = {f"{pref}{(lunes + timedelta(days=i)).day:02d}_" for i, (pref, *_) in enumerate(DIAS_INFO)}
    if args.archivar_previos:
        n_mov = archivar_guiones_viejos(prefijos_semana)
        print(f"📦 Archivados {n_mov} guiones de semanas anteriores.")

    from tpi_videos.blindaje import auditar_guion_blindaje

    creados = []
    for i, (pref, nombre_dia, tema, molde, estilo, materia, nivel) in enumerate(DIAS_INFO):
        fecha = lunes + timedelta(days=i)
        carpeta = PUBLICAR_DIR / f"{nombre_dia} {fecha.day:02d}-{fecha.month:02d}"
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "1300_Corto").mkdir(exist_ok=True)

        yaml_name = f"{pref}{fecha.day:02d}_1300_corto_pendiente.yaml"
        if fecha.month == 12 and fecha.day == 31:
            yaml_name = f"{pref}{fecha.day:02d}_1300_especial_fin_anio.yaml"
        elif fecha.month == 1 and fecha.day == 1:
            yaml_name = f"{pref}{fecha.day:02d}_1300_especial_anio_nuevo.yaml"

        yaml_path = GUIONES_DIR / yaml_name
        if not (args.sin_sobrescribir and yaml_path.exists()):
            datos = construir_yaml_base(pref, fecha, nombre_dia, tema, molde, estilo, materia, nivel)
            yaml_path.write_text(
                yaml.safe_dump(datos, allow_unicode=True, sort_keys=False, width=1000),
                encoding="utf-8",
            )
            creados.append(yaml_name)

        res = auditar_guion_blindaje(yaml_path)
        estado = "OK" if res.ok else f"ERROR: {res.errores}"
        print(f"  {nombre_dia:9} {fecha.day:02d}-{fecha.month:02d} | {yaml_name:38} | blindaje={estado}")

    print(f"✅ Semana iniciada en {lunes.isoformat()} lista ({len(creados)} YAMLs creados + 7 carpetas en Publicar/).")


if __name__ == "__main__":
    main()
