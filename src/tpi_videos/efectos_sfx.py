"""Síntesis y mezcla ligera de efectos sonoros cortos (SFX) asociados a eventos del guion (2D y 3D).

Eventos soportados globalmente en ``linea_de_tiempo.json`` (``eventos_sfx``):
- ``tab_click``: clic limpio y sutil al avanzar de pestaña activa (``consola_pasos``).
- ``cambio_paso``: transición suave al cambiar de paso.
- ``alerta_error``: pulso seco de advertencia al tachar un mito o error.
- ``error_fatal``: golpe grave breve al marcar el error fatal (``consola_error``).
- ``revelacion_resultado``: acorde armónico breve al revelar el resultado final.
- ``cuenta_atras``: pulso de inicio de barra regresiva de 5 segundos.
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np

FRECUENCIA = 48_000


def _clip_click() -> np.ndarray:
    t = np.arange(int(0.038 * FRECUENCIA)) / FRECUENCIA
    freq = 1350.0 + 1100.0 * np.exp(-t / 0.008)
    onda = np.sin(2 * np.pi * np.cumsum(freq) / FRECUENCIA)
    env = np.minimum(1.0, t / 0.002) * np.exp(-t / 0.011)
    return onda * env * 0.28


def _clip_cambio_paso() -> np.ndarray:
    t = np.arange(int(0.095 * FRECUENCIA)) / FRECUENCIA
    onda = 0.65 * np.sin(2 * np.pi * 540.0 * t) + 0.35 * np.sin(2 * np.pi * 810.0 * t)
    env = np.minimum(1.0, t / 0.008) * np.exp(-t / 0.032)
    return onda * env * 0.20


def _clip_alerta_error() -> np.ndarray:
    t = np.arange(int(0.13 * FRECUENCIA)) / FRECUENCIA
    freq = 210.0 - 65.0 * (t / max(t[-1], 1e-6))
    fase = 2 * np.pi * np.cumsum(freq) / FRECUENCIA
    onda = np.sin(fase) + 0.35 * np.sin(2 * fase)
    env = np.minimum(1.0, t / 0.003) * np.exp(-t / 0.045)
    return onda * env * 0.30


def _clip_error_fatal() -> np.ndarray:
    t = np.arange(int(0.20 * FRECUENCIA)) / FRECUENCIA
    freq = 155.0 * np.exp(-t / 0.075) + 52.0
    fase = 2 * np.pi * np.cumsum(freq) / FRECUENCIA
    golpe = np.sin(fase) + 0.4 * np.sin(2.5 * fase)
    env = np.minimum(1.0, t / 0.0025) * np.exp(-t / 0.065)
    return golpe * env * 0.40


def _clip_revelacion() -> np.ndarray:
    t = np.arange(int(0.28 * FRECUENCIA)) / FRECUENCIA
    # Tríada mayor luminosa (C5 - E5 - G5)
    onda = (
        0.45 * np.sin(2 * np.pi * 523.25 * t)
        + 0.35 * np.sin(2 * np.pi * 659.25 * t)
        + 0.28 * np.sin(2 * np.pi * 783.99 * t)
    )
    env = np.minimum(1.0, t / 0.010) * np.exp(-t / 0.095)
    return onda * env * 0.24


def _clip_cuenta_atras() -> np.ndarray:
    # 5 pulsos suaves de reloj de 1 segundo (0..4 s) para acompañar la barra regresiva
    dur_pulso = int(0.045 * FRECUENCIA)
    t_p = np.arange(dur_pulso) / FRECUENCIA
    pulso = np.sin(2 * np.pi * 880.0 * t_p) * np.minimum(1.0, t_p / 0.002) * np.exp(-t_p / 0.014) * 0.24
    total = np.zeros(int(4.2 * FRECUENCIA))
    for seg in range(5):
        ini = int(seg * FRECUENCIA)
        fin = min(len(total), ini + dur_pulso)
        if fin > ini:
            escala = 1.25 if seg == 4 else 1.0
            total[ini:fin] += pulso[: fin - ini] * escala
    return total


_GENERADORES = {
    "tab_click": _clip_click,
    "cambio_paso": _clip_cambio_paso,
    "alerta_error": _clip_alerta_error,
    "error_fatal": _clip_error_fatal,
    "revelacion_resultado": _clip_revelacion,
    "cuenta_atras": _clip_cuenta_atras,
}


def generar_pista_sfx(
    eventos: list[dict[str, Any]] | None,
    duracion_total: float,
    destino: Path,
) -> Path | None:
    """Sintetiza ``sfx.wav`` alineado a la línea de tiempo; devuelve ``None`` si no hay eventos."""
    if not eventos or duracion_total <= 0.1:
        return None
    n_muestras = max(1, int(round((duracion_total + 0.5) * FRECUENCIA)))
    pista = np.zeros(n_muestras, dtype=np.float32)
    puso_alguno = False

    for ev in eventos:
        tipo = str(ev.get("tipo", "")).strip()
        gen = _GENERADORES.get(tipo)
        if gen is None:
            continue
        t_ini = max(0.0, float(ev.get("tiempo", 0.0)))
        idx_ini = int(round(t_ini * FRECUENCIA))
        if idx_ini >= n_muestras:
            continue
        clip = gen().astype(np.float32)
        idx_fin = min(n_muestras, idx_ini + len(clip))
        pista[idx_ini:idx_fin] += clip[: idx_fin - idx_ini]
        puso_alguno = True

    if not puso_alguno:
        return None

    pista = np.clip(pista, -0.95, 0.95)
    pcm = (pista * 32767.0).astype(np.int16)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(destino), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(FRECUENCIA)
        wf.writeframes(pcm.tobytes())
    return destino
