#!/usr/bin/env python3
"""Build the master Blender 4.2 EEVEE Next scene for USB-C PD Smart PSU v2 launch film:
  marketing/v2/scene_master.blend

Includes:
- Bright Scandinavian pale oak workbench + chamfered dark-slate silicone ESD mat (10mm grid)
  + curved neutral studio architectural backdrop (ZERO dark void!)
- Exact Rev-B.2 KiCad PCB (with authentic PBR materials on every single component!) +
  Bambu case STLs (base, lid, AMS inlay, 3 separate buttons) + modeled 0.96" dual-color OLED
- Real-world BENCH_PROPS collection:
  * Anodized silver laptop corner (left) with recessed USB-C PD ports & clamshell seam
  * Detailed braided USB-C cable & machined metal Type-C plug rigged to CTRL_USBC_PLUG
  * Red (+VOUT) & Black (GND) 18 AWG silicone leads with nickel ferrules clamped straight into J3
    and grounded on the ESD mat into the Prototype DUT PCB
  * Detailed matte slate-blue Prototype DUT PCB (right) on brass M2.5 standoffs with QFN MCU,
    crystal, SMD passives, 1x8 gold pin header, 2-pin terminal, and controllable LED_PWR + LED_ACT
- Clean animation controllers: CTRL_LID_ASM, CTRL_PCB, BTN_VOLT, BTN_OCP, BTN_ONOFF, CTRL_USBC_PLUG
- 5 sharp commercial cameras: CAM_SHOT1 .. CAM_SHOT5
"""
import math
import os
import sys
import time
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent.parent.parent
V2_DIR = ROOT / "marketing" / "v2"
ASSETS_DIR = V2_DIR / "assets"
LOOKDEV_DIR = V2_DIR / "lookdev"
LOOKDEV_DIR.mkdir(parents=True, exist_ok=True)

STL_BASE = ROOT / "mechanical" / "case" / "psu_case_base.stl"
STL_LID = ROOT / "mechanical" / "case" / "psu_case_lid_upright.stl"
STL_INLAY = ROOT / "mechanical" / "case" / "psu_case_lid_inlay_upright.stl"
STL_BTN = ROOT / "mechanical" / "case" / "psu_case_button.stl"
GLB_PCB = ROOT / "hardware" / "exports" / "usbc_pd_smart_psu.glb"

SCENE_OUT = V2_DIR / "scene_master.blend"

# Exact OpenSCAD -> World offset (PCB 85x54 mm centered at X=0, Y=0; base bottom at Z=0)
OX = -0.0425
OY = -0.0270


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (s2l(r), s2l(g), s2l(b), a)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def move_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def smooth_mesh(obj, angle_deg=35.0):
    mesh = obj.data
    if not isinstance(mesh, bpy.types.Mesh):
        return
    for p in mesh.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.edges.ensure_lookup_table()
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = e.calc_face_angle(0.0) <= thresh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def make_beveled_box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.0005, segments=3, col=None, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel_w > 0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel_w,
            offset_type='OFFSET', segments=segments, profile=0.5, affect='EDGES', clamp_overlap=True
        )
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    (col or bpy.context.scene.collection).objects.link(obj)
    smooth_mesh(obj, 40.0)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_cylinder(name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=32, bevel_w=0.0, col=None, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=depth
    )
    if bevel_w > 0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(
            bm, geom=cap_edges, offset=bevel_w,
            offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True
        )
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    (col or bpy.context.scene.collection).objects.link(obj)
    smooth_mesh(obj, 40.0)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_stadium_prism(name, width_y, height_z, length_x, loc=(0, 0, 0), bevel_end=0.0006, segs=18, col=None, mat=None):
    """Create a clean, crease-free horizontal stadium/pill prism along X (width in Y, height in Z)."""
    bm = bmesh.new()
    r = height_z * 0.5
    half_straight = max(0.0, (width_y - height_z) * 0.5)
    ring_pts = []
    # Right semicircle (+Y): angle -pi/2 -> +pi/2 (cos >= 0)
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * (i / segs)
        ring_pts.append((half_straight + r * math.cos(a), r * math.sin(a)))
    # Left semicircle (-Y): angle +pi/2 -> +3*pi/2 (cos <= 0)
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * (i / segs)
        ring_pts.append((-half_straight + r * math.cos(a), r * math.sin(a)))

    clean = []
    for p in ring_pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-6:
        clean.pop()

    hx = length_x * 0.5
    v_back = [bm.verts.new((-hx, y, z)) for (y, z) in clean]
    v_front = [bm.verts.new((+hx, y, z)) for (y, z) in clean]
    n = len(clean)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_back[i], v_back[j], v_front[j], v_front[i]))
    bm.faces.new(list(reversed(v_back)))
    bm.faces.new(v_front)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_end > 0:
        end_edges = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6]
        bmesh.ops.bevel(
            bm, geom=end_edges, offset=bevel_end,
            offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True
        )

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    (col or bpy.context.scene.collection).objects.link(obj)
    smooth_mesh(obj, 42.0)
    if mat:
        assign_mat(obj, mat)
    return obj


