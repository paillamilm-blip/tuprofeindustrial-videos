#!/usr/bin/env python3
"""Script de renderizado de alta fidelidad y despacho para Viernes 17:30 y 21:15.

Aplica todos los estándares de animación de la Lección 29 Universal,
Prueba del Mudo (Lección 6) y Admisión PAES 2027 (Lección 30).
"""
import os
import sys
import shutil
import time
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

# Configurar rutas de binarios
rutas_bin = ["/Library/TeX/texbin", "/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin"]
path_actual = os.environ.get("PATH", "")
os.environ["PATH"] = ":".join([r for r in rutas_bin if os.path.isdir(r)] + [path_actual])
os.environ["TPI_RAIZ"] = str(RAIZ)

from src.tpi_videos.guion import cargar_guion
from src.tpi_videos.render import crear_video
from src.tpi_videos.publicar import crear_kit
from src.tpi_videos.carrusel import crear_carrusel, crear_hoja_completa, crear_formulario_pdf
from src.tpi_videos.historias import crear_historias

DIR_PUBLICAR_BASE = Path("/Users/documentos/Documents/tuprofeindustrial/Publicar")
DIR_VIERNES = DIR_PUBLICAR_BASE / "VIERNES"
DIR_ARTIFACTS = Path("/Users/documentos/.gemini/antigravity/brain/6e9c90e0-0162-4437-9be1-0e49c7a77ec7")

TARGETS = [
    {
        "id": "Viernes 17:30",
        "yaml": RAIZ / "guiones/viernes_1730_maxima_ganancia_vertice.yaml",
        "slug": "viernes-1730-maxima-ganancia-vertice",
        "alias": "VIERNES-1730-video-maxima-ganancia-vertice",
        "slot_dirs": [DIR_VIERNES / "1730_maxima_ganancia_vertice"],
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-VIERNES-1730-maxima-ganancia",
    },
    {
        "id": "Viernes 21:15",
        "yaml": RAIZ / "guiones/viernes_2115_fractal_copo_koch.yaml",
        "slug": "viernes-2115-fractal-copo-koch",
        "alias": "VIERNES-2115-noche07-copo-koch",
        "slot_dirs": [DIR_VIERNES / "2115_copo_koch", DIR_VIERNES / "2115_fractal_copo_koch"],
        "carrusel": False,
        "carrusel_folder": None,
    },
]

def log(msg: str):
    timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
    print(f"{timestamp} {msg}", flush=True)

