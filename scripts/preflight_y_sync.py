"""Pre-vuelo obligatorio y sincronización automática Motor → Grilla.

Uso solo pre-vuelo:
  uv run python scripts/preflight_y_sync.py

Uso con lote de render y sincronización al terminar:
  uv run python scripts/preflight_y_sync.py \\
    --render-cmd "uv run python scripts/batch_render_fin_de_semana.py" \\
    --sync PAREJA8-TIKTOK-SIGNO:salida/pareja8_tiktok/video.mp4:salida/pareja8_tiktok/portada.png
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITES_PREFLIGHT = [
    "pruebas/test_blindaje.py",
    "pruebas/test_blindaje_grilla.py",
    "pruebas/test_parametros_pilar.py",
    "pruebas/test_pilares.py",
    "pruebas/test_moldes.py",
    "pruebas/test_conductas.py",
    "pruebas/test_acento_heredado.py",
]


def validar_todos_los_yamls(patron: str | None = None, estricto: bool = False) -> int:
    """Valida todos los guiones/*.yaml con blindaje completo (esquema, tex:, asesor, cancelar, MP4)."""
    from tpi_videos.blindaje import validar_lote_guiones

    resultados = validar_lote_guiones(
        ROOT / "guiones",
        salida_dir=ROOT / "salida",
        patron=patron,
    )
    errores = [r for r in resultados if r.errores]
    avisos = [r for r in resultados if r.avisos]

    if errores:
        print(f"❌ Fallaron {len(errores)}/{len(resultados)} YAMLs en guiones/:")
        for r in errores:
            for e in r.errores:
                print(f"  - {r.ruta.name}: {e}")
        sys.exit(1)

    if avisos:
        print(f"⚠️  {len(avisos)} guiones con avisos de blindaje:")
        for r in avisos:
            print(f"  - {r.ruta.name}: {'; '.join(r.avisos)}")
        if estricto:
            print("❌ Modo --estricto activo: deteniendo antes de renderizar/exportar.")
            sys.exit(1)

    print(f"✅ Pre-vuelo YAMLs: {len(resultados)}/{len(resultados)} válidos.")
    return len(resultados)


def correr_suites_criticas() -> None:
    """Ejecuta la suite de blindaje, pilares, moldes, conductas y contraste."""
    cmd = [sys.executable, "-m", "unittest", *SUITES_PREFLIGHT, "-q"]
    subprocess.run(cmd, cwd=ROOT, check=True)
    print(f"✅ Pre-vuelo tests: {len(SUITES_PREFLIGHT)} suites en verde.")


def sincronizar_salidas(specs: list[str]) -> None:
    """Llama a scripts/sync_a_grilla.py --bake-cover para cada ASSET_ID:MP4[:PORTADA]."""
    for spec in specs:
        partes = spec.split(":")
        if len(partes) not in (2, 3):
            raise ValueError(f"Formato inválido para --sync: {spec!r} (usa ASSET_ID:MP4[:PORTADA])")
        asset_id, mp4 = partes[0], partes[1]
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "sync_a_grilla.py"),
            "--asset-id",
            asset_id,
            "--mp4",
            mp4,
            "--bake-cover",
        ]
        if len(partes) == 3:
            cmd.extend(["--portada", partes[2]])
        subprocess.run(cmd, cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pre-vuelo (YAMLs + blindaje + pilares) y sincronización final a /grilla"
    )
    parser.add_argument("--render-cmd", help="Comando de lote a ejecutar si el pre-vuelo pasa")
    parser.add_argument("--solo", help="Filtrar YAMLs por subcadena del nombre")
    parser.add_argument("--estricto", action="store_true", help="Frenar también si hay avisos de blindaje")
    parser.add_argument(
        "--sync",
        action="append",
        default=[],
        help="Salida a sincronizar al terminar: ASSET_ID:MP4[:PORTADA]",
    )
    args = parser.parse_args()

    validar_todos_los_yamls(patron=args.solo, estricto=args.estricto)
    correr_suites_criticas()

    if args.render_cmd:
        print(f"🎬 Ejecutando lote: {args.render_cmd}")
        subprocess.run(args.render_cmd, cwd=ROOT, shell=True, check=True)

    if args.sync:
        sincronizar_salidas(args.sync)


if __name__ == "__main__":
    main()
