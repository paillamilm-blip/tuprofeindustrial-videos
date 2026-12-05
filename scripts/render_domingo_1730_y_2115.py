#!/usr/bin/env python3
"""Script de producción integral y despacho de alta fidelidad para Domingo 17:30 y 21:15.

Aplica rigurosamente:
- Lección 1: Voz Institucional Gemini TTS · Charon.
- Lección 6 y 29: Prueba del Mudo y 6 Componentes Explicativos Universales.
- Lección 27 y 34: Historias 9:16 dinámicas, zonas seguras Meta y contextualización temática.
- Lección 28: Entrega limpia en Publicar/DOMINGO/ (Cero archivos en Desktop).
- Lección 30: Vigencia Académica Oficial ADMISIÓN PAES 2027.
- Lección 32 y 36: Sincronización léxica y foco numérico panorámico sin zoom de ahogo.
- Lección 33: Correspondencia cromática estricta Tema <-> Portada <-> Historias.
"""
import os
import sys
import shutil
import time
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

rutas_bin = ["/Library/TeX/texbin", "/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin"]
path_actual = os.environ.get("PATH", "")
os.environ["PATH"] = ":".join([r for r in rutas_bin if os.path.isdir(r)] + [path_actual])
os.environ["TPI_RAIZ"] = str(RAIZ)

from dotenv import load_dotenv
load_dotenv(RAIZ / ".env")

from src.tpi_videos.guion import cargar_guion
from src.tpi_videos.render import crear_video
from src.tpi_videos.publicar import crear_kit
from src.tpi_videos.carrusel import crear_carrusel, crear_hoja_completa, crear_formulario_pdf
from src.tpi_videos.historias import crear_historias

DIR_PUBLICAR_DOMINGO = Path("/Users/documentos/Documents/tuprofeindustrial/Publicar/DOMINGO")
DIR_WEB_ASSETS = Path("/Users/documentos/Downloads/tuprofeindustrial-web/public/motor-assets")
DIR_ARTIFACTS = Path("/Users/documentos/.gemini/antigravity/brain/b5b4983a-cd49-43e8-897a-fcce71306058")

TARGETS = [
    {
        "id": "Domingo 17:30",
        "yaml": RAIZ / "guiones/domingo_1730_gestion_tiempos_45s.yaml",
        "slug": "domingo-1730-gestion-tiempos-45s",
        "alias": "DOMINGO-1730-video-ingenieria-de-tiempos",
        "web_cover_name": "DOMINGO-1730-portada-ingenieria-de-tiempos.jpg",
        "slot_dirs": [DIR_PUBLICAR_DOMINGO / "1730_ingenieria_de_tiempos"],
        "carrusel": True,
        "carrusel_folder": "CARRUSEL-DOMINGO-1730-gestion-tiempos",
        "web_carrusel_dir": "carrusel-domingo-1730",
        "web_carrusel_sheet": "DOMINGO-1730-carrusel-hoja-completa.jpg",
    },
    {
        "id": "Domingo 21:15",
        "yaml": RAIZ / "guiones/domingo_2115_ritual_calma_paes.yaml",
        "slug": "domingo-2115-ritual-calma-paes",
        "alias": "DOMINGO-2115-noche09-ritual-confianza",
        "web_cover_name": "DOMINGO-2115-portada-ritual-confianza.jpg",
        "slot_dirs": [DIR_PUBLICAR_DOMINGO / "2115_ritual_confianza"],
        "carrusel": False,
        "carrusel_folder": None,
        "web_carrusel_dir": None,
        "web_carrusel_sheet": None,
    },
    {
        "id": "Domingo 23:59",
        "yaml": RAIZ / "guiones/domingo_2359_motivacional_paes.yaml",
        "slug": "domingo-2359-motivacional-paes",
        "alias": "DOMINGO-2359-motivacional-paes",
        "web_cover_name": "DOMINGO-2359-portada-motivacional-paes.jpg",
        "slot_dirs": [DIR_PUBLICAR_DOMINGO / "2359_motivacional_paes"],
        "carrusel": False,
        "carrusel_folder": None,
        "web_carrusel_dir": None,
        "web_carrusel_sheet": None,
    },
]


def log(msg: str) -> None:
    timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
    print(f"{timestamp} {msg}", flush=True)


def generar_contact_sheet_video(video_path: Path, output_jpg: Path, duracion: float) -> Path:
    timestamps = [(i + 0.5) * (duracion / 9.0) for i in range(9)]
    tmp_dir = video_path.parent / "tmp_frames_qc"
    tmp_dir.mkdir(exist_ok=True)
    for idx, t in enumerate(timestamps):
        f_path = tmp_dir / f"frame_{idx}.jpg"
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{t:.2f}",
                "-i", str(video_path),
                "-vframes", "1",
                "-vf", "scale=360:640",
                "-q:v", "2",
                str(f_path),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tmp_dir / "frame_%d.jpg"),
            "-vf", "tile=3x3",
            "-q:v", "2",
            str(output_jpg),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return output_jpg


