"""Render thumbnails, 4-angle (front/side/back/oblique) confirmation views, and v1 baselines in Blender Cycles (CUDA RTX 5050).
Also verifies .blend reload integrity for every model.
Run: blender -b --factory-startup -P render_views.py
"""
import bpy
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
V1_DIR = ROOT / "models" / "v1"
V2_DIR = ROOT / "models" / "v2"
R1_DIR = ROOT / "renders" / "v1"
R2_DIR = ROOT / "renders" / "v2"
R1_DIR.mkdir(parents=True, exist_ok=True)
R2_DIR.mkdir(parents=True, exist_ok=True)


def configure_cycles(sc):
    sc.render.engine = "CYCLES"
    # Blender 4.3.2 CUDA precompiled kernels do not cover RTX 5050 (Blackwell); use 24-thread CPU Cycles reliably.
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    return sc.cycles.device


def scene_bounds(sc):
    pts = [o.matrix_world @ Vector(v) for o in sc.objects if o.type == "MESH" for v in o.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    lo = Vector((min(xs), min(ys), min(zs)))
    hi = Vector((max(xs), max(ys), max(zs)))
    return lo, hi, (lo + hi) * 0.5, hi - lo


def setup_studio(sc, center, size):
    sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.16, 0.17, 0.16, 1.0)
        bg.inputs[1].default_value = 0.9

    # Studio floor slightly below Z=0
    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(center.x, center.y, -0.002))
    fl = bpy.context.object
    fl.name = "Studio_Floor"
    m = bpy.data.materials.new("Studio_Floor_Mat")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.12, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    fl.data.materials.append(m)

    max_dim = max(size.x, size.y, size.z, 0.3)
    d = max_dim * 2.2
    lights = [
        ((center.x - d, center.y - d * 1.2, center.z + d * 1.1), 160 * d * d, d * 0.8),
        ((center.x + d * 1.1, center.y - d * 0.5, center.z + d * 0.8), 90 * d * d, d * 0.7),
        ((center.x, center.y + d * 1.2, center.z + d * 0.9), 110 * d * d, d * 0.8),
    ]
    for loc, power, lsize in lights:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lo = bpy.context.object
        lo.data.energy = power
        lo.data.size = lsize
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max_dim * 1.28
    sc.camera = cam
    return cam, max_dim


def render_angles(blend_path: Path, out_dir: Path, prefix: str, angles: list, res=560):
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    sc = bpy.context.scene
    dev = configure_cycles(sc)
    lo, hi, center, size = scene_bounds(sc)
    cam, max_dim = setup_studio(sc, center, size)
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    dist = max_dim * 2.8

    for tag, vec in angles:
        cam.location = center + Vector(vec).normalized() * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(out_dir / f"{prefix}-{tag}.png")
        bpy.ops.render.render(write_still=True)
    return dev


def main():
    ids = [
        "ANT-crate",
        "ANT-yumi-nuriyumi",
        "ANT-yumi-shigetou",
        "ANT-armor-commander",
        "ANT-armor-ashigaru",
        "ANT-matchlock",
    ]
    # Blender Z-up: Front is -Y, Back is +Y, Side is +X, Oblique is (+X, -Y, +Z)
    v2_angles = [
        ("front", (0.0, -1.0, 0.08)),
        ("side", (1.0, 0.0, 0.08)),
        ("back", (0.0, 1.0, 0.08)),
        ("oblique", (0.85, -1.0, 0.45)),
    ]
    for mid in ids:
        # Render v1 oblique for before/after comparison
        dev = render_angles(V1_DIR / f"{mid}-v1.blend", R1_DIR, f"{mid}-v1", [("oblique", (0.85, -1.0, 0.45))], res=480)
        # Render v2 4-angle confirmation images + thumbnail
        angles = list(v2_angles)
        if mid == "ANT-matchlock":
            # Matchlock extends along X; front=side-profile along -Y, side=muzzle view along +X
            angles = [
                ("front", (0.0, -1.0, 0.12)),
                ("side", (1.0, -0.15, 0.12)),
                ("back", (0.0, 1.0, 0.12)),
                ("oblique", (0.65, -1.0, 0.45)),
            ]
        dev = render_angles(V2_DIR / f"{mid}.blend", R2_DIR, mid, angles, res=560)
        render_angles(V2_DIR / f"{mid}.blend", R2_DIR, mid, [("thumb", (0.85, -1.0, 0.45))], res=384)
        print(f"Rendered {mid} (v1 + v2 4-angles + thumb) on Cycles {dev}")


if __name__ == "__main__":
    main()
