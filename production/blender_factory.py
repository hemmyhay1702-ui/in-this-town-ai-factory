"""Run with Blender: blender -b --python production/blender_factory.py -- plan.json output_dir [--test-mode]"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap

import bpy
from mathutils import Vector


def args_after_separator():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) < 2:
        raise SystemExit("Expected scene-plan.json and output directory after --")
    return args


def material(name, colour, roughness=0.72, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*colour, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission:
            bsdf.inputs["Emission Color"].default_value = (*colour, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def cube(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft toy-like edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return obj


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def make_character(name, palette, index):
    skin, shirt, trousers, hair = palette
    root = bpy.data.objects.new(name + "_root", None)
    bpy.context.collection.objects.link(root)
    parts = {}
    specs = [
        ("torso", (0, 0, 1.75), (0.9, 0.48, 1.0), shirt),
        ("head", (0, 0, 2.65), (0.78, 0.72, 0.78), skin),
        ("hair", (0, 0.02, 3.04), (0.84, 0.78, 0.25), hair),
        ("hair_fringe", (0, -0.34, 2.91), (0.72, 0.16, 0.30), hair),
        ("neck", (0, 0, 2.23), (0.25, 0.28, 0.22), skin),
        ("left_leg", (-0.23, 0, 0.85), (0.34, 0.42, 0.9), trousers),
        ("right_leg", (0.23, 0, 0.85), (0.34, 0.42, 0.9), trousers),
        ("left_shoe", (-0.23, -0.10, 0.34), (0.38, 0.58, 0.22), material(name + "_shoes", (0.055, 0.06, 0.08))),
        ("right_shoe", (0.23, -0.10, 0.34), (0.38, 0.58, 0.22), material(name + "_shoes", (0.055, 0.06, 0.08))),
        ("left_arm", (-0.62, 0, 1.82), (0.28, 0.38, 0.92), skin),
        ("right_arm", (0.62, 0, 1.82), (0.28, 0.38, 0.92), skin),
    ]
    for label, local, scale, mat in specs:
        bevel = 0.14 if label in {"head", "torso"} else (0.10 if "leg" in label or "arm" in label else 0.07)
        obj = cube(name + "_" + label, local, scale, mat, bevel)
        obj.parent = root
        parts[label] = obj
    eye_mat = material(name + "_eyes", (0.025, 0.025, 0.035))
    for x in (-0.17, 0.17):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.055, location=(x, -0.365, 2.7))
        eye = bpy.context.object
        eye.name = name + "_eye"
        eye.data.materials.append(eye_mat)
        eye.parent = root
    mouth = cube(name + "_smile", (0, -0.373, 2.48), (0.20, 0.035, 0.045), eye_mat, 0.018)
    mouth.parent = root
    parts["mouth"] = mouth
    # Add recognisable toy-avatar details instead of a plain stack of boxes.
    neck = cube(name + "_neck", (0, 0, 2.20), (0.28, 0.30, 0.24), skin, 0.04)
    neck.parent = root
    nose_mat = material(name + "_nose", tuple(min(1.0, channel * 1.06) for channel in skin.diffuse_color[:3]))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.07, location=(0, -0.405, 2.57))
    nose = bpy.context.object
    nose.name = name + "_nose"
    nose.scale = (0.8, 0.65, 0.8)
    nose.data.materials.append(nose_mat)
    nose.parent = root
    brow_mat = material(name + "_brows", (0.07, 0.035, 0.02))
    for side, x in (("left", -0.17), ("right", 0.17)):
        brow = cube(name + "_" + side + "_eyebrow", (x, -0.365, 2.82), (0.17, 0.045, 0.045), brow_mat, 0.02)
        brow.parent = root
        parts[side + "_brow"] = brow
    # Layered hair cap and side locks give each avatar a clearer silhouette.
    for x in (-0.34, 0.34):
        lock = cube(name + "_hair_lock", (x, -0.015, 2.79), (0.18, 0.72, 0.52), hair, 0.07)
        lock.parent = root
    # Give recurring cast members different hair silhouettes, not recolours
    # of one identical cap: side-swept fringe, high bun, and tied-back puff.
    if index == 0:
        fringe = cube(name + "_side_swept_fringe", (-0.16, -0.405, 2.96), (0.52, 0.18, 0.18), hair, 0.08)
        fringe.rotation_euler.y = -0.20
        fringe.parent = root
    elif index == 1:
        for x in (-0.22, 0.22):
            curl = cube(name + "_textured_lock", (x, -0.36, 2.98), (0.25, 0.20, 0.22), hair, 0.10)
            curl.parent = root
        side_part = cube(name + "_side_part", (0.30, -0.18, 3.10), (0.18, 0.42, 0.16), hair, 0.07)
        side_part.parent = root
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.30, location=(0.0, 0.30, 3.18))
        bun = bpy.context.object
        bun.name = name + "_hair_bun"
        bun.data.materials.append(hair)
        bun.parent = root
        fringe = cube(name + "_curved_fringe", (0.08, -0.405, 2.97), (0.48, 0.17, 0.17), hair, 0.07)
        fringe.parent = root
    # Layered outfit details and hands make silhouettes read more clearly.
    trim_mat = material(name + "_outfit_trim", (0.96, 0.82, 0.42), roughness=0.5)
    collar = cube(name + "_collar", (0, -0.255, 2.12), (0.48, 0.045, 0.12), trim_mat, 0.025)
    collar.parent = root
    front_panel = cube(name + "_shirt_panel", (0, -0.252, 1.78), (0.12, 0.045, 0.54), trim_mat, 0.02)
    front_panel.parent = root
    for x in (-0.62, 0.62):
        cuff = cube(name + "_cuff", (x, -0.005, 1.42), (0.30, 0.40, 0.16), trim_mat, 0.035)
        cuff.parent = root
        palm = cube(name + "_palm", (x, -0.015, 1.22), (0.27, 0.30, 0.27), skin, 0.08)
        palm.parent = root
    eye_white = material(name + "_eye_glint", (0.98, 0.96, 0.88), roughness=0.25, emission=0.12)
    for x in (-0.17, 0.17):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.018, location=(x - 0.018, -0.423, 2.725))
        highlight = bpy.context.object
        highlight.name = name + "_eye_glint"
        highlight.data.materials.append(eye_white)
        highlight.parent = root
    root.location.x = (index - 1) * 2.2
    return {"root": root, "parts": parts}


def build_world():
    grass = material("Town grass", (0.12, 0.48, 0.20))
    road = material("Road", (0.10, 0.12, 0.17))
    white = material("Road markings", (1.0, 0.92, 0.65), 0.45, emission=0.10)
    wall_a = material("Bright blue building", (0.08, 0.48, 0.92))
    wall_b = material("Warm orange building", (1.0, 0.34, 0.10))
    roof = material("Roof", (0.12, 0.16, 0.28))
    trunk = material("Tree trunk", (0.28, 0.16, 0.09))
    leaves = material("Tree canopy", (0.12, 0.38, 0.18))
    window_glass = material("Window glass", (0.28, 0.72, 0.88), 0.25)
    cube("Town ground", (0, 0, -0.35), (50, 50, 0.5), grass)
    cube("Main street", (0, -1, -0.06), (48, 5, 0.12), road)
    for x in range(-20, 22, 5):
        cube("Road dash", (x, -1, 0.02), (2.4, 0.12, 0.025), white)
    for x, y, wall in [(-9, 5, wall_a), (0, 7, wall_b), (9, 5, wall_a)]:
        cube("Town building", (x, y, 2.2), (5.0, 4.0, 4.4), wall, 0.12)
        cube("Building roof", (x, y, 4.55), (5.4, 4.4, 0.35), roof, 0.08)
        cube("Front door", (x, y - 2.03, 1.0), (0.85, 0.08, 2.0), roof, 0.04)
        for wx in (-1.45, 1.45):
            cube("Window", (x + wx, y - 2.05, 2.65), (0.85, 0.08, 0.9), window_glass, 0.04)
    for x in (-15, -12, 12, 15):
        cube("Tree trunk", (x, 2, 1.0), (0.35, 0.35, 2.0), trunk, 0.05)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.25, location=(x, 2, 2.65))
        bpy.context.object.name = "Town tree canopy"
        bpy.context.object.data.materials.append(leaves)
    # Street furniture, sidewalks and readable shopfront details add depth.
    pavement = material("Warm concrete pavement", (0.52, 0.55, 0.58))
    metal = material("Street furniture metal", (0.10, 0.14, 0.20), metallic=0.35)
    sign = material("Shop sign", (1.0, 0.78, 0.16), emission=0.12)
    cube("Near sidewalk", (0, -4.0, -0.02), (48, 1.1, 0.18), pavement, 0.04)
    cube("Far sidewalk", (0, 2.0, -0.02), (48, 0.8, 0.18), pavement, 0.04)
    for x in (-7.0, 7.0):
        cube("Street lamp post", (x, -3.6, 2.0), (0.12, 0.12, 4.0), metal, 0.03)
        cube("Street lamp arm", (x + 0.32, -3.6, 3.85), (0.75, 0.12, 0.12), metal, 0.03)
        lamp = material("Lamp glow", (1.0, 0.83, 0.42), emission=1.2)
        cube("Street lamp", (x + 0.62, -3.6, 3.8), (0.35, 0.28, 0.18), lamp, 0.05)
    cube("Town notice board", (-3.6, -3.45, 1.75), (1.6, 0.16, 1.45), roof, 0.05)
    cube("Notice board poster", (-3.6, -3.55, 1.78), (1.35, 0.035, 1.12), sign, 0.02)
    for x in (-11, 11):
        cube("Park bench seat", (x, -3.5, 0.65), (2.0, 0.55, 0.16), trunk, 0.06)
        cube("Park bench back", (x, -3.78, 1.15), (2.0, 0.14, 0.9), trunk, 0.06)
        for leg_x in (-0.72, 0.72):
            cube("Bench leg", (x + leg_x, -3.5, 0.32), (0.12, 0.14, 0.55), metal, 0.03)

    # Layered town-square dressing: facade trim, crosswalk, planters and landmarks.
    cream = material("Facade trim", (0.96, 0.82, 0.58))
    brick = material("Terracotta brick", (0.63, 0.20, 0.13))
    teal = material("Teal shopfront", (0.04, 0.42, 0.43))
    for x in (-9, 0, 9):
        cube("Facade lower trim", (x, 2.88, 0.35), (5.1, 0.12, 0.22), cream, 0.03)
        for wx in (-1.5, 1.5):
            cube("Window frame vertical", (x + wx, 2.82, 2.55), (0.10, 0.14, 1.2), cream, 0.02)
            cube("Window frame horizontal", (x + wx, 2.82, 2.55), (0.9, 0.14, 0.10), cream, 0.02)
            cube("Window mullion", (x + wx, 2.78, 2.55), (0.06, 0.08, 1.1), cream, 0.01)
    for x in (-2.7, -1.8, -0.9, 0.0, 0.9, 1.8, 2.7):
        cube("Crosswalk stripe", (x, -1.0, 0.035), (0.48, 2.8, 0.035), cream, 0.02)
    for x in (-17, 17):
        cube("Square planter", (x, -3.1, 0.32), (2.1, 1.1, 0.6), cream, 0.12)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.62, location=(x, -3.1, 1.02))
        bpy.context.object.name = "Flowering planter shrub"
        bpy.context.object.data.materials.append(leaves)
    cube("School entrance canopy", (-9, 2.55, 4.75), (3.4, 0.55, 0.22), cream, 0.06)
    cube("School sign board", (-9, 2.45, 5.25), (3.2, 0.14, 0.62), teal, 0.06)
    cube("Community hall sign", (9, 2.45, 5.20), (3.2, 0.14, 0.62), brick, 0.06)
    # The central landmark is the school used by the current story: add
    # entrance steps, a canopy, framed notice panels and a readable sign.
    cube("School front canopy", (0, 4.78, 4.55), (4.0, 0.62, 0.24), cream, 0.08)
    cube("School entrance steps", (0, 4.42, 0.16), (3.0, 0.95, 0.30), pavement, 0.06)
    cube("School entrance landing", (0, 4.12, 0.31), (2.6, 0.70, 0.18), cream, 0.04)
    for x in (-2.05, 2.05):
        cube("School facade pillar", (x, 4.78, 2.45), (0.22, 0.24, 4.2), cream, 0.04)
    school_sign = bpy.data.curves.new("Town School lettering", type="FONT")
    school_sign.body = "TOWN SCHOOL"
    school_sign.align_x = "CENTER"
    school_sign.size = 0.42
    school_text = bpy.data.objects.new("Town School sign lettering", school_sign)
    bpy.context.collection.objects.link(school_text)
    school_text.location = (0, 4.68, 5.12)
    school_text.rotation_euler = (1.5708, 0, 0)
    school_text.data.materials.append(material("School sign lettering", (1.0, 0.96, 0.76), emission=0.35))
    # Planter beds and a flag make the school entrance feel inhabited.
    for x in (-2.8, 2.8):
        cube("School flower bed", (x, 4.55, 0.30), (1.15, 0.65, 0.45), brick, 0.08)
        for dx in (-0.28, 0.0, 0.28):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.22, location=(x + dx, 4.48, 0.68))
            bloom = bpy.context.object
            bloom.name = "School flower"
            bloom.data.materials.append(sign)
    for x in (-18, -3, 3, 18):
        cube("Decorative bollard", (x, -4.45, 0.42), (0.22, 0.22, 0.82), metal, 0.06)
        cube("Bollard cap", (x, -4.45, 0.86), (0.26, 0.26, 0.10), sign, 0.04)

    # Scene-specific foreground props are switched with the story location,
    # so a school scene, street scene and hall scene no longer share one set.
    location_sets = {"town school": [], "community hall": [], "maple street": [], "town square": []}
    school_set = location_sets["town school"]
    for x in (-2.5, 2.5):
        school_set.append(cube("School entrance planter", (x, 3.75, 0.38), (0.85, 0.72, 0.68), teal, 0.10))
    school_set.append(cube("School notice display", (2.65, 3.62, 1.75), (1.05, 0.18, 1.45), roof, 0.06))
    school_set.append(cube("School notice paper", (2.65, 3.51, 1.78), (0.82, 0.035, 1.18), cream, 0.02))

    hall_set = location_sets["community hall"]
    hall_set.append(cube("Hall welcome banner", (0, 4.50, 4.35), (4.5, 0.16, 0.72), brick, 0.05))
    hall_set.append(cube("Hall reception table", (0, 3.95, 1.05), (3.2, 0.95, 0.18), trunk, 0.06))
    for x in (-1.15, 1.15):
        hall_set.append(cube("Hall table leg", (x, 3.95, 0.52), (0.14, 0.16, 0.9), metal, 0.03))
    for x in (-3.1, 3.1):
        hall_set.append(cube("Hall column", (x, 4.5, 2.25), (0.28, 0.32, 4.1), cream, 0.05))
        hall_set.append(cube("Hall potted plant", (x, 3.75, 0.45), (0.85, 0.85, 0.9), leaves, 0.12))

    street_set = location_sets["maple street"]
    for x in (-4.0, -3.2, 3.2, 4.0):
        street_set.append(cube("Maple Street fence picket", (x, 4.15, 0.8), (0.12, 0.18, 1.55), cream, 0.025))
    for z in (0.42, 1.12):
        street_set.append(cube("Maple Street fence rail", (0, 4.15, z), (8.2, 0.18, 0.12), trunk, 0.025))
    street_set.append(cube("Maple Street mailbox", (4.6, 3.85, 1.1), (0.48, 0.48, 0.62), teal, 0.06))
    street_set.append(cube("Maple Street porch parcel", (-4.6, 3.75, 0.38), (0.62, 0.62, 0.58), brick, 0.06))

    square_set = location_sets["town square"]
    square_set.append(cube("Town square fountain base", (0, 4.1, 0.30), (2.5, 1.4, 0.55), cream, 0.12))
    square_set.append(cube("Town square fountain basin", (0, 4.1, 0.72), (2.0, 1.1, 0.28), teal, 0.12))
    for x in (-3.6, 3.6):
        square_set.append(cube("Square flower planter", (x, 4.0, 0.42), (1.2, 0.85, 0.72), brick, 0.10))

    # Interior sets are purpose-built and switched per shot. They replace the
    # generic outdoor backdrop with readable classroom/home/shop staging.
    interior_names = ("school hallway", "classroom", "maya's home", "home",
                      "living room", "bedroom", "shop", "community centre")
    for interior_name in interior_names:
        location_sets[interior_name] = []
        room = location_sets[interior_name]
        room.append(cube(interior_name + " floor", (0, 1.0, -0.12), (13, 11, 0.22), pavement, 0.06))
        room.append(cube(interior_name + " back wall", (0, 5.7, 3.0), (13, 0.22, 6.2), cream, 0.06))
        room.append(cube(interior_name + " left wall", (-6.4, 1.0, 3.0), (0.22, 9.5, 6.2), cream, 0.06))
        room.append(cube(interior_name + " right wall", (6.4, 1.0, 3.0), (0.22, 9.5, 6.2), cream, 0.06))
        room.append(cube(interior_name + " feature panel", (0, 5.54, 3.7), (4.4, 0.10, 1.25), teal, 0.04))
    classroom = location_sets["classroom"]
    classroom.append(cube("Classroom whiteboard", (0, 5.45, 3.65), (4.8, 0.12, 1.5), white, 0.04))
    for row in range(2):
        for col in range(3):
            x, y = (col - 1) * 2.7, -1.0 + row * 2.3
            classroom.append(cube("Classroom desk", (x, y, 1.05), (1.8, 0.85, 0.14), trunk, 0.05))
            classroom.append(cube("Classroom chair", (x, y + 0.72, 0.62), (0.72, 0.65, 0.12), teal, 0.04))
    hallway = location_sets["school hallway"]
    for x in (-4.2, -1.4, 1.4, 4.2):
        hallway.append(cube("Hallway locker", (x, 5.48, 1.7), (1.15, 0.22, 3.2), teal, 0.06))
    living = location_sets["living room"]
    for x in (-1.7, 1.7):
        living.append(cube("Living room sofa seat", (x, 2.0, 0.72), (2.6, 1.0, 0.42), teal, 0.18))
        living.append(cube("Living room sofa back", (x, 2.42, 1.45), (2.6, 0.30, 1.2), teal, 0.16))
    living.append(cube("Living room coffee table", (0, -0.3, 0.75), (2.8, 1.35, 0.16), trunk, 0.06))
    bedroom = location_sets["bedroom"]
    bedroom.append(cube("Bedroom bed frame", (0, 2.4, 0.48), (3.5, 4.0, 0.45), trunk, 0.10))
    bedroom.append(cube("Bedroom mattress", (0, 2.1, 0.82), (3.4, 3.6, 0.35), cream, 0.12))
    bedroom.append(cube("Bedroom headboard", (0, 4.2, 1.45), (3.6, 0.25, 1.5), teal, 0.08))
    home = location_sets["home"]
    home.extend(living[:])
    shop = location_sets["shop"]
    shop.append(cube("Shop service counter", (0, 3.1, 1.05), (5.0, 0.95, 1.25), trunk, 0.08))
    for x in (-3.8, 0.0, 3.8):
        shop.append(cube("Shop display shelf", (x, 5.25, 2.2), (1.6, 0.28, 3.2), teal, 0.05))
    community = location_sets["community centre"]
    community.append(cube("Community centre welcome desk", (0, 3.0, 1.0), (4.4, 1.0, 1.0), trunk, 0.08))
    for x in (-4.5, 4.5):
        community.append(cube("Community centre banner", (x, 5.45, 4.5), (2.2, 0.12, 0.8), brick, 0.04))
    return {"grass": grass, "location_sets": location_sets}


def add_caption(camera, shot, scene):
    curve = bpy.data.curves.new("Caption_" + str(shot["scene_number"]), type="FONT")
    caption = " ".join(str(shot.get("caption_text", "")).split())
    wrapped = textwrap.wrap(caption, width=31, break_long_words=True, break_on_hyphens=False)
    # Preserve every word while allowing up to three compact, phone-safe lines.
    if len(wrapped) > 3:
        wrapped = textwrap.wrap(caption, width=39, break_long_words=True, break_on_hyphens=False)
    curve.body = "\n".join(wrapped)
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = 0.135 if len(wrapped) > 2 else 0.155
    curve.extrude = 0.002
    obj = bpy.data.objects.new("Caption_" + str(shot["scene_number"]), curve)
    bpy.context.collection.objects.link(obj)
    obj.parent = camera
    obj.location = (0, -1.30, -7.7)
    obj.rotation_euler = (0, 0, 0)
    plate_mat = material("Caption plate " + str(shot["scene_number"]), (0.015, 0.025, 0.045), 0.9)
    plate = cube("Caption backing " + str(shot["scene_number"]), (0, 0, 0), (7.7, 1.12, 0.05), plate_mat, 0.10)
    plate.parent = camera
    plate.location = (0, -1.30, -7.78)
    obj.data.materials.append(material("Caption yellow " + str(shot["scene_number"]), (1.0, 0.88, 0.12), 0.35, emission=0.18))
    start, end = int(shot["start_frame"]), int(shot["end_frame"])
    # Both the text and its backing plate must be hidden outside this shot.
    # Otherwise every caption plate accumulates and remains visible for the
    # entire video, even when its text is hidden.
    for caption_part in (obj, plate):
        caption_part.hide_render = True
        caption_part.keyframe_insert(data_path="hide_render", frame=max(1, start - 1))
        caption_part.hide_render = False
        caption_part.keyframe_insert(data_path="hide_render", frame=start)
        caption_part.keyframe_insert(data_path="hide_render", frame=end)
        if end < scene.frame_end:
            caption_part.hide_render = True
            caption_part.keyframe_insert(data_path="hide_render", frame=end + 1)


def main():
    args = args_after_separator()
    plan_path, output_dir = args[0], args[1]
    os.makedirs(output_dir, exist_ok=True)
    with open(plan_path, encoding="utf-8") as handle:
        plan = json.load(handle)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    palette = [
        (material("Maya skin", (0.72, 0.43, 0.27)), material("Maya teal", (0.12, 0.62, 0.62)), material("Maya navy", (0.12, 0.18, 0.32)), material("Maya dark hair", (0.08, 0.045, 0.03))),
        (material("Leo skin", (0.86, 0.62, 0.43)), material("Leo orange", (0.92, 0.35, 0.12)), material("Leo jeans", (0.12, 0.25, 0.52)), material("Leo brown hair", (0.18, 0.08, 0.03))),
        (material("Nia skin", (0.48, 0.27, 0.16)), material("Nia purple", (0.48, 0.22, 0.72)), material("Nia trousers", (0.16, 0.22, 0.28)), material("Nia black hair", (0.025, 0.02, 0.02))),
    ]
    world_data = build_world()
    characters = {
        info["name"]: make_character(info["name"], palette[index % len(palette)], index)
        for index, info in enumerate(plan["characters"])
    }
    bpy.ops.object.camera_add(location=(8, -14, 8))
    camera = bpy.context.object
    camera.name = "Story camera"
    camera.data.lens = 52
    camera.data.dof.use_dof = False
    scene = bpy.context.scene
    scene.camera = camera
    bpy.ops.object.light_add(type="AREA", location=(0, -8, 12))
    key = bpy.context.object
    key.name = "Large soft key light"
    key.data.energy = 1800
    key.data.shape = "DISK"
    key.data.size = 10
    bpy.ops.object.light_add(type="AREA", location=(-8, 5, 8))
    fill = bpy.context.object
    fill.name = "Cool soft fill"
    fill.data.energy = 900
    fill.data.size = 8
    bpy.ops.object.light_add(type="AREA", location=(7, 4, 7))
    rim = bpy.context.object
    rim.name = "Warm character rim light"
    rim.data.energy = 1250
    rim.data.color = (1.0, 0.72, 0.48)
    rim.data.size = 6
    for light_obj in (key, fill, rim):
        if hasattr(light_obj.data, "use_shadow"):
            light_obj.data.use_shadow = True
    available_engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    requested_engine = plan["render"].get("engine", "BLENDER_EEVEE_NEXT")
    if requested_engine not in available_engines:
        requested_engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
    scene.render.engine = requested_engine
    if requested_engine == "BLENDER_WORKBENCH":
        shading = scene.display.shading
        shading.light = "STUDIO"
        shading.color_type = "MATERIAL"
        shading.show_shadows = True
        shading.show_cavity = True
    scene.render.resolution_x = int(plan["render"]["resolution_x"])
    scene.render.resolution_y = int(plan["render"]["resolution_y"])
    scene.render.resolution_percentage = int(plan["render"]["resolution_percentage"])
    # Keep the smoke render visually representative but much cheaper than
    # production: avoid the later global override that raised samples to 32.
    if requested_engine.startswith("BLENDER_EEVEE") and hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = int(plan.get("render", {}).get("samples", 8 if plan.get("render", {}).get("quality_profile") == "smoke_test" else 64))
    scene.render.fps = int(plan["fps"])
    scene.frame_start = int(plan["frame_start"])
    scene.frame_end = int(plan["frame_end"])
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = os.path.join(output_dir, "frame_")
    # A bright, softly graduated sky and filmic colour response replace the
    # flat charcoal world background seen in early preview renders.
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.20, 0.42, 0.68, 1.0)
        background.inputs["Strength"].default_value = 0.65
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.exposure = 0.35
    scene.view_settings.gamma = 1.0
    for shot in plan["scenes"]:
        start, end = int(shot["start_frame"]), int(shot["end_frame"])
        active_location = str(shot.get("location", "Maple Street")).lower()
        for location_name, set_objects in world_data["location_sets"].items():
            visible = location_name == active_location
            for prop in set_objects:
                prop.hide_render = True
                if start > scene.frame_start:
                    prop.keyframe_insert(data_path="hide_render", frame=start - 1)
                prop.hide_render = not visible
                prop.keyframe_insert(data_path="hide_render", frame=start)
                prop.keyframe_insert(data_path="hide_render", frame=end)
                prop.hide_render = True
                if end < scene.frame_end:
                    prop.keyframe_insert(data_path="hide_render", frame=end + 1)
        present = {item["character"]: item for item in shot["characters"]}
        for name, character in characters.items():
            root = character["root"]
            if name in present:
                root.location = Vector(present[name]["position"])
                root.keyframe_insert(data_path="location", frame=start)
                root.location.x += 0.22
                root.keyframe_insert(data_path="location", frame=end)
                emotion = str(shot.get("emotional_direction", "neutral")).lower()
                action_text = str(shot.get("visual_action", "")).lower()
                left = character["parts"]["left_arm"]
                right = character["parts"]["right_arm"]
                mouth = character["parts"].get("mouth")
                left_brow = character["parts"].get("left_brow")
                right_brow = character["parts"].get("right_brow")
                # Pose the face and hands to the emotional beat, with a
                # readable anticipation -> gesture -> settle rhythm.
                expressions = {
                    "surprise": (0.10, 0.10, 0.11),
                    "curiosity": (-0.08, 0.08, 0.08),
                    "worry": (0.12, -0.12, 0.035),
                    "relief": (-0.04, -0.04, 0.12),
                    "confidence": (-0.10, -0.10, 0.025),
                }
                brow_l, brow_r, mouth_width = expressions.get(emotion, (0.0, 0.0, 0.045))
                if left_brow:
                    left_brow.rotation_euler.y = brow_l
                    left_brow.keyframe_insert(data_path="rotation_euler", frame=start)
                if right_brow:
                    right_brow.rotation_euler.y = brow_r
                    right_brow.keyframe_insert(data_path="rotation_euler", frame=start)
                if mouth:
                    mouth.scale.x = max(0.45, mouth_width / 0.045)
                    mouth.keyframe_insert(data_path="scale", frame=start)
                gesture = 0.48 if any(word in action_text for word in ("point", "show", "raise", "wave", "explain")) else 0.30
                if emotion in {"surprise", "curiosity"}:
                    gesture = 0.62
                left.rotation_euler.y = -0.08
                right.rotation_euler.y = 0.08
                left.keyframe_insert(data_path="rotation_euler", frame=start)
                right.keyframe_insert(data_path="rotation_euler", frame=start)
                middle = start + max(1, (end - start) // 2)
                left.rotation_euler.y = -gesture
                right.rotation_euler.y = gesture
                left.keyframe_insert(data_path="rotation_euler", frame=middle)
                right.keyframe_insert(data_path="rotation_euler", frame=middle)
                left.rotation_euler.y = -0.06
                right.rotation_euler.y = 0.06
                left.keyframe_insert(data_path="rotation_euler", frame=end)
                right.keyframe_insert(data_path="rotation_euler", frame=end)
                # Action-specific acting: walk/run beats travel with a repeating
                # gait; dialogue/reaction beats use planted feet and expressive gestures.
                left_leg = character["parts"]["left_leg"]
                right_leg = character["parts"]["right_leg"]
                span = max(4, end - start)
                action_type = str(shot.get("action_type", "idle")).lower()
                moving = action_type == "walk"
                stride = 0.34 if "run" in action_text or "rush" in action_text else 0.22
                gait = (
                    [(start + span * step // 4, a * stride, b * stride) for step, a, b in
                     ((0, -1, 1), (1, 0, 0), (2, 1, -1), (3, 0, 0), (4, -1, 1))]
                    if moving else
                    [(start, 0.0, 0.0), (start + span // 2, 0.025, -0.025), (end, 0.0, 0.0)]
                )
                for frame, left_angle, right_angle in gait:
                    left_leg.rotation_euler.x = left_angle
                    right_leg.rotation_euler.x = right_angle
                    left_leg.keyframe_insert(data_path="rotation_euler", frame=frame)
                    right_leg.keyframe_insert(data_path="rotation_euler", frame=frame)
                    left.rotation_euler.y = -left_angle * 0.9
                    right.rotation_euler.y = -right_angle * 0.9
                    left.keyframe_insert(data_path="rotation_euler", frame=frame)
                    right.keyframe_insert(data_path="rotation_euler", frame=frame)
                # A subtle body bounce gives the gait weight without making
                # the avatar float far above the ground.
                base_z = root.location.z
                base_x = root.location.x - 0.22
                for frame, offset in ((start, 0.0), (start + span // 4, 0.035),
                                      (start + span // 2, 0.0), (start + (3 * span) // 4, 0.035),
                                      (end, 0.0)):
                    progress = (frame - start) / span
                    root.location.x = base_x + ((0.9 if moving else 0.12) * progress)
                    root.location.z = base_z + offset
                    root.keyframe_insert(data_path="location", frame=frame)
            else:
                root.location = (0, 30, -5)
                root.keyframe_insert(data_path="location", frame=start)
        # Compose each beat deliberately: establishing wide, shared medium,
        # then closer reaction framing. These are real camera changes, not labels.
        active_roots = [characters[name]["root"] for name in present if name in characters]
        center_x = sum(root.location.x for root in active_roots) / max(1, len(active_roots))
        shot_type = shot.get("shot_type", "medium_close_up")
        if shot_type == "wide_intro":
            camera.location = (center_x, -16.0, 7.0)
            camera.data.lens = 42
            target = (center_x, 0.0, 1.9)
        elif shot_type == "medium_two_shot":
            camera.location = (center_x, -11.0, 4.8)
            camera.data.lens = 55
            target = (center_x, 0.0, 1.9)
        elif shot_type == "over_shoulder":
            camera.location = (center_x - 1.65, -8.1, 4.15)
            camera.data.lens = 68
            target = (center_x + 0.25, 0.0, 2.05)
        elif shot_type == "reaction_close_up":
            camera.location = (center_x + 0.85, -7.7, 3.75)
            camera.data.lens = 76
            target = (center_x, 0.0, 2.48)
        elif shot_type in {"tracking_wide", "tracking_medium"}:
            camera.location = (center_x - 1.2, -10.5, 4.7)
            camera.data.lens = 52 if shot_type == "tracking_wide" else 64
            target = (center_x, 0.0, 1.9)
        else:
            camera.location = (center_x, -8.8, 4.1)
            camera.data.lens = 62
            target = (center_x, 0.0, 2.05)
        point_at(camera, target)
        camera.keyframe_insert(data_path="location", frame=start)
        camera.keyframe_insert(data_path="rotation_euler", frame=start)
        camera_move = str(shot.get("camera_move", "slow_pan"))
        if camera_move == "push_in":
            camera.location.y += 1.0
            camera.data.lens += 5
        elif camera_move == "tracking":
            camera.location.x += 0.9
        else:
            camera.location.x += 0.65
            camera.location.z += 0.18
        point_at(camera, target)
        camera.keyframe_insert(data_path="location", frame=end)
        camera.keyframe_insert(data_path="rotation_euler", frame=end)
        # Smooth motion between authored poses rather than abrupt linear slides.
        for animated in (camera, *[characters[name]["root"] for name in present if name in characters]):
            if animated.animation_data and animated.animation_data.action:
                # Blender 5.x stores keyframes in layered Action channel
                # bags; the legacy Action.fcurves collection is no longer
                # exposed. Blender's default keyframe interpolation is Bezier,
                # so only override it when the legacy collection exists.
                action = animated.animation_data.action
                legacy_curves = getattr(action, "fcurves", None)
                if legacy_curves is not None:
                    for fcurve in legacy_curves:
                        for keyframe in fcurve.keyframe_points:
                            keyframe.interpolation = "BEZIER"
        add_caption(camera, shot, scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(output_dir, "phase3_story.blend"))
    bpy.ops.render.render(animation=True)
    video_path = os.path.join(output_dir, "phase3_story.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(scene.render.fps),
        "-i", os.path.join(output_dir, "frame_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        video_path,
    ], check=True)
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", video_path,
    ], check=True, capture_output=True, text=True)
    actual_duration = float(probe.stdout.strip())
    expected_duration = (scene.frame_end - scene.frame_start + 1) / scene.render.fps
    if abs(actual_duration - expected_duration) > 1.0:
        raise RuntimeError(f"Encoded video duration {actual_duration:.2f}s does not match planned {expected_duration:.2f}s")
    with open(os.path.join(output_dir, "render_manifest.json"), "w", encoding="utf-8") as handle:
        json.dump({
            "title": plan["title"], "frames": scene.frame_end, "fps": scene.render.fps,
            "duration_seconds": round(actual_duration, 2), "expected_duration_seconds": round(expected_duration, 2),
            "video": "phase3_story.mp4", "blend": "phase3_story.blend",
            "scene_count": len(plan["scenes"]), "captions_included": True,
            "render_engine": requested_engine, "resolution": [scene.render.resolution_x, scene.render.resolution_y],
            "quality_profile": "smoke_test" if scene.render.fps <= 2 else "production",
            "visual_style": "vibrant_cinematic_block_world",
            "audio_included": False,
        }, handle, indent=2)


if __name__ == "__main__":
    main()
