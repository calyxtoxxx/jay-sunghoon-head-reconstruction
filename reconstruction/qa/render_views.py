#!/usr/bin/env python3
"""Render head-only clay previews from a Blender character blend.

Run with Blender (not the image Python), for example:

    blender -b path/to/state_fitted.blend -P reconstruction/qa/render_views.py -- --char jay --out reconstruction/qa/runs/jay/iter_01/renders

The script *never saves* the input blend.  It evaluates the mesh objects,
takes an in-memory copy, removes old cameras/lights/floors/body geometry, builds
an orthographic turnaround with a neutral grey world and soft three-point area
lights, and writes 1024x1024 PNGs named {char}_{view}_clay.png.

Coordinate convention used by the project:
  * the character faces -Y (as in the MPFB / FaceFit scenes),
  * +Z is up,
  * +X is the character's left (image right in the front view),
  * "right" camera side means the camera sits at -X (we see the character's
    right profile and the nose points to image right),
  * "left" camera side means the camera sits at +X (left profile, nose to image
    left).

Side / three-quarter convention:
  * jay      : camera on the character's RIGHT (matches ref_head_side.png, where
               the face points to image right),
  * sunghoon : camera on the character's LEFT  (matches ref_head_side.png, where
               the face points to image left),
  * other    : RIGHT unless --side-orientation is supplied.

Isolation is deliberately heuristic but conservative:
  * non-mesh objects (old cameras, lights, empties) are ignored;
  * mesh names matching floor/ground/backdrop/studio/plane/... are ignored;
  * giant flat/planar meshes (floors/backdrops) are ignored;
  * mesh objects that extend far below the head (a full-body mesh) are clipped
    to a vertical cylinder around the head plus a neck cut;
  * separate hair/eyes/head meshes are kept whole (the camera frame crops them).
Use --exclude / --include / --no-body-clip, or explicit --center and
--ortho-scale, when a blend has unusual naming or props.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
DEFAULT_VIEWS = "front,threequarter,side,side_left,side_right,back"
DEFAULT_RES = 1024
DEFAULT_SAMPLES = 32
DEFAULT_MARGIN = 0.07           # empty border fraction on each side in auto mode
DEFAULT_TQ_ANGLE = 35.0         # degrees from the front toward the profile side
DEFAULT_CLAY_SRGB = (0.63, 0.58, 0.53)   # matte warm grey
DEFAULT_BG_SRGB = 0.46          # neutral grey background
DEFAULT_AMBIENT = 0.17
# Area-light powers (W) calibrated for an orthographic scale of 0.34 m.  They
# are scaled by (ortho_scale / 0.34)^2 so the look is independent of framing.
BASE_LIGHT_WATTS = {"key": 40.0, "fill": 11.0, "rim": 30.0}
BASE_ORTHO = 0.34

FLOOR_NAME_RE = re.compile(
    r"(^|[_.\- ])(floor|ground|backdrop|backplate|background|studio|cyclorama|"
    r"wall|platform|plane|stage|room|environment|env|shadowcatcher)([_.\- 0-9]|$)",
    re.IGNORECASE,
)
FOCUS_NAME_RE = re.compile(
    r"(head|hair|face|eye|iris|pupil|brow|lash|skull|ear|teeth|tooth|tongue)",
    re.IGNORECASE,
)
# Names that should never be treated as the head when estimating the default
# centre (a tall crown or hat is rendered, but must not push the frame upward).
ACCESSORY_NAME_RE = re.compile(r"(crown|tiara|hat|cap|helmet|horn|antenna)", re.IGNORECASE)


def srgb_to_linear(c):
    c = float(c)
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def parse_vec3(text, name):
    try:
        vals = [float(x) for x in re.split(r"[,\s]+", text.strip()) if x]
    except Exception as exc:
        raise argparse.ArgumentTypeError(f"--{name}: invalid numbers: {text!r}") from exc
    if len(vals) != 3:
        raise argparse.ArgumentTypeError(f"--{name} expects 3 numbers (x y z), got {text!r}")
    return vals


def parse_args(argv):
    p = argparse.ArgumentParser(description="Render head-only clay views with Blender.")
    p.add_argument("--blend", default=None, help="Blend file to open (optional if Blender was given the .blend).")
    p.add_argument("--char", "--name", dest="char", default=None, help="Character name used in PNG filenames [default: parent dir or 'head'].")
    p.add_argument("--out", required=True, help="Output directory for PNGs and render_meta.json.")
    p.add_argument("--views", default=DEFAULT_VIEWS,
                   help=f"Comma-separated views [default: {DEFAULT_VIEWS}]. "
                        "Allowed: front, threequarter[_left|_right], side, side_left, side_right, back.")
    p.add_argument("--resolution", type=int, default=DEFAULT_RES, help=f"Square PNG size [default: {DEFAULT_RES}].")
    p.add_argument("--samples", type=int, default=DEFAULT_SAMPLES, help=f"Cycles samples [default: {DEFAULT_SAMPLES}].")
    p.add_argument("--engine", choices=["auto", "cycles", "eevee"], default="auto",
                   help="Render engine. auto/cycles use Cycles; eevee is a fast fallback.")
    p.add_argument("--device", choices=["auto", "cpu", "gpu"], default="auto", help="Cycles device preference.")
    p.add_argument("--center", nargs=3, type=float, default=None, metavar=("X", "Y", "Z"),
                   help="Head centre in world metres (three numbers: X Y Z). Default: auto from the visible head/hair region.")
    p.add_argument("--ortho-scale", type=float, default=None,
                   help="Orthographic square side in metres. Default: auto fit of the head/hair region.")
    p.add_argument("--margin", type=float, default=DEFAULT_MARGIN,
                   help=f"Auto-frame empty border fraction per side [default: {DEFAULT_MARGIN}].")
    p.add_argument("--side-orientation", choices=["left", "right", "auto"], default="auto",
                   help="Which profile 'side' and 'threequarter' use. auto: jay=right, sunghoon=left, others=right.")
    p.add_argument("--threequarter-angle", type=float, default=DEFAULT_TQ_ANGLE,
                   help=f"Three-quarter yaw from front in degrees [default: {DEFAULT_TQ_ANGLE}].")
    p.add_argument("--wireframe", action="store_true", help="Also render {char}_{view}_wire.png with dark topology lines.")
    p.add_argument("--no-body-clip", action="store_true",
                   help="Disable the vertical-cylinder/neck clip on full-body meshes (still ignores floors/lights/cameras).")
    p.add_argument("--include", action="append", default=[], metavar="OBJECT",
                   help="Only include this mesh object (repeatable / comma-separated).")
    p.add_argument("--exclude", action="append", default=[], metavar="OBJECT",
                   help="Exclude this mesh object (repeatable / comma-separated).")
    p.add_argument("--exclude-regex", default=None, help="Extra regex of mesh object names to exclude.")
    p.add_argument("--clay-color", default=",".join(str(x) for x in DEFAULT_CLAY_SRGB),
                   help="Clay base colour in sRGB 0-1 as r,g,b [default: 0.63,0.58,0.53].")
    p.add_argument("--bg-grey", type=float, default=DEFAULT_BG_SRGB, help=f"Background sRGB grey 0-1 [default: {DEFAULT_BG_SRGB}].")
    p.add_argument("--meta", default=None, help="Metadata JSON path [default: <out>/render_meta.json].")
    p.add_argument("--seed", type=int, default=7, help="Cycles sampling seed (fixed for repeatability).")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def world_bounds(vertices):
    v = np.asarray(vertices, dtype=np.float64)
    return v.min(axis=0), v.max(axis=0)


def split_names(values):
    out = []
    for v in values:
        out.extend([x.strip() for x in v.split(",") if x.strip()])
    return out


def evaluated_mesh_world(obj, depsgraph):
    """Return a new mesh datablock for obj's evaluated geometry in world space."""
    oe = obj.evaluated_get(depsgraph)
    me = bpy.data.meshes.new_from_object(oe, preserve_all_data_layers=True, depsgraph=depsgraph)
    mat = oe.matrix_world.copy()
    me.transform(mat)
    if mat.determinant() < 0:
        me.flip_normals()
    me.update()
    return me


