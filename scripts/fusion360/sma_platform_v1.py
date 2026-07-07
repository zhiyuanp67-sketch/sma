# Author: Codex
# Description: Generate v1 modular SMA antagonistic actuator platform parts.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    # Central rail base
    "central_len": 120.0,
    "central_w": 54.0,
    "central_t": 6.0,
    "corner_r": 3.0,
    "rail_len": 50.0,
    "rail_w": 8.5,
    "rail_center_x": 30.0,
    "rail_center_y": 13.0,
    "rail_recess_depth": 0.35,
    # Only two middle M2 screws per rail.
    "rail_hole_offsets": [-5.0, 5.0],
    "rail_hole_d": 2.3,
    "slider_window_len": 76.0,
    "slider_window_w": 16.0,
    "readhead_y": -23.0,
    "readhead_hole_pitch": 14.0,
    "readhead_hole_d": 2.4,
    "limit_x": 42.0,
    "limit_y": -18.0,
    "limit_hole_d": 3.3,
    # Side module and movable wall
    "side_base_len": 70.0,
    "side_base_w": 54.0,
    "side_base_t": 8.0,
    "module_gap": 2.0,
    "join_slot_x": 16.0,
    "join_slot_y": 18.0,
    "join_slot_len": 14.0,
    "join_slot_w": 4.5,
    "wall_x_from_inner": 44.0,
    "wall_w": 44.0,
    "wall_t": 8.0,
    "wall_h": 38.0,
    "wall_mount_y": 17.0,
    "wall_mount_slot_len": 16.0,
    "wall_mount_slot_w": 4.5,
    # Fine-adjust drawer
    "drawer_len": 34.0,
    "drawer_w": 24.0,
    "drawer_t": 8.0,
    "drawer_clear_z": 8.0,
    "drawer_slot_len": 22.0,
    "drawer_slot_w": 5.5,
    # SMA clamp blocks
    "sma_height": 30.0,
    "clamp_len": 14.0,
    "clamp_w": 16.0,
    "clamp_h": 14.0,
    "clamp_screw_d": 2.3,
    "wire_groove_d": 1.0,
}


def point(x, y, z=0):
    return adsk.core.Point3D.create(mm(x), mm(y), mm(z))


def add_center_rect(sketch, cx, cy, sx, sy):
    lines = sketch.sketchCurves.sketchLines
    x1 = cx - sx / 2.0
    x2 = cx + sx / 2.0
    y1 = cy - sy / 2.0
    y2 = cy + sy / 2.0
    p1 = point(x1, y1)
    p2 = point(x2, y1)
    p3 = point(x2, y2)
    p4 = point(x1, y2)
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p4)
    lines.addByTwoPoints(p4, p1)


def add_slot_x(sketch, cx, cy, length, width):
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    r = width / 2.0
    x1 = cx - length / 2.0
    x2 = cx + length / 2.0
    y1 = cy - r
    y2 = cy + r
    lines.addByTwoPoints(point(x1, y2), point(x2, y2))
    lines.addByTwoPoints(point(x2, y1), point(x1, y1))
    arcs.addByCenterStartSweep(point(x1, cy), point(x1, y1), -math.pi)
    arcs.addByCenterStartSweep(point(x2, cy), point(x2, y2), -math.pi)


def add_rounded_rect(sketch, cx, cy, sx, sy, r):
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    x1 = cx - sx / 2.0
    x2 = cx + sx / 2.0
    y1 = cy - sy / 2.0
    y2 = cy + sy / 2.0
    lines.addByTwoPoints(point(x1 + r, y1), point(x2 - r, y1))
    lines.addByTwoPoints(point(x2, y1 + r), point(x2, y2 - r))
    lines.addByTwoPoints(point(x2 - r, y2), point(x1 + r, y2))
    lines.addByTwoPoints(point(x1, y2 - r), point(x1, y1 + r))
    arcs.addByCenterStartSweep(point(x2 - r, y1 + r), point(x2 - r, y1), math.pi / 2.0)
    arcs.addByCenterStartSweep(point(x2 - r, y2 - r), point(x2, y2 - r), math.pi / 2.0)
    arcs.addByCenterStartSweep(point(x1 + r, y2 - r), point(x1 + r, y2), math.pi / 2.0)
    arcs.addByCenterStartSweep(point(x1 + r, y1 + r), point(x1, y1 + r), math.pi / 2.0)


