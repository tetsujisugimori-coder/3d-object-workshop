"""Blender 4.3.2 build script for Antigravity Phase 1 historical 3D study.
Generates v1 (baseline) and v2 (refined display + light) .blend and .glb assets.
Strictly non-functional museum display CG for weapons/armor (AGENTS.md compliant).
Run: blender -b --factory-startup -P build_models.py
"""
import bpy
import bmesh
import math
import json
import hashlib
import struct
from pathlib import Path
from math import pi, sin, cos
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = ROOT / "textures"
V1_DIR = ROOT / "models" / "v1"
V2_DIR = ROOT / "models" / "v2"
V1_DIR.mkdir(parents=True, exist_ok=True)
V2_DIR.mkdir(parents=True, exist_ok=True)

_IMG_CACHE = {}


def load_img(name: str, colorspace: str = "sRGB"):
    p = TEX_DIR / name
    if not p.exists():
        return None
    key = (str(p), colorspace)
    if key in _IMG_CACHE and _IMG_CACHE[key].name in bpy.data.images:
        return _IMG_CACHE[key]
    img = bpy.data.images.load(str(p), check_existing=True)
    img.colorspace_settings.name = colorspace
    _IMG_CACHE[key] = img
    return img


def make_mat(name, base_rgba, rough=0.65, metal=0.0, albedo_tex=None, rough_tex=None, use_textures=True):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = base_rgba
    mat.roughness = rough
    mat.metallic = metal
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal

    if use_textures and albedo_tex:
        img = load_img(albedo_tex, "sRGB")
        if img:
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.location = (-340, 260)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if use_textures and rough_tex:
        rimg = load_img(rough_tex, "Non-Color")
        if rimg:
            rtex = nt.nodes.new("ShaderNodeTexImage")
            rtex.image = rimg
            rtex.location = (-340, -20)
            nt.links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def clear_scene():
    _IMG_CACHE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.length_unit = "METERS"
    bpy.context.preferences.filepaths.save_version = 0
    return sc


def ensure_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    if col.name != "Collection":
        parent = bpy.data.objects.get(col.name)
        if parent is None:
            parent = bpy.data.objects.new(col.name, None)
            bpy.context.scene.collection.objects.link(parent)
        if parent is not obj and parent.type == "EMPTY":
            obj.parent = parent


def box_uv(obj, scale=2.0):
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv_layer[li].uv = (v.x * scale + 0.5, v.y * scale + 0.5)
            elif ax >= ay and ax >= az:
                uv_layer[li].uv = (v.y * scale + 0.5, v.z * scale + 0.5)
            else:
                uv_layer[li].uv = (v.x * scale + 0.5, v.z * scale + 0.5)