def bbox_stats_from_arrays(arrays):
    v = np.concatenate([np.asarray(a, dtype=np.float64) for a in arrays], axis=0) if arrays else np.zeros((0, 3))
    if not len(v):
        return None
    return v.min(axis=0), v.max(axis=0)


def is_giant_flat(mn, mx):
    span = mx - mn
    big = float(span.max())
    small = float(span.min())
    # A floor or a backdrop is a huge, paper-thin slab in at least one axis.
    return big >= 2.5 and small <= 0.025


def compute_head_anchor(items, raw_arrays):
    """Estimate (initial centre, head radius R, focus zmax, used_named_focus).

    The top 24 cm of the highest focus geometry is treated as the head/hair
    region.  Focus geometry prefers objects named head/hair/face/eye/...; if
    there are none (e.g. a single 'Human' base body), all candidates are used.
    """
    focus_idx = [i for i, it in enumerate(items)
                 if FOCUS_NAME_RE.search(it["name"]) and not ACCESSORY_NAME_RE.search(it["name"])]
    focus = np.concatenate([raw_arrays[i] for i in focus_idx], axis=0) if focus_idx else None
    if focus is None or len(focus) < 20:
        focus = np.concatenate(raw_arrays, axis=0)
    zmax = float(focus[:, 2].max())
    band = focus[focus[:, 2] >= zmax - 0.24]
    if len(band) < 12:
        band = focus
    bmn, bmx = band.min(axis=0), band.max(axis=0)
    c0 = (bmn + bmx) * 0.5
    # c0[2] is the centre of the 24 cm top band (= zmax - 0.12 when the band is full).
    upper = focus[focus[:, 2] >= zmax - 0.20]
    if len(upper) < 12:
        upper = focus
    rad = np.sqrt((upper[:, 0] - c0[0]) ** 2 + (upper[:, 1] - c0[1]) ** 2)
    R = float(np.percentile(rad, 99.0) * 1.15)
    # Keep the clip cylinder sane in case of a stray far-away vertex.
    R = max(R, 0.045)
    return c0, R, zmax, len(focus_idx) > 0


