"""Simulación física 2D de cuerpos rígidos con Pymunk a 30 fps para Manim."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pymunk


@dataclass
class CuerpoConfig:
    nombre: str
    forma: str = "caja"  # "caja" | "circulo" | "poligono"
    masa: float = 1.0
    posicion: tuple[float, float] = (0.0, 2.0)
    velocidad: tuple[float, float] = (0.0, 0.0)
    angulo: float = 0.0
    velocidad_angular: float = 0.0
    radio: float = 0.35
    ancho: float = 0.8
    alto: float = 0.5
    vertices: list[tuple[float, float]] = field(default_factory=list)
    friccion: float = 0.5
    restitucion: float = 0.4
    estatico: bool = False
    color: str = ""


@dataclass
class PlanoConfig:
    p1: tuple[float, float]
    p2: tuple[float, float]
    grosor: float = 0.08
    friccion: float = 0.5
    restitucion: float = 0.3


@dataclass
class SimulacionFisica:
    fps: int
    duracion: float
    cuadros: list[dict[str, tuple[float, float, float]]]
    cuerpos: list[CuerpoConfig]
    planos: list[PlanoConfig]

    def pose_en(self, p: float, nombre: str) -> tuple[float, float, float]:
        """Devuelve (x, y, angulo) interpolado para el progreso normalizado p ∈ [0, 1]."""
        if not self.cuadros:
            return (0.0, 0.0, 0.0)
        p_clamped = max(0.0, min(1.0, float(p)))
        idx_f = p_clamped * (len(self.cuadros) - 1)
        i0 = int(idx_f)
        i1 = min(i0 + 1, len(self.cuadros) - 1)
        frac = idx_f - i0
        x0, y0, a0 = self.cuadros[i0].get(nombre, (0.0, 0.0, 0.0))
        x1, y1, a1 = self.cuadros[i1].get(nombre, (x0, y0, a0))
        return (
            x0 + (x1 - x0) * frac,
            y0 + (y1 - y0) * frac,
            a0 + (a1 - a0) * frac,
        )


def _crear_cuerpo(space: pymunk.Space, cfg: CuerpoConfig) -> pymunk.Body:
    if cfg.estatico:
        body = pymunk.Body(body_type=pymunk.Body.STATIC)
    else:
        if cfg.forma == "circulo":
            momento = pymunk.moment_for_circle(cfg.masa, 0, cfg.radio)
        elif cfg.forma == "poligono" and cfg.vertices:
            momento = pymunk.moment_for_poly(cfg.masa, cfg.vertices)
        else:
            momento = pymunk.moment_for_box(cfg.masa, (cfg.ancho, cfg.alto))
        body = pymunk.Body(cfg.masa, momento)

    body.position = cfg.posicion
    body.angle = cfg.angulo
    if not cfg.estatico:
        body.velocity = cfg.velocidad
        body.angular_velocity = cfg.velocidad_angular

    if cfg.forma == "circulo":
        shape = pymunk.Circle(body, cfg.radio)
    elif cfg.forma == "poligono" and cfg.vertices:
        shape = pymunk.Poly(body, cfg.vertices)
    else:
        shape = pymunk.Poly.create_box(body, (cfg.ancho, cfg.alto))

    shape.friction = cfg.friccion
    shape.elasticity = cfg.restitucion
    space.add(body, shape)
    return body


def simular_fisica(espec: dict[str, Any]) -> SimulacionFisica:
    """Ejecuta la simulación rígida 2D a ``fps`` y exporta trayectorias ``(x, y, angulo)``."""
    fps = max(1, int(espec.get("fps", 30)))
    duracion = max(0.1, float(espec.get("duracion", 3.0)))
    gravedad = tuple(espec.get("gravedad", (0.0, -9.81)))

    space = pymunk.Space()
    space.gravity = (float(gravedad[0]), float(gravedad[1]))
    space.damping = float(espec.get("amortiguamiento", 0.995))

    planos_cfg: list[PlanoConfig] = []
    for pl in espec.get("planos", []):
        p_cfg = PlanoConfig(
            p1=(float(pl["p1"][0]), float(pl["p1"][1])),
            p2=(float(pl["p2"][0]), float(pl["p2"][1])),
            grosor=float(pl.get("grosor", 0.08)),
            friccion=float(pl.get("friccion", 0.5)),
            restitucion=float(pl.get("restitucion", 0.3)),
        )
        seg = pymunk.Segment(space.static_body, p_cfg.p1, p_cfg.p2, p_cfg.grosor * 0.5)
        seg.friction = p_cfg.friccion
        seg.elasticity = p_cfg.restitucion
        space.add(seg)
        planos_cfg.append(p_cfg)

    cuerpos_cfg: list[CuerpoConfig] = []
    bodies: dict[str, pymunk.Body] = {}
    for idx, c_raw in enumerate(espec.get("cuerpos", [])):
        nombre = str(c_raw.get("nombre") or f"cuerpo_{idx}")
        c_cfg = CuerpoConfig(
            nombre=nombre,
            forma=str(c_raw.get("forma", "caja")),
            masa=float(c_raw.get("masa", 1.0)),
            posicion=(float(c_raw.get("posicion", (0.0, 2.0))[0]), float(c_raw.get("posicion", (0.0, 2.0))[1])),
            velocidad=(float(c_raw.get("velocidad", (0.0, 0.0))[0]), float(c_raw.get("velocidad", (0.0, 0.0))[1])),
            angulo=float(c_raw.get("angulo", 0.0)),
            velocidad_angular=float(c_raw.get("velocidad_angular", 0.0)),
            radio=float(c_raw.get("radio", 0.35)),
            ancho=float(c_raw.get("ancho", 0.8)),
            alto=float(c_raw.get("alto", 0.5)),
            vertices=[(float(v[0]), float(v[1])) for v in c_raw.get("vertices", [])],
            friccion=float(c_raw.get("friccion", 0.5)),
            restitucion=float(c_raw.get("restitucion", 0.4)),
            estatico=bool(c_raw.get("estatico", False)),
            color=str(c_raw.get("color", "")),
        )
        bodies[nombre] = _crear_cuerpo(space, c_cfg)
        cuerpos_cfg.append(c_cfg)

    total_cuadros = max(2, int(round(duracion * fps)))
    dt = 1.0 / fps
    substeps = 4
    sub_dt = dt / substeps

    cuadros: list[dict[str, tuple[float, float, float]]] = []
    for frame_idx in range(total_cuadros):
        cuadros.append({
            nombre: (float(body.position.x), float(body.position.y), float(body.angle))
            for nombre, body in bodies.items()
        })
        if frame_idx < total_cuadros - 1:
            for _ in range(substeps):
                space.step(sub_dt)

    return SimulacionFisica(
        fps=fps,
        duracion=duracion,
        cuadros=cuadros,
        cuerpos=cuerpos_cfg,
        planos=planos_cfg,
    )
