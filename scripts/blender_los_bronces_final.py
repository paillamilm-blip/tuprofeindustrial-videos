"""Escena Blender 2.5D 'Version Definitiva' para Los Bronces (9:16, 1080x1920, 30 fps).

Integra todo el feedback:
- Fondo negro puro (#07080B), SIN cuadricula ni bordes en las ilustraciones (viñeta suave al negro)
- Gancho: 'Los Bronces: impacto ambiental' con ilustracion tenue de fondo
- Sin la palabra 'escena' en pantalla ni en voz
- Formulas LaTeX reales via Manim MathTex + chips grandes sincronizados a la voz
- FLUJOS 3D REALES (mallas curvas con shader procedural de agua/espuma/derrame y ondas), sin circulos 2D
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
    raise SystemExit("Uso: blender --background --python blender_los_bronces_final.py -- <work_dir>")
WORK_DIR = Path(argv[argv.index("--") + 1]).resolve()
LAYERS_DIR = WORK_DIR / "capas_final"
TIMELINE = json.loads((WORK_DIR / "timeline_final.json").read_text(encoding="utf-8"))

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
) -> tuple[bpy.types.Material, bpy.types.ShaderNodeValue]:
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
    tex.extension = "CLIP"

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
    return mat, val_alpha


def crear_material_fluido_3d(
    nombre: str,
    color_base: tuple[float, float, float, float],
    color_espuma: tuple[float, float, float, float],
    *,
    escala_uv: tuple[float, float, float] = (2.5, 10.0, 1.0),
    velocidad_u: float = -12.0,
    total_frames: int = 2500,
    opacidad_max: float = 0.88,
) -> tuple[bpy.types.Material, bpy.types.ShaderNodeValue]:
    """Shader procedural de liquido 3D suave (sin ruido de dither) con vetas de espuma y bordes difuminados."""
    mat = bpy.data.materials.new(name=nombre)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 1.15

    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = escala_uv

    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mapping.inputs["Location"].default_value = (velocidad_u, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=total_frames)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.50

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.40
    ramp.color_ramp.elements[0].color = color_base
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = color_espuma

    # Solo crestas de espuma/ondas visibles; el resto 100% transparente para no tapar la cascada real
    ramp_espuma_alpha = nt.nodes.new("ShaderNodeValToRGB")
    ramp_espuma_alpha.color_ramp.elements[0].position = 0.46
    ramp_espuma_alpha.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_espuma_alpha.color_ramp.elements[1].position = 0.66
    ramp_espuma_alpha.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sub_v = nt.nodes.new("ShaderNodeMath")
    sub_v.operation = "SUBTRACT"
    sub_v.inputs[1].default_value = 0.5
    abs_v = nt.nodes.new("ShaderNodeMath")
    abs_v.operation = "ABSOLUTE"
    ramp_borde = nt.nodes.new("ShaderNodeValToRGB")
    ramp_borde.color_ramp.elements[0].position = 0.05
    ramp_borde.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_borde.color_ramp.elements[1].position = 0.46
    ramp_borde.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    val_alpha = nt.nodes.new("ShaderNodeValue")
    val_alpha.outputs[0].default_value = 0.0

    mult_esp = nt.nodes.new("ShaderNodeMath")
    mult_esp.operation = "MULTIPLY"
    mult_op = nt.nodes.new("ShaderNodeMath")
    mult_op.operation = "MULTIPLY"
    mult_max = nt.nodes.new("ShaderNodeMath")
    mult_max.operation = "MULTIPLY"
    mult_max.inputs[1].default_value = opacidad_max

    nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], ramp_espuma_alpha.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emis.inputs["Color"])

    nt.links.new(coord.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], sub_v.inputs[0])
    nt.links.new(sub_v.outputs["Value"], abs_v.inputs[0])
    nt.links.new(abs_v.outputs["Value"], ramp_borde.inputs["Fac"])

    nt.links.new(ramp_borde.outputs["Color"], mult_esp.inputs[0])
    nt.links.new(ramp_espuma_alpha.outputs["Color"], mult_esp.inputs[1])
    nt.links.new(mult_esp.outputs["Value"], mult_op.inputs[0])
    nt.links.new(val_alpha.outputs[0], mult_op.inputs[1])
    nt.links.new(mult_op.outputs["Value"], mult_max.inputs[0])
    nt.links.new(mult_max.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix_vis.inputs[2])
    nt.links.new(mix_vis.outputs["Shader"], out.inputs["Surface"])
    return mat, val_alpha


def crear_cinta_fluido_3d(
    nombre: str,
    puntos: list[tuple[float, float, float]],
    ancho: float,
    color_base: tuple[float, float, float, float],
    color_espuma: tuple[float, float, float, float],
    *,
    escala_uv: tuple[float, float, float] = (2.5, 9.0, 1.0),
    velocidad_u: float = -12.0,
    total_frames: int = 2500,
    opacidad_max: float = 0.88,
) -> tuple[bpy.types.Object, bpy.types.ShaderNodeValue]:
    """Crea una malla 3D curva (ribbon con volumen suave) que sigue el cauce o vertedero."""
    curva = bpy.data.curves.new(name=f"Curve_{nombre}", type="CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 32
    curva.extrude = ancho * 0.5
    curva.bevel_depth = ancho * 0.06
    curva.bevel_resolution = 3

    spline = curva.splines.new("NURBS")
    spline.points.add(len(puntos) - 1)
    n_pts = len(puntos)
    for idx, pt in enumerate(puntos):
        spline.points[idx].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[idx].tilt = math.pi * 0.5  # orientar la cara ancha hacia la camara (+Z)
        # Afilar puntas para que parezca una ola/flujo real y no una cinta cortada
        if idx == 0:
            spline.points[idx].radius = 0.18
        elif idx == n_pts - 1:
            spline.points[idx].radius = 0.25
        else:
            spline.points[idx].radius = 1.0
    spline.use_endpoint_u = True
    spline.order_u = min(4, n_pts)

    obj = bpy.data.objects.new(nombre, curva)
    bpy.context.collection.objects.link(obj)
    mat, val_alpha = crear_material_fluido_3d(
        f"Mat_{nombre}",
        color_base,
        color_espuma,
        escala_uv=escala_uv,
        velocidad_u=velocidad_u,
        total_frames=total_frames,
        opacidad_max=opacidad_max,
    )
    obj.data.materials.append(mat)
    return obj, val_alpha


def crear_plano(
    nombre: str,
    ruta_img: Path,
    ancho: float,
    alto: float,
    pos: tuple[float, float, float],
    *,
    alpha_inicial: float = 0.0,
) -> tuple[bpy.types.Object, bpy.types.ShaderNodeValue]:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=pos)
    obj = bpy.context.active_object
    obj.name = nombre
    obj.scale = (ancho, alto, 1.0)
    mat, val_alpha = crear_material_imagen(f"Mat_{nombre}", ruta_img, alpha_inicial=alpha_inicial)
    obj.data.materials.append(mat)
    return obj, val_alpha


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
            ("taa_render_samples", 8),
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

    # Fondo negro puro (#07080B), sin cuadricula
    world = bpy.data.worlds.new("MundoNegro")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.004, 0.005, 0.008, 1.0)
        bg.inputs["Strength"].default_value = 1.0

    # Luz sutil para resaltar relieve 3D de los fluidos
    bpy.ops.object.light_add(type="SUN", location=(2.0, 4.0, 10.0))
    sun = bpy.context.active_object
    sun.data.energy = 1.5

    bpy.ops.object.camera_add(location=(0.0, 0.0, 14.5))
    cam = bpy.context.active_object
    cam.name = "CamaraFinal"
    cam.data.lens = 50.0
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    scene.camera = cam

    t_g0, t_g1 = TIMELINE["gancho"]
    t_10, t_11 = TIMELINE["bloque1"]
    t_20, t_21 = TIMELINE["bloque2"]
    t_30, t_31 = TIMELINE["bloque3"]

    # Cabecera fija arriba y pie de fuente justo debajo (sin tocar subtitulos en y=0.74)
    _, a_hdr = crear_plano("CabeceraFija", LAYERS_DIR / "cabecera_fija.png", 8.6, 1.45, (0.0, 6.05, 0.15), alpha_inicial=0.0)
    _, a_pie = crear_plano("PieFuente", LAYERS_DIR / "pie_fuente.png", 8.6, 0.72, (0.0, 5.05, 0.15), alpha_inicial=0.0)
    animar_alpha(a_hdr, f_de_s(t_10), f_de_s(t_10 + 0.35), 0.0, 1.0)
    animar_alpha(a_pie, f_de_s(t_10), f_de_s(t_10 + 0.35), 0.0, 1.0)

    # --- GANCHO ---
    g_bg, a_gbg = crear_plano("GanchoFondo", LAYERS_DIR / "b3_art.png", 8.6, 4.84, (0.0, -0.1, 0.12))
    g_tit, a_gtit = crear_plano("GanchoTitulo", LAYERS_DIR / "gancho_titulo.png", 8.5, 3.25, (-0.3, 1.7, 0.35))
    g_al, a_galert = crear_plano("GanchoAlerta", LAYERS_DIR / "gancho_alerta.png", 7.8, 0.9, (0.0, -0.65, 0.50))
    animar_loc(g_tit, f_de_s(t_g0), (-0.30, 1.7, 0.35))
    animar_loc(g_tit, f_de_s(t_g0 + 0.45), (0.0, 1.7, 0.35))
    g_bg.hide_render = False
    g_bg.keyframe_insert(data_path="hide_render", frame=1)
    g_bg.hide_render = True
    g_bg.keyframe_insert(data_path="hide_render", frame=f_de_s(t_10) + 1)
    animar_alpha(a_gbg, 1, f_de_s(t_g0 + 0.45), 0.0, 0.28)
    animar_alpha(a_gbg, max(1, f_de_s(t_10) - 8), f_de_s(t_10), 0.28, 0.0)
    ventana_visibilidad(g_tit, a_gtit, f_de_s(t_g0), f_de_s(t_10))
    ventana_visibilidad(g_al, a_galert, f_de_s(t_g0 + 0.45), f_de_s(t_10))

    animar_loc(cam, f_de_s(t_g0), (0.0, 0.0, 14.8))
    animar_loc(cam, f_de_s(t_10 - 0.15), (0.0, 0.1, 14.1))

    # --- BLOQUE 1: CAUDAL DE DESHIELO 3D REAL ---
    b1_card, a_b1_card = crear_plano("B1Card", LAYERS_DIR / "b1_card.png", 8.4, 1.32, (0.0, 4.02, 0.25))
    b1_art, a_b1_art = crear_plano("B1Art", LAYERS_DIR / "b1_art.png", 8.3, 4.67, (0.0, 0.95, 0.30))
    b1_flujo3d, a_b1_flujo = crear_cinta_fluido_3d(
        "B1CaudalDeshielo3D",
        puntos=[
            (-2.48, 1.55, 0.46),
            (-2.62, 1.25, 0.48),
            (-2.15, 0.92, 0.50),
            (-1.60, 0.58, 0.50),
            (-0.90, 0.52, 0.48),
            (0.05, 0.72, 0.48),
        ],
        ancho=0.18,
        color_base=(0.06, 0.55, 0.95, 1.0),
        color_espuma=(0.88, 0.98, 1.0, 1.0),
        escala_uv=(2.2, 2.5, 1.0),
        velocidad_u=-18.0,
        total_frames=total_frames,
        opacidad_max=0.72,
    )
    b1_warn, a_b1_warn = crear_plano("B1Warn", LAYERS_DIR / "b1_warn.png", 0.85, 0.85, (-1.85, 2.25, 0.58))
    b1_med_base, a_b1_med_b = crear_plano("B1MedidorBase", LAYERS_DIR / "b1_medidor_base.png", 8.5, 0.98, (0.0, -1.78, 0.45))
    b1_med_fill, a_b1_med_f = crear_plano("B1MedidorFill", LAYERS_DIR / "b1_medidor_fill.png", 8.04, 0.27, (-0.03, -1.83, 0.50))
    b1_med_cov, a_b1_med_c = crear_plano("B1MedidorCover", LAYERS_DIR / "b1_medidor_cover.png", 8.04, 0.30, (-0.03, -1.83, 0.54))
    b1_def, a_b1_def = crear_plano("B1Deficit", LAYERS_DIR / "b1_deficit.png", 8.2, 1.25, (0.0, -2.95, 0.35))

    ventana_visibilidad(b1_card, a_b1_card, f_de_s(t_10), f_de_s(t_20))
    ventana_visibilidad(b1_art, a_b1_art, f_de_s(t_10), f_de_s(t_20))
    ventana_visibilidad(b1_flujo3d, a_b1_flujo, f_de_s(t_10 + 0.3), f_de_s(t_20))
    ventana_visibilidad(b1_warn, a_b1_warn, f_de_s(t_10 + 0.5), f_de_s(t_20))
    ventana_visibilidad(b1_med_base, a_b1_med_b, f_de_s(t_10 + 0.4), f_de_s(t_20))
    ventana_visibilidad(b1_med_fill, a_b1_med_f, f_de_s(t_10 + 0.4), f_de_s(t_20))
    ventana_visibilidad(b1_med_cov, a_b1_med_c, f_de_s(t_10 + 0.4), f_de_s(t_20))

    # Animacion de semaforo: primero llena verde hasta 100% diseno, luego cruza al rojo (+86,7% sobrecarga)
    t_100 = t_10 + (t_11 - t_10) * 0.25
    t_147 = t_10 + (t_11 - t_10) * 0.52
    x_der = 3.99
    # 0% -> 45% inicio -> 100% diseno (queda ~3.53 sin cubrir a la derecha) -> 147% (tapa = 0.02)
    animar_scale(b1_med_cov, f_de_s(t_10 + 0.5), (4.5, 0.30, 1.0))
    animar_loc(b1_med_cov, f_de_s(t_10 + 0.5), (x_der - 4.5 * 0.5, -1.83, 0.54))
    animar_scale(b1_med_cov, f_de_s(t_100), (3.53, 0.30, 1.0))
    animar_loc(b1_med_cov, f_de_s(t_100), (x_der - 3.53 * 0.5, -1.83, 0.54))
    animar_scale(b1_med_cov, f_de_s(t_147), (0.02, 0.30, 1.0))
    animar_loc(b1_med_cov, f_de_s(t_147), (x_der - 0.01, -1.83, 0.54))

    t_def = t_10 + (t_11 - t_10) * 0.62
    ventana_visibilidad(b1_def, a_b1_def, f_de_s(t_def), f_de_s(t_20), fade=5)
    animar_loc(b1_def, f_de_s(t_def), (0.0, -2.90, 0.25))
    animar_loc(b1_def, f_de_s(t_def + 0.22), (0.0, -2.90, 0.58))
    animar_loc(b1_def, f_de_s(t_def + 0.40), (0.0, -2.90, 0.50))

    for k in range(5):
        tk = t_10 + 0.8 + k * 1.6
        if tk + 0.5 < t_20:
            animar_scale(b1_warn, f_de_s(tk), (0.85, 0.85, 1.0))
            animar_scale(b1_warn, f_de_s(tk + 0.22), (1.02, 1.02, 1.0))
            animar_scale(b1_warn, f_de_s(tk + 0.48), (0.85, 0.85, 1.0))

    animar_loc(cam, f_de_s(t_10), (-0.10, 0.20, 14.2))
    animar_loc(cam, f_de_s(t_10 + (t_11 - t_10) * 0.55), (0.10, 0.12, 14.0))
    animar_loc(cam, f_de_s(t_20 - 0.15), (0.0, 0.05, 14.35))

    # --- BLOQUE 2: DERRAME 3D CONTINUO DEL CLARIFICADOR (pH 3,6) ---
    b2_eq, a_b2_eq = crear_plano("B2EcuacionLaTeX", LAYERS_DIR / "b2_ecuacion_latex.png", 8.4, 1.48, (0.0, 4.00, 0.40))
    b2_art, a_b2_art = crear_plano("B2Art", LAYERS_DIR / "b2_art.png", 8.3, 4.67, (0.0, 0.90, 0.30))
    b2_derr3d, a_b2_derr = crear_cinta_fluido_3d(
        "B2DerrameClarificador3D",
        puntos=[(1.55, 0.85, 0.48), (1.82, 0.58, 0.54), (1.96, 0.05, 0.52), (2.00, -0.52, 0.44)],
        ancho=0.52,
        color_base=(0.85, 0.48, 0.08, 1.0),
        color_espuma=(1.0, 0.94, 0.72, 1.0),
        escala_uv=(2.4, 3.0, 1.0),
        velocidad_u=-20.0,
        total_frames=total_frames,
        opacidad_max=0.92,
    )
    b2_ph, a_b2_ph = crear_plano("B2MedidorPH", LAYERS_DIR / "b2_medidor_ph.png", 8.5, 0.80, (0.0, -1.78, 0.45))
    b_fe, a_fe = crear_plano("BadgeFe", LAYERS_DIR / "b2_fe.png", 2.65, 0.95, (-2.85, -2.85, 0.35))
    b_cu, a_cu = crear_plano("BadgeCu", LAYERS_DIR / "b2_cu.png", 2.65, 0.95, (0.0, -2.85, 0.35))
    b_as, a_as = crear_plano("BadgeAs", LAYERS_DIR / "b2_as.png", 2.65, 0.95, (2.85, -2.85, 0.35))

    ventana_visibilidad(b2_eq, a_b2_eq, f_de_s(t_20), f_de_s(t_30))
    ventana_visibilidad(b2_art, a_b2_art, f_de_s(t_20), f_de_s(t_30))
    ventana_visibilidad(b2_derr3d, a_b2_derr, f_de_s(t_20 + 0.35), f_de_s(t_30))
    ventana_visibilidad(b2_ph, a_b2_ph, f_de_s(t_20 + 0.4), f_de_s(t_30))

    animar_scale(b2_eq, f_de_s(t_20), (0.1, 0.1, 1.0))
    animar_scale(b2_eq, f_de_s(t_20 + 0.45), (8.4, 1.48, 1.0))

    t_met = t_20 + (t_21 - t_20) * 0.66
    for idx, (bo, ba, xb) in enumerate([(b_fe, a_fe, -2.85), (b_cu, a_cu, 0.0), (b_as, a_as, 2.85)]):
        tb = t_met + idx * 0.95
        ventana_visibilidad(bo, ba, f_de_s(tb), f_de_s(t_30), fade=4)
        animar_loc(bo, f_de_s(tb), (xb, -2.85, 0.25))
        animar_loc(bo, f_de_s(tb + 0.22), (xb, -2.85, 0.58))
        animar_loc(bo, f_de_s(tb + 0.38), (xb, -2.85, 0.50))

    animar_loc(cam, f_de_s(t_20), (0.0, 0.15, 14.3))
    animar_loc(cam, f_de_s(t_20 + (t_21 - t_20) * 0.45), (0.12, 0.08, 13.95))
    animar_loc(cam, f_de_s(t_met), (0.0, 0.0, 14.35))

    # --- BLOQUE 3: CORRIENTES 3D EN RIOS MAPOCHO Y MAIPO ---
    b3_card, a_b3_card = crear_plano("B3Card", LAYERS_DIR / "b3_card.png", 8.4, 1.32, (0.0, 4.02, 0.30))
    b3_art, a_b3_art = crear_plano("B3Art", LAYERS_DIR / "b3_art.png", 8.3, 4.67, (0.0, 0.95, 0.30))
    b3_mapocho3d, a_b3_map = crear_cinta_fluido_3d(
        "B3CorrienteMapocho3D",
        puntos=[(-2.35, 1.45, 0.48), (-1.90, 1.10, 0.50), (-1.50, 0.65, 0.50), (-0.95, 0.05, 0.50), (-0.40, -0.35, 0.48)],
        ancho=0.18,
        color_base=(0.72, 0.28, 0.04, 1.0),
        color_espuma=(0.98, 0.62, 0.18, 1.0),
        escala_uv=(2.0, 2.2, 1.0),
        velocidad_u=-14.0,
        total_frames=total_frames,
        opacidad_max=0.68,
    )
    b3_maipo3d, a_b3_mai = crear_cinta_fluido_3d(
        "B3CorrienteMaipo3D",
        puntos=[(0.10, 2.05, 0.48), (0.15, 1.35, 0.50), (0.75, 0.78, 0.50), (1.15, 0.28, 0.48), (1.40, -0.22, 0.48)],
        ancho=0.20,
        color_base=(0.06, 0.52, 0.92, 1.0),
        color_espuma=(0.75, 0.95, 1.0, 1.0),
        escala_uv=(2.0, 2.2, 1.0),
        velocidad_u=-15.0,
        total_frames=total_frames,
        opacidad_max=0.68,
    )
    b3_xmap, a_b3_xmap = crear_plano("B3XMapocho", LAYERS_DIR / "b3_x_mapocho.png", 0.90, 0.90, (-1.15, 0.85, 0.62))
    b3_par, a_b3_par = crear_plano("B3Paralizacion", LAYERS_DIR / "b3_paralizacion.png", 8.4, 1.9, (0.0, -2.50, 0.25))

    ventana_visibilidad(b3_card, a_b3_card, f_de_s(t_30), f_de_s(total_seg - 0.1))
    ventana_visibilidad(b3_art, a_b3_art, f_de_s(t_30), f_de_s(total_seg - 0.1))
    ventana_visibilidad(b3_mapocho3d, a_b3_map, f_de_s(t_30 + 0.3), f_de_s(total_seg - 0.1))
    ventana_visibilidad(b3_maipo3d, a_b3_mai, f_de_s(t_30 + 0.3), f_de_s(total_seg - 0.1))

    t_xm = t_30 + 1.2
    ventana_visibilidad(b3_xmap, a_b3_xmap, f_de_s(t_xm), f_de_s(total_seg - 0.1), fade=4)
    animar_scale(b3_xmap, f_de_s(t_xm), (1.20, 1.20, 1.0))
    animar_scale(b3_xmap, f_de_s(t_xm + 0.22), (0.90, 0.90, 1.0))

    t_par = t_30 + (t_31 - t_30) * 0.45
    ventana_visibilidad(b3_par, a_b3_par, f_de_s(t_par), f_de_s(total_seg - 0.1), fade=5)
    animar_scale(b3_par, f_de_s(t_par), (9.6, 2.18, 1.0))
    animar_scale(b3_par, f_de_s(t_par + 0.22), (8.4, 1.9, 1.0))
    animar_loc(b3_par, f_de_s(t_par), (0.0, -2.50, 0.20))
    animar_loc(b3_par, f_de_s(t_par + 0.25), (0.0, -2.50, 0.55))

    animar_loc(cam, f_de_s(t_30), (-0.10, 0.12, 14.2))
    animar_loc(cam, f_de_s(t_par), (0.10, 0.05, 14.25))
    animar_loc(cam, f_de_s(total_seg - 1.5), (0.0, 0.0, 14.6))
    animar_loc(cam, f_de_s(total_seg), (0.0, 0.0, 14.6))

    if cam.animation_data and cam.animation_data.action:
        for fcurve in iterar_fcurves(cam.animation_data.action):
            keyframe_ease_out(fcurve)

    frames_dir = WORK_DIR / "frames_final"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    if "--test-frames" in argv:
        for fr in (320, 1150, 2000):
            scene.frame_set(fr)
            scene.render.filepath = str(frames_dir / f"test_{fr:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("Test frames listos")
        return
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)
    print(f"Cuadros Version Final 3D Fluidos listos en: {frames_dir}")


if __name__ == "__main__":
    main()
