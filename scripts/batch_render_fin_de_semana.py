#!/usr/bin/env python3
"""Script de renderizado en lote — Fin de Semana PAES (27 al 29 de Noviembre 2026).

Ejecuta de forma secuencial y desatendida la producción completa de los 9 contenidos:
- Video vertical 9:16 con Manim y voz oficial Charon (Gemini TTS).
- Subtítulos Whisper con estilo CapCut.
- Carruseles 4:5 de 8 láminas con Formulario de Bolsillo (Slide 7) y Hoja de Contacto.
- Historias para Instagram y TikTok en zona segura 35%.
- Hoja de contacto (Contact Sheet 3x3 de 9 cuadros) para control de calidad.
- Copys de publicación (.txt) y entrega directa en /Users/documentos/Documents/tuprofeindustrial/Publicar/.
"""

import os
import sys
import time
import shutil
import subprocess
from pathlib import Path

# Configurar rutas y entorno binario
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

rutas_bin = ["/Library/TeX/texbin", "/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin"]
path_actual = os.environ.get("PATH", "")
path_nuevo = ":".join([r for r in rutas_bin if os.path.isdir(r)] + [path_actual])
os.environ["PATH"] = path_nuevo
os.environ["TPI_RAIZ"] = str(RAIZ)

from src.tpi_videos.guion import cargar_guion
from src.tpi_videos.render import crear_video
from src.tpi_videos.publicar import crear_kit
from src.tpi_videos.carrusel import crear_carrusel, crear_hoja_completa, crear_formulario_pdf
from src.tpi_videos.historias import crear_historias

DIR_PUBLICAR = Path("/Users/documentos/Documents/tuprofeindustrial/Publicar")
DIR_CARRUSELES = DIR_PUBLICAR / "carruseles"
DIR_HISTORIAS = DIR_PUBLICAR / "historias"
DIR_ARTIFACTS = Path("/Users/documentos/.gemini/antigravity/brain/6e9c90e0-0162-4437-9be1-0e49c7a77ec7")
FORZAR_RENDER = False

TARGETS = [
    # ── VIERNES 27 ──
    {
        "id": "Viernes 12:30",
        "yaml": RAIZ / "guiones/viernes_1230_inecuaciones_trampa_signo.yaml",
        "slug": "viernes-1230-inecuaciones-trampa-signo",
        "alias": "VIERNES-1230-video-inecuaciones-signo",
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-VIERNES-1230-inecuaciones",
    },
    {
        "id": "Viernes 17:30",
        "yaml": RAIZ / "guiones/viernes_1730_maxima_ganancia_vertice.yaml",
        "slug": "viernes-1730-maxima-ganancia-vertice",
        "alias": "VIERNES-1730-video-maxima-ganancia-vertice",
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-VIERNES-1730-maxima-ganancia",
    },
    {
        "id": "Viernes 21:15",
        "yaml": RAIZ / "guiones/viernes_2115_fractal_copo_koch.yaml",
        "slug": "viernes-2115-fractal-copo-koch",
        "alias": "VIERNES-2115-noche07-copo-koch",
        "carrusel": False,
        "carrusel_folder": None,
    },
    # ── SÁBADO 28 ──
    {
        "id": "Sábado 12:30",
        "yaml": RAIZ / "guiones/sabado_1230_tres_errores_funcion_inversa.yaml",
        "slug": "sabado-1230-tres-errores-funcion-inversa",
        "alias": "SABADO-1230-video-funcion-inversa",
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-SABADO-1230-funcion-inversa",
    },
    {
        "id": "Sábado 17:30",
        "yaml": RAIZ / "guiones/sabado_1730_interseccion_ejes_10s.yaml",
        "slug": "sabado-1730-interseccion-ejes-10s",
        "alias": "SABADO-1730-video-interseccion-ejes",
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-SABADO-1730-interseccion-ejes",
    },
    {
        "id": "Sábado 21:15",
        "yaml": RAIZ / "guiones/sabado_2115_identidad_euler_poster.yaml",
        "slug": "sabado-2115-identidad-euler-poster",
        "alias": "SABADO-2115-noche08-identidad-euler",
        "carrusel": False,
        "carrusel_folder": None,
    },
    # ── DOMINGO 29 ──
    {
        "id": "Domingo 12:30",
        "yaml": RAIZ / "guiones/domingo_1230_cinco_trampas_demre.yaml",
        "slug": "domingo-1230-cinco-trampas-demre",
        "alias": "DOMINGO-1230-video-5-trampas-demre",
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-DOMINGO-1230-5-trampas",
    },
    {
        "id": "Domingo 17:30",
        "yaml": RAIZ / "guiones/domingo_1730_gestion_tiempos_45s.yaml",
        "slug": "domingo-1730-gestion-tiempos-45s",
        "alias": "DOMINGO-1730-video-ingenieria-de-tiempos",
        "carrusel": False,
        "carrusel_folder": None,
    },
    {
        "id": "Domingo 21:15",
        "yaml": RAIZ / "guiones/domingo_2115_ritual_calma_paes.yaml",
        "slug": "domingo-2115-ritual-calma-paes",
        "alias": "DOMINGO-2115-noche09-ritual-confianza",
        "carrusel": False,
        "carrusel_folder": None,
    },
]