def generar_contact_sheet_video(video_path: Path, output_jpg: Path, duracion: float):
    timestamps = [(i + 0.5) * (duracion / 9.0) for i in range(9)]
    select_filter = "+".join([f"eq(n\\,{int(t * 30)})" for t in timestamps])
    vf = f"select='{select_filter}',scale=360:640,tile=3x3"
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", vf,
        "-vsync", "vfr",
        "-q:v", "3",
        str(output_jpg),
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return output_jpg
    except Exception as e:
        log(f"   ⚠️ Contact sheet con filtro falló ({e}), intentando método robusto por fotogramas...")
        tmp_dir = video_path.parent / "tmp_frames"
        tmp_dir.mkdir(exist_ok=True)
        for idx, t in enumerate(timestamps):
            f_path = tmp_dir / f"frame_{idx}.jpg"
            subprocess.run([
                "ffmpeg", "-y", "-ss", f"{t:.2f}",
                "-i", str(video_path),
                "-vframes", "1",
                "-vf", "scale=360:640",
                "-q:v", "3",
                str(f_path)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tile_cmd = [
            "ffmpeg", "-y",
            "-i", str(tmp_dir / "frame_%d.jpg"),
            "-vf", "tile=3x3",
            "-q:v", "3",
            str(output_jpg)
        ]
        subprocess.run(tile_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return output_jpg

def render_target(t: dict):
    log(f"\n========================================================")
    log(f"🎬 RENDERIZANDO: {t['id']} — {t['slug']}")
    log(f"========================================================")
    
    yaml_path = t["yaml"]
    slug = t["slug"]
    alias = t["alias"]
    salida_slug = RAIZ / "salida" / slug
    
    # 0. Limpiar audio anterior si se actualizó el texto/cierre
    voz_cache = salida_slug / "manim" / "voiceovers"
    if voz_cache.exists():
        shutil.rmtree(voz_cache, ignore_errors=True)

    guion = cargar_guion(yaml_path)
    log(f"   Guión cargado: '{guion.titulo.replace(chr(10), ' ')}'")
    
    # 1. Renderizar video con Gemini Charon (o Edge fallback)
    existing_video = salida_slug / slug / f"{slug}.mp4"
    if existing_video.exists() and time.time() - existing_video.stat().st_mtime < 1800:
        log(f"   ⚡ Reutilizando video recién renderizado con éxito ({existing_video.name})")
        video_path = existing_video
        duracion = 45.0
    else:
        t0 = time.time()
        try:
            log(f"   🎙️ Renderizando video con voz Gemini Charon...")
            resultado = crear_video(
                yaml_path,
                calidad="final",
                proveedor="gemini",
                voz="Charon",
                subtitulos=True,
                carpeta_salida=salida_slug,
            )
            video_path = resultado.video
            duracion = resultado.duracion
            log(f"   ✅ Video renderizado en {time.time() - t0:.1f}s | Duración: {duracion:.1f}s")
        except Exception as e:
            log(f"   ⚠️ Gemini Charon falló ({e}). Usando Edge es-CL-LorenzoNeural...")
            resultado = crear_video(
                yaml_path,
                calidad="final",
                proveedor="edge",
                voz="es-CL-LorenzoNeural",
                subtitulos=True,
                carpeta_salida=salida_slug,
            )
            video_path = resultado.video
            duracion = resultado.duracion
            log(f"   ✅ Video renderizado con fallback en {time.time() - t0:.1f}s | Duración: {duracion:.1f}s")

    carpeta_video = video_path.parent

    # 2. Generar Kit (Portada + publicacion.md)
    log(f"   📦 Generando Kit de publicación...")
    try:
        crear_kit(video_path, con_ia=False)
    except Exception as e:
        log(f"   ⚠️ Aviso en kit: {e}")

    # 3. Generar Historias oficiales (Admisión PAES 2027)
    log(f"   📱 Generando Historias 9:16 con safe zone 35% y badge 2027...")
    try:
        historias = crear_historias(carpeta_video, guion)
        log(f"   ✅ Historias generadas: {list(historias.keys())}")
    except Exception as e:
        log(f"   ⚠️ Aviso en historias: {e}")

    # 4. Carrusel (si aplica)
    if t["carrusel"]:
        log(f"   📑 Generando Carrusel 4:5 con Formulario y Slide 8 CTA PAES 2027...")
        slides = crear_carrusel(carpeta_video, guion)
        crear_hoja_completa(carpeta_video / "carrusel", carpeta_video / "carrusel_hoja_completa.jpg")
        try:
            crear_formulario_pdf(carpeta_video, guion)
        except Exception as e:
            log(f"   ⚠️ Formulario PDF: {e}")
        log(f"   ✅ Carrusel listo: {len(slides)} láminas + Hoja Completa")

    # 5. Generar Contact Sheet (Prueba del Mudo)
    log(f"   📸 Generando Hoja de Contactos (Prueba del Mudo 3x3)...")
    contact_path = carpeta_video / f"contact_{slug}.jpg"
    generar_contact_sheet_video(video_path, contact_path, duracion)

    # 6. Despachar a carpetas de Publicar
    for dest_dir in t["slot_dirs"]:
        dest_dir.mkdir(parents=True, exist_ok=True)
        log(f"   🚚 Despachando a slot oficial: {dest_dir}...")
        
        # Video
        shutil.copy2(video_path, dest_dir / f"{alias}.mp4")
        shutil.copy2(video_path, dest_dir / f"{slug}.mp4")
        shutil.copy2(video_path, dest_dir / "video.mp4")

        # Portada
        for p_name in ["portada.jpg", f"{slug}-portada.jpg"]:
            p_src = carpeta_video / p_name
            if p_src.exists():
                shutil.copy2(p_src, dest_dir / "portada.jpg")
                shutil.copy2(p_src, dest_dir / f"{alias}-portada.jpg")
                shutil.copy2(p_src, dest_dir / f"{slug}-portada.jpg")
                break

        # Textos
        pub_md = carpeta_video / "publicacion.md"
        if pub_md.exists():
            shutil.copy2(pub_md, dest_dir / "copy.txt")
            shutil.copy2(pub_md, dest_dir / f"{alias}.txt")
            shutil.copy2(pub_md, dest_dir / f"{slug}.txt")

        # Historias
        h1 = carpeta_video / "historia_01_encuesta.png"
        h2 = carpeta_video / "historia_02_clases.png"
        if h1.exists():
            shutil.copy2(h1, dest_dir / "historia_01_encuesta.png")
            shutil.copy2(h1, dest_dir / f"{alias}-historia-01.png")
            shutil.copy2(h1, dest_dir / f"{slug}-historia-01-encuesta.png")
            if "copo" in slug:
                shutil.copy2(h1, dest_dir / f"{alias}-quiz.png")
        if h2.exists():
            shutil.copy2(h2, dest_dir / "historia_02_clases.png")
            shutil.copy2(h2, dest_dir / f"{alias}-historia-02.png")
            shutil.copy2(h2, dest_dir / f"{slug}-historia-02-clases.png")
            if "copo" in slug:
                shutil.copy2(h2, dest_dir / f"{alias}-clases.png")

        # Carrusel (si aplica)
        if t["carrusel"] and (carpeta_video / "carrusel").exists():
            carrusel_dest = dest_dir / (t["carrusel_folder"] or f"CARRUSEL-{slug}")
            carrusel_dest.mkdir(parents=True, exist_ok=True)
            for s in (carpeta_video / "carrusel").glob("*.png"):
                shutil.copy2(s, carrusel_dest / s.name)
            if (carpeta_video / "carrusel_hoja_completa.jpg").exists():
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", carrusel_dest / "carrusel_hoja_completa.jpg")
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", dest_dir / "carrusel_hoja_completa.jpg")
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", dest_dir / f"{slug}-carrusel-hoja-completa.jpg")
            if (carpeta_video / "formulario_maestro_ingenieria.pdf").exists():
                shutil.copy2(carpeta_video / "formulario_maestro_ingenieria.pdf", dest_dir / "formulario_maestro_ingenieria.pdf")

        # Contact sheet
        if contact_path.exists():
            shutil.copy2(contact_path, dest_dir / "contact_sheet.jpg")
            shutil.copy2(contact_path, dest_dir / f"{slug}-contact-sheet.jpg")

    # Copia a Artifacts
    if contact_path.exists() and DIR_ARTIFACTS.exists():
        shutil.copy2(contact_path, DIR_ARTIFACTS / f"contact_{slug}.jpg")

    log(f"   ✨ COMPLETADO EXITOSAMENTE: {t['id']} — {slug}\n")

def main():
    log("🚀 INICIANDO RENDERIZADO Y ACTUALIZACIÓN MAESTRA DE 17:30 Y 21:15")
    for t in TARGETS:
        render_target(t)
    log("🏁 FINALIZADO CON ÉXITO")

if __name__ == "__main__":
    main()