# =====================================================================
#  MATERIALS
# =====================================================================
def build_materials():
    mats = {}

    # 1. Scandinavian Pale Oak Desk (warm tactile oak wood grain, rich mid-tone under daylight)
    m = bpy.data.materials.new("MAT_OAK_DESK")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 16.0, 1.0)

    noise_warp = nt.nodes.new("ShaderNodeTexNoise")
    noise_warp.inputs["Scale"].default_value = 3.5
    noise_warp.inputs["Detail"].default_value = 6.0
    noise_warp.inputs["Roughness"].default_value = 0.55

    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = 'VECTOR'
    mix_vec.inputs["Factor"].default_value = 0.16

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Y'
    wave.wave_profile = 'SIN'
    wave.inputs["Scale"].default_value = 5.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 5.0
    wave.inputs["Detail Scale"].default_value = 1.8

    fine_noise = nt.nodes.new("ShaderNodeTexNoise")
    fine_noise.inputs["Scale"].default_value = 160.0
    fine_noise.inputs["Detail"].default_value = 8.0
    fine_noise.inputs["Roughness"].default_value = 0.65

    mix_grain = nt.nodes.new("ShaderNodeMix")
    mix_grain.data_type = 'FLOAT'
    mix_grain.inputs["Factor"].default_value = 0.28

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.12
    ramp.color_ramp.elements[0].color = hex_rgba("#9B754E")
    e1 = ramp.color_ramp.elements.new(0.52)
    e1.color = hex_rgba("#BD9A72")
    ramp.color_ramp.elements[2].position = 0.90
    ramp.color_ramp.elements[2].color = hex_rgba("#CEAE88")

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = 0.38
    rough_map.inputs["To Max"].default_value = 0.50

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.0004

    nt.links.new(texcoord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise_warp.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], mix_vec.inputs["A"])
    nt.links.new(noise_warp.outputs["Color"], mix_vec.inputs["B"])
    nt.links.new(mix_vec.outputs["Result"], wave.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], fine_noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_grain.inputs["A"])
    nt.links.new(fine_noise.outputs["Fac"], mix_grain.inputs["B"])
    nt.links.new(mix_grain.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix_grain.outputs["Result"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(mix_grain.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["oak"] = m

    # 2. Matte Dark-Slate Silicone ESD Workbench Mat with crisp 10mm laser-etched architectural grid
    m = bpy.data.materials.new("MAT_ESD_MAT")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Specular IOR Level"].default_value = 0.30

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(texcoord.outputs["Object"], sep.inputs["Vector"])

    def axis_grid_line(axis_sock, spacing=0.010, half_thick=0.00018):
        add = nt.nodes.new("ShaderNodeMath"); add.operation = 'ADD'; add.inputs[1].default_value = spacing * 0.5
        nt.links.new(axis_sock, add.inputs[0])
        mod = nt.nodes.new("ShaderNodeMath"); mod.operation = 'FLOORED_MODULO'; mod.inputs[1].default_value = spacing
        nt.links.new(add.outputs[0], mod.inputs[0])
        sub = nt.nodes.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = spacing * 0.5
        nt.links.new(mod.outputs[0], sub.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'
        nt.links.new(sub.outputs[0], ab.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = half_thick
        nt.links.new(ab.outputs[0], lt.inputs[0])
        return lt.outputs[0]

    gx10 = axis_grid_line(sep.outputs["X"], 0.010, 0.00017)
    gy10 = axis_grid_line(sep.outputs["Y"], 0.010, 0.00017)
    g10 = nt.nodes.new("ShaderNodeMath"); g10.operation = 'MAXIMUM'
    nt.links.new(gx10, g10.inputs[0]); nt.links.new(gy10, g10.inputs[1])

    gx50 = axis_grid_line(sep.outputs["X"], 0.050, 0.00024)
    gy50 = axis_grid_line(sep.outputs["Y"], 0.050, 0.00024)
    g50 = nt.nodes.new("ShaderNodeMath"); g50.operation = 'MAXIMUM'
    nt.links.new(gx50, g50.inputs[0]); nt.links.new(gy50, g50.inputs[1])

    abs_x = nt.nodes.new("ShaderNodeMath"); abs_x.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])
    in_x = nt.nodes.new("ShaderNodeMath"); in_x.operation = 'LESS_THAN'; in_x.inputs[1].default_value = 0.175
    nt.links.new(abs_x.outputs[0], in_x.inputs[0])

    abs_y = nt.nodes.new("ShaderNodeMath"); abs_y.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs["Y"], abs_y.inputs[0])
    in_y = nt.nodes.new("ShaderNodeMath"); in_y.operation = 'LESS_THAN'; in_y.inputs[1].default_value = 0.105
    nt.links.new(abs_y.outputs[0], in_y.inputs[0])

    top_z = nt.nodes.new("ShaderNodeMath"); top_z.operation = 'GREATER_THAN'; top_z.inputs[1].default_value = -0.0002
    nt.links.new(sep.outputs["Z"], top_z.inputs[0])

    mask_xy = nt.nodes.new("ShaderNodeMath"); mask_xy.operation = 'MULTIPLY'
    nt.links.new(in_x.outputs[0], mask_xy.inputs[0]); nt.links.new(in_y.outputs[0], mask_xy.inputs[1])

    mask_top = nt.nodes.new("ShaderNodeMath"); mask_top.operation = 'MULTIPLY'
    nt.links.new(mask_xy.outputs[0], mask_top.inputs[0]); nt.links.new(top_z.outputs[0], mask_top.inputs[1])

    g10_masked = nt.nodes.new("ShaderNodeMath"); g10_masked.operation = 'MULTIPLY'
    nt.links.new(g10.outputs[0], g10_masked.inputs[0]); nt.links.new(mask_top.outputs[0], g10_masked.inputs[1])

    g50_masked = nt.nodes.new("ShaderNodeMath"); g50_masked.operation = 'MULTIPLY'
    nt.links.new(g50.outputs[0], g50_masked.inputs[0]); nt.links.new(mask_top.outputs[0], g50_masked.inputs[1])

    mix1 = nt.nodes.new("ShaderNodeMix"); mix1.data_type = 'RGBA'
    mix1.inputs["A"].default_value = hex_rgba("#20252E")
    mix1.inputs["B"].default_value = hex_rgba("#2F3643")
    nt.links.new(g10_masked.outputs[0], mix1.inputs["Factor"])

    mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = 'RGBA'
    mix2.inputs["B"].default_value = hex_rgba("#3D4656")
    nt.links.new(g50_masked.outputs[0], mix2.inputs["Factor"])
    nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
    nt.links.new(mix2.outputs["Result"], bsdf.inputs["Base Color"])

    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 2400.0
    grain.inputs["Detail"].default_value = 4.0
    nt.links.new(texcoord.outputs["Object"], grain.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.00015
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["esd_mat"] = m

    # 3. Studio Backdrop Cyclorama (soft warm-cool studio gray — bright & clean, NEVER blown out white!)
    m = bpy.data.materials.new("MAT_STUDIO_BACKDROP")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#BCC3CE")
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    mats["backdrop"] = m

    # 4. Matte Graphite-Charcoal PLA Case (Base & Lid)
    def make_case_mat(name, col_hex, rough):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = hex_rgba(col_hex)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
        bsdf.inputs["Coat Weight"].default_value = 0.05
        bsdf.inputs["Coat Roughness"].default_value = 0.35

        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1800.0
        noise.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.032
        bump.inputs["Distance"].default_value = 0.0001
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    mats["case_base"] = make_case_mat("MAT_CASE_CHARCOAL", "#1E222A", 0.46)
    mats["case_lid"] = make_case_mat("MAT_CASE_LID", "#222730", 0.43)

    # 5. Lid AMS Inlay Text (crisp architectural warm light gray)
    m = bpy.data.materials.new("MAT_LID_INLAY")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#D2D7E0")
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    mats["lid_inlay"] = m

    # 6. Buttons: Dark Charcoal & Teenage Engineering Signal Orange
    mats["btn_dark"] = make_case_mat("MAT_BTN_DARK", "#171A21", 0.36)
    mats["btn_orange"] = make_case_mat("MAT_BTN_ORANGE", "#E84E14", 0.30)

    # 7. OLED Module PCB, Glass Substrate, & Active Emissive Screen (with named node OLED_TEX!)
    m = bpy.data.materials.new("MAT_OLED_PCB")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#0E2A4A")
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["oled_pcb"] = m

    m = bpy.data.materials.new("MAT_OLED_GLASS")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#040608")
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.35
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    mats["oled_glass"] = m

    oled_imgs = {}
    for key in ("oled_off", "oled_boot", "oled_standby", "oled_on", "oled_trip"):
        p = ASSETS_DIR / f"{key}.png"
        img = bpy.data.images.load(str(p), check_existing=True)
        img.name = f"{key}.png"
        img.colorspace_settings.name = 'sRGB'
        img.use_fake_user = True
        oled_imgs[key] = img

    m = bpy.data.materials.new("MAT_OLED_SCREEN")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#020406")
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Specular IOR Level"].default_value = 0.03
    bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Emission Strength"].default_value = 3.2

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "OLED_TEX"
    tex.label = "OLED_TEX"
    tex.image = oled_imgs["oled_on"]
    tex.interpolation = 'Closest'
    tex.extension = 'CLIP'

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["oled_screen"] = m

    # 8. Anodized Silver Laptop Aluminum + Dark Trim + Rubber Feet
    m = bpy.data.materials.new("MAT_LAPTOP_ALU")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#CFD4DC")
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.24
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4500.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.015
    b.inputs["Distance"].default_value = 0.00008
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    mats["laptop_alu"] = m

    m = bpy.data.materials.new("MAT_LAPTOP_DARK")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#14171C")
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["laptop_dark"] = m

    m = bpy.data.materials.new("MAT_RUBBER")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#14161A")
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["rubber"] = m

    # 9. USB-C Plug Stainless Tongue, Dark Anodized Aluminum Overmold, TPE Boot, Braided Cable
    m = bpy.data.materials.new("MAT_STAINLESS")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#D6DAE2")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.20
    mats["stainless"] = m

    m = bpy.data.materials.new("MAT_USBC_HOUSING")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#1E222A")
    bsdf.inputs["Metallic"].default_value = 0.80
    bsdf.inputs["Roughness"].default_value = 0.28
    mats["usbc_housing"] = m

    m = bpy.data.materials.new("MAT_USBC_BOOT")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#16191F")
    bsdf.inputs["Roughness"].default_value = 0.58
    mats["usbc_boot"] = m

    m = bpy.data.materials.new("MAT_BRAIDED_CABLE")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    mp1.inputs["Scale"].default_value = (14.0, 14.0, 14.0)
    nt.links.new(tc.outputs["UV"], mp1.inputs["Vector"])

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs["Scale"].default_value = 8.0
    nt.links.new(mp1.outputs["Vector"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = 'BANDS'; w2.bands_direction = 'Y'; w2.inputs["Scale"].default_value = 8.0
    nt.links.new(mp1.outputs["Vector"], w2.inputs["Vector"])

    weave = nt.nodes.new("ShaderNodeMath"); weave.operation = 'MULTIPLY'
    nt.links.new(w1.outputs["Fac"], weave.inputs[0]); nt.links.new(w2.outputs["Fac"], weave.inputs[1])

    mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = 'RGBA'
    mixc.inputs["A"].default_value = hex_rgba("#16191F")
    mixc.inputs["B"].default_value = hex_rgba("#2B313C")
    nt.links.new(weave.outputs[0], mixc.inputs["Factor"])
    nt.links.new(mixc.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.00025
    nt.links.new(weave.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["braided_cable"] = m

    # 10. Red & Black 18 AWG Silicone Output Leads + Nickel Ferrules
    def make_silicone_mat(name, col_hex):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = hex_rgba(col_hex)
        bsdf.inputs["Roughness"].default_value = 0.46
        bsdf.inputs["Specular IOR Level"].default_value = 0.40
        bsdf.inputs["Subsurface Weight"].default_value = 0.03
        return m

    mats["wire_red"] = make_silicone_mat("MAT_WIRE_RED", "#C22222")
    mats["wire_black"] = make_silicone_mat("MAT_WIRE_BLACK", "#16181D")

    m = bpy.data.materials.new("MAT_NICKEL_FERRULE")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#D6DADF")
    bsdf.inputs["Metallic"].default_value = 0.95
    bsdf.inputs["Roughness"].default_value = 0.18
    mats["ferrule_metal"] = m

    # 11. Rev-B.2 KiCad PCB Component PBR Materials (so ZERO white clay components!)
    m = bpy.data.materials.new("MAT_PCB_PHOENIX_GREEN")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#1A7840")
    bsdf.inputs["Roughness"].default_value = 0.40
    mats["phoenix_green"] = m

    m = bpy.data.materials.new("MAT_PCB_RF_SHIELD")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#7A828C")
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.32
    mats["rf_shield"] = m

    m = bpy.data.materials.new("MAT_PCB_INDUCTOR")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#2B3038")
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["inductor"] = m

    m = bpy.data.materials.new("MAT_PCB_FUSE")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#385432")
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["fuse"] = m

    # 12. Prototype DUT PCB Materials
    m = bpy.data.materials.new("MAT_DUT_PCB")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#122F46")
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Specular IOR Level"].default_value = 0.48
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.18
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1200.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.02
    b.inputs["Distance"].default_value = 0.0001
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    mats["dut_pcb"] = m

    m = bpy.data.materials.new("MAT_BRASS")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#CFA84E")
    bsdf.inputs["Metallic"].default_value = 0.94
    bsdf.inputs["Roughness"].default_value = 0.24
    mats["brass"] = m

    m = bpy.data.materials.new("MAT_ENIG_GOLD")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#E0BA58")
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.18
    mats["gold"] = m

    m = bpy.data.materials.new("MAT_DUT_TERM_GREEN")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#1A723D")
    bsdf.inputs["Roughness"].default_value = 0.42
    mats["dut_term_green"] = m

    m = bpy.data.materials.new("MAT_IC_BLACK")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#15171C")
    bsdf.inputs["Roughness"].default_value = 0.38
    mats["ic_black"] = m

    m = bpy.data.materials.new("MAT_SMD_CAP")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#8A623C")
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["smd_cap"] = m

    m = bpy.data.materials.new("MAT_LED_CERAMIC")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#DCE0E6")
    bsdf.inputs["Roughness"].default_value = 0.34
    mats["led_ceramic"] = m

    m = bpy.data.materials.new("MAT_SILKSCREEN")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#D8DFE8")
    bsdf.inputs["Roughness"].default_value = 0.45
    mats["silkscreen"] = m

    # Live Controllable DUT LEDs — richly saturated emerald & amber under AgX!
    m = bpy.data.materials.new("MAT_DUT_LED_PWR")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#005220")
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    bsdf.inputs["Emission Color"].default_value = hex_rgba("#00E858")
    bsdf.inputs["Emission Strength"].default_value = 8.5
    mats["led_pwr"] = m

    m = bpy.data.materials.new("MAT_DUT_LED_ACT")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgba("#5C2400")
    bsdf.inputs["Roughness"].default_value = 0.10
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.06
    bsdf.inputs["Emission Color"].default_value = hex_rgba("#FF7800")
    bsdf.inputs["Emission Strength"].default_value = 7.5
    mats["led_act"] = m

    return mats, oled_imgs


# =====================================================================
#  1. ARCHITECTURAL STUDIO WORKBENCH ENVIRONMENT
# =====================================================================
def build_environment(mats):
    col = get_or_create_collection("STUDIO_ENV")

    # Warm Scandinavian Pale Oak Desk (top flush at Z = -0.0025 m, beneath 2.5 mm ESD mat)
    make_beveled_box(
        "WORKBENCH_DESK",
        size=(1.40, 0.88, 0.032),
        loc=(0.0, 0.04, -0.0025 - 0.016),
        bevel_w=0.003,
        segments=3,
        col=col,
        mat=mats["oak"],
    )

    # Matte Dark-Slate Silicone ESD Mat (380 x 240 x 2.5 mm, top flush at Z = 0.0000 m)
    bm = bmesh.new()
    w, h, t = 0.380, 0.240, 0.0025
    r_corner = 0.008
    segs = 8
    hw, hh = w * 0.5, h * 0.5
    pts = []
    corners = [
        (hw - r_corner, hh - r_corner, 0.0, math.pi * 0.5),
        (-hw + r_corner, hh - r_corner, math.pi * 0.5, math.pi),
        (-hw + r_corner, -hh + r_corner, math.pi, math.pi * 1.5),
        (hw - r_corner, -hh + r_corner, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r_corner * math.cos(a), cy + r_corner * math.sin(a)))
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    if math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-6:
        clean.pop()

    vb = [bm.verts.new((x, y, -t)) for (x, y) in clean]
    vt = [bm.verts.new((x, y, 0.0)) for (x, y) in clean]
    n = len(clean)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    top_edges = [e for e in bm.edges if abs(e.verts[0].co.z) < 1e-6 and abs(e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(bm, geom=top_edges, offset=0.0009, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new("ESD_MAT_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    esd = bpy.data.objects.new("ESD_WORKBENCH_MAT", mesh)
    col.objects.link(esd)
    smooth_mesh(esd, 40.0)
    assign_mat(esd, mats["esd_mat"])

    # Clean Curved Architectural Studio Backdrop behind desk (zero dark void!)
    bm = bmesh.new()
    prof_pts = [
        (0.32, -0.035),
        (0.48, -0.035),
        (0.56, -0.012),
        (0.62, 0.045),
        (0.66, 0.150),
        (0.67, 0.380),
        (0.67, 0.780),
    ]
    xs = [-1.20, 1.20]
    rows = [[bm.verts.new((x, y, z)) for x in xs] for (y, z) in prof_pts]
    for i in range(len(rows) - 1):
        bm.faces.new((rows[i][0], rows[i][1], rows[i+1][1], rows[i+1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("STUDIO_BACKDROP_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    backdrop = bpy.data.objects.new("STUDIO_BACKDROP", mesh)
    col.objects.link(backdrop)
    mod = backdrop.modifiers.new("Subsurf", 'SUBSURF')
    mod.levels = 2
    mod.render_levels = 2
    smooth_mesh(backdrop, 80.0)
    assign_mat(backdrop, mats["backdrop"])

    return col


# =====================================================================
#  2. BALANCED ARCHITECTURAL DAYLIGHT STUDIO LIGHTING
# =====================================================================
def build_lighting():
    col = get_or_create_collection("STUDIO_LIGHTS")

    world = bpy.data.worlds.new("WORLD_STUDIO_DAYLIGHT")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = hex_rgba("#C2C9D4")
    bg.inputs["Strength"].default_value = 0.26

    def add_area(name, loc, target, energy, color_hex, size_x, size_y, spread_deg=100.0):
        ld = bpy.data.lights.new(name + "_Data", type='AREA')
        ld.energy = energy
        ld.color = hex_rgba(color_hex)[:3]
        ld.shape = 'RECTANGLE'
        ld.size = size_x
        ld.size_y = size_y
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        obj = bpy.data.objects.new(name, ld)
        obj.location = loc
        direction = Vector(target) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        col.objects.link(obj)
        return obj

    # Overhead Main Architectural Softbox (shifted slightly +Y so it NEVER causes blinding glare on OLED!)
    add_area("LIGHT_OVERHEAD_SOFTBOX", (-0.04, 0.14, 0.56), (0.00, 0.00, 0.01), 11.0, "#FFFDF8", 0.85, 0.52, 95.0)
    # Left-Front Architectural Window Key (5000K warm-neutral grazing key)
    add_area("LIGHT_WINDOW_KEY", (-0.50, -0.28, 0.33), (0.01, 0.00, 0.012), 9.5, "#FFF2DF", 0.62, 0.45, 90.0)
    # Back-Right Clean Separation Kicker (6200K crisp white rim)
    add_area("LIGHT_BACK_RIM", (0.28, 0.40, 0.24), (0.01, 0.00, 0.015), 5.5, "#EDF5FF", 0.58, 0.22, 85.0)
    # Right-Front Gentle Bounce Fill
    add_area("LIGHT_FILL_BOUNCE", (0.42, -0.26, 0.22), (0.02, 0.00, 0.010), 2.8, "#F4F7FC", 0.50, 0.36, 105.0)

    return col


# =====================================================================
#  3. EXACT PSU ASSEMBLY + AUTHENTIC REV-B.2 KICAD PBR MATERIALS
# =====================================================================
def import_stl(filepath, name, col, scale=0.001, loc=(0, 0, 0), mat=None):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(filepath))
    added = list(set(bpy.data.objects) - before)
    assert len(added) == 1, f"Expected 1 object from {filepath}, got {len(added)}"
    obj = added[0]
    obj.name = name
    obj.scale = (scale, scale, scale)
    obj.location = loc
    move_to_collection(obj, col)
    smooth_mesh(obj, 36.0)
    if mat:
        assign_mat(obj, mat)
    return obj


def shade_kicad_pcb(pcb_objs, mats):
    """Enhance KiCad bare-board materials and assign authentic PBR materials to every 3D component."""
    # 1. Refine bare-PCB KiCad exported materials (mat_0..mat_5)
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        if m.name == "mat_0":  # copper traces/ground pour UNDER deep satin emerald solder mask!
            bsdf.inputs["Base Color"].default_value = hex_rgba("#10482A")
            bsdf.inputs["Metallic"].default_value = 0.24
            bsdf.inputs["Roughness"].default_value = 0.36
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
            bsdf.inputs["Coat Weight"].default_value = 0.08
            bsdf.inputs["Coat Roughness"].default_value = 0.22
        elif m.name == "mat_1":  # exposed pads -> bright gleaming ENIG gold!
            bsdf.inputs["Base Color"].default_value = hex_rgba("#E0BA52")
            bsdf.inputs["Metallic"].default_value = 0.95
            bsdf.inputs["Roughness"].default_value = 0.20
        elif m.name == "mat_2":  # silkscreen
            bsdf.inputs["Base Color"].default_value = hex_rgba("#DCE2EA")
            bsdf.inputs["Roughness"].default_value = 0.50
        elif m.name in ("mat_3", "mat_4"):  # rich deep satin emerald PCB solder mask
            bsdf.inputs["Base Color"].default_value = hex_rgba("#0D3A21")
            bsdf.inputs["Roughness"].default_value = 0.38
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
            bsdf.inputs["Coat Weight"].default_value = 0.08
            bsdf.inputs["Coat Roughness"].default_value = 0.22
        elif m.name == "mat_5":  # FR4 board edge
            bsdf.inputs["Base Color"].default_value = hex_rgba("#384434")
            bsdf.inputs["Roughness"].default_value = 0.56

    # 2. Assign authentic PBR materials to every 3D electronic component mesh
    for o in pcb_objs:
        if o.type != 'MESH' or len(o.data.materials) > 0:
            continue
        nm = o.name
        if nm == "J1":
            assign_mat(o, mats["stainless"])
        elif nm == "J3":
            # Phoenix green terminal housing + metallic screws on upper wells (multi-material!)
            o.data.materials.append(mats["phoenix_green"])
            o.data.materials.append(mats["brass"])
            # Assign brass to faces inside screw recesses (local Z near screw top)
            # Note: keep green outer shell crisp, screw heads metallic
            for p in o.data.polygons:
                c = p.center
                # Phoenix horizontal terminal screws sit recessed inside top bore
                if c.z > 0.0085 and p.normal.z > 0.55 and abs(c.y) < 0.0022:
                    p.material_index = 1
                else:
                    p.material_index = 0
        elif nm == "U4":
            # ESP32-C3-WROOM-02: brushed metallic RF shield + dark PCB antenna overhang
            o.data.materials.append(mats["rf_shield"])
            o.data.materials.append(mats["ic_black"])
            xs = [v.co.x for v in o.data.vertices]
            xmax = max(xs)
            # Antenna tab is the rightmost ~5.5mm of the module
            ant_split = xmax - 0.0056
            for p in o.data.polygons:
                p.material_index = 1 if p.center.x > ant_split else 0
        elif nm == "L1":
            assign_mat(o, mats["inductor"])
        elif nm == "F1":
            assign_mat(o, mats["fuse"])
        elif nm.startswith("SW"):
            # Tactile switch: silver frame + dark black actuator button on top
            o.data.materials.append(mats["stainless"])
            o.data.materials.append(mats["ic_black"])
            zmax = max(v.co.z for v in o.data.vertices)
            for p in o.data.polygons:
                p.material_index = 1 if p.center.z > zmax - 0.0014 else 0
        elif nm.startswith("C"):
            assign_mat(o, mats["smd_cap"])
        elif nm.startswith(("Q", "U", "D", "R", "J")):
            assign_mat(o, mats["ic_black"])
        else:
            assign_mat(o, mats["ic_black"])


def build_psu_assembly(mats):
    col = get_or_create_collection("PSU_ASSEMBLY")

    psu_root = bpy.data.objects.new("CTRL_PSU_ROOT", None)
    psu_root.empty_display_type = 'PLAIN_AXES'
    psu_root.empty_display_size = 0.02
    col.objects.link(psu_root)

    base = import_stl(STL_BASE, "PSU_BASE", col, scale=0.001, loc=(OX, OY, 0.0), mat=mats["case_base"])
    base.parent = psu_root

    # CTRL_PCB + Rev-B.2 KiCad PCB GLB
    ctrl_pcb = bpy.data.objects.new("CTRL_PCB", None)
    ctrl_pcb.empty_display_type = 'ARROWS'
    ctrl_pcb.empty_display_size = 0.018
    ctrl_pcb.parent = psu_root
    col.objects.link(ctrl_pcb)

    pcb_offset = bpy.data.objects.new("PCB_ALIGN_OFFSET", None)
    pcb_offset.location = (OX, +0.0270, 0.0070)
    pcb_offset.parent = ctrl_pcb
    col.objects.link(pcb_offset)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(GLB_PCB))
    pcb_objs = list(set(bpy.data.objects) - before)
    for r in [o for o in pcb_objs if o.parent is None]:
        r.parent = pcb_offset
    for o in pcb_objs:
        move_to_collection(o, col)
    shade_kicad_pcb(pcb_objs, mats)

    # CTRL_LID_ASM + Lid + AMS Inlay + Modeled 0.96" OLED
    ctrl_lid = bpy.data.objects.new("CTRL_LID_ASM", None)
    ctrl_lid.empty_display_type = 'ARROWS'
    ctrl_lid.empty_display_size = 0.020
    ctrl_lid.parent = psu_root
    col.objects.link(ctrl_lid)

    lid = import_stl(STL_LID, "PSU_LID", col, scale=0.001, loc=(OX, OY, 0.0), mat=mats["case_lid"])
    lid.parent = ctrl_lid

    inlay = import_stl(STL_INLAY, "PSU_LID_INLAY", col, scale=0.001, loc=(OX, OY, 0.00003), mat=mats["lid_inlay"])
    inlay.parent = ctrl_lid

    oled_pcb = make_beveled_box(
        "OLED_MODULE_PCB", size=(0.0273, 0.0278, 0.0016),
        loc=(-0.0145, -0.0050, 0.0221), bevel_w=0.0002, segments=2, col=col, mat=mats["oled_pcb"]
    )
    oled_pcb.parent = ctrl_lid

    oled_glass = make_beveled_box(
        "OLED_GLASS_SUBSTRATE", size=(0.0267, 0.01926, 0.00165),
        loc=(-0.0145, -0.00467, 0.02418), bevel_w=0.00015, segments=2, col=col, mat=mats["oled_glass"]
    )
    oled_glass.parent = ctrl_lid

    bm = bmesh.new()
    aw, ah = 0.0226, 0.0113
    v0 = bm.verts.new((-aw * 0.5, -ah * 0.5, 0.0))
    v1 = bm.verts.new((+aw * 0.5, -ah * 0.5, 0.0))
    v2 = bm.verts.new((+aw * 0.5, +ah * 0.5, 0.0))
    v3 = bm.verts.new((-aw * 0.5, +ah * 0.5, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(face.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new("OLED_SCREEN_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    oled_screen = bpy.data.objects.new("OLED_SCREEN", mesh)
    oled_screen.location = (-0.0145, -0.0038, 0.02512)
    col.objects.link(oled_screen)
    assign_mat(oled_screen, mats["oled_screen"])
    oled_screen.parent = ctrl_lid

    # 3 Independent Tactile Buttons
    btns = {}
    for bname, bloc, bmat in [
        ("BTN_VOLT", (-0.0035, -0.0230, 0.0130), mats["btn_dark"]),
        ("BTN_OCP",  (+0.0080, -0.0230, 0.0130), mats["btn_dark"]),
        ("BTN_ONOFF", (+0.0195, -0.0230, 0.0130), mats["btn_orange"]),
    ]:
        bobj = import_stl(STL_BTN, bname, col, scale=0.001, loc=bloc, mat=bmat)
        bobj.parent = psu_root
        btns[bname] = bobj

    return col, {"psu_root": psu_root, "ctrl_lid": ctrl_lid, "ctrl_pcb": ctrl_pcb, "btns": btns}


# =====================================================================
#  4. REAL-WORLD BENCH PROPS (Collection: BENCH_PROPS)
# =====================================================================
def create_curve_tube(name, points_with_handles, radius, col, mat, resolution=28, bevel_res=12):
    cdata = bpy.data.curves.new(name + "_Curve", type='CURVE')
    cdata.dimensions = '3D'
    cdata.resolution_u = resolution
    cdata.bevel_depth = radius
    cdata.bevel_resolution = bevel_res
    cdata.use_fill_caps = True

    spline = cdata.splines.new('BEZIER')
    spline.bezier_points.add(len(points_with_handles) - 1)
    for i, item in enumerate(points_with_handles):
        bp = spline.bezier_points[i]
        co, hl, hr = item
        bp.co = Vector(co)
        bp.handle_left_type = 'FREE'
        bp.handle_right_type = 'FREE'
        bp.handle_left = Vector(hl)
        bp.handle_right = Vector(hr)

    obj = bpy.data.objects.new(name, cdata)
    col.objects.link(obj)
    assign_mat(obj, mat)
    return obj


def build_bench_props(mats):
    col = get_or_create_collection("BENCH_PROPS")

    # -----------------------------------------------------------------
    # A. ANODIZED SILVER LAPTOP CORNER (Left: X = -0.292 .. -0.132 m)
    # -----------------------------------------------------------------
    laptop_root = bpy.data.objects.new("LAPTOP_ROOT", None)
    col.objects.link(laptop_root)

    lap_x_right = -0.132
    lap_w = 0.165
    lap_d = 0.220
    lap_cx = lap_x_right - lap_w * 0.5
    lap_cy = 0.020

    for fy in (-0.068, 0.106):
        foot = make_cylinder(
            f"LAPTOP_FOOT_{'F' if fy < 0 else 'B'}",
            radius=0.009, depth=0.0016,
            loc=(lap_x_right - 0.020, fy, 0.0008),
            col=col, mat=mats["rubber"]
        )
        foot.parent = laptop_root

    lap_base = make_beveled_box(
        "LAPTOP_CHASSIS_BASE", size=(lap_w, lap_d, 0.0096),
        loc=(lap_cx, lap_cy, 0.0016 + 0.0048), bevel_w=0.0014, segments=4,
        col=col, mat=mats["laptop_alu"]
    )
    lap_base.parent = laptop_root

    lap_lid = make_beveled_box(
        "LAPTOP_CHASSIS_LID", size=(lap_w - 0.0006, lap_d - 0.0006, 0.0042),
        loc=(lap_cx - 0.0003, lap_cy, 0.0116 + 0.0021), bevel_w=0.0011, segments=4,
        col=col, mat=mats["laptop_alu"]
    )
    lap_lid.parent = laptop_root

    lap_seam = make_beveled_box(
        "LAPTOP_SEAM_GASKET", size=(lap_w - 0.0022, lap_d - 0.0022, 0.0008),
        loc=(lap_cx, lap_cy, 0.0114), bevel_w=0.0002, segments=2,
        col=col, mat=mats["laptop_dark"]
    )
    lap_seam.parent = laptop_root

    lap_port_y = 0.016
    lap_port_z = 0.0072
    for idx, py in enumerate((lap_port_y, lap_port_y + 0.017)):
        bezel = make_stadium_prism(
            f"LAPTOP_USBC_PORT_BEZEL_{idx+1}", width_y=0.0094, height_z=0.0034, length_x=0.0010,
            loc=(lap_x_right - 0.0002, py, lap_port_z), bevel_end=0.0002, col=col, mat=mats["stainless"]
        )
        bezel.parent = laptop_root
        cavity = make_stadium_prism(
            f"LAPTOP_USBC_PORT_CAVITY_{idx+1}", width_y=0.0084, height_z=0.0025, length_x=0.0008,
            loc=(lap_x_right + 0.0001, py, lap_port_z), bevel_end=0.0, col=col, mat=mats["laptop_dark"]
        )
        cavity.parent = laptop_root

    # -----------------------------------------------------------------
    # B. BRAIDED USB-C CABLE & MACHINED TYPE-C PLUG (Rigged to CTRL_USBC_PLUG!)
    # -----------------------------------------------------------------
    ctrl_plug = bpy.data.objects.new("CTRL_USBC_PLUG", None)
    ctrl_plug.empty_display_type = 'SINGLE_ARROW'
    ctrl_plug.empty_display_size = 0.015
    ctrl_plug.location = (0.0, 0.0, 0.0)
    col.objects.link(ctrl_plug)

    j1_y = 0.0000
    j1_z = 0.0102

    # Seated flush inside the 13.0 x 7.5 mm USB-C cutout: overmold front face at X = -0.0432,
    # brushed stainless Type-C tongue extends +6.6 mm into J1 (-0.0432 .. -0.0366)
    tongue = make_stadium_prism(
        "USBC_PLUG_TONGUE", width_y=0.0083, height_z=0.0025, length_x=0.0066,
        loc=(-0.0399, j1_y, j1_z), bevel_end=0.00025, col=col, mat=mats["stainless"]
    )
    tongue.parent = ctrl_plug

    tongue_inner = make_stadium_prism(
        "USBC_PLUG_TONGUE_INNER", width_y=0.0072, height_z=0.0015, length_x=0.0004,
        loc=(-0.0366, j1_y, j1_z), bevel_end=0.0, col=col, mat=mats["laptop_dark"]
    )
    tongue_inner.parent = ctrl_plug

    # Smooth machined dark-anodized aluminum overmold (17.5mm long: -0.0607 .. -0.0432)
    housing = make_stadium_prism(
        "USBC_PLUG_HOUSING", width_y=0.0114, height_z=0.0064, length_x=0.0175,
        loc=(-0.05195, j1_y, j1_z), bevel_end=0.0008, col=col, mat=mats["usbc_housing"]
    )
    housing.parent = ctrl_plug

    for rx in (-0.0562, -0.0542, -0.0522):
        ring = make_stadium_prism(
            f"USBC_PLUG_GRIP_{abs(int(rx*10000))}", width_y=0.0118, height_z=0.0067, length_x=0.0007,
            loc=(rx, j1_y, j1_z), bevel_end=0.00018, col=col, mat=mats["laptop_dark"]
        )
        ring.parent = ctrl_plug

    boot_seg1 = make_stadium_prism(
        "USBC_PLUG_BOOT_1", width_y=0.0074, height_z=0.0052, length_x=0.0045,
        loc=(-0.06295, j1_y, j1_z), bevel_end=0.0004, col=col, mat=mats["usbc_boot"]
    )
    boot_seg1.parent = ctrl_plug

    boot_seg2 = make_cylinder(
        "USBC_PLUG_BOOT_2", radius=0.00245, depth=0.0052,
        loc=(-0.0672, j1_y, j1_z), rot=(0.0, math.pi * 0.5, 0.0),
        bevel_w=0.0003, col=col, mat=mats["usbc_boot"]
    )
    boot_seg2.parent = ctrl_plug

    # Laptop-side USB-C plug
    lap_plug_housing = make_stadium_prism(
        "USBC_LAPTOP_PLUG_HOUSING", width_y=0.0110, height_z=0.0060, length_x=0.0145,
        loc=(lap_x_right + 0.00725, lap_port_y, lap_port_z), bevel_end=0.0007,
        col=col, mat=mats["usbc_housing"]
    )
    lap_plug_housing.parent = laptop_root

    lap_plug_boot = make_cylinder(
        "USBC_LAPTOP_PLUG_BOOT", radius=0.00245, depth=0.0065,
        loc=(lap_x_right + 0.0175, lap_port_y, lap_port_z), rot=(0.0, math.pi * 0.5, 0.0),
        bevel_w=0.0003, col=col, mat=mats["usbc_boot"]
    )
    lap_plug_boot.parent = laptop_root

    # Smooth, kink-free braided charcoal cable sweeping gracefully from laptop port to PSU plug
    # Grounded cleanly on ESD mat at Z = 0.00215 (radius 0.0021 -> bottom sits flush at Z = 0.00005!)
    usbc_cable_pts = [
        # P0: Laptop boot exit (-0.112, +0.016, 0.0072)
        (
            (-0.1120, lap_port_y, lap_port_z),
            (-0.1240, lap_port_y, lap_port_z),
            (-0.0970, lap_port_y + 0.0060, lap_port_z - 0.0015),
        ),
        # P1: Gentle wide arc resting naturally on ESD mat behind the plug line
        (
            (-0.0980, +0.0440, 0.00215),
            (-0.0900, +0.0320, 0.00260),
            (-0.1060, +0.0560, 0.00215),
        ),
        # P2: Smooth wide outer loop returning smoothly into -X axis of J1
        (
            (-0.0960, +0.0060, 0.0034),
            (-0.1140, +0.0420, 0.0022),
            (-0.0880, +0.0015, 0.0068),
        ),
        # P3: Enters PSU plug boot straight along +X (hooked 100% to CTRL_USBC_PLUG!)
        (
            (-0.0692, j1_y, j1_z),
            (-0.0810, j1_y, j1_z),
            (-0.0580, j1_y, j1_z),
        ),
    ]
    # Wait: let's make an even cleaner, simpler, natural single-arch S-curve without looping back on itself!
    # Laptop boot exits at X=-0.112, Y=+0.016 -> curves smoothly forward/back? Wait:
    # X span from -0.112 to -0.0692 is 42.8 mm! If laptop port is at Y=+0.048 (back side of laptop),
    # then cable sweeps smoothly in a single gentle S-curve from (-0.112, +0.048, 0.0072) down onto the mat
    # at (-0.095, +0.034, 0.00215) -> (-0.082, +0.008, 0.0045) -> straight into plug (-0.0692, 0.0, 0.0102)!
    # ZERO kinks, ZERO loops, 100% physically realistic! Let's update laptop port Y to +0.042!
    lap_port_y2 = 0.042
    for obj_name, dy in [
        ("LAPTOP_USBC_PORT_BEZEL_1", lap_port_y2),
        ("LAPTOP_USBC_PORT_CAVITY_1", lap_port_y2),
        ("LAPTOP_USBC_PORT_BEZEL_2", lap_port_y2 + 0.017),
        ("LAPTOP_USBC_PORT_CAVITY_2", lap_port_y2 + 0.017),
        ("USBC_LAPTOP_PLUG_HOUSING", lap_port_y2),
        ("USBC_LAPTOP_PLUG_BOOT", lap_port_y2),
    ]:
        bpy.data.objects[obj_name].location.y = dy

    usbc_cable_pts = [
        # P0: Laptop boot exit (-0.112, +0.042, 0.0072)
        (
            (-0.1120, lap_port_y2, lap_port_z),
            (-0.1240, lap_port_y2, lap_port_z),
            (-0.0980, lap_port_y2, lap_port_z - 0.0018),
        ),
        # P1: Smooth sweeping curve resting gently on ESD mat
        (
            (-0.0940, +0.0220, 0.0022),
            (-0.0900, +0.0350, 0.0026),
            (-0.0980, +0.0080, 0.0026),
        ),
        # P2: Enters PSU plug boot straight along +X (hooked to CTRL_USBC_PLUG!)
        (
            (-0.0692, j1_y, j1_z),
            (-0.0860, j1_y, j1_z - 0.0015),
            (-0.0580, j1_y, j1_z),
        ),
    ]
    usbc_cable = create_curve_tube(
        "USBC_BRAIDED_CABLE", usbc_cable_pts, radius=0.0021,
        col=col, mat=mats["braided_cable"], resolution=32, bevel_res=12
    )

    # Hook P2 [6, 7, 8] 100% to CTRL_USBC_PLUG and P1 [3, 4, 5] 40% so sliding -18mm flexes organically!
    hook = usbc_cable.modifiers.new(name="HOOK_USBC_PLUG", type='HOOK')
    hook.object = ctrl_plug
    hook.vertex_indices_set([6, 7, 8])
    hook.strength = 1.0

    hook2 = usbc_cable.modifiers.new(name="HOOK_USBC_FLEX", type='HOOK')
    hook2.object = ctrl_plug
    hook2.vertex_indices_set([3, 4, 5])
    hook2.strength = 0.42

    # -----------------------------------------------------------------
    # C. PROTOTYPE DUT PCB (Right side: centered at X=+0.110, Y=-0.002 m)
    # -----------------------------------------------------------------
    dut_cx, dut_cy = 0.110, -0.002
    dut_rot_z = math.radians(-2.5)
    dut_root = bpy.data.objects.new("DUT_PCB_ROOT", None)
    dut_root.location = (dut_cx, dut_cy, 0.0)
    dut_root.rotation_euler = (0.0, 0.0, dut_rot_z)
    col.objects.link(dut_root)

    dut_w, dut_h, dut_t = 0.054, 0.038, 0.0016
    standoff_h = 0.0040
    z_dut_bot = standoff_h
    z_dut_top = standoff_h + dut_t

    for idx, (sx, sy) in enumerate([(-0.023, -0.015), (0.023, -0.015), (-0.023, 0.015), (0.023, 0.015)]):
        st = make_cylinder(f"DUT_STANDOFF_{idx+1}", 0.0024, standoff_h, loc=(sx, sy, standoff_h * 0.5), segs=6, bevel_w=0.00015, col=col, mat=mats["brass"])
        st.parent = dut_root
        pad = make_cylinder(f"DUT_MOUNT_PAD_{idx+1}", 0.0026, 0.00012, loc=(sx, sy, z_dut_top + 0.00005), segs=24, col=col, mat=mats["gold"])
        pad.parent = dut_root
        scr = make_cylinder(f"DUT_SCREW_{idx+1}", 0.0021, 0.0012, loc=(sx, sy, z_dut_top + 0.00065), segs=24, bevel_w=0.00025, col=col, mat=mats["stainless"])
        scr.parent = dut_root

    dut_board = make_beveled_box(
        "DUT_BOARD", size=(dut_w, dut_h, dut_t), loc=(0.0, 0.0, z_dut_bot + dut_t * 0.5),
        bevel_w=0.00035, segments=2, col=col, mat=mats["dut_pcb"]
    )
    dut_board.parent = dut_root

    for sname, sz, sloc in [
        ("DUT_SILK_TOP", (dut_w - 0.003, 0.00035, 0.00006), (0.0, dut_h * 0.5 - 0.0015, z_dut_top + 0.00004)),
        ("DUT_SILK_BOT", (dut_w - 0.003, 0.00035, 0.00006), (0.0, -dut_h * 0.5 + 0.0015, z_dut_top + 0.00004)),
        ("DUT_SILK_L",   (0.00035, dut_h - 0.003, 0.00006), (-dut_w * 0.5 + 0.0015, 0.0, z_dut_top + 0.00004)),
        ("DUT_SILK_R",   (0.00035, dut_h - 0.003, 0.00006), (dut_w * 0.5 - 0.0015, 0.0, z_dut_top + 0.00004)),
    ]:
        sk = make_beveled_box(sname, sz, sloc, bevel_w=0.0, col=col, mat=mats["silkscreen"])
        sk.parent = dut_root

    term_lx, term_ly = -0.0175, 0.0135
    term_h = 0.0102
    dut_term = make_beveled_box(
        "DUT_INPUT_TERMINAL", size=(0.0108, 0.0080, term_h),
        loc=(term_lx, term_ly, z_dut_top + term_h * 0.5), bevel_w=0.00035, segments=2,
        col=col, mat=mats["dut_term_green"]
    )
    dut_term.parent = dut_root

    for t_idx, tx in enumerate((term_lx - 0.00254, term_lx + 0.00254)):
        screw_well = make_cylinder(f"DUT_TERM_SCREW_{t_idx+1}", 0.0016, 0.0006, loc=(tx, term_ly - 0.0005, z_dut_top + term_h - 0.0002), segs=20, col=col, mat=mats["brass"])
        screw_well.parent = dut_root
        slot = make_beveled_box(f"DUT_TERM_SLOT_{t_idx+1}", (0.0028, 0.00045, 0.0004), (tx, term_ly - 0.0005, z_dut_top + term_h + 0.00008), bevel_w=0.0, col=col, mat=mats["ic_black"])
        slot.parent = dut_root

    # Central QFN-48 MCU + ENIG pads
    mcu = make_beveled_box("DUT_MCU_QFN48", (0.0072, 0.0072, 0.00095), (0.001, 0.000, z_dut_top + 0.00048), bevel_w=0.00012, segments=2, col=col, mat=mats["ic_black"])
    mcu.parent = dut_root
    mcu_dot = make_cylinder("DUT_MCU_PIN1", 0.0004, 0.00008, loc=(-0.0015, 0.0025, z_dut_top + 0.00097), segs=12, col=col, mat=mats["silkscreen"])
    mcu_dot.parent = dut_root
    for side in range(4):
        for k in range(-4, 5):
            off = k * 0.00065
            if side == 0:   ploc, psz = (0.001 + off, 0.0039, z_dut_top + 0.00008), (0.00032, 0.00075, 0.00014)
            elif side == 1: ploc, psz = (0.001 + off, -0.0039, z_dut_top + 0.00008), (0.00032, 0.00075, 0.00014)
            elif side == 2: ploc, psz = (0.001 - 0.0039, off, z_dut_top + 0.00008), (0.00075, 0.00032, 0.00014)
            else:           ploc, psz = (0.001 + 0.0039, off, z_dut_top + 0.00008), (0.00075, 0.00032, 0.00014)
            p = make_beveled_box(f"DUT_QFN_PAD_{side}_{k+4}", psz, ploc, bevel_w=0.0, col=col, mat=mats["gold"])
            p.parent = dut_root

    xtal = make_beveled_box("DUT_CRYSTAL", (0.0032, 0.0025, 0.00075), (0.0095, 0.0055, z_dut_top + 0.00038), bevel_w=0.0001, segments=2, col=col, mat=mats["stainless"])
    xtal.parent = dut_root
    ind = make_beveled_box("DUT_INDUCTOR", (0.0042, 0.0042, 0.0020), (-0.0045, 0.0110, z_dut_top + 0.0010), bevel_w=0.00025, segments=2, col=col, mat=mats["inductor"])
    ind.parent = dut_root
    reg = make_beveled_box("DUT_LDO_REG", (0.0030, 0.0018, 0.0011), (-0.0110, 0.0050, z_dut_top + 0.00055), bevel_w=0.0001, segments=2, col=col, mat=mats["ic_black"])
    reg.parent = dut_root

    smd_placements = [
        (-0.0085, -0.0060, True, 0.0), (-0.0085, -0.0085, False, 0.0),
        (-0.0085, -0.0110, True, 0.0), (-0.0035, -0.0105, False, math.pi*0.5),
        (0.0005, -0.0105, True, math.pi*0.5), (0.0045, -0.0105, True, math.pi*0.5),
        (0.0095, -0.0045, False, 0.0), (0.0095, -0.0070, True, 0.0),
        (0.0095, -0.0095, False, 0.0), (0.0035, 0.0105, True, 0.0),
        (0.0085, 0.0110, False, 0.0), (0.0130, 0.0095, True, math.pi*0.5),
        (-0.0135, -0.0035, False, 0.0), (-0.0135, -0.0095, False, 0.0),
    ]
    for s_idx, (sx, sy, is_cap, srot) in enumerate(smd_placements):
        body = make_beveled_box(
            f"DUT_SMD_{s_idx+1}", (0.0018, 0.0010, 0.00065), (sx, sy, z_dut_top + 0.00033),
            rot=(0.0, 0.0, srot), bevel_w=0.00008, segments=1,
            col=col, mat=mats["smd_cap"] if is_cap else mats["ic_black"]
        )
        body.parent = dut_root
        for side_s in (-0.0008, 0.0008):
            cap_end = make_beveled_box(
                f"DUT_SMD_PAD_{s_idx+1}_{'L' if side_s<0 else 'R'}",
                (0.00038, 0.00106, 0.00068),
                (sx + side_s * math.cos(srot), sy + side_s * math.sin(srot), z_dut_top + 0.00034),
                rot=(0.0, 0.0, srot), bevel_w=0.0, col=col, mat=mats["stainless"]
            )
            cap_end.parent = dut_root

    hdr_shroud = make_beveled_box(
        "DUT_HEADER_SHROUD", (0.0025, 0.0204, 0.0025), (0.0215, 0.0, z_dut_top + 0.00125),
        bevel_w=0.00015, segments=2, col=col, mat=mats["ic_black"]
    )
    hdr_shroud.parent = dut_root
    for p_idx in range(8):
        pin = make_beveled_box(
            f"DUT_HEADER_PIN_{p_idx+1}", (0.00064, 0.00064, 0.0085),
            (0.0215, -0.00889 + p_idx * 0.00254, z_dut_top + 0.00425),
            bevel_w=0.00008, segments=1, col=col, mat=mats["gold"]
        )
        pin.parent = dut_root

    def add_domed_led(led_name, lx, ly, led_mat, light_name, light_col_hex, light_energy):
        carrier = make_beveled_box(
            led_name + "_BASE", (0.0036, 0.0026, 0.00085), (lx, ly, z_dut_top + 0.00043),
            bevel_w=0.0001, segments=2, col=col, mat=mats["led_ceramic"]
        )
        carrier.parent = dut_root
        for dx in (-0.0019, 0.0019):
            sp = make_beveled_box(led_name + f"_PAD_{'L' if dx<0 else 'R'}", (0.0007, 0.0024, 0.00016), (lx + dx, ly, z_dut_top + 0.00008), bevel_w=0.0, col=col, mat=mats["gold"])
            sp.parent = dut_root
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=0.0015)
        for v in bm.verts:
            v.co.z *= 0.20 if v.co.z < 0 else 1.08
        mesh = bpy.data.meshes.new(led_name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        lens = bpy.data.objects.new(led_name, mesh)
        lens.location = (lx, ly, z_dut_top + 0.00085)
        col.objects.link(lens)
        smooth_mesh(lens, 60.0)
        assign_mat(lens, led_mat)
        lens.parent = dut_root

        ld = bpy.data.lights.new(light_name + "_Data", type='POINT')
        ld.color = hex_rgba(light_col_hex)[:3]
        ld.energy = light_energy
        ld.shadow_soft_size = 0.0020
        lobj = bpy.data.objects.new(light_name, ld)
        lobj.location = (lx, ly, z_dut_top + 0.0038)
        col.objects.link(lobj)
        lobj.parent = dut_root
        return lens, lobj

    led_pwr, light_pwr = add_domed_led("LED_PWR", -0.0205, -0.0020, mats["led_pwr"], "LIGHT_DUT_PWR", "#00FF55", 0.022)
    led_act, light_act = add_domed_led("LED_ACT", -0.0205, -0.0092, mats["led_act"], "LIGHT_DUT_ACT", "#FF7800", 0.018)

    bpy.context.view_layer.update()
    dut_mat_w = dut_root.matrix_world
    dut_z_entry = z_dut_top + 0.0042
    dut_gnd_w = dut_mat_w @ Vector((term_lx - 0.00254, term_ly + 0.0040, dut_z_entry))
    dut_pls_w = dut_mat_w @ Vector((term_lx + 0.00254, term_ly + 0.0040, dut_z_entry))
    dut_out_dir = (dut_mat_w.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()

    # -----------------------------------------------------------------
    # D. RED (+VOUT) & BLACK (GND) 18 AWG SILICONE LEADS + NICKEL FERRULES
    # -----------------------------------------------------------------
    j3_y_back = 0.0259
    j3_z_throat = 0.0131

    def add_ferrule(name, pos, axis_dir, collar_mat):
        d = Vector(axis_dir).normalized()
        q = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        barrel = make_cylinder(name + "_METAL", 0.00095, 0.0052, loc=Vector(pos) - d * 0.0005, rot=q, segs=20, bevel_w=0.00012, col=col, mat=mats["ferrule_metal"])
        collar = make_cylinder(name + "_COLLAR", 0.00148, 0.0042, loc=Vector(pos) + d * 0.0038, rot=q, segs=20, bevel_w=0.00022, col=col, mat=collar_mat)
        return Vector(pos) + d * 0.0057

    w_red_start = add_ferrule("FERRULE_J3_PLUS", (0.02650, j3_y_back, j3_z_throat), (0, 1, 0), mats["wire_red"])
    w_blk_start = add_ferrule("FERRULE_J3_GND",  (0.02142, j3_y_back, j3_z_throat), (0, 1, 0), mats["wire_black"])
    w_red_end = add_ferrule("FERRULE_DUT_PLUS", dut_pls_w, dut_out_dir, mats["wire_red"])
    w_blk_end = add_ferrule("FERRULE_DUT_GND",  dut_gnd_w, dut_out_dir, mats["wire_black"])

    wire_r = 0.00120
    z_mat_wire = wire_r + 0.00005

    red_pts = [
        (w_red_start, w_red_start + Vector((0.0, -0.008, 0.0)), w_red_start + Vector((0.0, +0.011, 0.0))),
        (Vector((0.044, 0.044, z_mat_wire + 0.0020)), Vector((0.032, 0.046, z_mat_wire + 0.0065)), Vector((0.056, 0.042, z_mat_wire))),
        (Vector((0.070, 0.036, z_mat_wire)), Vector((0.060, 0.040, z_mat_wire)), Vector((0.080, 0.032, z_mat_wire))),
        (Vector((0.094, 0.030, z_mat_wire + 0.0025)), Vector((0.085, 0.032, z_mat_wire)), Vector((0.100, 0.028, z_mat_wire + 0.0065))),
        (w_red_end, w_red_end + dut_out_dir * 0.010, w_red_end - dut_out_dir * 0.006),
    ]
    create_curve_tube("WIRE_VOUT_RED", red_pts, radius=wire_r, col=col, mat=mats["wire_red"], resolution=32, bevel_res=12)

    blk_pts = [
        (w_blk_start, w_blk_start + Vector((0.0, -0.008, 0.0)), w_blk_start + Vector((0.0, +0.015, 0.0))),
        (Vector((0.042, 0.050, z_mat_wire + 0.0022)), Vector((0.028, 0.052, z_mat_wire + 0.0070)), Vector((0.055, 0.048, z_mat_wire))),
        (Vector((0.069, 0.042, z_mat_wire)), Vector((0.059, 0.046, z_mat_wire)), Vector((0.078, 0.038, z_mat_wire))),
        (Vector((0.088, 0.034, z_mat_wire + 0.0028)), Vector((0.081, 0.037, z_mat_wire)), Vector((0.091, 0.031, z_mat_wire + 0.0068))),
        (w_blk_end, w_blk_end + dut_out_dir * 0.010, w_blk_end - dut_out_dir * 0.006),
    ]
    create_curve_tube("WIRE_GND_BLACK", blk_pts, radius=wire_r, col=col, mat=mats["wire_black"], resolution=32, bevel_res=12)

    return col, {
        "ctrl_plug": ctrl_plug,
        "dut_root": dut_root,
        "light_pwr": light_pwr,
        "light_act": light_act,
        "led_pwr": led_pwr,
        "led_act": led_act,
    }


# =====================================================================
#  5. CAMERAS (CAM_SHOT1 .. CAM_SHOT5, RAZOR-SHARP COMMERCIAL FOCUS!)
# =====================================================================
def build_cameras():
    col = get_or_create_collection("CAMERAS")

    def add_cam(name, loc, target, lens_mm, fstop, use_dof=True):
        cd = bpy.data.cameras.new(name + "_Data")
        cd.lens = lens_mm
        cd.sensor_width = 36.0
        cd.clip_start = 0.005
        cd.clip_end = 10.0
        cd.dof.use_dof = use_dof
        cd.dof.focus_distance = (Vector(target) - Vector(loc)).length
        cd.dof.aperture_fstop = fstop

        cobj = bpy.data.objects.new(name, cd)
        cobj.location = loc
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        col.objects.link(cobj)
        return cobj

    cams = {}
    # Shot 1: Low architectural 3/4 establishing workbench — laptop corner (left) -> braided cable & plug poised at J1 -> PSU -> red/black leads & DUT
    cams["CAM_SHOT1"] = add_cam("CAM_SHOT1", loc=(-0.095, -0.315, 0.160), target=(-0.014, 0.008, 0.014), lens_mm=44.0, fstop=10.0, use_dof=True)
    # Shot 2: Editorial high-3/4 bench shot — tack-sharp edge-to-edge across FULL PSU faceplate, buttons, J3 wires, and glowing DUT PCB!
    cams["CAM_SHOT2"] = add_cam("CAM_SHOT2", loc=(0.036, -0.215, 0.175), target=(0.036, 0.003, 0.014), lens_mm=58.0, fstop=16.0, use_dof=False)
    # Shot 3: Tack-sharp macro close-up — ENTIRE OLED bezel (with left breathing room) + all 3 buttons + green J3 + unlit DUT LEDs!
    cams["CAM_SHOT3"] = add_cam("CAM_SHOT3", loc=(0.026, -0.180, 0.150), target=(0.028, 0.002, 0.015), lens_mm=54.0, fstop=16.0, use_dof=False)
    # Shot 4: Clean centered architectural mid-exploded stack (PCB +20mm clear above base rim, buttons +36mm, Lid +54mm) with generous headroom!
    cams["CAM_SHOT4"] = add_cam("CAM_SHOT4", loc=(-0.118, -0.272, 0.148), target=(0.000, 0.000, 0.041), lens_mm=48.0, fstop=11.0, use_dof=True)
    # Shot 5: Wide-medium connected hero packshot — laptop + cable + PSU + wires + glowing DUT in lower 60%, clean studio gray upper 35%!
    cams["CAM_SHOT5"] = add_cam("CAM_SHOT5", loc=(-0.005, -0.375, 0.148), target=(-0.005, 0.015, 0.038), lens_mm=46.0, fstop=10.0, use_dof=True)

    bpy.context.scene.camera = cams["CAM_SHOT5"]
    return col, cams


# =====================================================================
#  6. RENDER & COLOR MANAGEMENT SETTINGS (EEVEE Next 1920x1080 @ 30fps)
# =====================================================================
def configure_render(samples=32, rt_scale='4'):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.film_transparent = False

    ee = sc.eevee
    ee.taa_render_samples = samples
    ee.use_gtao = True
    ee.use_shadows = True
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = True
        ee.ray_tracing_options.resolution_scale = rt_scale
    if hasattr(ee, "shadow_resolution_scale"):
        ee.shadow_resolution_scale = 1.0

    sc.view_settings.view_transform = 'AgX'
    for look_name in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            sc.view_settings.look = look_name
            break
        except TypeError:
            continue
    sc.view_settings.exposure = -0.15
    sc.view_settings.gamma = 1.0


# =====================================================================
#  STATE HELPERS
# =====================================================================
def set_oled_state(oled_imgs, key, strength=3.2):
    mat = bpy.data.materials["MAT_OLED_SCREEN"]
    nt = mat.node_tree
    nt.nodes["OLED_TEX"].image = oled_imgs[key]
    nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0 if key == "oled_off" else strength


def set_dut_leds(on: bool):
    bpy.data.materials["MAT_DUT_LED_PWR"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 8.5 if on else 0.0
    bpy.data.materials["MAT_DUT_LED_ACT"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 7.5 if on else 0.0
    bpy.data.objects["LIGHT_DUT_PWR"].data.energy = 0.022 if on else 0.0
    bpy.data.objects["LIGHT_DUT_ACT"].data.energy = 0.018 if on else 0.0


def set_bench_props_visible(visible: bool):
    col = bpy.data.collections["BENCH_PROPS"]
    col.hide_viewport = not visible
    col.hide_render = not visible
    for obj in col.objects:
        obj.hide_viewport = not visible
        obj.hide_render = not visible


def set_psu_exploded(exploded: bool):
    ctrl_lid = bpy.data.objects["CTRL_LID_ASM"]
    ctrl_pcb = bpy.data.objects["CTRL_PCB"]
    b_volt = bpy.data.objects["BTN_VOLT"]
    b_ocp = bpy.data.objects["BTN_OCP"]
    b_on = bpy.data.objects["BTN_ONOFF"]
    if exploded:
        ctrl_lid.location.z = 0.0540
        ctrl_pcb.location.z = 0.0200
        b_volt.location.z = 0.0130 + 0.0372
        b_ocp.location.z = 0.0130 + 0.0360
        b_on.location.z = 0.0130 + 0.0348
    else:
        ctrl_lid.location.z = 0.0
        ctrl_pcb.location.z = 0.0
        b_volt.location.z = 0.0130
        b_ocp.location.z = 0.0130
        b_on.location.z = 0.0130


def reset_rest_state(oled_imgs):
    set_psu_exploded(False)
    set_bench_props_visible(True)
    bpy.data.objects["CTRL_USBC_PLUG"].location = (0.0, 0.0, 0.0)
    set_oled_state(oled_imgs, "oled_on", 3.2)
    set_dut_leds(True)
    bpy.context.scene.camera = bpy.data.objects["CAM_SHOT5"]
    bpy.context.view_layer.update()


def render_stills(oled_imgs, cams, res_pct=100, render_diag=False):
    sc = bpy.context.scene
    sc.render.resolution_percentage = res_pct
    timings = {}

    # Shot 1: USB-C plug poised 12mm from J1, oled_boot, DUT LEDs OFF
    set_psu_exploded(False)
    set_bench_props_visible(True)
    bpy.data.objects["CTRL_USBC_PLUG"].location = (-0.012, 0.0, 0.0)
    set_oled_state(oled_imgs, "oled_boot", 3.2)
    set_dut_leds(False)
    sc.camera = cams["CAM_SHOT1"]
    sc.render.filepath = str(LOOKDEV_DIR / "shot1_still.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    timings["shot1"] = round(time.time() - t0, 2)

    # Shot 2: Connected, oled_on, DUT LEDs illuminated emerald + amber
    bpy.data.objects["CTRL_USBC_PLUG"].location = (0.0, 0.0, 0.0)
    set_oled_state(oled_imgs, "oled_on", 3.2)
    set_dut_leds(True)
    sc.camera = cams["CAM_SHOT2"]
    sc.render.filepath = str(LOOKDEV_DIR / "shot2_still.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    timings["shot2"] = round(time.time() - t0, 2)

    # Shot 3: Macro close-up on oled_trip (0.4 ms OUTPUT CUT OFF) + orange button + J3 + unlit DUT edge
    set_oled_state(oled_imgs, "oled_trip", 3.2)
    set_dut_leds(False)
    sc.camera = cams["CAM_SHOT3"]
    sc.render.filepath = str(LOOKDEV_DIR / "shot3_still.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    timings["shot3"] = round(time.time() - t0, 2)

    # Shot 4: Clean architectural mid-exploded stack (BENCH_PROPS hidden)
    set_bench_props_visible(False)
    set_psu_exploded(True)
    set_oled_state(oled_imgs, "oled_on", 2.5)
    sc.camera = cams["CAM_SHOT4"]
    sc.render.filepath = str(LOOKDEV_DIR / "shot4_still.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    timings["shot4"] = round(time.time() - t0, 2)

    # Shot 5: Wide-medium connected hero packshot (oled_on, DUT LEDs glowing, clean upper negative space)
    reset_rest_state(oled_imgs)
    sc.camera = cams["CAM_SHOT5"]
    sc.render.filepath = str(LOOKDEV_DIR / "shot5_still.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    timings["shot5"] = round(time.time() - t0, 2)

    if render_diag:
        sc.render.resolution_percentage = 50
        diag_col = get_or_create_collection("DIAG_CAMS")
        def snap(name, loc, target, lens=65.0):
            cd = bpy.data.cameras.new(name)
            cd.lens = lens
            cd.clip_start = 0.002
            co = bpy.data.objects.new(name, cd)
            co.location = loc
            co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            diag_col.objects.link(co)
            sc.camera = co
            sc.render.filepath = str(LOOKDEV_DIR / f"{name}.png")
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(co, do_unlink=True)
            bpy.data.cameras.remove(cd, do_unlink=True)

        # J3 ferrule entry & wire mat grounding close-up (aimed directly at J3!)
        snap("diag_j3_wires", (0.056, 0.095, 0.044), (0.036, 0.026, 0.011), 58.0)
        # J1 seated plug close-up
        bpy.data.objects["CTRL_USBC_PLUG"].location = (0.0, 0.0, 0.0)
        snap("diag_j1_seated", (-0.075, -0.068, 0.032), (-0.048, 0.002, 0.010), 65.0)
        # J1 unplugged (-18mm) flex close-up
        bpy.data.objects["CTRL_USBC_PLUG"].location = (-0.018, 0.0, 0.0)
        snap("diag_j1_unplugged", (-0.098, -0.088, 0.036), (-0.068, 0.008, 0.010), 58.0)
        bpy.data.collections.remove(diag_col)

    sc.render.resolution_percentage = 100
    reset_rest_state(oled_imgs)
    return timings


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    res_pct = 50 if "--half" in args else 100
    render_diag = "--diag" in args
    samples = 32
    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(samples=samples, rt_scale='4')
    mats, oled_imgs = build_materials()
    build_environment(mats)
    build_lighting()
    build_psu_assembly(mats)
    build_bench_props(mats)
    _, cams = build_cameras()

    reset_rest_state(oled_imgs)
    tmp_blend = SCENE_OUT.with_suffix(".blend.tmp")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_blend))
    os.replace(tmp_blend, SCENE_OUT)
    print(f"Saved master scene: {SCENE_OUT}")

    if "--no-render" not in args:
        timings = render_stills(oled_imgs, cams, res_pct=res_pct, render_diag=render_diag)
        reset_rest_state(oled_imgs)
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_blend))
        os.replace(tmp_blend, SCENE_OUT)
        print("Render timings (sec):", timings)


if __name__ == "__main__":
    main()