def make_mesh(name, verts, faces, mat, col=None, smooth=False, uv_scale=2.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(obj)
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    if col:
        link_to(obj, col)
    return obj


def add_box(name, loc, dim, mat, col=None, bevel=0.0, rot=(0, 0, 0), uv_scale=2.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.data.name = name
    obj.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    box_uv(obj, uv_scale)
    if col:
        link_to(obj, col)
    return obj


def add_lathe(name, profile, mat, col=None, segs=32, ox=0.0, oy=0.0, rx=1.0, ry=1.0, smooth=True, uv_scale=2.0):
    verts = []
    for r, z in profile:
        for i in range(segs):
            a = 2 * pi * i / segs
            verts.append((ox + r * rx * cos(a), oy + r * ry * sin(a), z))
    faces = []
    for j in range(len(profile) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            faces.append((j * segs + i, j * segs + ni, (j + 1) * segs + ni, (j + 1) * segs + i))
    faces.append(tuple(reversed(range(segs))))
    faces.append(tuple((len(profile) - 1) * segs + i for i in range(segs)))
    return make_mesh(name, verts, faces, mat, col, smooth=smooth, uv_scale=uv_scale)


def add_curved_shell(name, a0, a1, r_profile, thick, mat, col=None, a_segs=16, z_segs=None, ox=0.0, oy=0.0, rx=1.0, ry=1.0, flare=0.0, uv_scale=2.5):
    """Curved open arc shell with thickness (outward/downward plate for dou, kusazuri, sode, suneate)."""
    z_segs = len(r_profile)
    verts = []
    # outer surface then inner surface
    for side in (0, 1):
        for r, z in r_profile:
            rr = r - (thick if side == 1 else 0.0)
            for i in range(a_segs + 1):
                a = a0 + (a1 - a0) * i / a_segs
                f = 1.0 + flare * (1.0 - (z - r_profile[-1][1]) / max(1e-4, r_profile[0][1] - r_profile[-1][1]))
                verts.append((ox + rr * rx * f * cos(a), oy + rr * ry * f * sin(a), z))
    stride = a_segs + 1
    off = z_segs * stride
    faces = []
    for j in range(z_segs - 1):
        for i in range(a_segs):
            # outer
            faces.append((j * stride + i, j * stride + i + 1, (j + 1) * stride + i + 1, (j + 1) * stride + i))
            # inner (reversed)
            faces.append((off + j * stride + i, off + (j + 1) * stride + i, off + (j + 1) * stride + i + 1, off + j * stride + i + 1))
    # top and bottom caps
    for i in range(a_segs):
        faces.append((i, off + i, off + i + 1, i + 1))
        b = (z_segs - 1) * stride
        faces.append((b + i, b + i + 1, off + b + i + 1, off + b + i))
    # side caps
    for j in range(z_segs - 1):
        faces.append((j * stride, (j + 1) * stride, off + (j + 1) * stride, off + j * stride))
        e = a_segs
        faces.append((j * stride + e, off + j * stride + e, off + (j + 1) * stride + e, (j + 1) * stride + e))
    return make_mesh(name, verts, faces, mat, col, smooth=True, uv_scale=uv_scale)


def add_tube(name, pts, radii, mat, col=None, sides=10, closed_ends=True, uv_scale=3.0):
    verts = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        p = Vector(pt)
        a = Vector(pts[max(0, idx - 1)])
        b = Vector(pts[min(len(pts) - 1, idx + 1)])
        t = (b - a).normalized() if (b - a).length > 1e-6 else Vector((0, 0, 1))
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        w = t.cross(u).normalized()
        rx_v, ry_v = rad if isinstance(rad, tuple) else (rad, rad)
        for k in range(sides):
            ang = 2 * pi * k / sides
            verts.append(tuple(p + u * (rx_v * cos(ang)) + w * (ry_v * sin(ang))))
    faces = []
    for i in range(len(pts) - 1):
        for k in range(sides):
            nk = (k + 1) % sides
            faces.append((i * sides + k, i * sides + nk, (i + 1) * sides + nk, (i + 1) * sides + k))
    if closed_ends:
        faces.append(tuple(reversed(range(sides))))
        faces.append(tuple((len(pts) - 1) * sides + k for k in range(sides)))
    return make_mesh(name, verts, faces, mat, col, smooth=True, uv_scale=uv_scale)


def normalize_to_ground(sc):
    bpy.context.view_layer.update()
    min_z = float("inf")
    xs, ys = [], []
    for o in sc.objects:
        if o.type == "MESH":
            for v in o.bound_box:
                wv = o.matrix_world @ Vector(v)
                min_z = min(min_z, wv.z)
                xs.append(wv.x)
                ys.append(wv.y)
    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    for o in sc.objects:
        if o.type == "MESH":
            o.location.x -= cx
            o.location.y -= cy
            o.location.z -= min_z
    bpy.context.view_layer.update()


def apply_light_decimate(sc, ratio=0.45, min_faces=24):
    for o in list(sc.objects):
        if o.type != "MESH":
            continue
        bpy.context.view_layer.objects.active = o
        tri = o.modifiers.new("Tri", "TRIANGULATE")
        bpy.ops.object.modifier_apply(modifier=tri.name)
        if len(o.data.polygons) > min_faces:
            dec = o.modifiers.new("Decimate", "DECIMATE")
            dec.ratio = ratio
            bpy.ops.object.modifier_apply(modifier=dec.name)


# ==============================================================================
# 1. CRATE (木箱): 450 x 300 x 250 mm (HOBJ-001 comparison baseline)
# ==============================================================================
def build_crate(version="v2", light=False):
    sc = clear_scene()
    ut = not light
    wood_main = make_mat("Wood_Cedar", (0.38, 0.22, 0.10, 1.0), 0.72, 0.0, "wood_aged_albedo.png", "wood_aged_rough.png", ut)
    wood_end = make_mat("Wood_EndGrain", (0.48, 0.30, 0.14, 1.0), 0.84, 0.0, "wood_aged_albedo.png", "wood_aged_rough.png", ut)
    wood_dark = make_mat("Wood_AgedBase", (0.20, 0.11, 0.05, 1.0), 0.86, 0.0, "wood_stock_albedo.png", None, ut)
    peg_mat = make_mat("Wood_Peg", (0.12, 0.06, 0.025, 1.0), 0.80, 0.0)

    col_body = ensure_collection("Crate_Body")
    col_lid = ensure_collection("Crate_Lid")
    bev = 0.0 if version == "v1" else (0.0012 if light else 0.0022)

    # Dimensions strictly match 450 x 300 x 250 mm
    add_box("Base_Plank", (0, 0, 0.010), (0.450, 0.300, 0.020), wood_dark if version == "v2" else wood_main, col_body, bev)
    for y in (-0.141, 0.141):
        for idx, z in enumerate((0.073, 0.178)):
            add_box(f"Side_Long_{'F' if y < 0 else 'B'}_{idx+1}", (0, y, z), (0.450, 0.018, 0.104), wood_main, col_body, bev)
    for x in (-0.216, 0.216):
        for idx, z in enumerate((0.073, 0.178)):
            add_box(f"Side_Short_{'L' if x < 0 else 'R'}_{idx+1}", (x, 0, z), (0.018, 0.264, 0.104), wood_end, col_body, bev)

    if version == "v2":
        # Corner reinforcement cleats (inside corner)
        for x in (-0.197, 0.197):
            for y in (-0.122, 0.122):
                add_box(f"Corner_Cleat_{int(x*100)}_{int(y*100)}", (x, y, 0.124), (0.020, 0.020, 0.206), wood_dark, col_body, bev * 0.5)
        # Lid battens (recessed inside rim)
        for x in (-0.145, 0.145):
            add_box(f"Lid_Batten_{int(x*1000)}", (x, 0, 0.223), (0.024, 0.256, 0.014), wood_dark, col_lid, bev * 0.5)

    for i in range(3):
        add_box(f"Lid_Board_{i+1}", (0, (i - 1) * 0.100, 0.240), (0.450, 0.099, 0.020), wood_main if i != 1 else wood_end, col_lid, bev)

    if version == "v2" and not light:
        for x in (-0.198, 0.198):
            for y in (-0.130, 0.130):
                bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.003, depth=0.001, location=(x, y, 0.250))
                p = bpy.context.object
                p.name = f"Wood_Peg_{int(x*100)}_{int(y*100)}"
                p.data.name = p.name
                p.data.materials.append(peg_mat)
                link_to(p, col_lid)

    normalize_to_ground(sc)
    if light:
        apply_light_decimate(sc, 0.50, 12)
    return sc


# ==============================================================================
# 2. YUMI (和弓): Asymmetric ~2.21 m non-functional museum display CG
# ==============================================================================
def build_yumi(variant="nuriyumi", version="v2", light=False):
    sc = clear_scene()
    ut = not light
    urushi = make_mat("Urushi_Black", (0.05, 0.03, 0.025, 1.0), 0.24, 0.0, "urushi_black_albedo.png", "urushi_black_rough.png", ut)
    grip_mat = make_mat("Nigiri_Leather", (0.22, 0.12, 0.06, 1.0), 0.68, 0.0, "wood_stock_albedo.png", None, ut)
    rattan_mat = make_mat("Rattan_Wrap", (0.58, 0.42, 0.20, 1.0), 0.60, 0.0, "rattan_wrap_albedo.png", None, ut)
    string_mat = make_mat("Hemp_String", (0.76, 0.68, 0.50, 1.0), 0.85, 0.0)
    stand_mat = make_mat("Display_Stand_Wood", (0.14, 0.08, 0.04, 1.0), 0.65, 0.0, "wood_aged_albedo.png", None, ut)

    col_bow = ensure_collection("Yumi_Body")
    col_grip = ensure_collection("Yumi_Grip")
    col_str = ensure_collection("Yumi_String")
    col_stand = ensure_collection("Display_Stand")

    if version == "v1":
        # Coarse straight-ish bow
        pts = [(0.0, 0.0, 0.02), (0.03, 0.0, 0.45), (0.04, 0.0, 0.74), (0.02, 0.0, 1.45), (-0.01, 0.0, 2.18)]
        rads = [(0.008, 0.008), (0.011, 0.013), (0.013, 0.015), (0.011, 0.013), (0.008, 0.008)]
        add_tube("Yumi_Stave", pts, rads, urushi, col_bow, sides=8)
        add_tube("Yumi_String_Cord", [(-0.14, 0.0, 0.03), (-0.14, 0.0, 2.17)], [0.002, 0.002], string_mat, col_str, sides=6)
    else:
        # Refined authentic asymmetric double-curve silhouette (urahazu higher, motohazu lower, nigiri at ~1/3)
        # X axis = arrow direction (-X is belly/tsuru side, +X is back/se side)
        curve = [
            (-0.135, 0.0, 0.035),  # motohazu tip
            (-0.045, 0.0, 0.140),  # hime-zori lower
            (0.018,  0.0, 0.340),  # do-zori lower
            (0.052,  0.0, 0.580),
            (0.042,  0.0, 0.740),  # nigiri (grip, ~1/3 of 2.21m)
            (0.038,  0.0, 0.920),
            (0.055,  0.0, 1.280),  # naka-zori upper curve
            (0.042,  0.0, 1.660),
            (-0.018, 0.0, 1.960),  # torikuchi / uwa-zori
            (-0.095, 0.0, 2.130),
            (-0.145, 0.0, 2.210),  # urahazu top tip
        ]
        # Rectangular-rounded stave cross section radii (thickness in X, width in Y)
        rads = [
            (0.006, 0.007), (0.008, 0.010), (0.010, 0.013), (0.011, 0.014),
            (0.011, 0.014), (0.011, 0.014), (0.010, 0.014), (0.009, 0.013),
            (0.008, 0.011), (0.007, 0.009), (0.006, 0.007),
        ]
        sides = 8 if light else 14
        add_tube("Yumi_Stave", curve, rads, urushi, col_bow, sides=sides)

        # Leather nigiri grip wrap (z = 0.69 to 0.80)
        grip_pts = [(0.045, 0.0, 0.685), (0.042, 0.0, 0.740), (0.040, 0.0, 0.805)]
        add_tube("Yumi_Nigiri_Grip", grip_pts, [(0.0135, 0.016), (0.0145, 0.0165), (0.0135, 0.016)], grip_mat, col_grip, sides=sides)

        # Hazu tips & bindings
        for label, z0, z1, x0, x1 in [("Motohazu", 0.035, 0.068, -0.135, -0.105), ("Urahazu", 2.180, 2.210, -0.125, -0.145)]:
            add_tube(f"Yumi_{label}", [(x0, 0.0, z0), (x1, 0.0, z1)], [(0.007, 0.008), (0.007, 0.008)], rattan_mat, col_bow, sides=8)

        # Comparative Shigetou rattan wraps (clearly marked as comparative decorative bands)
        if variant == "shigetou":
            for idx, (x_pos, z_pos) in enumerate([
                (-0.010, 0.22), (0.025, 0.38), (0.048, 0.54),
                (0.044, 0.96), (0.054, 1.15), (0.055, 1.35), (0.046, 1.56),
                (0.015, 1.78), (-0.035, 1.98), (-0.085, 2.10)
            ]):
                add_tube(f"Shigetou_Wrap_{idx+1}", [(x_pos, 0, z_pos - 0.022), (x_pos, 0, z_pos + 0.022)], [(0.0118, 0.0152), (0.0118, 0.0152)], rattan_mat, col_grip, sides=sides)

        # Static braced bowstring (non-functional visual line)
        add_tube("Yumi_String_Static", [(-0.135, 0.0, 0.040), (-0.145, 0.0, 2.205)], [0.0016, 0.0016], string_mat, col_str, sides=6)

        # Minimal museum vertical cradle stand (grounded at Z=0)
        add_box("Stand_Base", (-0.04, 0.0, 0.012), (0.28, 0.22, 0.024), stand_mat, col_stand, 0.002)
        add_box("Stand_Post", (-0.18, 0.0, 0.360), (0.030, 0.030, 0.700), stand_mat, col_stand, 0.002)
        add_box("Stand_Cradle_Arm", (-0.07, 0.0, 0.675), (0.22, 0.042, 0.022), stand_mat, col_stand, 0.002)

    normalize_to_ground(sc)
    if light:
        apply_light_decimate(sc, 0.45, 16)
    return sc


# ==============================================================================
# 3 & 4. SENGOKU ARMOR (戦国甲冑: 武将用当世具足 / 足軽用御貸具足)
# ==============================================================================
def build_armor(rank="commander", version="v2", light=False):
    sc = clear_scene()
    ut = not light
    is_cmd = rank == "commander"

    iron = make_mat("Iron_Black_Lacquer", (0.09, 0.09, 0.10, 1.0), 0.36 if is_cmd else 0.56, 0.72, "iron_patina_albedo.png", "iron_patina_rough.png", ut)
    urushi = make_mat("Urushi_Lacquer", (0.04, 0.03, 0.028, 1.0), 0.22 if is_cmd else 0.45, 0.15, "urushi_black_albedo.png", "urushi_black_rough.png", ut)
    odoshi = make_mat("Odoshi_Navy", (0.09, 0.14, 0.28, 1.0), 0.76, 0.0, "odoshi_navy_albedo.png", "odoshi_navy_rough.png", ut)
    hemp = make_mat("Hemp_Indigo", (0.11, 0.13, 0.19, 1.0), 0.88, 0.0, "hemp_indigo_albedo.png", None, ut)
    brass = make_mat("Brass_Trim", (0.72, 0.54, 0.22, 1.0), 0.28, 0.88, "brass_aged_albedo.png", "brass_aged_rough.png", ut)
    stand_mat = make_mat("Armor_Stand", (0.18, 0.12, 0.07, 1.0), 0.72, 0.0, "wood_aged_albedo.png", None, ut)

    # Named collections/groups matching 工程E & 工程H part-by-part display
    c_stand = ensure_collection("DisplayStand")
    c_kabuto = ensure_collection("Kabuto")
    c_dou = ensure_collection("Dou")
    c_sode = ensure_collection("Sode")
    c_kusa = ensure_collection("Kusazuri")
    c_kote = ensure_collection("Kote")
    c_sune = ensure_collection("Suneate")
    c_haidate = ensure_collection("Haidate")

    segs = 20 if light else 32
    aseg = 10 if light else 18

    # --- Display Stand / Mannequin Core (Z=0 to Z=1.48) ---
    add_box("DisplayStand_Base", (0, 0, 0.020), (0.44, 0.36, 0.040), stand_mat, c_stand, 0.004)
    add_tube("DisplayStand_Post", [(0, 0, 0.04), (0, 0, 1.46)], [0.022, 0.018], stand_mat, c_stand, sides=10)
    add_box("DisplayStand_ShoulderBar", (0, 0, 1.33), (0.36, 0.035, 0.030), stand_mat, c_stand, 0.003)

    # --- 1. DOU (胴): Z = 0.90 to 1.36 ---
    if version == "v1":
        add_lathe("Dou_Torso", [(0.15, 0.90), (0.17, 1.12), (0.16, 1.32), (0.09, 1.34)], urushi if is_cmd else iron, c_dou, segs=16, rx=1.15, ry=0.82)
    else:
        # Anatomically tapered okegawa-do (wider chest, slight waist nip, bottom rim)
        dou_prof = [
            (0.148, 0.90), (0.144, 0.98), (0.155, 1.08),
            (0.172, 1.18), (0.174, 1.27), (0.152, 1.34), (0.105, 1.355)
        ]
        add_lathe("Dou_Cuirass_Core", dou_prof, urushi if is_cmd else iron, c_dou, segs=segs, rx=1.18, ry=0.82)
        if is_cmd:
            # Horizontal lame bands (yokohagi okegawa-do) + brass muna-ita trim
            for idx, z in enumerate((0.94, 1.01, 1.08, 1.15, 1.22, 1.29)):
                r_band = 0.149 + 0.024 * sin((z - 0.90) * 3.8)
                add_curved_shell(f"Dou_Lame_{idx+1}", -pi, pi, [(r_band + 0.005, z + 0.028), (r_band + 0.005, z)], 0.006, odoshi if idx in (1, 3) else iron, c_dou, a_segs=segs, rx=1.18, ry=0.82)
            # Brass chest/collar trim
            add_curved_shell("Dou_Brass_Trim", -0.85, 0.85, [(0.164, 1.335), (0.168, 1.305)], 0.007, brass, c_dou, a_segs=14, ox=0.0, oy=0.0, rx=1.18, ry=0.82)
        # Watagami (shoulder straps)
        for side in (-1, 1):
            pts = [(side * 0.115, 0.08, 1.30), (side * 0.120, 0.03, 1.39), (side * 0.120, -0.04, 1.39), (side * 0.115, -0.08, 1.30)]
            add_tube(f"Dou_Watagami_{'L' if side<0 else 'R'}", pts, [(0.028, 0.010)] * 4, odoshi if is_cmd else hemp, c_dou, sides=8)

    # --- 2. KABUTO (兜) or JINGASA (陣笠): Z = 1.44 to 1.66 ---
    if is_cmd:
        # Suji-kabuto bowl (rounded multi-tier dome)
        bowl = [(0.115, 1.47), (0.118, 1.52), (0.108, 1.575), (0.078, 1.620), (0.035, 1.645), (0.005, 1.652)]
        add_lathe("Kabuto_Bowl", bowl, iron, c_kabuto, segs=segs, rx=0.95, ry=1.08)
        if version == "v2":
            # Raised suji ridges
            num_suji = 8 if light else 12
            for i in range(num_suji):
                ang = 2 * pi * i / num_suji
                pts = [(r * 0.96 * cos(ang), r * 1.09 * sin(ang), z) for r, z in bowl[:-1]]
                add_tube(f"Kabuto_Suji_{i+1}", pts, [0.003] * len(pts), iron, c_kabuto, sides=5)
            # Mabizashi (visor peak, front is -Y)
            add_curved_shell("Kabuto_Visor", -pi * 0.80, -pi * 0.20, [(0.116, 1.485), (0.145, 1.458)], 0.005, iron, c_kabuto, a_segs=12, rx=0.95, ry=1.08)
            # Generic crescent reference maedate (no specific historical clan crest!)
            add_curved_shell("Kabuto_Maedate_Ref", -pi * 0.62, -pi * 0.38, [(0.125, 1.59), (0.125, 1.52)], 0.006, brass, c_kabuto, a_segs=8, ox=0.0, oy=-0.02, rx=1.1, ry=1.0)
        # Shikoro (neck guard: 4 or 5 tiered back/side arcs)
        tiers = 3 if (version == "v1" or light) else 5
        for t in range(tiers):
            z_top = 1.47 - t * 0.028
            r_top = 0.120 + t * 0.012
            add_curved_shell(f"Kabuto_Shikoro_{t+1}", -0.22, pi + 0.22, [(r_top, z_top), (r_top + 0.010, z_top - 0.025)], 0.006, odoshi, c_kabuto, a_segs=aseg, rx=0.96, ry=1.08)
    else:
        # Ashigaru Jingasa (flared conical war hat)
        if version == "v1":
            add_lathe("Kabuto_Jingasa", [(0.19, 1.46), (0.11, 1.53), (0.01, 1.60)], iron, c_kabuto, segs=16)
        else:
            j_prof = [(0.195, 1.455), (0.165, 1.480), (0.120, 1.520), (0.065, 1.565), (0.015, 1.595), (0.004, 1.600)]
            add_lathe("Kabuto_Jingasa", j_prof, iron, c_kabuto, segs=segs, rx=0.96, ry=1.04)
            add_curved_shell("Kabuto_Jingasa_Cord", -0.8, 0.8, [(0.08, 1.48), (0.07, 1.38)], 0.004, hemp, c_kabuto, a_segs=8, oy=-0.03)

    # --- 3. SODE (袖): Z = 1.05 to 1.36 ---
    for side in (-1, 1):
        lbl = "L" if side < 0 else "R"
        a_mid = pi if side < 0 else 0.0
        if is_cmd:
            s_tiers = 4 if (version == "v1" or light) else 6
            for t in range(s_tiers):
                z_top = 1.345 - t * 0.042
                r_off = 0.220 + t * 0.005
                add_curved_shell(f"Sode_{lbl}_{t+1}", a_mid - 0.55, a_mid + 0.55, [(r_off, z_top), (r_off + 0.006, z_top - 0.038)], 0.006, odoshi if t % 2 == 0 else urushi, c_sode, a_segs=8, rx=1.05, ry=0.88)
        else:
            # Ashigaru minimal shoulder guard (ko-hire)
            for t in range(2):
                z_top = 1.345 - t * 0.035
                add_curved_shell(f"Sode_Kohire_{lbl}_{t+1}", a_mid - 0.42, a_mid + 0.42, [(0.205 + t * 0.004, z_top), (0.210 + t * 0.004, z_top - 0.032)], 0.005, iron, c_sode, a_segs=6, rx=1.05, ry=0.88)

    # --- 4. KUSAZURI (草摺): Z = 0.62 to 0.90 (flared outward to prevent clipping!) ---
    # Angles around body: front (-pi/2), back (+pi/2), left (pi), right (0)
    k_panels = [
        ("FrontL", -pi * 0.72, -pi * 0.52),
        ("FrontR", -pi * 0.48, -pi * 0.28),
        ("BackL", pi * 0.52, pi * 0.72),
        ("BackR", pi * 0.28, pi * 0.48),
        ("SideL", pi * 0.80, pi * 1.18),
        ("SideR", -0.18, 0.18),
    ] if is_cmd else [
        ("Front", -pi * 0.68, -pi * 0.32),
        ("Back", pi * 0.32, pi * 0.68),
        ("SideL", pi * 0.82, pi * 1.16),
        ("SideR", -0.16, 0.16),
    ]
    k_tiers = (3 if light else 5) if is_cmd else 3
    for pname, a0, a1 in k_panels:
        for t in range(k_tiers):
            z_top = 0.905 - t * 0.048
            # v2 flares outward smoothly so there is clear clearance over haidate
            r_in = (0.158 if version == "v1" else 0.166) + t * (0.004 if version == "v1" else 0.011)
            mat_k = odoshi if (is_cmd and t < k_tiers - 1) else urushi
            add_curved_shell(f"Kusazuri_{pname}_{t+1}", a0, a1, [(r_in, z_top), (r_in + 0.009, z_top - 0.044)], 0.006, mat_k, c_kusa, a_segs=6, rx=1.18, ry=0.84)

    # --- 5. HAIDATE (佩楯 - commander only, or minimal cloth thigh guard): Z = 0.50 to 0.82 ---
    if is_cmd:
        for side in (-1, 1):
            lbl = "L" if side < 0 else "R"
            add_curved_shell(f"Haidate_{lbl}", -pi * 0.78 if side < 0 else -pi * 0.38, -pi * 0.60 if side < 0 else -pi * 0.22,
                             [(0.145, 0.78), (0.148, 0.54)], 0.006, hemp, c_haidate, a_segs=6, rx=1.05, ry=0.82)

    # --- 6. KOTE (籠手): Z = 0.78 to 1.28 ---
    for side in (-1, 1):
        lbl = "L" if side < 0 else "R"
        arm_pts = [(side * 0.225, 0.0, 1.27), (side * 0.255, -0.02, 1.05), (side * 0.265, -0.08, 0.82)]
        add_tube(f"Kote_Sleeve_{lbl}", arm_pts, [0.048, 0.042, 0.036], hemp, c_kote, sides=10 if light else 14)
        # Forearm iron splints (shino-gote)
        if version == "v2":
            splint_n = 3 if is_cmd else 2
            for s_i in range(splint_n):
                off_y = -0.02 - s_i * 0.015
                add_box(f"Kote_Splint_{lbl}_{s_i+1}", (side * 0.278, off_y - 0.04, 0.94), (0.012, 0.018, 0.16), iron, c_kote, 0.002, rot=(0.24, side * 0.06, 0))
            if is_cmd:
                add_box(f"Kote_Tekkou_{lbl}", (side * 0.265, -0.09, 0.80), (0.022, 0.055, 0.055), iron, c_kote, 0.003)

    # --- 7. SUNEATE (脛当): Z = 0.12 to 0.52 ---
    for side in (-1, 1):
        lbl = "L" if side < 0 else "R"
        x_leg = side * 0.095
        add_curved_shell(f"Suneate_Shin_{lbl}", -pi * 0.85, -pi * 0.15, [(0.058, 0.46), (0.054, 0.28), (0.048, 0.13)], 0.006, iron, c_sune, a_segs=8, ox=x_leg, oy=0.0)
        if version == "v2" and is_cmd:
            add_curved_shell(f"Suneate_Knee_{lbl}", -pi * 0.82, -pi * 0.18, [(0.062, 0.53), (0.060, 0.46)], 0.006, hemp, c_sune, a_segs=6, ox=x_leg, oy=0.0)

    normalize_to_ground(sc)
    if light:
        apply_light_decimate(sc, 0.45, 20)
    return sc


# ==============================================================================
# 5. MATCHLOCK (火縄銃: 非機能・外観限定展示CG) ~1.28 m
# Strictly closed solid geometry: NO bore, NO internal lock, NO trigger mechanism
# ==============================================================================
def build_matchlock(version="v2", light=False):
    sc = clear_scene()
    ut = not light
    stock_mat = make_mat("Stock_Oak", (0.24, 0.12, 0.055, 1.0), 0.62, 0.0, "wood_stock_albedo.png", None, ut)
    iron = make_mat("Barrel_Iron_Solid", (0.085, 0.085, 0.092, 1.0), 0.38, 0.78, "iron_patina_albedo.png", "iron_patina_rough.png", ut)
    brass = make_mat("Mount_Brass", (0.72, 0.54, 0.22, 1.0), 0.28, 0.88, "brass_aged_albedo.png", "brass_aged_rough.png", ut)
    stand_mat = make_mat("Display_Stand", (0.14, 0.08, 0.04, 1.0), 0.72, 0.0, "wood_aged_albedo.png", None, ut)

    c_stock = ensure_collection("Stock_Solid")
    c_barrel = ensure_collection("Barrel_Solid_Exterior")
    c_mount = ensure_collection("Mount_Bands")
    c_lock = ensure_collection("Lock_Plate_Exterior")
    c_ramrod = ensure_collection("Ramrod_Exterior")
    c_stand = ensure_collection("Display_Stand")

    # Orientation: length along X (-0.64 m butt to +0.64 m muzzle), gun held upright at Z ~ 0.34 m on display rack
    z_base = 0.30
    if version == "v1":
        add_box("Stock_Main", (-0.12, 0, z_base), (0.98, 0.036, 0.055), stock_mat, c_stock)
        # Solid closed octagonal bar (NO bore)
        add_tube("Barrel_Solid_Octagonal", [(-0.34, 0, z_base + 0.035), (0.64, 0, z_base + 0.035)], [0.015, 0.014], iron, c_barrel, sides=8)
        add_box("Lock_Plate_Solid", (-0.28, -0.022, z_base + 0.01), (0.12, 0.008, 0.038), brass, c_lock)
    else:
        # Refined curved Tanegashima buttstock & fore-end (solid closed wood block)
        stock_pts = [
            (-0.62, 0.0, z_base - 0.048),  # butt end (hō-ate curved downward)
            (-0.50, 0.0, z_base - 0.025),
            (-0.36, 0.0, z_base + 0.002),  # wrist
            (-0.18, 0.0, z_base + 0.012),  # lock bed
            (0.18,  0.0, z_base + 0.014),
            (0.48,  0.0, z_base + 0.015),  # fore-end tip
        ]
        stock_rads = [(0.018, 0.034), (0.019, 0.030), (0.018, 0.024), (0.020, 0.027), (0.017, 0.022), (0.014, 0.018)]
        add_tube("Stock_Solid_Body", stock_pts, stock_rads, stock_mat, c_stock, sides=10 if light else 14)

        # Solid tapered octagonal barrel exterior (NO bore, solid closed ends)
        barrel_pts = [(-0.33, 0.0, z_base + 0.036), (0.15, 0.0, z_base + 0.036), (0.58, 0.0, z_base + 0.036), (0.64, 0.0, z_base + 0.036)]
        barrel_rads = [0.016, 0.0135, 0.0125, 0.015]  # slight swell at closed muzzle ring (suguchi)
        add_tube("Barrel_Solid_Octagonal", barrel_pts, barrel_rads, iron, c_barrel, sides=8)

        # Exterior sight blocks (solid shapes on top of barrel)
        add_box("Barrel_Rear_Sight_Ext", (-0.28, 0.0, z_base + 0.054), (0.018, 0.010, 0.010), iron, c_barrel, 0.001)
        add_box("Barrel_Front_Sight_Ext", (0.59, 0.0, z_base + 0.052), (0.014, 0.006, 0.008), iron, c_barrel, 0.001)

        # Brass barrel bands (dōgane)
        for idx, bx in enumerate((-0.06, 0.22, 0.45)):
            add_tube(f"Mount_Band_{idx+1}", [(bx - 0.008, 0, z_base + 0.025), (bx + 0.008, 0, z_base + 0.025)], [(0.018, 0.026), (0.018, 0.026)], brass, c_mount, sides=12)

        # Exterior solid lock plate & serpentine silhouette (no internal sear/springs/moving parts)
        add_box("Lock_Plate_Solid_Ext", (-0.27, -0.021, z_base + 0.012), (0.145, 0.006, 0.036), brass, c_lock, 0.0015)
        add_box("Lock_Flashpan_Ext", (-0.29, -0.020, z_base + 0.034), (0.024, 0.014, 0.010), iron, c_lock, 0.001)
        # Solid S-curved serpentine silhouette (hibasami)
        serp = [(-0.23, -0.025, z_base + 0.012), (-0.24, -0.027, z_base + 0.044), (-0.275, -0.026, z_base + 0.060)]
        add_tube("Lock_Serpentine_Silhouette", serp, [0.004, 0.0045, 0.005], brass, c_lock, sides=8)
        # Solid trigger guard loop silhouette (non-moving)
        add_box("Trigger_Guard_Solid_Ext", (-0.33, 0.0, z_base - 0.024), (0.075, 0.012, 0.020), brass, c_lock, 0.002)

        # Solid exterior ramrod silhouette tucked under fore-end
        add_tube("Ramrod_Solid_Ext", [(0.05, 0.0, z_base - 0.006), (0.52, 0.0, z_base - 0.006)], [0.0045, 0.004], stock_mat, c_ramrod, sides=8)

    # Museum horizontal twin-cradle stand (Z=0 grounded)
    add_box("DisplayStand_BaseBar", (-0.05, 0.0, 0.012), (0.72, 0.16, 0.024), stand_mat, c_stand, 0.002)
    for sx in (-0.32, 0.24):
        add_box(f"DisplayStand_Post_{int(sx*100)}", (sx, 0.0, 0.155), (0.028, 0.040, 0.265), stand_mat, c_stand, 0.002)
        add_box(f"DisplayStand_Cradle_{int(sx*100)}", (sx, 0.0, 0.285), (0.032, 0.058, 0.022), stand_mat, c_stand, 0.002)

    normalize_to_ground(sc)
    if light:
        apply_light_decimate(sc, 0.48, 16)
    return sc


# ==============================================================================
# BUILD PIPELINE & METRICS
# ==============================================================================
def _node_matrix(n):
    if "matrix" in n:
        arr = n["matrix"]
        return Matrix([arr[0:4], arr[4:8], arr[8:12], arr[12:16]]).transposed()
    t = n.get("translation", [0.0, 0.0, 0.0])
    rx, ry, rz, rw = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = n.get("scale", [1.0, 1.0, 1.0])
    m = Matrix.Translation(Vector(t))
    rot = Matrix((
        (1 - 2*(ry*ry + rz*rz), 2*(rx*ry - rz*rw), 2*(rx*rz + ry*rw), 0),
        (2*(rx*ry + rz*rw), 1 - 2*(rx*rx + rz*rz), 2*(ry*rz - rx*rw), 0),
        (2*(rx*rz - ry*rw), 2*(ry*rz + rx*rw), 1 - 2*(rx*rx + ry*ry), 0),
        (0, 0, 0, 1),
    ))
    sc = Matrix.Diagonal((s[0], s[1], s[2], 1.0))
    return m @ rot @ sc


def glb_stats(path: Path) -> dict:
    raw = path.read_bytes()
    magic, ver, total, jlen, jtype = struct.unpack_from("<5I", raw, 0)
    assert magic == 0x46546C67 and ver == 2 and total == len(raw) and jtype == 0x4E4F534A
    g = json.loads(raw[20:20 + jlen])
    bin_off = 20 + jlen + 8
    bin_data = raw[bin_off:]
    tris = 0
    verts = 0
    mins = [float("inf")] * 3
    maxs = [-float("inf")] * 3

    def visit(ni, parent_m):
        nonlocal tris, verts
        n = g["nodes"][ni]
        wm = parent_m @ _node_matrix(n)
        if "mesh" in n:
            m = g["meshes"][n["mesh"]]
            for p in m.get("primitives", []):
                acc = g["accessors"][p["attributes"]["POSITION"]]
                bv = g["bufferViews"][acc["bufferView"]]
                stride = bv.get("byteStride", 12)
                base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                verts += acc["count"]
                for idx in range(acc["count"]):
                    x, y, z = struct.unpack_from("<3f", bin_data, base + idx * stride)
                    wv = wm @ Vector((x, y, z))
                    for k in range(3):
                        mins[k] = min(mins[k], wv[k])
                        maxs[k] = max(maxs[k], wv[k])
                if "indices" in p:
                    tris += g["accessors"][p["indices"]]["count"] // 3
                else:
                    tris += acc["count"] // 3
        for ch in n.get("children", []):
            visit(ch, wm)

    for root_i in g["scenes"][g.get("scene", 0)]["nodes"]:
        visit(root_i, Matrix.Identity(4))

    mesh_nodes = [n["name"] for n in g.get("nodes", []) if "mesh" in n]
    return {
        "file": path.name,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "vertices": verts,
        "triangles": tris,
        "materials": len(g.get("materials", [])),
        "imagesEmbedded": len(g.get("images", [])),
        "meshNodes": len(mesh_nodes),
        "extentsM": [round(maxs[k] - mins[k], 4) for k in range(3)],
        "minY_m": round(mins[1], 5),
    }


def export_model(sc, blend_path: Path, glb_path: Path):
    # Pack external textures into .blend so .blend is self-contained and editable
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
    )


def main():
    specs = [
        ("ANT-crate", "木箱（比較対照）", lambda ver, lt: build_crate(ver, lt)),
        ("ANT-yumi-nuriyumi", "和弓（黒漆塗弓・共通基準）", lambda ver, lt: build_yumi("nuriyumi", ver, lt)),
        ("ANT-yumi-shigetou", "和弓（重籐弓・比較候補）", lambda ver, lt: build_yumi("shigetou", ver, lt)),
        ("ANT-armor-commander", "戦国甲冑（武将用当世具足）", lambda ver, lt: build_armor("commander", ver, lt)),
        ("ANT-armor-ashigaru", "戦国甲冑（足軽用御貸具足）", lambda ver, lt: build_armor("ashigaru", ver, lt)),
        ("ANT-matchlock", "火縄銃（非機能・外観限定展示CG）", lambda ver, lt: build_matchlock(ver, lt)),
    ]
    summary = {}
    for mid, label, fn in specs:
        # 1. Build v1 baseline
        sc1 = fn("v1", False)
        v1_blend = V1_DIR / f"{mid}-v1.blend"
        v1_glb = V1_DIR / f"{mid}-v1.glb"
        export_model(sc1, v1_blend, v1_glb)
        s_v1 = glb_stats(v1_glb)

        # 2. Build v2 display (textured, refined)
        sc2 = fn("v2", False)
        v2_blend = V2_DIR / f"{mid}.blend"
        v2_disp = V2_DIR / f"{mid}-display.glb"
        export_model(sc2, v2_blend, v2_disp)
        s_disp = glb_stats(v2_disp)

        # 3. Build v2 light (web-optimized, untextured scalar PBR + decimated)
        sc2l = fn("v2", True)
        v2_light_blend = V2_DIR / f"{mid}-light.blend"
        v2_light = V2_DIR / f"{mid}-light.glb"
        export_model(sc2l, v2_light_blend, v2_light)
        s_light = glb_stats(v2_light)

        blend_bytes = v2_blend.stat().st_size
        summary[mid] = {
            "id": mid,
            "title": label,
            "v1": s_v1,
            "v2_display": s_disp,
            "v2_light": s_light,
            "blend": {
                "file": v2_blend.name,
                "bytes": blend_bytes,
                "sha256": hashlib.sha256(v2_blend.read_bytes()).hexdigest(),
            },
            "triReductionPct": round((1.0 - s_light["triangles"] / max(1, s_disp["triangles"])) * 100.0, 1),
            "byteReductionPct": round((1.0 - s_light["bytes"] / max(1, s_disp["bytes"])) * 100.0, 1),
        }
        print(f"{mid}: v1={s_v1['triangles']}t/{s_v1['bytes']}B | v2_disp={s_disp['triangles']}t/{s_disp['bytes']}B | v2_light={s_light['triangles']}t/{s_light['bytes']}B ({summary[mid]['triReductionPct']}% tris, {summary[mid]['byteReductionPct']}% bytes)")

    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "build-metrics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
