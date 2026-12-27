"""Sincroniza un render del motor (MP4 + portada) hacia tuprofeindustrial-web (/grilla).

Uso:
  uv run python scripts/sync_a_grilla.py \\
    --asset-id PAREJA8-TIKTOK-SIGNO \\
    --mp4 salida/pareja8_tiktok_signo/video.mp4 \\
    --portada salida/pareja8_tiktok_signo/portada.png
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from PIL import Image

WEB_REPO = Path("/Users/documentos/Downloads/tuprofeindustrial-web")
VIDEOS_DIR = WEB_REPO / "public" / "motor-assets" / "videos"
PORTADAS_DIR = WEB_REPO / "public" / "motor-assets" / "portadas"
GRILLA_DATA = WEB_REPO / "app" / "grilla" / "grilla-data.ts"


def bake_cover_frame0(mp4_path: Path, cover_jpg: Path) -> None:
    """Inyecta la portada en los primeros 0.20 s del MP4 manteniendo audio y dimensiones exactas."""
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "csv=p=0", str(mp4_path),
    ]).decode().strip()
    w, h, fps_str = probe.split(",")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        cover_mp4 = tmp / "cover.mp4"
        tail_mp4 = tmp / "tail.mp4"
        merged_mp4 = tmp / "merged.mp4"
        concat_txt = tmp / "concat.txt"

        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-t", "0.20", "-i", str(cover_jpg),
            "-f", "lavfi", "-t", "0.20", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-vf", f"scale={w}:{h},fps={fps_str},format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-c:a", "aac", "-b:a", "128k", "-shortest", str(cover_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        subprocess.run([
            "ffmpeg", "-y", "-ss", "0.20", "-i", str(mp4_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(tail_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        concat_txt.write_text(f"file {cover_mp4}\nfile {tail_mp4}\n", encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c", "copy", "-movflags", "+faststart", str(merged_mp4),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.move(str(merged_mp4), str(mp4_path))


def update_grilla_data(asset_id: str, version_tag: str, set_qc_pending: bool = True) -> bool:
    """Actualiza cache-bust (?v=...) y qcDefaultPending en grilla-data.ts para asset_id."""
    text = GRILLA_DATA.read_text(encoding="utf-8")
    updated = re.sub(
        rf'(/motor-assets/(?:videos|portadas)/{re.escape(asset_id)}\.(?:mp4|jpg))(?:\?v=[^"\s]*)?',
        rf"\1?v={version_tag}",
        text,
    )

    if set_qc_pending:
        # Solo en bloques dual (que tienen mp4Label), y solo si no existe ya qcDefaultPending
        pattern = re.compile(
            rf'(mp4Label:\s*"[^"]*{re.escape(asset_id)}\.mp4[^\n]*\n'
            rf'[ \t]*coverUrl:\s*"/motor-assets/portadas/{re.escape(asset_id)}\.jpg\?v={re.escape(version_tag)}",\n)'
            rf'([ \t]+)(?!\s*qcDefaultPending:)',
        )
        updated = pattern.sub(rf"\1\2qcDefaultPending: true,\n\2", updated)

    if updated != text:
        GRILLA_DATA.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Sincroniza MP4 y portada del motor hacia /grilla")
    parser.add_argument("--asset-id", required=True, help="Nombre base del asset (ej. PAREJA8-TIKTOK-SIGNO)")
    parser.add_argument("--mp4", required=True, type=Path, help="Ruta al MP4 renderizado")
    parser.add_argument("--portada", type=Path, help="Ruta a portada.png o portada.jpg")
    parser.add_argument("--version", default=datetime.now().strftime("%Y%m%d%H%M"), help="Tag ?v=...")
    parser.add_argument("--bake-cover", action="store_true", help="Fija la portada en los primeros 0.20 s del MP4")
    parser.add_argument("--no-qc", action="store_true", help="No marcar qcDefaultPending: true")
    parser.add_argument("--forzar", action="store_true", help="Saltar el bloqueo de auditar_video si falla")
    args = parser.parse_args()

    if not args.mp4.exists():
        raise FileNotFoundError(f"No existe el MP4: {args.mp4}")

    if not args.forzar:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
        from tpi_videos.auditoria import auditar_video

        audit = auditar_video(args.mp4)
        if not audit.ok:
            print(f"❌ BLOQUEADO por auditar_video ({args.mp4.name}):")
            for h in audit.hallazgos:
                if h.nivel == "error":
                    print(f"   ✖ [{h.leccion}] {h.mensaje}")
            print("   Corrige el video o usa --forzar si deseas copiarlo igual.")
            raise SystemExit(1)

    portada_src = args.portada or args.mp4.with_name("portada.jpg")
    if not portada_src.exists():
        alt = args.mp4.with_name("portada.png")
        if alt.exists():
            portada_src = alt

    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    PORTADAS_DIR.mkdir(parents=True, exist_ok=True)

    dest_mp4 = VIDEOS_DIR / f"{args.asset_id}.mp4"
    dest_jpg = PORTADAS_DIR / f"{args.asset_id}.jpg"

    if args.mp4.resolve() != dest_mp4.resolve():
        shutil.copy2(args.mp4, dest_mp4)
    if portada_src.exists():
        Image.open(portada_src).convert("RGB").save(dest_jpg, "JPEG", quality=92, optimize=True)
        if args.bake_cover:
            bake_cover_frame0(dest_mp4, dest_jpg)

    changed = update_grilla_data(args.asset_id, args.version, set_qc_pending=not args.no_qc)
    subprocess.run(["node", "scripts/sync-qc-defaults.mjs", "--check"], cwd=WEB_REPO, check=True)
    print(
        f"✅ {args.asset_id} sincronizado -> {dest_mp4.name} + {dest_jpg.name} "
        f"(grilla-data.ts {'actualizado' if changed else 'sin cambios de ruta'}, ?v={args.version})"
    )


if __name__ == "__main__":
    main()
