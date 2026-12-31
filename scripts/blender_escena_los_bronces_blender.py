"""Escena 2.5D en Blender para 'Los Bronces: 3 Escenas de la Falla' (9:16, 1080x1920, 30 fps).

Se ejecuta en modo headless:
    blender --background --python scripts/blender_escena_los_bronces.py -- <carpeta_trabajo>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Extraer argumentos despues de '--'
argv = sys.argv
if "--" not in argv:
    raise SystemExit("Uso: blender --background --python blender_escena_los_bronces.py -- <carpeta_trabajo>")
WORK_DIR = Path(argv[argv.index("--") + 1]).resolve()
LAYERS_DIR = WORK_DIR / "capas"
TIMELINE = json.loads((WORK_DIR / "timeline.json").read_text(encoding="utf-8"))

FPS = 30
RES_X = 1080
RES_Y = 1920


def limpiar_escena() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def elegir_motor_eevee() -> str:
    scene = bpy.context.scene
    for candidato in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = candidato
            return candidato
        except TypeError:
            continue
    scene.render.engine = "CYCLES"
    return "CYCLES"


def crear_material_imagen(
    nombre: str,
    ruta_img: Path,
    *,
    alpha_inicial: float = 1.0,
    uv_scroll: bool = False,
) -> tuple[bpy.types.Material, bpy.types.ShaderNodeValue, bpy.types.ShaderNodeMapping | None]:
    mat = bpy.data.materials.new(name=nombre)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)

    # Usamos Emission + Transparent BSDF mezclados con alpha para color exacto sin lavado por luz
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (380, 0)
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (140, 120)
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.location = (140, -60)
    emis.inputs["Strength"].default_value = 1.0

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-260, 0)
    img = bpy.data.images.load(str(ruta_img), check_existing=True)
    tex.image = img
    tex.extension = "REPEAT" if uv_scroll else "CLIP"

    mapping = None
    if uv_scroll:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        coord.location = (-680, 0)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-480, 0)
        nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    val_alpha = nt.nodes.new("ShaderNodeValue")
    val_alpha.location = (-40, 220)
    val_alpha.outputs[0].default_value = alpha_inicial

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.location = (160, 220)

    nt.links.new(tex.outputs["Color"], emis.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mult.inputs[0])
    nt.links.new(val_alpha.outputs[0], mult.inputs[1])
    nt.links.new(mult.outputs[0], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    return mat, val_alpha, mapping


def crear_plano(
    nombre: str,
    ruta_img: Path,
    ancho: float,
    alto: float,
    pos: tuple[float, float, float],
    *,
    alpha_inicial: float = 1.0,
    uv_scroll: bool = False,
) -> tuple[bpy.types.Object, bpy.types.ShaderNodeValue, bpy.types.ShaderNodeMapping | None]:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=pos)
    obj = bpy.context.active_object
    obj.name = nombre
    obj.scale = (ancho, alto, 1.0)
    mat, val_alpha, mapping = crear_material_imagen(
        f"Mat_{nombre}", ruta_img, alpha_inicial=alpha_inicial, uv_scroll=uv_scroll
    )
    obj.data.materials.append(mat)
    return obj, val_alpha, mapping


def iterar_fcurves(action: bpy.types.Action):
    if hasattr(action, "fcurves"):
        yield from action.fcurves
        return
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for cb in getattr(strip, "channelbags", ()):
                yield from getattr(cb, "fcurves", ())


def keyframe_ease_out(fcurve: bpy.types.FCurve) -> None:
    for kp in fcurve.keyframe_points:
        kp.interpolation = "BEZIER"
        kp.easing = "EASE_OUT"


def animar_alpha(val_node: bpy.types.ShaderNodeValue, frame_ini: int, frame_fin: int, a0: float, a1: float) -> None:
    out = val_node.outputs[0]
    out.default_value = a0
    out.keyframe_insert(data_path="default_value", frame=frame_ini)
    out.default_value = a1
    out.keyframe_insert(data_path="default_value", frame=frame_fin)


def animar_loc(obj: bpy.types.Object, frame: int, loc: tuple[float, float, float]) -> None:
    obj.location = Vector(loc)
    obj.keyframe_insert(data_path="location", frame=frame)


def animar_scale(obj: bpy.types.Object, frame: int, scale: tuple[float, float, float]) -> None:
    obj.scale = Vector(scale)
    obj.keyframe_insert(data_path="scale", frame=frame)


def f_de_s(seg: float) -> int:
    return max(1, int(round(seg * FPS)) + 1)


def main() -> None:
    limpiar_escena()
    scene = bpy.context.scene
    motor = elegir_motor_eevee()
    print(f"Blender {bpy.app.version_string} · Motor: {motor}")
    if hasattr(scene, "eevee"):
        for attr, val in (
            ("taa_render_samples", 1),
            ("use_shadows", False),
            ("use_raytracing", False),
            ("use_gtao", False),
            ("use_bloom", False),
        ):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, val)

    total_seg = float(TIMELINE["total"])
    total_frames = int(math.ceil(total_seg * FPS))
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = FPS
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"

    # Mundo oscuro minimalista (#0B0F17)
    world = bpy.data.worlds.new("MundoTPI")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.043, 0.059, 0.090, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # Camara (lente 50mm, sensor horizontal 36mm -> en 9:16 1080x1920, sensor vertical manda)
    bpy.ops.object.camera_add(location=(0.0, 5.2, 16.0))
    cam = bpy.context.active_object
    cam.name = "CamaraPrincipal"
    cam.data.lens = 50.0
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    cam.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera = cam

    # Fondo blueprint cuadriculado (Z = 0.0)
    crear_plano("FondoBlueprint", LAYERS_DIR / "fondo_grid.png", 16.0, 28.0, (0.0, 0.0, 0.0))

    # --- CAPA 1 (Z = 0.15): Header y Footer ---
    titulo, a_titulo, _ = crear_plano(
        "TituloPrincipal", LAYERS_DIR / "titulo_header.png", 9.6, 2.5, (-0.45, 7.6, 0.15), alpha_inicial=0.0
    )
    footer, a_footer, _ = crear_plano(
        "PieFuente", LAYERS_DIR / "footer_fuente.png", 9.6, 1.8, (0.0, -7.8, 0.15), alpha_inicial=0.0
    )

    # --- CAPA 2 (Z = 0.30): Tarjetas e ilustraciones fijas ---
    crear_plano("Tarjeta1", LAYERS_DIR / "tarjeta_1.png", 9.4, 4.3, (0.0, 3.6, 0.30))
    crear_plano("Tarjeta2", LAYERS_DIR / "tarjeta_2.png", 9.4, 4.3, (0.0, -1.2, 0.30))
    crear_plano("Tarjeta3", LAYERS_DIR / "tarjeta_3.png", 9.4, 4.3, (0.0, -6.0, 0.30))

    # --- CAPA 3 (Z = 0.50): Chips, alertas, ecuaciones, badges ---
    chip_dato, _, _ = crear_plano("ChipDato", LAYERS_DIR / "chip_dato.png", 2.0, 0.72, (3.3, 8.6, 0.50))

    # Escena 1 overlays
    alerta_amarilla, a_warn, _ = crear_plano(
        "AlertaAmarilla", LAYERS_DIR / "e1_warn.png", 1.1, 1.1, (-2.6, 4.3, 0.50), alpha_inicial=0.0
    )
    caja_deficit, a_def, _ = crear_plano(
        "CajaDeficit", LAYERS_DIR / "e1_deficit.png", 4.6, 1.35, (2.0, 4.1, 0.35), alpha_inicial=0.0
    )
    badge_86, a_86, _ = crear_plano(
        "Badge86", LAYERS_DIR / "e1_badge_86.png", 3.6, 0.85, (2.1, 2.35, 0.50), alpha_inicial=0.0
    )

    # Escena 2 overlays
    caja_eq, a_eq, _ = crear_plano(
        "CajaEcuacion", LAYERS_DIR / "e2_ecuacion.png", 4.4, 1.35, (-2.0, -2.0, 0.50), alpha_inicial=0.0
    )
    badge_fe, a_fe, _ = crear_plano(
        "BadgeFe", LAYERS_DIR / "e2_fe.png", 2.4, 0.72, (2.3, -0.4, 0.42), alpha_inicial=0.0
    )
    badge_cu, a_cu, _ = crear_plano(
        "BadgeCu", LAYERS_DIR / "e2_cu.png", 2.4, 0.72, (2.3, -1.2, 0.42), alpha_inicial=0.0
    )
    badge_as, a_as, _ = crear_plano(
        "BadgeAs", LAYERS_DIR / "e2_as.png", 2.4, 0.72, (2.3, -2.0, 0.42), alpha_inicial=0.0
    )

    # Escena 3 overlays
    x_mapocho, a_xmap, _ = crear_plano(
        "XMapocho", LAYERS_DIR / "e3_x_mapocho.png", 1.15, 1.15, (-2.1, -5.8, 0.50), alpha_inicial=0.0
    )
    caja_paralizacion, a_par, _ = crear_plano(
        "Paralizacion", LAYERS_DIR / "e3_paralizacion.png", 4.5, 1.6, (2.0, -5.7, 0.10), alpha_inicial=0.0
    )

    # --- CAPA 4 (Z = 0.65): Flujos animados ---
    flujo_e1, a_flujo1, map_flujo1 = crear_plano(
        "FlujoE1", LAYERS_DIR / "e1_flujo_particulas.png", 3.4, 1.5, (-2.2, 3.3, 0.65), alpha_inicial=0.0, uv_scroll=True
    )
    derrame_e2, a_derrame2, map_derrame2 = crear_plano(
        "DerrameE2", LAYERS_DIR / "e2_derrame_uv.png", 1.8, 2.0, (0.2, -1.7, 0.65), alpha_inicial=0.0, uv_scroll=True
    )

    # --- TIMELINE DE KEYFRAMES SINCRONIZADOS A LA VOZ ---
    t_g0, t_g1 = TIMELINE["gancho"]
    t_10, t_11 = TIMELINE["escena1"]
    t_20, t_21 = TIMELINE["escena2"]
    t_30, t_31 = TIMELINE["escena3"]

    # 1. GANCHO: camara avanza en Z encuadrando parte superior
    animar_loc(cam, f_de_s(t_g0), (0.0, 5.2, 16.0))
    animar_loc(cam, f_de_s(t_g1 - 0.2), (0.0, 5.0, 14.3))

    # Titulo entra con deslizamiento corto en X y opacidad 0->1
    animar_loc(titulo, f_de_s(0.0), (-0.65, 7.6, 0.15))
    animar_loc(titulo, f_de_s(0.55), (0.0, 7.6, 0.15))
    animar_alpha(a_titulo, f_de_s(0.0), f_de_s(0.55), 0.0, 1.0)

    # Chip DATO micro-escala 1.0 -> 1.08 -> 1.0
    animar_scale(chip_dato, f_de_s(0.2), (2.0, 0.72, 1.0))
    animar_scale(chip_dato, f_de_s(0.5), (2.16, 0.78, 1.0))
    animar_scale(chip_dato, f_de_s(0.85), (2.0, 0.72, 1.0))

    # 2. ESCENA 1: camara baja en Y hacia tarjeta 1 y pan lateral en X
    animar_loc(cam, f_de_s(t_10), (0.0, 4.0, 14.2))
    animar_loc(cam, f_de_s(t_10 + 1.2), (-0.55, 3.6, 13.8))
    animar_loc(cam, f_de_s(t_11 - 0.5), (0.45, 3.5, 13.8))

    animar_alpha(a_warn, f_de_s(t_10 + 0.3), f_de_s(t_10 + 0.6), 0.0, 1.0)
    animar_alpha(a_flujo1, f_de_s(t_10 + 0.4), f_de_s(t_10 + 0.8), 0.0, 1.0)

    # Pulso de alerta amarilla
    for k in range(5):
        tk = t_10 + 0.8 + k * 1.4
        if tk + 0.6 < t_11:
            animar_scale(alerta_amarilla, f_de_s(tk), (1.1, 1.1, 1.0))
            animar_scale(alerta_amarilla, f_de_s(tk + 0.25), (1.22, 1.22, 1.0))
            animar_scale(alerta_amarilla, f_de_s(tk + 0.55), (1.1, 1.1, 1.0))

    # Recuadro rojo deficit pop-in en Z con leve rebote
    t_def = t_10 + (t_11 - t_10) * 0.58
    animar_alpha(a_def, f_de_s(t_def), f_de_s(t_def + 0.2), 0.0, 1.0)
    animar_loc(caja_deficit, f_de_s(t_def), (2.0, 4.1, 0.35))
    animar_loc(caja_deficit, f_de_s(t_def + 0.25), (2.0, 4.1, 0.58))
    animar_loc(caja_deficit, f_de_s(t_def + 0.45), (2.0, 4.1, 0.50))

    # Etiqueta +86,7%
    t_b86 = t_10 + (t_11 - t_10) * 0.42
    animar_alpha(a_86, f_de_s(t_b86), f_de_s(t_b86 + 0.35), 0.0, 1.0)

    # 3. ESCENA 2: baja a tarjeta 2, acerca en Z a ecuacion y panea en X hacia Fe, Cu, As
    animar_loc(cam, f_de_s(t_20), (0.0, -1.0, 14.0))
    animar_loc(cam, f_de_s(t_20 + 2.0), (-0.6, -1.3, 13.2))
    animar_loc(cam, f_de_s(t_20 + (t_21 - t_20) * 0.60), (0.65, -1.2, 13.5))
    animar_loc(cam, f_de_s(t_21 - 0.3), (0.4, -1.2, 13.8))

    animar_alpha(a_derrame2, f_de_s(t_20 + 0.3), f_de_s(t_20 + 0.7), 0.0, 1.0)

    # Ecuacion escala 0 -> 1
    t_eq = t_20 + (t_21 - t_20) * 0.28
    animar_alpha(a_eq, f_de_s(t_eq), f_de_s(t_eq + 0.15), 0.0, 1.0)
    animar_scale(caja_eq, f_de_s(t_eq), (0.05, 0.05, 1.0))
    animar_scale(caja_eq, f_de_s(t_eq + 0.4), (4.4, 1.35, 1.0))

    # Fe, Cu, As escalonadas (~0.25s entre cada una) avanzando en Z
    t_met = t_20 + (t_21 - t_20) * 0.64
    for idx, (b_obj, b_alpha, y_b) in enumerate(
        [(badge_fe, a_fe, -0.4), (badge_cu, a_cu, -1.2), (badge_as, a_as, -2.0)]
    ):
        tb = t_met + idx * 0.45
        animar_alpha(b_alpha, f_de_s(tb), f_de_s(tb + 0.18), 0.0, 1.0)
        animar_loc(b_obj, f_de_s(tb), (2.3, y_b, 0.38))
        animar_loc(b_obj, f_de_s(tb + 0.25), (2.3, y_b, 0.50))

    # 4. ESCENA 3: baja a tarjeta 3 y en ultimos ~4.5s retrocede en Z para encuadrar todo
    animar_loc(cam, f_de_s(t_30), (0.0, -5.7, 14.0))
    animar_loc(cam, f_de_s(t_30 + 2.5), (-0.3, -5.9, 13.8))
    t_zoom_out = max(t_30 + 3.0, t_31 - 3.5)
    animar_loc(cam, f_de_s(t_zoom_out), (0.0, -5.8, 14.2))
    animar_loc(cam, f_de_s(total_seg - 1.5), (0.0, -0.4, 24.5))
    animar_loc(cam, f_de_s(total_seg), (0.0, -0.4, 24.5))

    # X roja sobre Mapocho con golpe de escala 1.2 -> 1.0
    t_xm = t_30 + 1.0
    animar_alpha(a_xmap, f_de_s(t_xm), f_de_s(t_xm + 0.1), 0.0, 1.0)
    animar_scale(x_mapocho, f_de_s(t_xm), (1.38, 1.38, 1.0))
    animar_scale(x_mapocho, f_de_s(t_xm + 0.25), (1.15, 1.15, 1.0))

    # Paralizacion total entra desde atras en Z
    t_par = t_30 + (t_31 - t_30) * 0.48
    animar_alpha(a_par, f_de_s(t_par), f_de_s(t_par + 0.2), 0.0, 1.0)
    animar_loc(caja_paralizacion, f_de_s(t_par), (2.0, -5.7, 0.10))
    animar_loc(caja_paralizacion, f_de_s(t_par + 0.45), (2.0, -5.7, 0.50))

    # Footer aparece limpio al cierre
    animar_alpha(a_footer, f_de_s(t_zoom_out), f_de_s(t_zoom_out + 0.6), 0.0, 1.0)

    # UV scroll continuo en Capa 4 (flujos)
    if map_flujo1 is not None:
        map_flujo1.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        map_flujo1.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
        map_flujo1.inputs["Location"].default_value = (-14.0, 4.0, 0.0)
        map_flujo1.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)
    if map_derrame2 is not None:
        map_derrame2.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        map_derrame2.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
        map_derrame2.inputs["Location"].default_value = (0.0, -18.0, 0.0)
        map_derrame2.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)

    # Suavizar curvas de camara (ease-out)
    if cam.animation_data and cam.animation_data.action:
        for fcurve in iterar_fcurves(cam.animation_data.action):
            keyframe_ease_out(fcurve)

    # Salida por cuadros JPEG (Blender 5.x) para codificar luego en FFmpeg
    frames_dir = WORK_DIR / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(frames_dir / "frame_")

    bpy.ops.render.render(animation=True)
    print(f"Cuadros Blender listos en: {frames_dir}")


if __name__ == "__main__":
    main()
