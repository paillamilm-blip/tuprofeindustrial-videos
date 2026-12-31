"""Escena Blender 2.5D 'Fusion A + B' para Los Bronces (9:16, 1080x1920, 30 fps).

Combina:
- Estructura visual de Opcion A (una escena limpia a la vez: Gancho -> Escena 1 -> Escena 2 -> Escena 3 -> Cierre)
- Camara 2.5D (paneos X/Y y zoom Z ease-out dentro de cada escena)
- Medidores animados (carga 100%->147%, pH 5.2->3.6) y badges escalonados en Z
- Flujo liquido y derrame realista con textura UV animada + ondas
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv
if "--" not in argv:
    raise SystemExit("Uso: blender --background --python blender_fusion_los_bronces.py -- <work_dir>")
WORK_DIR = Path(argv[argv.index("--") + 1]).resolve()
LAYERS_DIR = WORK_DIR / "capas_fusion"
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
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.0

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(ruta_img), check_existing=True)
    tex.extension = "REPEAT" if uv_scroll else "CLIP"

    mapping = None
    if uv_scroll:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    val_alpha = nt.nodes.new("ShaderNodeValue")
    val_alpha.outputs[0].default_value = alpha_inicial

    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"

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
    alpha_inicial: float = 0.0,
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


def animar_alpha(val_node: bpy.types.ShaderNodeValue, frame_ini: int, frame_fin: int, a0: float, a1: float) -> None:
    out = val_node.outputs[0]
    out.default_value = a0
    out.keyframe_insert(data_path="default_value", frame=frame_ini)
    out.default_value = a1
    out.keyframe_insert(data_path="default_value", frame=frame_fin)


def ventana_visibilidad(
    obj: bpy.types.Object, val_node: bpy.types.ShaderNodeValue, f_in: int, f_out: int, fade: int = 8
) -> None:
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=1)
    if f_in > 2:
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=f_in - 2)
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_render", frame=max(1, f_in - 1))
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=f_out + 1)

    animar_alpha(val_node, max(1, f_in - 1), f_in + fade, 0.0, 1.0)
    animar_alpha(val_node, max(f_in + fade + 1, f_out - fade), f_out, 1.0, 0.0)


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

    world = bpy.data.worlds.new("MundoTPI")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.043, 0.059, 0.090, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    bpy.ops.object.camera_add(location=(0.0, 0.0, 14.5))
    cam = bpy.context.active_object
    cam.name = "CamaraFusion"
    cam.data.lens = 50.0
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    scene.camera = cam

    t_g0, t_g1 = TIMELINE["gancho"]
    t_10, t_11 = TIMELINE["escena1"]
    t_20, t_21 = TIMELINE["escena2"]
    t_30, t_31 = TIMELINE["escena3"]

    # Fondo y cabecera fija estilo Opcion A (Z = 0.0 y Z = 0.15)
    crear_plano("FondoBlueprint", LAYERS_DIR / "fondo_grid.png", 12.0, 21.0, (0.0, 0.0, 0.0), alpha_inicial=1.0)
    _, a_hdr, _ = crear_plano("CabeceraFija", LAYERS_DIR / "cabecera_fija.png", 8.6, 1.6, (0.0, 5.8, 0.15), alpha_inicial=0.0)
    _, a_pie, _ = crear_plano("PieFuente", LAYERS_DIR / "pie_fuente.png", 8.6, 0.9, (0.0, -4.1, 0.15), alpha_inicial=0.0)
    animar_alpha(a_hdr, f_de_s(t_10), f_de_s(t_10 + 0.35), 0.0, 1.0)
    animar_alpha(a_pie, f_de_s(t_10), f_de_s(t_10 + 0.35), 0.0, 1.0)

    # --- BLOQUE 0: GANCHO ---
    g_tit, a_gtit, _ = crear_plano("GanchoTitulo", LAYERS_DIR / "gancho_titulo.png", 8.4, 3.2, (-0.3, 1.6, 0.35))
    g_al, a_galert, _ = crear_plano("GanchoAlerta", LAYERS_DIR / "gancho_alerta.png", 7.6, 0.85, (0.0, -0.6, 0.50))
    animar_loc(g_tit, f_de_s(t_g0), (-0.35, 1.6, 0.35))
    animar_loc(g_tit, f_de_s(t_g0 + 0.45), (0.0, 1.6, 0.35))
    ventana_visibilidad(g_tit, a_gtit, f_de_s(t_g0), f_de_s(t_10))
    ventana_visibilidad(g_al, a_galert, f_de_s(t_g0 + 0.4), f_de_s(t_10))

    # Camara Gancho: push-in suave
    animar_loc(cam, f_de_s(t_g0), (0.0, 0.0, 14.8))
    animar_loc(cam, f_de_s(t_10 - 0.15), (0.0, 0.2, 13.8))

    # --- BLOQUE 1: ESCENA 1 (Deshielo y Sobrecarga) ---
    e1_card, a_e1_card, _ = crear_plano("E1Card", LAYERS_DIR / "e1_card.png", 8.4, 1.35, (0.0, 4.15, 0.25))
    e1_art, a_e1_art, _ = crear_plano("E1Art", LAYERS_DIR / "e1_art.png", 8.4, 4.72, (0.0, 1.0, 0.30))
    e1_flujo, a_e1_flujo, map_e1 = crear_plano(
        "E1FlujoLiquido", LAYERS_DIR / "flujo_agua_uv.png", 2.2, 1.8, (-2.3, 1.6, 0.60), uv_scroll=True
    )
    e1_flujo.rotation_euler = (0.0, 0.0, -0.65)
    e1_warn, a_e1_warn, _ = crear_plano("E1Warn", LAYERS_DIR / "e1_warn.png", 0.9, 0.9, (-1.8, 2.2, 0.55))
    e1_med_base, a_e1_med_b, _ = crear_plano("E1MedidorBase", LAYERS_DIR / "e1_medidor_base.png", 8.4, 0.85, (0.0, -1.75, 0.45))
    e1_med_fill, a_e1_med_f, _ = crear_plano("E1MedidorFill", LAYERS_DIR / "e1_medidor_fill.png", 0.1, 0.32, (-2.4, -1.85, 0.52))
    e1_def, a_e1_def, _ = crear_plano("E1Deficit", LAYERS_DIR / "e1_deficit.png", 7.8, 1.15, (0.0, -2.85, 0.35))

    ventana_visibilidad(e1_card, a_e1_card, f_de_s(t_10), f_de_s(t_20))
    ventana_visibilidad(e1_art, a_e1_art, f_de_s(t_10), f_de_s(t_20))
    ventana_visibilidad(e1_flujo, a_e1_flujo, f_de_s(t_10 + 0.3), f_de_s(t_20))
    ventana_visibilidad(e1_warn, a_e1_warn, f_de_s(t_10 + 0.5), f_de_s(t_20))
    ventana_visibilidad(e1_med_base, a_e1_med_b, f_de_s(t_10 + 0.4), f_de_s(t_20))
    ventana_visibilidad(e1_med_fill, a_e1_med_f, f_de_s(t_10 + 0.4), f_de_s(t_20))

    # Medidor 100% -> 147% (+86,7%)
    t_m1 = t_10 + (t_11 - t_10) * 0.35
    animar_scale(e1_med_fill, f_de_s(t_10 + 0.5), (3.8, 0.32, 1.0))
    animar_loc(e1_med_fill, f_de_s(t_10 + 0.5), (-0.7, -1.85, 0.52))
    animar_scale(e1_med_fill, f_de_s(t_m1), (5.9, 0.32, 1.0))
    animar_loc(e1_med_fill, f_de_s(t_m1), (0.35, -1.85, 0.52))

    # Deficit pop-in en Z
    t_def = t_10 + (t_11 - t_10) * 0.56
    ventana_visibilidad(e1_def, a_e1_def, f_de_s(t_def), f_de_s(t_20), fade=6)
    animar_loc(e1_def, f_de_s(t_def), (0.0, -2.85, 0.25))
    animar_loc(e1_def, f_de_s(t_def + 0.25), (0.0, -2.85, 0.58))
    animar_loc(e1_def, f_de_s(t_def + 0.45), (0.0, -2.85, 0.50))

    # Pulso warn
    for k in range(5):
        tk = t_10 + 0.8 + k * 1.6
        if tk + 0.5 < t_20:
            animar_scale(e1_warn, f_de_s(tk), (0.9, 0.9, 1.0))
            animar_scale(e1_warn, f_de_s(tk + 0.22), (1.06, 1.06, 1.0))
            animar_scale(e1_warn, f_de_s(tk + 0.48), (0.9, 0.9, 1.0))

    # Camara Escena 1: cordillera izquierda -> planta derecha -> centro
    animar_loc(cam, f_de_s(t_10), (-0.45, 0.55, 13.7))
    animar_loc(cam, f_de_s(t_10 + (t_11 - t_10) * 0.55), (0.45, 0.35, 13.4))
    animar_loc(cam, f_de_s(t_20 - 0.2), (0.0, 0.1, 14.2))

    # --- BLOQUE 2: ESCENA 2 (Colapso del pH y Metales) ---
    e2_eq, a_e2_eq, _ = crear_plano("E2Ecuacion", LAYERS_DIR / "e2_ecuacion.png", 8.4, 1.45, (0.0, 4.10, 0.40))
    e2_art, a_e2_art, _ = crear_plano("E2Art", LAYERS_DIR / "e2_art.png", 8.4, 4.72, (0.0, 0.90, 0.30))
    e2_derr, a_e2_derr, map_e2 = crear_plano(
        "E2DerrameUV", LAYERS_DIR / "derrame_acido_uv.png", 1.5, 2.3, (1.85, 0.45, 0.65), uv_scroll=True
    )
    e2_ph, a_e2_ph, _ = crear_plano("E2MedidorPH", LAYERS_DIR / "e2_medidor_ph.png", 8.4, 0.78, (0.0, -1.75, 0.45))
    b_fe, a_fe, _ = crear_plano("BadgeFe", LAYERS_DIR / "e2_fe.png", 2.55, 0.85, (-2.8, -2.75, 0.35))
    b_cu, a_cu, _ = crear_plano("BadgeCu", LAYERS_DIR / "e2_cu.png", 2.55, 0.85, (0.0, -2.75, 0.35))
    b_as, a_as, _ = crear_plano("BadgeAs", LAYERS_DIR / "e2_as.png", 2.55, 0.85, (2.8, -2.75, 0.35))

    ventana_visibilidad(e2_eq, a_e2_eq, f_de_s(t_20), f_de_s(t_30))
    ventana_visibilidad(e2_art, a_e2_art, f_de_s(t_20), f_de_s(t_30))
    ventana_visibilidad(e2_derr, a_e2_derr, f_de_s(t_20 + 0.35), f_de_s(t_30))
    ventana_visibilidad(e2_ph, a_e2_ph, f_de_s(t_20 + 0.4), f_de_s(t_30))

    # Escala ecuacion 0 -> 1
    animar_scale(e2_eq, f_de_s(t_20), (0.1, 0.1, 1.0))
    animar_scale(e2_eq, f_de_s(t_20 + 0.45), (8.4, 1.45, 1.0))

    # Badges Fe, Cu, As escalonados en Z
    t_met = t_20 + (t_21 - t_20) * 0.62
    for idx, (bo, ba, xb) in enumerate([(b_fe, a_fe, -2.8), (b_cu, a_cu, 0.0), (b_as, a_as, 2.8)]):
        tb = t_met + idx * 0.45
        ventana_visibilidad(bo, ba, f_de_s(tb), f_de_s(t_30), fade=5)
        animar_loc(bo, f_de_s(tb), (xb, -2.75, 0.30))
        animar_loc(bo, f_de_s(tb + 0.25), (xb, -2.75, 0.56))
        animar_loc(bo, f_de_s(tb + 0.42), (xb, -2.75, 0.50))

    # Camara Escena 2: acercamiento al vertedero derecho -> regreso a centro para badges
    animar_loc(cam, f_de_s(t_20), (0.0, 0.3, 14.1))
    animar_loc(cam, f_de_s(t_20 + (t_21 - t_20) * 0.42), (0.75, 0.2, 13.1))
    animar_loc(cam, f_de_s(t_met), (0.0, -0.1, 14.2))
    animar_loc(cam, f_de_s(t_30 - 0.15), (0.0, 0.0, 14.4))

    # --- BLOQUE 3: ESCENA 3 (Impacto y Clausura Legal) ---
    e3_card, a_e3_card, _ = crear_plano("E3Card", LAYERS_DIR / "e3_card.png", 8.4, 1.35, (0.0, 4.15, 0.30))
    e3_art, a_e3_art, _ = crear_plano("E3Art", LAYERS_DIR / "e3_art.png", 8.4, 4.72, (0.0, 0.95, 0.30))
    e3_pluma, a_e3_pluma, map_e3 = crear_plano(
        "E3PlumaRios", LAYERS_DIR / "pluma_rios_uv.png", 2.6, 2.0, (-0.8, 0.7, 0.58), uv_scroll=True
    )
    e3_xmap, a_e3_xmap, _ = crear_plano("E3XMapocho", LAYERS_DIR / "e3_x_mapocho.png", 0.95, 0.95, (-1.15, 0.85, 0.62))
    e3_par, a_e3_par, _ = crear_plano("E3Paralizacion", LAYERS_DIR / "e3_paralizacion.png", 8.2, 1.85, (0.0, -2.45, 0.25))

    ventana_visibilidad(e3_card, a_e3_card, f_de_s(t_30), f_de_s(total_seg - 0.1))
    ventana_visibilidad(e3_art, a_e3_art, f_de_s(t_30), f_de_s(total_seg - 0.1))
    ventana_visibilidad(e3_pluma, a_e3_pluma, f_de_s(t_30 + 0.3), f_de_s(total_seg - 0.1))

    # Golpe de escala X roja Mapocho
    t_xm = t_30 + 0.85
    ventana_visibilidad(e3_xmap, a_e3_xmap, f_de_s(t_xm), f_de_s(total_seg - 0.1), fade=4)
    animar_scale(e3_xmap, f_de_s(t_xm), (1.25, 1.25, 1.0))
    animar_scale(e3_xmap, f_de_s(t_xm + 0.22), (0.95, 0.95, 1.0))

    # Sello PARALIZACION TOTAL
    t_par = t_30 + (t_31 - t_30) * 0.45
    ventana_visibilidad(e3_par, a_e3_par, f_de_s(t_par), f_de_s(total_seg - 0.1), fade=5)
    animar_scale(e3_par, f_de_s(t_par), (9.6, 2.15, 1.0))
    animar_scale(e3_par, f_de_s(t_par + 0.22), (8.2, 1.85, 1.0))
    animar_loc(e3_par, f_de_s(t_par), (0.0, -2.45, 0.20))
    animar_loc(e3_par, f_de_s(t_par + 0.25), (0.0, -2.45, 0.55))

    # Camara Escena 3: compuerta izquierda -> Maipo derecho -> zoom-out limpio final
    animar_loc(cam, f_de_s(t_30), (-0.55, 0.25, 13.6))
    animar_loc(cam, f_de_s(t_par), (0.40, 0.1, 13.8))
    animar_loc(cam, f_de_s(total_seg - 1.5), (0.0, 0.0, 14.8))
    animar_loc(cam, f_de_s(total_seg), (0.0, 0.0, 14.8))

    # UV Scroll continuo en flujos liquidos
    if map_e1:
        map_e1.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        map_e1.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
        map_e1.inputs["Location"].default_value = (-18.0, 0.0, 0.0)
        map_e1.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)
    if map_e2:
        map_e2.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        map_e2.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
        map_e2.inputs["Location"].default_value = (0.0, -22.0, 0.0)
        map_e2.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)
    if map_e3:
        map_e3.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        map_e3.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
        map_e3.inputs["Location"].default_value = (-14.0, 6.0, 0.0)
        map_e3.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)

    if cam.animation_data and cam.animation_data.action:
        for fcurve in iterar_fcurves(cam.animation_data.action):
            keyframe_ease_out(fcurve)

    frames_dir = WORK_DIR / "frames_fusion"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print(f"Cuadros Fusion A+B listos en: {frames_dir}")


if __name__ == "__main__":
    main()