def extrude_profile(comp, profile, dist_mm, operation):
    extrudes = comp.features.extrudeFeatures
    ext_input = extrudes.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(dist_mm)))
    return extrudes.add(ext_input)


def cut_profile_up(comp, profile, depth_mm):
    return extrude_profile(comp, profile, depth_mm, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_profile_down(comp, profile, depth_mm):
    return extrude_profile(comp, profile, -depth_mm, adsk.fusion.FeatureOperations.CutFeatureOperation)


def new_component(root, name, x=0, y=0, z=0):
    occs = root.occurrences
    matrix = adsk.core.Matrix3D.create()
    matrix.translation = adsk.core.Vector3D.create(mm(x), mm(y), mm(z))
    occ = occs.addNewComponent(matrix)
    comp = occ.component
    comp.name = name
    return comp


def make_box(comp, name, sx, sy, sz, rounded=False):
    sketch = comp.sketches.add(comp.xYConstructionPlane)
    sketch.name = name + " sketch"
    if rounded:
        add_rounded_rect(sketch, 0, 0, sx, sy, P["corner_r"])
    else:
        add_center_rect(sketch, 0, 0, sx, sy)
    ext = extrude_profile(comp, sketch.profiles.item(0), sz, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = name
    return ext.bodies.item(0)


def add_through_circles(comp, circles):
    sketch = comp.sketches.add(comp.xYConstructionPlane)
    sketch.name = "through holes"
    sc = sketch.sketchCurves.sketchCircles
    for x, y, d in circles:
        sc.addByCenterRadius(point(x, y), mm(d / 2.0))
    for prof in sketch.profiles:
        cut_profile_up(comp, prof, 80.0)


def add_through_slots(comp, slots):
    sketch = comp.sketches.add(comp.xYConstructionPlane)
    sketch.name = "through slots"
    for x, y, length, width in slots:
        add_slot_x(sketch, x, y, length, width)
    for prof in sketch.profiles:
        cut_profile_up(comp, prof, 80.0)


def add_top_recesses(comp, rects, top_z, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(top_z)))
    top_plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(top_plane)
    sketch.name = "top recesses"
    for x, y, sx, sy in rects:
        add_center_rect(sketch, x, y, sx, sy)
    for prof in sketch.profiles:
        cut_profile_down(comp, prof, depth)


def make_central_base(root):
    p = P
    comp = new_component(root, "01_central_rail_base")
    make_box(comp, "central rail base", p["central_len"], p["central_w"], p["central_t"], rounded=True)

    # Central slider clearance window.
    sketch = comp.sketches.add(comp.xYConstructionPlane)
    sketch.name = "slider window"
    add_center_rect(sketch, 0, 0, p["slider_window_len"], p["slider_window_w"])
    cut_profile_up(comp, sketch.profiles.item(0), p["central_t"] + 1.0)

    # Four rail seats, 2x2 symmetric. Only two middle M2 holes per rail.
    recesses = []
    holes = []
    for cx in [-p["rail_center_x"], p["rail_center_x"]]:
        for cy in [-p["rail_center_y"], p["rail_center_y"]]:
            recesses.append((cx, cy, p["rail_len"] + 1.0, p["rail_w"] + 0.4))
            for off in p["rail_hole_offsets"]:
                holes.append((cx + off, cy, p["rail_hole_d"]))
    add_top_recesses(comp, recesses, p["central_t"], p["rail_recess_depth"])
    add_through_circles(comp, holes)

    readhead_holes = [
        (-p["readhead_hole_pitch"] / 2.0, p["readhead_y"], p["readhead_hole_d"]),
        (p["readhead_hole_pitch"] / 2.0, p["readhead_y"], p["readhead_hole_d"]),
    ]
    limit_holes = [
        (-p["limit_x"], p["limit_y"], p["limit_hole_d"]),
        (p["limit_x"], p["limit_y"], p["limit_hole_d"]),
    ]
    add_through_circles(comp, readhead_holes + limit_holes)
    return comp


def make_side_base(root, side):
    p = P
    x0 = side * (p["central_len"] / 2.0 + p["module_gap"] + p["side_base_len"] / 2.0)
    name = "02_left_side_base" if side < 0 else "03_right_side_base"
    comp = new_component(root, name, x=x0)
    make_box(comp, name, p["side_base_len"], p["side_base_w"], p["side_base_t"], rounded=True)

    inner_x = -side * (p["side_base_len"] / 2.0 - p["join_slot_x"])
    slots = []
    for y in [-p["join_slot_y"], p["join_slot_y"]]:
        slots.append((inner_x, y, p["join_slot_len"], p["join_slot_w"]))
    add_through_slots(comp, slots)
    return comp


def make_wall(root, side):
    p = P
    base_x = side * (p["central_len"] / 2.0 + p["module_gap"] + p["wall_x_from_inner"])
    name = "04_left_movable_wall" if side < 0 else "05_right_movable_wall"
    comp = new_component(root, name, x=base_x, z=p["side_base_t"])

    # Wall is sketched in XZ and extruded through Y thickness.
    sketch = comp.sketches.add(comp.xZConstructionPlane)
    sketch.name = "wall plate sketch"
    add_center_rect(sketch, 0, p["wall_h"] / 2.0, p["wall_t"], p["wall_h"])
    ext = comp.features.extrudeFeatures
    ext_input = ext.createInput(sketch.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext_input.setSymmetricExtent(adsk.core.ValueInput.createByReal(mm(p["wall_w"])), True)
    body = ext.add(ext_input).bodies.item(0)
    body.name = name
    return comp


def make_drawer(root, side):
    p = P
    x0 = side * (p["central_len"] / 2.0 + p["module_gap"] + p["wall_x_from_inner"])
    name = "06_left_fine_adjust_drawer" if side < 0 else "07_right_fine_adjust_drawer"
    comp = new_component(root, name, x=x0, z=p["side_base_t"] + p["drawer_clear_z"])
    make_box(comp, name, p["drawer_len"], p["drawer_w"], p["drawer_t"], rounded=False)
    add_through_slots(comp, [(0, 0, p["drawer_slot_len"], p["drawer_slot_w"])])
    return comp


def make_sma_clamp(root, side, suffix, x, z):
    p = P
    name = suffix
    comp = new_component(root, name, x=x, z=z)
    make_box(comp, name, p["clamp_len"], p["clamp_w"], p["clamp_h"], rounded=False)

    holes = [
        (0, -4.0, p["clamp_screw_d"]),
        (0, 4.0, p["clamp_screw_d"]),
    ]
    add_through_circles(comp, holes)
    return comp


def make_platform(root):
    p = P
    make_central_base(root)

    for side in [-1, 1]:
        make_side_base(root, side)
        make_wall(root, side)
        make_drawer(root, side)

    # Slider-side SMA dead clamps near the moving center.
    make_sma_clamp(root, -1, "08_slider_left_sma_dead_clamp", -18.0, p["sma_height"] - p["clamp_h"] / 2.0)
    make_sma_clamp(root, 1, "09_slider_right_sma_dead_clamp", 18.0, p["sma_height"] - p["clamp_h"] / 2.0)

    # Wall-side SMA clamps mounted on each fine-adjust drawer.
    side_clamp_x = p["central_len"] / 2.0 + p["module_gap"] + p["wall_x_from_inner"]
    make_sma_clamp(root, -1, "10_left_wall_sma_clamp", -side_clamp_x, p["sma_height"] - p["clamp_h"] / 2.0)
    make_sma_clamp(root, 1, "11_right_wall_sma_clamp", side_clamp_x, p["sma_height"] - p["clamp_h"] / 2.0)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
            design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        make_platform(design.rootComponent)
        ui.messageBox("SMA platform v1 generated. Four rails, two center M2 holes per rail.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass

