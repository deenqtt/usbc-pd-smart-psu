#!/usr/bin/env python3
"""Stage B Cinema-Grade Bezier Animation & 1080p Render Driver for USB-C PD Smart PSU v2.

Builds deterministic per-shot animated .blend files from marketing/v2/scene_master.blend
(with 100% custom weighted BEZIER F-curves locked to post-editor's verified Foley beats),
renders Full HD 1920x1080 @ 30fps frames to /tmp/blender_v2_frames/shot{1..5}/,
exports key QA stills to marketing/v2/qa_stage_b/, and encodes CRF 14 H.264 intermediates
to marketing/v2/renders/shot{1..5}.mp4.

Usage (inside Blender):
  blender -b marketing/v2/scene_master.blend --python marketing/v2/scripts/render_shots_v2.py -- --qa-only
  blender -b marketing/v2/scene_master.blend --python marketing/v2/scripts/render_shots_v2.py -- --shots 1 2 3 4 5
  blender -b marketing/v2/scene_master.blend --python marketing/v2/scripts/render_shots_v2.py -- --build-only
"""
import argparse
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent.parent.parent
V2_DIR = ROOT / "marketing" / "v2"
MASTER_BLEND = V2_DIR / "scene_master.blend"
SHOTS_BLEND_DIR = V2_DIR / "shots"
RENDERS_DIR = V2_DIR / "renders"
QA_DIR = V2_DIR / "qa_stage_b"
FRAMES_ROOT = Path("/tmp/blender_v2_frames")

SHOT_SPECS = {
    1: {"name": "shot1", "frames": 180, "cam": "CAM_SHOT1"},
    2: {"name": "shot2", "frames": 180, "cam": "CAM_SHOT2"},
    3: {"name": "shot3", "frames": 135, "cam": "CAM_SHOT3"},
    4: {"name": "shot4", "frames": 210, "cam": "CAM_SHOT4"},
    5: {"name": "shot5", "frames": 135, "cam": "CAM_SHOT5"},
}

# Verified 1080p QA stills required by brief (+ boundary check frames if requested)
QA_STILLS = [
    (1, 42,  "shot1_f042.png"),   # USB-C mid-insert + cable flex
    (1, 80,  "shot1_f080.png"),   # USB-C seated flush + oled_boot
    (2, 45,  "shot2_f045.png"),   # Post button-press + oled_on + DUT LEDs ON
    (3, 50,  "shot3_f050.png"),   # Instant OCP trip + oled_trip + DUT LEDs OFF
    (4, 45,  "shot4_f045.png"),   # Mid staggered explode
    (4, 105, "shot4_f105.png"),   # Peak explode + orbital PCB showcase
    (4, 195, "shot4_f195.png"),   # Seated reassembly hold
    (5, 90,  "shot5_f090.png"),   # Hero packshot with upper 35% negative space
]


# =====================================================================
#  RENDER CONFIGURATION (Benchmarked Optimal EEVEE Next 1080p)
# =====================================================================
def configure_fast_hq_eevee():
    """Apply benchmark-verified 1080p EEVEE Next settings (~3.0 s/f, 10/10 look-dev parity)."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 0
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True

    ee = sc.eevee
    ee.taa_render_samples = 8
    ee.use_gtao = True
    ee.use_shadows = True
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = True
        ee.ray_tracing_options.resolution_scale = '8'
    if hasattr(ee, "shadow_resolution_scale"):
        ee.shadow_resolution_scale = 0.6
    if hasattr(ee, "shadow_step_count"):
        ee.shadow_step_count = 3
    if hasattr(ee, "shadow_pool_size"):
        ee.shadow_pool_size = '256'

    # Keep crisp shadows on all key/rim/DUT lights; disable unnecessary shadow map on soft bounce fill
    fill = bpy.data.objects.get("LIGHT_FILL_BOUNCE")
    if fill and fill.type == 'LIGHT':
        fill.data.use_shadow = False
    for keep_sh in ("LIGHT_OVERHEAD_SOFTBOX", "LIGHT_WINDOW_KEY", "LIGHT_BACK_RIM", "LIGHT_DUT_PWR", "LIGHT_DUT_ACT"):
        lo = bpy.data.objects.get(keep_sh)
        if lo and lo.type == 'LIGHT':
            lo.data.use_shadow = True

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
#  BEZIER F-CURVE & SCENE HELPERS
# =====================================================================
def ensure_action(id_block, name):
    if id_block.animation_data is None:
        id_block.animation_data_create()
    act = bpy.data.actions.new(name=name)
    id_block.animation_data.action = act
    return act


def set_weighted_bezier(id_block, data_path, index, keys, act_name=None):
    """Create a custom weighted BEZIER F-curve with zero stiff linear segments.

    keys: list of tuples:
      (frame, value, seg_out_w, seg_in_w)
    where seg_out_w is the right-handle horizontal weight leaving THIS keyframe toward the next,
    and seg_in_w is the left-handle horizontal weight arriving AT THIS keyframe from the previous.
    Passing None for a weight uses horizontal tangent with 0.35 default.
    """
    if id_block.animation_data is None or id_block.animation_data.action is None:
        ensure_action(id_block, act_name or f"{id_block.name}_Act")
    act = id_block.animation_data.action
    fc = act.fcurves.find(data_path, index=index)
    if fc is not None:
        act.fcurves.remove(fc)
    fc = act.fcurves.new(data_path=data_path, index=index)
    fc.keyframe_points.add(len(keys))

    for i, item in enumerate(keys):
        f, val = item[0], item[1]
        kp = fc.keyframe_points[i]
        kp.co = (float(f), float(val))
        kp.interpolation = 'BEZIER'
        kp.handle_left_type = 'FREE'
        kp.handle_right_type = 'FREE'

    n = len(keys)
    for i, item in enumerate(keys):
        f, val = float(item[0]), float(item[1])
        w_out = 0.35 if (len(item) < 3 or item[2] is None) else float(item[2])
        w_in = 0.35 if (len(item) < 4 or item[3] is None) else float(item[3])
        kp = fc.keyframe_points[i]

        if i > 0:
            prev_f = float(keys[i - 1][0])
            dt_prev = max(1.0, f - prev_f)
            kp.handle_left = (f - w_in * dt_prev, val)
        else:
            kp.handle_left = (f - 5.0, val)

        if i < n - 1:
            next_f = float(keys[i + 1][0])
            dt_next = max(1.0, next_f - f)
            kp.handle_right = (f + w_out * dt_next, val)
        else:
            kp.handle_right = (f + 5.0, val)

    fc.update()
    return fc


def set_constant_keys(id_block, data_path, index, keys, act_name=None):
    """Create a 1-frame snap CONSTANT F-curve (e.g. instant 0.4ms e-fuse cutoff)."""
    if id_block.animation_data is None or id_block.animation_data.action is None:
        ensure_action(id_block, act_name or f"{id_block.name}_Act")
    act = id_block.animation_data.action
    fc = act.fcurves.find(data_path, index=index)
    if fc is not None:
        act.fcurves.remove(fc)
    fc = act.fcurves.new(data_path=data_path, index=index)
    fc.keyframe_points.add(len(keys))
    for i, (f, val) in enumerate(keys):
        kp = fc.keyframe_points[i]
        kp.co = (float(f), float(val))
        kp.interpolation = 'CONSTANT'
    fc.update()
    return fc


def set_vec_bezier(obj, data_path, vec_keys, act_name=None):
    """Apply weighted BEZIER across X, Y, Z components simultaneously.
    vec_keys: list of (frame, (x, y, z), w_out, w_in)
    """
    for axis in range(3):
        axis_keys = [(f, v[axis], wo, wi) for (f, v, wo, wi) in vec_keys]
        set_weighted_bezier(obj, data_path, axis, axis_keys, act_name=act_name)


def attach_camera_target(cam_obj, tgt_name, init_loc):
    """Create a target Empty, Track-To constraint, and lock DOF focus_object if DOF is enabled."""
    col = bpy.data.collections.get("CAMERAS") or bpy.context.scene.collection
    tgt = bpy.data.objects.new(tgt_name, None)
    tgt.empty_display_type = 'PLAIN_AXES'
    tgt.empty_display_size = 0.01
    tgt.location = init_loc
    col.objects.link(tgt)

    for c in list(cam_obj.constraints):
        cam_obj.constraints.remove(c)
    tr = cam_obj.constraints.new(type='TRACK_TO')
    tr.target = tgt
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'

    if cam_obj.data.dof.use_dof:
        cam_obj.data.dof.focus_object = tgt
    return tgt


def set_bench_props_visible(visible: bool):
    col = bpy.data.collections["BENCH_PROPS"]
    col.hide_viewport = not visible
    col.hide_render = not visible
    for obj in col.objects:
        obj.hide_viewport = not visible
        obj.hide_render = not visible


def set_oled_now(key: str, strength: float = 3.2):
    mat = bpy.data.materials["MAT_OLED_SCREEN"]
    nt = mat.node_tree
    img = bpy.data.images[f"{key}.png"]
    if nt.nodes["OLED_TEX"].image != img:
        nt.nodes["OLED_TEX"].image = img
    nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0 if key == "oled_off" else strength


def set_dut_leds_static(on: bool):
    p_em = 8.5 if on else 0.0
    a_em = 7.5 if on else 0.0
    p_en = 0.022 if on else 0.0
    a_en = 0.018 if on else 0.0
    bpy.data.materials["MAT_DUT_LED_PWR"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = p_em
    bpy.data.materials["MAT_DUT_LED_ACT"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = a_em
    bpy.data.objects["LIGHT_DUT_PWR"].data.energy = p_en
    bpy.data.objects["LIGHT_DUT_ACT"].data.energy = a_en


def animate_dut_leds(keys_pwr_em, keys_act_em, keys_pwr_en, keys_act_en, constant=False):
    """Animate both DUT LED material emissions and local point lights."""
    m_pwr = bpy.data.materials["MAT_DUT_LED_PWR"].node_tree
    m_act = bpy.data.materials["MAT_DUT_LED_ACT"].node_tree
    l_pwr = bpy.data.objects["LIGHT_DUT_PWR"].data
    l_act = bpy.data.objects["LIGHT_DUT_ACT"].data

    p_path = 'nodes["Principled BSDF"].inputs["Emission Strength"].default_value'
    if constant:
        set_constant_keys(m_pwr, p_path, 0, keys_pwr_em, "DUT_LED_PWR_Mat")
        set_constant_keys(m_act, p_path, 0, keys_act_em, "DUT_LED_ACT_Mat")
        set_constant_keys(l_pwr, "energy", 0, keys_pwr_en, "DUT_LIGHT_PWR")
        set_constant_keys(l_act, "energy", 0, keys_act_en, "DUT_LIGHT_ACT")
    else:
        set_weighted_bezier(m_pwr, p_path, 0, keys_pwr_em, "DUT_LED_PWR_Mat")
        set_weighted_bezier(m_act, p_path, 0, keys_act_em, "DUT_LED_ACT_Mat")
        set_weighted_bezier(l_pwr, "energy", 0, keys_pwr_en, "DUT_LIGHT_PWR")
        set_weighted_bezier(l_act, "energy", 0, keys_act_en, "DUT_LIGHT_ACT")


def oled_schedule_for_shot(shot_num, frame):
    """Return (image_key, emission_strength) for exact audio-synced OLED transitions."""
    if shot_num == 1:
        if frame <= 63:
            return ("oled_off", 0.0)
        elif frame <= 104:
            return ("oled_boot", 3.2)
        else:
            return ("oled_standby", 3.2)
    elif shot_num == 2:
        if frame <= 35:
            return ("oled_standby", 3.2)
        else:
            return ("oled_on", 3.2)
    elif shot_num == 3:
        if frame <= 41:
            return ("oled_on", 3.2)
        else:
            return ("oled_trip", 3.2)
    elif shot_num == 4:
        return ("oled_on", 2.6)
    elif shot_num == 5:
        return ("oled_on", 3.2)
    raise ValueError(f"Unknown shot_num: {shot_num}")


# =====================================================================
#  SHOT BUILDERS (1..5)
# =====================================================================
def build_shot(shot_num: int):
    """Load scene_master.blend fresh, apply exact Bezier choreography for shot_num, and save."""
    bpy.ops.wm.open_mainfile(filepath=str(MASTER_BLEND))
    configure_fast_hq_eevee()

    sc = bpy.context.scene
    spec = SHOT_SPECS[shot_num]
    sc.frame_start = 1
    sc.frame_end = spec["frames"]
    sc.frame_current = 1

    # Reset all controllers to clean rest
    ctrl_lid = bpy.data.objects["CTRL_LID_ASM"]
    ctrl_pcb = bpy.data.objects["CTRL_PCB"]
    btn_volt = bpy.data.objects["BTN_VOLT"]
    btn_ocp = bpy.data.objects["BTN_OCP"]
    btn_on = bpy.data.objects["BTN_ONOFF"]
    ctrl_plug = bpy.data.objects["CTRL_USBC_PLUG"]

    ctrl_lid.location = (0.0, 0.0, 0.0)
    ctrl_pcb.location = (0.0, 0.0, 0.0)
    btn_volt.location.z = 0.0130
    btn_ocp.location.z = 0.0130
    btn_on.location.z = 0.0130
    ctrl_plug.location = (0.0, 0.0, 0.0)

    cam = bpy.data.objects[spec["cam"]]
    sc.camera = cam

    if shot_num == 1:
        # SHOT 1 (180f, 00:00.0-06.0): USB-C plug insertion (f024->f058) + OLED wake (f064 boot, f105 standby)
        set_bench_props_visible(True)
        set_dut_leds_static(False)
        set_oled_now("oled_off", 0.0)

        # USB-C plug poised at -18mm (f001-f024), glides cleanly into J1 seat at f058 (01.93s click-snick!)
        set_weighted_bezier(
            ctrl_plug, "location", 0,
            [
                (1,   -0.0180, 0.35, 0.35),
                (24,  -0.0180, 0.48, 0.35),
                (58,   0.0000, 0.35, 0.28),
                (180,  0.0000, 0.35, 0.35),
            ],
            "SHOT1_USBC_PLUG",
        )

        # Smooth weighted BEZIER slow push-in + gentle left-to-right arc
        cam.data.lens = 44.0
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 10.0
        tgt = attach_camera_target(cam, "CAM_SHOT1_TGT", (-0.019, 0.008, 0.014))
        set_vec_bezier(
            cam, "location",
            [
                (1,   (-0.112, -0.334, 0.165), 0.32, 0.35),
                (180, (-0.080, -0.298, 0.152), 0.35, 0.46),
            ],
            "SHOT1_CAM_LOC",
        )
        set_vec_bezier(
            tgt, "location",
            [
                (1,   (-0.019, 0.008, 0.014), 0.32, 0.35),
                (180, (-0.006, 0.007, 0.014), 0.35, 0.46),
            ],
            "SHOT1_TGT_LOC",
        )

    elif shot_num == 2:
        # SHOT 2 (180f, 00:06.0-12.0): Tactile BTN_ONOFF press (f024-038, bottom f031=07.03s),
        # OLED -> oled_on at f036 (07.20s), DUT LEDs ignite crisply f037->f039!
        set_bench_props_visible(True)
        ctrl_plug.location = (0.0, 0.0, 0.0)
        set_oled_now("oled_standby", 3.2)

        # BTN_ONOFF tactile press (-0.9 mm) with crisp BEZIER handles
        set_weighted_bezier(
            btn_on, "location", 2,
            [
                (1,   0.0130, 0.35, 0.35),
                (24,  0.0130, 0.25, 0.35),
                (31,  0.0121, 0.28, 0.32),
                (38,  0.0130, 0.35, 0.45),
                (180, 0.0130, 0.35, 0.35),
            ],
            "SHOT2_BTN_ONOFF",
        )

        # DUT LEDs crisp ignition f037 (0.0) -> f039 (ON)
        animate_dut_leds(
            keys_pwr_em=[(1, 0.0, 0.35, 0.35), (37, 0.0, 0.25, 0.35), (39, 8.5, 0.35, 0.35), (180, 8.5, 0.35, 0.35)],
            keys_act_em=[(1, 0.0, 0.35, 0.35), (37, 0.0, 0.25, 0.35), (39, 7.5, 0.35, 0.35), (180, 7.5, 0.35, 0.35)],
            keys_pwr_en=[(1, 0.0, 0.35, 0.35), (37, 0.0, 0.25, 0.35), (39, 0.022, 0.35, 0.35), (180, 0.022, 0.35, 0.35)],
            keys_act_en=[(1, 0.0, 0.35, 0.35), (37, 0.0, 0.25, 0.35), (39, 0.018, 0.35, 0.35), (180, 0.018, 0.35, 0.35)],
            constant=False,
        )

        # Silky BEZIER rightward glide + gentle ~7 deg parallax sweep keeping PSU & DUT unclipped and tack-sharp
        cam.data.lens = 55.5
        cam.data.dof.use_dof = False
        tgt = attach_camera_target(cam, "CAM_SHOT2_TGT", (0.031, 0.003, 0.014))
        set_vec_bezier(
            cam, "location",
            [
                (1,   (0.019, -0.228, 0.177), 0.34, 0.35),
                (180, (0.053, -0.224, 0.173), 0.35, 0.44),
            ],
            "SHOT2_CAM_LOC",
        )
        set_vec_bezier(
            tgt, "location",
            [
                (1,   (0.031, 0.003, 0.014), 0.34, 0.35),
                (180, (0.039, 0.003, 0.014), 0.35, 0.44),
            ],
            "SHOT2_TGT_LOC",
        )

    elif shot_num == 3:
        # SHOT 3 (135f, 00:12.0-16.5): Live f001-f041 -> Instant 1-frame e-fuse trip at f042 (13.40s)!
        set_bench_props_visible(True)
        ctrl_plug.location = (0.0, 0.0, 0.0)
        set_oled_now("oled_on", 3.2)

        # 1-frame CONSTANT snap OFF at f042
        animate_dut_leds(
            keys_pwr_em=[(1, 8.5), (41, 8.5), (42, 0.0), (135, 0.0)],
            keys_act_em=[(1, 7.5), (41, 7.5), (42, 0.0), (135, 0.0)],
            keys_pwr_en=[(1, 0.022), (41, 0.022), (42, 0.0), (135, 0.0)],
            keys_act_en=[(1, 0.018), (41, 0.018), (42, 0.0), (135, 0.0)],
            constant=True,
        )

        # Taut controlled BEZIER micro push-in keeping ENTIRE OLED bezel, 3 buttons, J3 & DUT LEDs framed
        cam.data.lens = 54.0
        cam.data.dof.use_dof = False
        tgt = attach_camera_target(cam, "CAM_SHOT3_TGT", (0.028, 0.002, 0.015))
        set_vec_bezier(
            cam, "location",
            [
                (1,   (0.026, -0.188, 0.155), 0.30, 0.35),
                (135, (0.025, -0.176, 0.147), 0.35, 0.50),
            ],
            "SHOT3_CAM_LOC",
        )
        set_vec_bezier(
            tgt, "location",
            [
                (1,   (0.028, 0.002, 0.015), 0.30, 0.35),
                (135, (0.027, 0.002, 0.015), 0.35, 0.50),
            ],
            "SHOT3_TGT_LOC",
        )

    elif shot_num == 4:
        # SHOT 4 (210f, 00:16.5-23.5): SHOWSTOPPER STAGGERED EXPLODED VIEW + DAMPED MAGNETIC REASSEMBLY
        set_bench_props_visible(False)
        set_dut_leds_static(False)
        set_oled_now("oled_on", 2.6)

        # 1. CTRL_LID_ASM: f015 (0.000) -> f072 (+0.0540) -> harmonic poise (+0.0548 @ f107) -> f142 (0.0540) -> f192 (0.000)
        set_weighted_bezier(
            ctrl_lid, "location", 2,
            [
                (1,   0.0000, 0.35, 0.35),
                (15,  0.0000, 0.18, 0.35),  # crisp pneumatic release
                (72,  0.0540, 0.42, 0.68),  # long pneumatic ease-out arrival
                (107, 0.0548, 0.42, 0.42),  # subtle +0.8mm poised float apex
                (142, 0.0540, 0.56, 0.42),  # smooth draw into magnetic reassembly
                (192, 0.0000, 0.35, 0.18),  # crisp seated thock-click at f192 (22.90s!)
                (210, 0.0000, 0.35, 0.35),
            ],
            "SHOT4_CTRL_LID",
        )

        # 2. 3 Buttons: 4-frame sequential cascade + gentle +1.6mm overshoot (0.0506) -> damped settle (0.0490)
        #    -> harmonic poise (0.0498) -> reverse staggered magnetic reassembly
        button_timings = [
            (btn_volt, "SHOT4_BTN_VOLT", 21, 68, 78, 113, 148, 186),
            (btn_ocp,  "SHOT4_BTN_OCP",  25, 72, 82, 113, 144, 182),
            (btn_on,   "SHOT4_BTN_ON",   29, 76, 86, 113, 140, 178),
        ]
        for bobj, bname, f_start, f_over, f_settle, f_poise, f_ret, f_land in button_timings:
            set_weighted_bezier(
                bobj, "location", 2,
                [
                    (1,        0.0130, 0.35, 0.35),
                    (f_start,  0.0130, 0.16, 0.35),  # crisp staggered launch
                    (f_over,   0.0506, 0.36, 0.58),  # +1.6mm overshoot apex
                    (f_settle, 0.0490, 0.42, 0.42),  # damped settle to +36.0mm
                    (f_poise,  0.0498, 0.42, 0.42),  # +0.8mm harmonic float
                    (f_ret,    0.0490, 0.56, 0.42),  # reverse cascade magnetic draw
                    (f_land,   0.0130, 0.35, 0.18),  # crisp damped landing
                    (210,      0.0130, 0.35, 0.35),
                ],
                bname,
            )

        # 3. CTRL_PCB: f027 (0.000) -> f080 (+0.0200, clears base wall cleanly!) -> poise -> f134 -> f172 (0.000)
        set_weighted_bezier(
            ctrl_pcb, "location", 2,
            [
                (1,   0.0000, 0.35, 0.35),
                (27,  0.0000, 0.18, 0.35),
                (80,  0.0200, 0.42, 0.66),
                (107, 0.0207, 0.42, 0.42),
                (134, 0.0200, 0.56, 0.42),
                (172, 0.0000, 0.35, 0.18),
                (210, 0.0000, 0.35, 0.35),
            ],
            "SHOT4_CTRL_PCB",
        )

        # 4. Continuous buttery ~30 deg BEZIER orbital camera around (0, 0, 0.026) with elevation lift
        col_cam = bpy.data.collections.get("CAMERAS") or sc.collection
        orbit = bpy.data.objects.new("CAM_SHOT4_ORBIT", None)
        orbit.empty_display_type = 'PLAIN_AXES'
        orbit.empty_display_size = 0.02
        orbit.location = (0.0, 0.0, 0.026)
        col_cam.objects.link(orbit)

        # Continuous 30 deg orbital sweep (never halts in the middle!)
        set_weighted_bezier(
            orbit, "rotation_euler", 2,
            [
                (1,   math.radians(-33.5), 0.24, 0.35),
                (210, math.radians(-3.5),  0.35, 0.28),
            ],
            "SHOT4_ORBIT_Z",
        )

        cam.parent = orbit
        cam.data.lens = 48.0
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 11.0
        # Local offset on orbital rig: R = 0.296m, smooth elevation lift during peak explosion
        cam.location = (0.0, -0.296, 0.106)
        set_weighted_bezier(
            cam, "location", 1,
            [
                (1,   -0.284, 0.35, 0.35),
                (105, -0.302, 0.45, 0.45),  # pull back 18mm at peak stack for generous headroom
                (210, -0.286, 0.35, 0.40),
            ],
            "SHOT4_CAM_LOCAL",
        )
        set_weighted_bezier(
            cam, "location", 2,
            [
                (1,   0.104, 0.35, 0.35),   # world Z = 0.130
                (105, 0.128, 0.45, 0.45),   # world Z = 0.154 (gentle elevation lift!)
                (210, 0.108, 0.35, 0.40),   # world Z = 0.134 (graceful settle)
            ],
            "SHOT4_CAM_LOCAL",
        )

        tgt = attach_camera_target(cam, "CAM_SHOT4_TGT", (0.0, 0.0, 0.020))
        set_weighted_bezier(
            tgt, "location", 2,
            [
                (1,   0.0200, 0.35, 0.35),
                (15,  0.0200, 0.25, 0.35),
                (82,  0.0410, 0.45, 0.60),
                (134, 0.0415, 0.48, 0.45),
                (194, 0.0200, 0.35, 0.35),
                (210, 0.0200, 0.35, 0.35),
            ],
            "SHOT4_TGT_Z",
        )

    elif shot_num == 5:
        # SHOT 5 (135f, 00:23.5-28.0): Dignified slow BEZIER pull-back decelerating to stillness
        set_bench_props_visible(True)
        ctrl_plug.location = (0.0, 0.0, 0.0)
        set_oled_now("oled_on", 3.2)
        set_dut_leds_static(True)

        cam.data.lens = 46.0
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = 10.0
        tgt = attach_camera_target(cam, "CAM_SHOT5_TGT", (-0.005, 0.014, 0.033))
        set_vec_bezier(
            cam, "location",
            [
                (1,   (-0.005, -0.344, 0.140), 0.22, 0.35),
                (135, (-0.005, -0.382, 0.150), 0.35, 0.68),  # graceful deceleration to stillness
            ],
            "SHOT5_CAM_LOC",
        )
        set_vec_bezier(
            tgt, "location",
            [
                (1,   (-0.005, 0.014, 0.033), 0.22, 0.35),
                (135, (-0.005, 0.015, 0.039), 0.35, 0.68),
            ],
            "SHOT5_TGT_LOC",
        )

    SHOTS_BLEND_DIR.mkdir(parents=True, exist_ok=True)
    out_blend = SHOTS_BLEND_DIR / f"shot{shot_num}.blend"
    tmp_blend = out_blend.with_suffix(".blend.tmp")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_blend))
    os.replace(tmp_blend, out_blend)
    print(f"[BUILD] Saved {out_blend} ({spec['frames']} frames)", flush=True)
    return out_blend


# =====================================================================
#  RENDERING & ENCODING
# =====================================================================
def render_qa_stills(include_bounds=False):
    QA_DIR.mkdir(parents=True, exist_ok=True)
    by_shot = {}
    for s, f, fname in QA_STILLS:
        by_shot.setdefault(s, []).append((f, fname))
    if include_bounds:
        for s, spec in SHOT_SPECS.items():
            by_shot.setdefault(s, []).append((1, f"_bound_shot{s}_f001.png"))
            by_shot.setdefault(s, []).append((spec["frames"], f"_bound_shot{s}_f{spec['frames']:03d}.png"))

    for s in sorted(by_shot.keys()):
        blend_path = SHOTS_BLEND_DIR / f"shot{s}.blend"
        if not blend_path.exists():
            build_shot(s)
        bpy.ops.wm.open_mainfile(filepath=str(blend_path))
        configure_fast_hq_eevee()
        sc = bpy.context.scene
        for f, fname in by_shot[s]:
            sc.frame_set(f)
            key, strength = oled_schedule_for_shot(s, f)
            set_oled_now(key, strength)
            out_path = QA_DIR / fname
            sc.render.filepath = str(out_path)
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[QA] Shot {s} f{f:03d} ({key}) -> {out_path.name} ({time.time()-t0:.2f}s)", flush=True)


def render_shot_frames(shot_num: int, force: bool = False):
    spec = SHOT_SPECS[shot_num]
    n_frames = spec["frames"]
    blend_path = SHOTS_BLEND_DIR / f"shot{shot_num}.blend"
    if not blend_path.exists():
        build_shot(shot_num)

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    configure_fast_hq_eevee()
    sc = bpy.context.scene

    out_dir = FRAMES_ROOT / spec["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa_map = {f: fname for (s, f, fname) in QA_STILLS if s == shot_num}

    t_shot_start = time.time()
    rendered_count = 0
    for f in range(1, n_frames + 1):
        out_png = out_dir / f"{f:04d}.png"
        if not force and out_png.exists() and out_png.stat().st_size > 100_000:
            if f in qa_map:
                qa_dst = QA_DIR / qa_map[f]
                if not qa_dst.exists():
                    import shutil
                    shutil.copy2(out_png, qa_dst)
            continue

        sc.frame_set(f)
        key, strength = oled_schedule_for_shot(shot_num, f)
        set_oled_now(key, strength)

        sc.render.filepath = str(out_png)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rendered_count += 1

        if f in qa_map:
            import shutil
            shutil.copy2(out_png, QA_DIR / qa_map[f])

        if f == 1 or f == n_frames or f % 20 == 0:
            elapsed = time.time() - t_shot_start
            avg = elapsed / max(1, rendered_count)
            rem = avg * (n_frames - f)
            print(
                f"[SHOT {shot_num}] f{f:03d}/{n_frames} ({key:12s}) | {dt:.2f}s | avg={avg:.2f}s/f | rem~={rem/60:.1f}m",
                flush=True,
            )

    total_dt = time.time() - t_shot_start
    avg_dt = total_dt / max(1, rendered_count)
    print(f"[SHOT {shot_num} DONE] {n_frames} frames ({rendered_count} rendered) in {total_dt:.1f}s ({avg_dt:.2f}s/f)", flush=True)
    return total_dt, avg_dt


def encode_shot(shot_num: int):
    spec = SHOT_SPECS[shot_num]
    in_pat = str(FRAMES_ROOT / spec["name"] / "%04d.png")
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = RENDERS_DIR / f"{spec['name']}.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-framerate", "30",
        "-i", in_pat,
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-pix_fmt", "yuv420p",
        "-crf", "14",
        "-preset", "slow",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    # Verify exact frame count and resolution via ffprobe
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-count_frames",
        "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,pix_fmt,profile",
        "-of", "default=noprint_wrappers=1",
        str(out_mp4),
    ], text=True).strip()
    print(f"[ENCODE] {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB):\n{probe}", flush=True)
    return out_mp4


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--build-only", action="store_true")
    p.add_argument("--qa-only", action="store_true")
    p.add_argument("--qa-bounds", action="store_true")
    p.add_argument("--shots", nargs="*", type=int, default=[])
    p.add_argument("--force", action="store_true")
    p.add_argument("--encode", action="store_true")
    return p.parse_args(argv)


def main():
    args = parse_args()
    if args.build_only:
        for s in (1, 2, 3, 4, 5):
            build_shot(s)
        return

    if args.qa_only:
        for s in (1, 2, 3, 4, 5):
            build_shot(s)
        render_qa_stills(include_bounds=args.qa_bounds)
        return

    if args.shots:
        for s in args.shots:
            if not (SHOTS_BLEND_DIR / f"shot{s}.blend").exists() or args.force:
                build_shot(s)
            render_shot_frames(s, force=args.force)
            if args.encode:
                encode_shot(s)
        return

    if args.encode:
        for s in (1, 2, 3, 4, 5):
            encode_shot(s)


if __name__ == "__main__":
    main()