def render_target(t: dict) -> dict:
    log("========================================================")
    log(f"🎬 PRODUCIENDO: {t['id']} — {t['slug']}")
    log("========================================================")

    yaml_path = t["yaml"]
    slug = t["slug"]
    alias = t["alias"]
    salida_slug = RAIZ / "salida" / slug

    # Preservar voiceovers de Gemini Charon ya generados en esta sesión, limpiando solo imágenes previas
    for old_f in ["portada.jpg", "carrusel_hoja_completa.jpg", "historia_01_encuesta.png", "historia_02_clases.png"]:
        p_old = salida_slug / slug / old_f
        if p_old.exists():
            p_old.unlink(missing_ok=True)

    guion = cargar_guion(yaml_path)
    log(f"   Guion validado: '{guion.titulo.replace(chr(10), ' ')}' | Molde: {guion.molde} | Tema: {guion.tema}")

    t0 = time.time()
    proveedor_usado = "gemini (Charon)"
    try:
        log("   🎙️ Renderizando video HD 1080x1920 con voz institucional Gemini Charon...")
        resultado = crear_video(
            yaml_path,
            calidad="final",
            proveedor="gemini",
            voz="Charon",
            subtitulos=True,
            carpeta_salida=salida_slug,
        )
    except Exception as e:
        log(f"   ⚠️ Intento 1 reportó ({e}). Reintentando con Gemini Charon tras 4s...")
        time.sleep(4)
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
    log(f"   ✅ Video completado en {time.time() - t0:.1f}s | Duración: {duracion:.1f}s | Voz: {proveedor_usado}")

    carpeta_video = video_path.parent

    # Kit de publicación (portada + publicacion.md)
    log("   📦 Generando Portada Cromática y Kit de publicación...")
    crear_kit(video_path, con_ia=False)

    # Historias 9:16 (Admisión PAES 2027)
    log("   📱 Generando Historias 9:16 dinámicas (Encuesta A/B + Tutorías $20k)...")
    historias = crear_historias(carpeta_video, guion)
    log(f"   ✅ Historias listas: {list(historias.keys())}")

    # Carrusel 4:5 (si aplica)
    if t["carrusel"]:
        log("   📑 Generando Carrusel 8 Láminas 4:5 + Hoja Completa + Formulario PDF...")
        slides = crear_carrusel(carpeta_video, guion)
        crear_hoja_completa(carpeta_video / "carrusel", carpeta_video / "carrusel_hoja_completa.jpg")
        try:
            crear_formulario_pdf(carpeta_video, guion)
        except Exception as e:
            log(f"   ⚠️ Nota en formulario PDF: {e}")
        log(f"   ✅ Carrusel completado: {len(slides)} láminas")

    # Contact Sheet 3x3 (Prueba del Mudo)
    log("   📸 Generando Hoja de Control de Calidad 3x3 (Prueba del Mudo)...")
    contact_path = carpeta_video / f"contact_{slug}.jpg"
    generar_contact_sheet_video(video_path, contact_path, duracion)

    # Despacho a Publicar/DOMINGO/
    portada_src = carpeta_video / "portada.jpg"
    if not portada_src.exists():
        portada_src = carpeta_video / f"{slug}-portada.jpg"

    for dest_dir in t["slot_dirs"]:
        dest_dir.mkdir(parents=True, exist_ok=True)
        log(f"   🚚 Despachando a {dest_dir}...")

        shutil.copy2(video_path, dest_dir / f"{alias}.mp4")
        shutil.copy2(video_path, dest_dir / f"{slug}.mp4")
        shutil.copy2(video_path, dest_dir / "video.mp4")

        if portada_src.exists():
            shutil.copy2(portada_src, dest_dir / "portada.jpg")
            shutil.copy2(portada_src, dest_dir / f"{alias}-portada.jpg")
            shutil.copy2(portada_src, dest_dir / f"{slug}-portada.jpg")

        pub_md = carpeta_video / "publicacion.md"
        if pub_md.exists():
            shutil.copy2(pub_md, dest_dir / "copy.txt")
            shutil.copy2(pub_md, dest_dir / f"{alias}.txt")
            shutil.copy2(pub_md, dest_dir / f"{slug}.txt")

        h1 = carpeta_video / "historia_01_encuesta.png"
        h2 = carpeta_video / "historia_02_clases.png"
        if h1.exists():
            shutil.copy2(h1, dest_dir / "historia_01_encuesta.png")
            shutil.copy2(h1, dest_dir / f"{alias}-historia-01.png")
            shutil.copy2(h1, dest_dir / f"{slug}-historia-01-encuesta.png")
        if h2.exists():
            shutil.copy2(h2, dest_dir / "historia_02_clases.png")
            shutil.copy2(h2, dest_dir / f"{alias}-historia-02.png")
            shutil.copy2(h2, dest_dir / f"{slug}-historia-02-clases.png")

        if t["carrusel"] and (carpeta_video / "carrusel").exists():
            carrusel_dest = dest_dir / t["carrusel_folder"]
            carrusel_dest.mkdir(parents=True, exist_ok=True)
            for s in (carpeta_video / "carrusel").glob("*.png"):
                shutil.copy2(s, carrusel_dest / s.name)
            if (carpeta_video / "carrusel_hoja_completa.jpg").exists():
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", carrusel_dest / "carrusel_hoja_completa.jpg")
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", dest_dir / "carrusel_hoja_completa.jpg")
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", dest_dir / f"{slug}-carrusel-hoja-completa.jpg")
            if (carpeta_video / "formulario_maestro_ingenieria.pdf").exists():
                shutil.copy2(carpeta_video / "formulario_maestro_ingenieria.pdf", dest_dir / "formulario_maestro_ingenieria.pdf")

        if contact_path.exists():
            shutil.copy2(contact_path, dest_dir / "contact_sheet.jpg")
            shutil.copy2(contact_path, dest_dir / f"{slug}-contact-sheet.jpg")
            shutil.copy2(contact_path, dest_dir / f"{alias}-contact-sheet.jpg")

    # Sincronización directa con Web Assets (Grilla Móvil)
    if DIR_WEB_ASSETS.exists():
        log("   🌐 Actualizando motor-assets de la Grilla Web...")
        (DIR_WEB_ASSETS / "videos").mkdir(parents=True, exist_ok=True)
        (DIR_WEB_ASSETS / "portadas").mkdir(parents=True, exist_ok=True)
        (DIR_WEB_ASSETS / "historias").mkdir(parents=True, exist_ok=True)

        shutil.copy2(video_path, DIR_WEB_ASSETS / "videos" / f"{alias}.mp4")
        if portada_src.exists():
            shutil.copy2(portada_src, DIR_WEB_ASSETS / "portadas" / t["web_cover_name"])
        if (carpeta_video / "historia_01_encuesta.png").exists():
            shutil.copy2(carpeta_video / "historia_01_encuesta.png", DIR_WEB_ASSETS / "historias" / f"{slug}-historia-01-encuesta.png")
        if (carpeta_video / "historia_02_clases.png").exists():
            shutil.copy2(carpeta_video / "historia_02_clases.png", DIR_WEB_ASSETS / "historias" / f"{slug}-historia-02-clases.png")
        if t["carrusel"] and (carpeta_video / "carrusel").exists():
            web_c_dir = DIR_WEB_ASSETS / t["web_carrusel_dir"]
            web_c_dir.mkdir(parents=True, exist_ok=True)
            for s in (carpeta_video / "carrusel").glob("*.png"):
                shutil.copy2(s, web_c_dir / s.name)
            if (carpeta_video / "carrusel_hoja_completa.jpg").exists():
                shutil.copy2(carpeta_video / "carrusel_hoja_completa.jpg", DIR_WEB_ASSETS / t["web_carrusel_sheet"])

    # Copia a Artifacts para mostrar en el reporte QC
    if DIR_ARTIFACTS.exists():
        if contact_path.exists():
            shutil.copy2(contact_path, DIR_ARTIFACTS / f"qc_contact_{slug}.jpg")
        if portada_src.exists():
            shutil.copy2(portada_src, DIR_ARTIFACTS / f"qc_portada_{slug}.jpg")
        if (carpeta_video / "historia_01_encuesta.png").exists():
            shutil.copy2(carpeta_video / "historia_01_encuesta.png", DIR_ARTIFACTS / f"qc_h1_{slug}.png")
        if (carpeta_video / "historia_02_clases.png").exists():
            shutil.copy2(carpeta_video / "historia_02_clases.png", DIR_ARTIFACTS / f"qc_h2_{slug}.png")

    log(f"   ✨ FINALIZADO: {t['id']} ({duracion:.1f}s)\n")
    return {"id": t["id"], "slug": slug, "duracion": duracion, "voz": proveedor_usado}


def main() -> None:
     target_filter = sys.argv[1] if len(sys.argv) > 1 else "all"
     log(f"🚀 INICIANDO PRODUCCIÓN DOMINGO (filtro={target_filter})")
     for t in TARGETS:
         if target_filter == "all" or target_filter in t["slug"] or target_filter in t["id"]:
             render_target(t)
     log("🏁 PRODUCCIÓN COMPLETA")


if __name__ == "__main__":
    main()