def clip_mesh_bodylike(me, clip_cx, clip_cy, radius, neck_z):
    """Clip a full-body mesh to the head cylinder and a clean planar neck cut.

    The neck is cut with bmesh.ops.bisect_plane so the cut follows the plane
    exactly (deleting vertices would leave a ragged, topology-dependent edge).
    The radial cylinder clip then removes arms/shoulders away from the neck.
    """
    bm = bmesh.new()
    bm.from_mesh(me)
    n_before = len(bm.verts)
    # Clean horizontal neck cut: keep z >= neck_z, remove everything below.
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(
        bm, geom=geom, dist=1e-7,
        plane_co=(clip_cx, clip_cy, neck_z), plane_no=(0.0, 0.0, 1.0),
        clear_inner=True, clear_outer=False,
    )
    # Radial head cylinder: remove remaining torso/arm geometry outside R.
    r2 = radius * radius
    rm = []
    for v in bm.verts:
        dx = v.co.x - clip_cx
        dy = v.co.y - clip_cy
        if dx * dx + dy * dy > r2:
            rm.append(v)
    if rm:
        bmesh.ops.delete(bm, geom=rm, context="VERTS")
    n_after = len(bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return n_before - n_after


def compute_body_clip(body_arrays, user_center=None):
    """Derive the neck cut and cylinder radius from the full-body mesh itself.

    Only the skin/body mesh is used, so separate hair or a tall accessory can
    neither raise the neck cut nor widen the clip radius.  Returns
    (clip_cx, clip_cy, radius, neck_cut_z, body_zmax, body_center_xy).
    """
    b = np.concatenate(body_arrays, axis=0)
    zmax = float(b[:, 2].max())
    band = b[b[:, 2] >= zmax - 0.24]
    if len(band) < 12:
        band = b
    bmn, bmx = band.min(axis=0), band.max(axis=0)
    bcx, bcy = float((bmn[0] + bmx[0]) * 0.5), float((bmn[1] + bmx[1]) * 0.5)
    upper = b[b[:, 2] >= zmax - 0.20]
    if len(upper) < 12:
        upper = b
    rad = np.sqrt((upper[:, 0] - bcx) ** 2 + (upper[:, 1] - bcy) ** 2)
    R = max(float(np.percentile(rad, 99.0) * 1.15), 0.045)
    neck_z = float(zmax - 2.05 * R)
    if user_center is not None:
        cx, cy = float(user_center[0]), float(user_center[1])
    else:
        cx, cy = bcx, bcy
    return cx, cy, R, neck_z, zmax, (bcx, bcy)


def mesh_vertices_np(me):
    n = len(me.vertices)
    if not n:
        return np.zeros((0, 3), dtype=np.float64)
    arr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", arr)
    return arr.reshape(n, 3).astype(np.float64)


# ---------------------------------------------------------------------------
# Scene construction
# ---------------------------------------------------------------------------
def clear_scene_keep_meshes(scene):
    """Remove every object and collection from the scene; mesh datablocks survive."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    root = scene.collection
    for coll in list(root.children):
        root.children.unlink(coll)
    for coll in list(bpy.data.collections):
        try:
            bpy.data.collections.remove(coll)
        except Exception:
            pass


def make_clay_material(clay_srgb):
    lin = tuple(srgb_to_linear(c) for c in clay_srgb)
    mat = bpy.data.materials.new("QA_Clay")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.32
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0
    mat.diffuse_color = (*lin, 1.0)
    return mat


def make_wire_material(clay_mat):
    mat = clay_mat.copy()
    mat.name = "QA_ClayWire"
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = True
    wire.inputs["Size"].default_value = 1.15
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    clay_col = tuple(bsdf.inputs["Base Color"].default_value)
    mix.inputs["Color1"].default_value = clay_col
    mix.inputs["Color2"].default_value = (0.035, 0.030, 0.028, 1.0)
    nt.links.new(wire.outputs["Factor"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_world(scene, bg_srgb, ambient_strength):
    bg_lin = srgb_to_linear(bg_srgb)
    world = bpy.data.worlds.new("QA_World")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.name = "QA_Background_Camera"
    bg_cam.inputs["Color"].default_value = (bg_lin, bg_lin, bg_lin, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.name = "QA_Ambient_Light"
    bg_amb.inputs["Color"].default_value = (0.92, 0.95, 1.0, 1.0)
    bg_amb.inputs["Strength"].default_value = ambient_strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_amb.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    scene.world = world
    return world


def new_area_light(name, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, type="AREA")
    data.shape = "DISK"
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def orient_object_to(obj, target, loc):
    obj.location = loc
    obj.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat("Z", "Y").to_euler()


def setup_light_rig(scene, ortho_scale):
    """Create key/fill/rim area lights; positions/orientation are updated per view."""
    rf = float(ortho_scale)
    scale_pow = (rf / BASE_ORTHO) ** 2
    key = new_area_light("QA_Key", (1.0, 0.965, 0.92))
    fill = new_area_light("QA_Fill", (0.90, 0.95, 1.0))
    rim = new_area_light("QA_Rim", (1.0, 0.975, 0.94))
    key.data.energy = BASE_LIGHT_WATTS["key"] * scale_pow
    fill.data.energy = BASE_LIGHT_WATTS["fill"] * scale_pow
    rim.data.energy = BASE_LIGHT_WATTS["rim"] * scale_pow
    key.data.size = 3.0 * rf
    fill.data.size = 3.6 * rf
    rim.data.size = 2.2 * rf
    return {"key": key, "fill": fill, "rim": rim, "rf": rf}


def place_light_rig(rig, target, cam_dir):
    """Rotate the three-point studio with the camera so every view is lit alike."""
    d = Vector((cam_dir[0], cam_dir[1], 0.0)).normalized()
    r = Vector((-d.y, d.x, 0.0))     # camera/image right
    up = Vector((0.0, 0.0, 1.0))
    rf = rig["rf"]
    t = Vector(target)
    pos_key = t + (d * 4.2 - r * 2.6 + up * 2.6) * rf
    pos_fill = t + (d * 4.8 + r * 2.8 + up * 0.6) * rf
    pos_rim = t + (-d * 3.6 + r * 1.6 + up * 2.8) * rf
    orient_object_to(rig["key"], t, pos_key)
    orient_object_to(rig["fill"], t, pos_fill)
    orient_object_to(rig["rim"], t, pos_rim)


def make_camera(scene, ortho_scale):
    data = bpy.data.cameras.new("QA_OrthoCam")
    data.type = "ORTHO"
    data.ortho_scale = float(ortho_scale)
    data.clip_start = 0.01
    data.clip_end = 100.0
    data.lens = 50.0
    cam = bpy.data.objects.new("QA_OrthoCam", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def place_camera(cam, target, cam_dir, ortho_scale):
    t = Vector(target)
    d = Vector((cam_dir[0], cam_dir[1], 0.0)).normalized()
    dist = max(3.0, 10.0 * float(ortho_scale))
    loc = t + d * dist
    cam.location = loc
    cam.rotation_euler = (loc - t).to_track_quat("Z", "Y").to_euler()
    cam.data.ortho_scale = float(ortho_scale)


def resolve_views(view_names, side_sign, tq_angle):
    """Return [(name, cam_dir_xyz, azimuth_deg)] for the requested names."""
    a = math.radians(tq_angle)
    sa, ca = math.sin(a), math.cos(a)
    table = {
        "front": ((0.0, -1.0, 0.0), 0.0),
        "back": ((0.0, 1.0, 0.0), 180.0),
        "side": ((float(side_sign), 0.0, 0.0), 90.0 * side_sign),
        "side_right": ((-1.0, 0.0, 0.0), -90.0),
        "side_left": ((1.0, 0.0, 0.0), 90.0),
        "threequarter": ((side_sign * sa, -ca, 0.0), side_sign * tq_angle),
        "threequarter_right": ((-sa, -ca, 0.0), -tq_angle),
        "threequarter_left": ((sa, -ca, 0.0), tq_angle),
    }
    out = []
    for raw in view_names:
        name = raw.strip().lower()
        if not name:
            continue
        if name not in table:
            raise ValueError(f"Unknown view {raw!r}; allowed: {', '.join(table)}")
        d, az = table[name]
        out.append((name, d, az))
    if not out:
        raise ValueError("No views requested.")
    return out


def configure_render(scene, args, engine, device_label):
    r = scene.render
    r.resolution_x = args.resolution
    r.resolution_y = args.resolution
    r.resolution_percentage = 100
    r.pixel_aspect_x = 1.0
    r.pixel_aspect_y = 1.0
    r.film_transparent = False
    r.use_file_extension = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = "sRGB"
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    if engine == "eevee":
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        try:
            scene.eevee.taa_render_samples = max(16, min(args.samples * 2, 128))
            scene.eevee.use_raytracing = True
        except Exception:
            pass
    else:
        scene.render.engine = "CYCLES"
        cy = scene.cycles
        cy.samples = int(args.samples)
        cy.seed = int(args.seed)
        cy.use_animated_seed = False
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.02
        cy.use_denoising = True
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
        try:
            cy.max_bounces = 4
            cy.diffuse_bounces = 2
            cy.glossy_bounces = 2
            cy.transmission_bounces = 0
            cy.transparent_max_bounces = 4
            cy.volume_bounces = 0
        except Exception:
            pass
        cy.device = "GPU" if device_label != "CPU" else "CPU"


def setup_cycles_device(scene, prefer):
    """Pick a GPU backend when requested/available; returns label like GPU:OPTIX or CPU."""
    if prefer == "cpu":
        scene.cycles.device = "CPU"
        return "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        scene.cycles.device = "CPU"
        return "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            names = [d.name for d in prefs.devices if d.type == backend]
            if not names:
                continue
            for d in prefs.devices:
                d.use = (d.type == backend)
            scene.cycles.device = "GPU"
            return f"GPU:{backend}"
        except Exception:
            continue
    scene.cycles.device = "CPU"
    return "CPU"


def detect_gpu_backend():
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.get_devices()
        for backend in ("OPTIX", "CUDA"):
            if any(d.type == backend for d in prefs.devices):
                return backend
    except Exception:
        pass
    return None


def render_one(scene, filepath):
    scene.render.filepath = str(filepath)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv):
    args = parse_args(argv)
    t_start = time.time()

    if args.blend:
        want = Path(args.blend).expanduser().resolve()
        cur = Path(bpy.data.filepath).resolve() if bpy.data.filepath else None
        if cur != want:
            bpy.ops.wm.open_mainfile(filepath=str(want))

    scene = bpy.context.scene
    blend_path = str(Path(bpy.data.filepath).resolve()) if bpy.data.filepath else (args.blend or "")
    if not blend_path:
        raise SystemExit("render_views.py: no blend file is open; pass a .blend to Blender or --blend PATH")

    char = args.char
    if not char:
        parent = Path(blend_path).parent.name
        char = parent if parent else "head"
    char = re.sub(r"[^A-Za-z0-9_.-]+", "_", char)

    if args.side_orientation == "auto":
        side_orientation = "left" if char.lower() == "sunghoon" else "right"
    else:
        side_orientation = args.side_orientation
    side_sign = -1.0 if side_orientation == "right" else 1.0

    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    meta_path = Path(args.meta).expanduser().resolve() if args.meta else out_dir / "render_meta.json"

    include_names = set(split_names(args.include))
    exclude_names = set(split_names(args.exclude))
    extra_excl = re.compile(args.exclude_regex, re.IGNORECASE) if args.exclude_regex else None

    clay_srgb = parse_vec3(args.clay_color, "clay-color")
    view_specs = resolve_views([v for v in args.views.split(",")], side_sign, args.threequarter_angle)

    # ---- Collect and evaluate candidate meshes before deleting anything ----
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    items = []        # {name, mesh, raw_min, raw_max, array}
    excluded = []     # {name, type, reason}
    for obj in list(scene.objects):
        if obj.type != "MESH":
            if obj.type in {"CAMERA", "LIGHT"}:
                excluded.append({"name": obj.name, "type": obj.type, "reason": "non-mesh (old camera/light)"})
            continue
        if obj.hide_render:
            excluded.append({"name": obj.name, "type": "MESH", "reason": "hide_render"})
            continue
        if include_names and obj.name not in include_names:
            excluded.append({"name": obj.name, "type": "MESH", "reason": "not in --include"})
            continue
        if obj.name in exclude_names:
            excluded.append({"name": obj.name, "type": "MESH", "reason": "--exclude"})
            continue
        if FLOOR_NAME_RE.search(obj.name) or (extra_excl and extra_excl.search(obj.name)):
            excluded.append({"name": obj.name, "type": "MESH", "reason": "floor/backdrop name"})
            continue
        me = evaluated_mesh_world(obj, depsgraph)
        if len(me.vertices) == 0:
            bpy.data.meshes.remove(me)
            excluded.append({"name": obj.name, "type": "MESH", "reason": "empty evaluated mesh"})
            continue
        arr = mesh_vertices_np(me)
        mn, mx = world_bounds(arr)
        if is_giant_flat(mn, mx):
            bpy.data.meshes.remove(me)
            excluded.append({"name": obj.name, "type": "MESH", "reason": "giant flat plane (floor/backdrop geometry)"})
            continue
        items.append({"name": obj.name, "mesh": me, "raw_min": mn, "raw_max": mx, "array": arr})

    if not items:
        raise SystemExit("render_views.py: no usable mesh objects found after filtering. "
                         "Check --include/--exclude and object names.")

    raw_arrays = [it["array"] for it in items]
    c0, head_radius, focus_zmax, had_named_focus = compute_head_anchor(items, raw_arrays)
    c0 = np.asarray(c0, dtype=np.float64)

    # A mesh is treated as a full body if it extends far below the head region.
    body_like = []
    for it in items:
        it["body_like"] = bool((not args.no_body_clip) and it["raw_min"][2] < c0[2] - 0.36)
    # Drop non-body mesh objects that sit far away from the head (stray props,
    # instruments, distant set pieces).  Head/hair/accessories are kept whole.
    far_thresh = max(0.35, 4.0 * float(head_radius))
    kept_items = []
    for it in items:
        if not it["body_like"]:
            mn, mx = it["raw_min"], it["raw_max"]
            nearest = np.maximum(np.maximum(mn - c0, 0.0), c0 - mx)
            dist = float(np.linalg.norm(nearest))
            if dist > far_thresh:
                excluded.append({"name": it["name"], "type": "MESH",
                                 "reason": f"unrelated prop far from head (nearest bbox distance {dist:.3f} m > {far_thresh:.3f} m)"})
                bpy.data.meshes.remove(it["mesh"])
                continue
        if it["body_like"]:
            body_like.append(it["name"])
        kept_items.append(it)
    items = kept_items
    if not items:
        raise SystemExit("render_views.py: every candidate mesh was classified as a far-away prop.")
    raw_arrays = [it["array"] for it in items]

    center_arg = np.asarray(args.center, dtype=np.float64) if args.center is not None else None

    # Body-only head anchor: the neck cut and clip cylinder are derived from
    # the full-body mesh itself, never from separate hair / tall accessories.
    body_indices = [i for i, it in enumerate(items) if it["body_like"]]
    if body_indices and not args.no_body_clip:
        body_arrays = [raw_arrays[i] for i in body_indices]
        clip_cx, clip_cy, clip_radius, neck_cut_z, body_zmax, body_center_xy = compute_body_clip(
            body_arrays, user_center=center_arg)
        removed_counts = {}
        for i in body_indices:
            it = items[i]
            removed_counts[it["name"]] = clip_mesh_bodylike(
                it["mesh"], clip_cx, clip_cy, clip_radius, neck_cut_z)
    else:
        clip_cx, clip_cy = float(c0[0]), float(c0[1])
        clip_radius = float(head_radius)
        neck_cut_z = float(focus_zmax - 2.05 * head_radius)
        body_zmax = float(focus_zmax)
        body_center_xy = (clip_cx, clip_cy)
        removed_counts = {}

    # ---- Framing ----
    # Auto framing fits all isolated geometry (head + neck stub + whole separate
    # hair/eyes/accessories) into one square orthographic frame shared by every
    # view.  The horizontal extent uses max(X span, Y span) so front and profile
    # views share exactly the same ortho_scale.
    frame_arrays = []
    for it in items:
        a = mesh_vertices_np(it["mesh"])
        if len(a):
            frame_arrays.append(a)
    if not frame_arrays:
        raise SystemExit("render_views.py: body clipping removed every vertex; supply --center/--ortho-scale or --no-body-clip.")
    smn, smx = bbox_stats_from_arrays(frame_arrays)
    bbox_center = (smn + smx) * 0.5
    span = smx - smn
    horizontal_span = float(max(span[0], span[1]))
    vertical_span = float(span[2])
    margin = float(max(0.0, min(0.35, args.margin)))
    auto_ortho = float(max(horizontal_span, vertical_span) / (1.0 - 2.0 * margin))

    explicit_center = center_arg is not None
    if explicit_center and args.ortho_scale is not None:
        frame_mode = "explicit"
        center = center_arg
        ortho = float(args.ortho_scale)
    elif args.ortho_scale is not None:
        frame_mode = "explicit-ortho+auto-center"
        center = bbox_center
        ortho = float(args.ortho_scale)
    elif center_arg is not None:
        frame_mode = "explicit-center+auto-ortho"
        center = center_arg
        ortho = float(max(auto_ortho, 0.05))
    else:
        frame_mode = "auto"
        center = bbox_center
        ortho = float(max(auto_ortho, 0.05))
    if not (ortho > 0):
        raise SystemExit("--ortho-scale must be > 0")

    # ---- Build clean render scene ----
    clear_scene_keep_meshes(scene)

    collection = bpy.data.collections.new("QA_ClayStage")
    scene.collection.children.link(collection)
    clay_mat = make_clay_material(clay_srgb)
    wire_mat = make_wire_material(clay_mat) if args.wireframe else None

    final_objects = []
    for it in items:
        me = it["mesh"]
        if len(me.vertices) == 0:
            continue
        me.materials.clear()
        me.materials.append(clay_mat)
        for poly in me.polygons:
            poly.use_smooth = True
        ob = bpy.data.objects.new(f"QA_{it['name']}", me)
        collection.objects.link(ob)
        ob["qa_source_name"] = it["name"]
        final_objects.append(ob)
    if not final_objects:
        raise SystemExit("render_views.py: no renderable geometry remains after isolation.")

    make_world(scene, args.bg_grey, DEFAULT_AMBIENT)

    # Engine / device
    if args.engine == "eevee":
        engine_used = "eevee"
        device_used = "EEVEE"
        device_backend = None
    else:
        engine_used = "cycles"
        if args.device == "cpu":
            device_backend = None
        else:
            detected = detect_gpu_backend()
            if args.device == "gpu" and not detected:
                print("[render_views] no GPU backend detected; using CPU", flush=True)
            device_backend = detected
        # Configure and remember the actual backend chosen.
        if device_backend:
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = device_backend
                prefs.get_devices()
                for d in prefs.devices:
                    d.use = (d.type == device_backend)
                scene.cycles.device = "GPU"
                device_used = f"GPU:{device_backend}"
            except Exception:
                scene.cycles.device = "CPU"
                device_backend = None
                device_used = "CPU"
        else:
            scene.cycles.device = "CPU"
            device_used = "CPU"

    configure_render(scene, args, engine_used, device_used)
    cam = make_camera(scene, ortho)
    rig = setup_light_rig(scene, ortho)

    # ---- Render views ----
    view_meta = []
    files_meta = {}
    per_view_seconds = {}
    for vname, cam_dir, az in view_specs:
        t0 = time.time()
        place_camera(cam, center, cam_dir, ortho)
        place_light_rig(rig, center, cam_dir)
        clay_name = f"{char}_{vname}_clay.png"
        clay_path = out_dir / clay_name
        for ob in final_objects:
            if len(ob.data.materials) == 0:
                ob.data.materials.append(clay_mat)
            elif ob.data.materials[0] != clay_mat:
                ob.data.materials[0] = clay_mat
        render_one(scene, clay_path)
        entry = {"clay": clay_name}
        if args.wireframe:
            wire_name = f"{char}_{vname}_wire.png"
            wire_path = out_dir / wire_name
            for ob in final_objects:
                ob.data.materials[0] = wire_mat
            render_one(scene, wire_path)
            entry["wire"] = wire_name
        per_view_seconds[vname] = round(time.time() - t0, 2)
        files_meta[vname] = entry
        view_meta.append({
            "name": vname,
            "camera_dir_from_target": [round(float(x), 6) for x in cam_dir],
            "azimuth_deg": round(float(az), 2),
            "clay_png": clay_name,
            **({"wire_png": entry["wire"]} if "wire" in entry else {}),
        })
        print(f"[render_views] {char}/{vname} -> {clay_path} ({per_view_seconds[vname]}s)", flush=True)

    meta = {
        "tool": "reconstruction/qa/render_views.py",
        "created_unix": time.time(),
        "blender_version": bpy.app.version_string,
        "blend": blend_path,
        "character": char,
        "out_dir": str(out_dir),
        "views": view_meta,
        "files": files_meta,
        "frame": {
            "mode": frame_mode,
            "center": [round(float(x), 6) for x in center],
            "ortho_scale": round(float(ortho), 6),
            "resolution": int(args.resolution),
            "margin": margin,
            "auto_bbox_center": [round(float(x), 6) for x in bbox_center],
            "auto_ortho_scale": round(float(auto_ortho), 6),
            "isolated_bbox_min": [round(float(x), 6) for x in smn],
            "isolated_bbox_max": [round(float(x), 6) for x in smx],
        },
        "side_orientation": side_orientation,
        "side_sign": side_sign,
        "threequarter_angle_deg": float(args.threequarter_angle),
        "isolation": {
            "no_body_clip": bool(args.no_body_clip),
            "included_objects": [it["name"] for it in items],
            "excluded_objects": excluded,
            "body_like_objects": body_like,
            "body_vertices_removed": removed_counts,
            "clip_cylinder_center_xy": [round(clip_cx, 6), round(clip_cy, 6)],
            "clip_radius_m": round(float(clip_radius), 6),
            "neck_cut_z": round(float(neck_cut_z), 6),
            "body_zmax": round(float(body_zmax), 6),
            "body_center_xy": [round(float(body_center_xy[0]), 6), round(float(body_center_xy[1]), 6)],
            "anchor_center": [round(float(x), 6) for x in c0],
            "anchor_used_named_head_parts": bool(had_named_focus),
        },
        "clay": {
            "color_srgb": [float(x) for x in clay_srgb],
            "roughness": 0.72,
            "specular_ior_level": 0.32,
            "wireframe": bool(args.wireframe),
        },
        "world": {"background_srgb_grey": float(args.bg_grey), "ambient_strength": DEFAULT_AMBIENT},
        "lighting": {
            "type": "camera-relative soft three-point area lights",
            "key_watts": round(rig["key"].data.energy, 3),
            "fill_watts": round(rig["fill"].data.energy, 3),
            "rim_watts": round(rig["rim"].data.energy, 3),
            "key_size_m": round(rig["key"].data.size, 4),
            "fill_size_m": round(rig["fill"].data.size, 4),
            "rim_size_m": round(rig["rim"].data.size, 4),
        },
        "render": {
            "engine": scene.render.engine,
            "requested_engine": args.engine,
            "device": device_used,
            "samples": int(args.samples),
            "seed": int(args.seed),
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
        },
        "per_view_render_seconds": per_view_seconds,
        "total_render_seconds": round(time.time() - t_start, 2),
        "command_argv": list(argv),
    }
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[render_views] DONE char={char} frame={frame_mode} center={meta['frame']['center']} "
          f"ortho_scale={meta['frame']['ortho_scale']} views={[v['name'] for v in view_meta]} "
          f"engine={scene.render.engine} device={device_used} total={meta['total_render_seconds']}s", flush=True)


if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    try:
        main(argv)
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"[render_views] ERROR: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