def log(msg: str):
    timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
    linea = f"{timestamp} {msg}"
    print(linea, flush=True)
    with open(RAIZ / "salida/batch_render_paes.log", "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def generar_contact_sheet_video(video_path: Path, output_jpg: Path, duracion: float = 45.0, fps: int = 30):
    """Genera una hoja de contactos 3x3 (9 cuadros) del video vertical."""
    if not video_path.exists():
        return None
    total_frames = int(duracion * fps) if duracion > 0 else 1350
    step = max(1, total_frames // 9)
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", f"select='not(mod(n\\,{step}))',scale=360:640,tile=3x3",
        "-frames:v", "1", "-update", "1", str(output_jpg)
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return output_jpg
    except Exception as e:
        log(f"   ⚠️  No se pudo generar contact sheet de {video_path.name}: {e}")
        return None


def encontrar_video(slug: str) -> Path | None:
    candidatos = [
        RAIZ / f"salida/{slug}/{slug}/{slug}.mp4",
        RAIZ / f"salida/{slug}/{slug}.mp4",
    ]
    for c in candidatos:
        if c.exists() and c.stat().st_size > 500000:
            return c
    # Buscar en subcarpetas
    sub = list((RAIZ / f"salida/{slug}").rglob(f"{slug}.mp4")) if (RAIZ / f"salida/{slug}").exists() else []
    for s in sub:
        if "partial_movie_files" not in str(s) and s.stat().st_size > 500000:
            return s
    return None


def procesar_target(t: dict, index: int, total: int):
    log(f"\n========================================================")
    log(f"▶ [{index}/{total}] PROCESANDO: {t['id']} — {t['slug']}")
    log(f"========================================================")

    yaml_path = t["yaml"]
    slug = t["slug"]
    alias = t["alias"]

    # 1. Cargar guión
    guion = cargar_guion(yaml_path)
    log(f"   Guión cargado: '{guion.titulo.replace(chr(10), ' ')}' | Molde: {guion.molde} | Tema: {guion.tema}")

    # 2. Renderizar o localizar Video
    video_path = encontrar_video(slug) if not FORZAR_RENDER else None
    duracion = 48.0
    if video_path:
        log(f"   ℹ️ Video ya renderizado ({video_path.stat().st_size // 1024} KB): {video_path.name}")
    else:
        log(f"   🎬 Renderizando video 9:16 con Manim (Voz Gemini Charon)...")
        t0 = time.time()
        try:
            resultado = crear_video(
                yaml_path,
                calidad="final",
                proveedor="gemini",
                voz="Charon",
                subtitulos=True,
                carpeta_salida=RAIZ / "salida" / slug,
            )
            video_path = resultado.video
            duracion = resultado.duracion
            log(f"   ✅ Video renderizado en {time.time() - t0:.1f}s | Duración video: {duracion:.1f}s")
        except Exception as e:
            log(f"   ⚠️ Render con voz Gemini Charon falló ({e}). Intentando con voz Edge...")
            resultado = crear_video(
                yaml_path,
                calidad="final",
                proveedor="edge",
                voz="es-CL-LorenzoNeural",
                subtitulos=True,
                carpeta_salida=RAIZ / "salida" / slug,
            )
            video_path = resultado.video
            duracion = resultado.duracion
            log(f"   ✅ Video renderizado con fallback en {time.time() - t0:.1f}s | Duración: {duracion:.1f}s")

    carpeta_video = video_path.parent

    # 3. Generar Kit de Publicación (Portada + Historias + publicacion.md)
    log(f"   📦 Generando Kit de Publicación e Historias...")
    try:
        kit = crear_kit(video_path, con_ia=False)
        log(f"   ✅ Kit generado (portada: {kit.portada.name if kit.portada else 'N/A'}, historias: {len(kit.historias)})")
    except Exception as e:
        log(f"   ⚠️ Aviso en kit: {e}")

    # 4. Carrusel (si aplica)
    if t["carrusel"]:
        log(f"   📑 Generando Carrusel 4:5 (8 láminas) con Slide 7 Formulario...")
        slides = crear_carrusel(carpeta_video, guion)
        hoja_carrusel = crear_hoja_completa(carpeta_video / "carrusel", carpeta_video / "carrusel_hoja_completa.jpg")
        try:
            pdf_form = crear_formulario_pdf(carpeta_video, guion)
        except Exception as e:
            log(f"   ⚠️ Formulario PDF: {e}")
        log(f"   ✅ Carrusel listo: {len(slides)} láminas + Hoja Completa")

    # 5. Generar Contact Sheet del Video (9 cuadros)
    log(f"   📸 Generando Hoja de Contactos (Prueba del Mudo 9 cuadros)...")
    contact_path = carpeta_video / f"contact_{slug}.jpg"
    generar_contact_sheet_video(video_path, contact_path, duracion)

    # 6. Depositar Deliverables en Carpeta Oficial Publicar/
    log(f"   🚚 Depositando archivos en {DIR_PUBLICAR}...")
    DIR_PUBLICAR.mkdir(parents=True, exist_ok=True)
    DIR_CARRUSELES.mkdir(parents=True, exist_ok=True)
    DIR_HISTORIAS.mkdir(parents=True, exist_ok=True)

    # A. Video (.mp4) — Guardar tanto con slug como con alias
    shutil.copy2(video_path, DIR_PUBLICAR / f"{slug}.mp4")
    if alias:
        shutil.copy2(video_path, DIR_PUBLICAR / f"{alias}.mp4")

    # B. Portada (.jpg)
    portada_src = carpeta_video / "portada.jpg"
    if portada_src.exists():
        shutil.copy2(portada_src, DIR_PUBLICAR / f"{slug}-portada.jpg")
        if alias:
            shutil.copy2(portada_src, DIR_PUBLICAR / f"{alias}-portada.jpg")

    # C. Publicación .txt (Para scan.cjs y bots)
    pub_md = carpeta_video / "publicacion.md"
    if pub_md.exists():
        shutil.copy2(pub_md, DIR_PUBLICAR / f"{slug}.txt")
        if alias:
            shutil.copy2(pub_md, DIR_PUBLICAR / f"{alias}.txt")

    # D. Carrusel (8 láminas)
    if t["carrusel"] and (carpeta_video / "carrusel").exists():
        folder_name = t["carrusel_folder"] or f"CARRUSEL-{slug}"
        dest_carrusel_dir = DIR_CARRUSELES / folder_name
        dest_carrusel_dir.mkdir(parents=True, exist_ok=True)
        for s in (carpeta_video / "carrusel").glob("*.png"):
            shutil.copy2(s, dest_carrusel_dir / s.name)
        if (carpeta_video / "carrusel_hoja_completa.jpg").exists():
            shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", dest_carrusel_dir / "carrusel_hoja_completa.jpg")
            shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", DIR_CARRUSELES / f"{slug}-carrusel-hoja-completa.jpg")

    # E. Historias (9:16 safe zone 35%)
    h1 = carpeta_video / "historia_01_encuesta.png"
    h2 = carpeta_video / "historia_02_clases.png"
    if h1.exists():
        shutil.copy2(h1, DIR_HISTORIAS / f"{slug}-historia-01-encuesta.png")
    if h2.exists():
        shutil.copy2(h2, DIR_HISTORIAS / f"{slug}-historia-02-clases.png")

    # F. Contact Sheet a Artifacts y Publicar
    if contact_path and contact_path.exists():
        shutil.copy2(contact_path, DIR_PUBLICAR / f"{slug}-contact-sheet.jpg")
        if DIR_ARTIFACTS.exists():
            shutil.copy2(contact_path, DIR_ARTIFACTS / f"contact_{slug}.jpg")

    log(f"   ✨ COMPLETADO EXITOSAMENTE: {t['id']} — {slug}\n")


def main():
    log("🚀 REANUDANDO PRODUCCIÓN MAESTRA — FIN DE SEMANA PAES (9 CONTENIDOS)")
    t_start = time.time()
    
    DIR_PUBLICAR.mkdir(parents=True, exist_ok=True)
    DIR_CARRUSELES.mkdir(parents=True, exist_ok=True)
    DIR_HISTORIAS.mkdir(parents=True, exist_ok=True)

    total = len(TARGETS)
    for idx, t in enumerate(TARGETS, start=1):
        try:
            procesar_target(t, idx, total)
        except Exception as e:
            log(f"❌ ERROR CRÍTICO EN {t['id']}: {e}")
            import traceback
            log(traceback.format_exc())

    t_total = time.time() - t_start
    log(f"🏁 FIN DE LA PRODUCCIÓN EN LOTE. Tiempo total: {t_total / 60:.1f} minutos.")


if __name__ == "__main__":
    main()
