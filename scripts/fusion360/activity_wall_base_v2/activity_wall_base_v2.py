# Author: Codex
# Description: Generate activity_wall_base_v2 for SMA activity wall coarse/fine adjustment base.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "module_l": 80.0,
    "module_w": 60.0,
    "base_t": 10.0,
    "step_l": 20.0,
    "step_t": 5.0,
    "m4_d": 4.4,
    "m4_x": 10.0,
    "m4_ys": [-18.0, 18.0],
    "m4_nut_af": 7.2,
    "m4_nut_depth": 3.4,
    "slot_l": 45.0,
    "slot_w": 4.4,
    "slot_x1": 32.5,
    "slot_x2": 77.5,
    "slot_ys": [-10.0, 10.0],
    "wall_x1": 72.0,
    "wall_x2": 80.0,
    "wall_h": 40.0,
    "m3_d": 3.4,
    "m3_y": 0.0,
    "m3_z": 26.0,
    "drawer_x1": 52.0,
    "drawer_x2": 72.0,
    "drawer_w": 16.0,
    "drawer_depth": 3.0,
    "outer_chamfer": 0.5,
    "slot_top_chamfer": 0.5,
    "slot_bottom_chamfer": 0.3,
    "hole_chamfer": 0.3,
}


def point(x, y, z=0.0):
    return adsk.core.Point3D.create(mm(x), mm(y), mm(z))


def add_center_rect(sketch, cx, cy, sx, sy):
    lines = sketch.sketchCurves.sketchLines
    x1 = cx - sx / 2.0
    x2 = cx + sx / 2.0
    y1 = cy - sy / 2.0
    y2 = cy + sy / 2.0
    pts = [point(x1, y1), point(x2, y1), point(x2, y2), point(x1, y2)]
    for i in range(4):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 4])


def add_rounded_slot(sketch, cx, cy, length, width):
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    radius = width / 2.0
    straight = length - width
    x1 = cx - straight / 2.0
    x2 = cx + straight / 2.0
    y1 = cy - radius
    y2 = cy + radius
    lines.addByTwoPoints(point(x1, y2), point(x2, y2))
    lines.addByTwoPoints(point(x2, y1), point(x1, y1))
    arcs.addByCenterStartSweep(point(x1, cy), point(x1, y1), -math.pi)
    arcs.addByCenterStartSweep(point(x2, cy), point(x2, y2), -math.pi)


def add_hex_xy(sketch, cx, cy, across_flats):
    lines = sketch.sketchCurves.sketchLines
    radius = across_flats / math.sqrt(3.0)
    pts = []
    for i in range(6):
        angle = math.pi / 6.0 + i * math.pi / 3.0
        pts.append(point(cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    for i in range(6):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 6])


def extrude_profile(comp, profile, distance_mm, operation):
    ext = comp.features.extrudeFeatures
    ext_input = ext.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return ext.add(ext_input)


def make_xy_block(comp, name, x1, x2, y1, y2, z1, z2, operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z1)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name + " sketch"
    add_center_rect(sketch, (x1 + x2) / 2.0, (y1 + y2) / 2.0, x2 - x1, y2 - y1)
    result = extrude_profile(comp, sketch.profiles.item(0), z2 - z1, operation)
    result.bodies.item(0).name = name
    return result.bodies.item(0)


def cut_xy_rect(comp, name, x1, x2, y1, y2, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect(sketch, (x1 + x2) / 2.0, (y1 + y2) / 2.0, x2 - x1, y2 - y1)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_circle(comp, name, cx, cy, diameter, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    sketch.sketchCurves.sketchCircles.addByCenterRadius(point(cx, cy), mm(diameter / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_hex(comp, name, cx, cy, across_flats, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_hex_xy(sketch, cx, cy, across_flats)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_slot(comp, name, cx, cy, length, width, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_rounded_slot(sketch, cx, cy, length, width)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_circle(comp, name, x0, cy, cz, diameter, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    center = sketch.modelToSketchSpace(point(x0, cy, cz))
    sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(diameter / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def edge_midpoint_mm(edge):
    try:
        ok, start_param, end_param = edge.evaluator.getParameterExtents()
        if not ok:
            return None
        ok, pt = edge.evaluator.getPointAtParameter((start_param + end_param) / 2.0)
        if not ok:
            return None
        return (pt.x * 10.0, pt.y * 10.0, pt.z * 10.0)
    except Exception:
        return None


def chamfer_matching_edges(comp, distance_mm, predicate):
    chamfers = comp.features.chamferFeatures
    for body in comp.bRepBodies:
        for edge in list(body.edges):
            midpoint = edge_midpoint_mm(edge)
            if midpoint is None or not predicate(midpoint):
                continue
            try:
                edges = adsk.core.ObjectCollection.create()
                edges.add(edge)
                chamfer_input = chamfers.createInput(edges, True)
                chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
                chamfers.add(chamfer_input)
            except Exception:
                pass


def is_external_edge(midpoint):
    p = P
    x, y, z = midpoint
    eps = 0.7
    near_y_outer = abs(abs(y) - p["module_w"] / 2.0) <= eps
    near_x_outer = abs(x - 0.0) <= eps or abs(x - p["module_l"]) <= eps
    near_z_bottom = abs(z - 0.0) <= eps
    near_z_step_top = abs(z - p["step_t"]) <= eps and -eps <= x <= p["step_l"] + eps
    near_z_base_top = abs(z - p["base_t"]) <= eps and p["step_l"] - eps <= x <= p["module_l"] + eps
    near_z_wall_top = abs(z - (p["base_t"] + p["wall_h"])) <= eps
    near_wall_face = p["wall_x1"] - eps <= x <= p["wall_x2"] + eps and p["base_t"] - eps <= z <= p["base_t"] + p["wall_h"] + eps
    wall_base_joint = p["wall_x1"] - eps <= x <= p["wall_x2"] + eps and abs(z - p["base_t"]) <= eps and abs(y) <= p["module_w"] / 2.0 + eps
    if wall_base_joint:
        return False
    return near_y_outer or near_x_outer or near_z_bottom or near_z_step_top or near_z_base_top or near_z_wall_top or near_wall_face


def is_slot_top_edge(midpoint):
    p = P
    x, y, z = midpoint
    if abs(z - p["base_t"]) > 0.7:
        return False
    return p["slot_x1"] - 1.0 <= x <= p["slot_x2"] + 1.0 and any(abs(y - sy) <= p["slot_w"] / 2.0 + 0.8 for sy in p["slot_ys"])


def is_slot_bottom_edge(midpoint):
    p = P
    x, y, z = midpoint
    if abs(z - 0.0) > 0.7:
        return False
    return p["slot_x1"] - 1.0 <= x <= p["slot_x2"] + 1.0 and any(abs(y - sy) <= p["slot_w"] / 2.0 + 0.8 for sy in p["slot_ys"])


def is_m4_hole_edge(midpoint):
    p = P
    x, y, z = midpoint
    if not (-0.7 <= z <= 0.7 or p["step_t"] - 0.7 <= z <= p["step_t"] + 0.7):
        return False
    return abs(x - p["m4_x"]) <= p["m4_d"] / 2.0 + 0.8 and any(abs(y - hy) <= p["m4_d"] / 2.0 + 0.8 for hy in p["m4_ys"])


def is_m3_hole_edge(midpoint):
    p = P
    x, y, z = midpoint
    near_wall_face = abs(x - p["wall_x1"]) <= 0.8 or abs(x - p["wall_x2"]) <= 0.8
    near_hole = abs(y - p["m3_y"]) <= p["m3_d"] / 2.0 + 0.8 and abs(z - p["m3_z"]) <= p["m3_d"] / 2.0 + 0.8
    return near_wall_face and near_hole


def delete_existing_activity_wall(root):
    for occ in list(root.occurrences):
        try:
            if occ.component.name.startswith("activity_wall_base"):
                occ.deleteMe()
        except Exception:
            pass


def add_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    return comp


def build_activity_wall_base(comp):
    p = P
    half_w = p["module_w"] / 2.0

    make_xy_block(comp, "activity wall base 80x60x10", 0, p["module_l"], -half_w, half_w, 0, p["base_t"])

    # Front 20 mm region is reduced from 10 mm to 5 mm, forming a true step.
    cut_xy_rect(comp, "front upper half removed for 5 mm step", 0, p["step_l"], -half_w - 0.1, half_w + 0.1, p["base_t"] + 0.05, -(p["base_t"] - p["step_t"] + 0.2))

    make_xy_block(
        comp,
        "rear back wall 8x60x40",
        p["wall_x1"],
        p["wall_x2"],
        -half_w,
        half_w,
        p["base_t"],
        p["base_t"] + p["wall_h"],
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    chamfer_matching_edges(comp, p["outer_chamfer"], is_external_edge)

    for y in p["m4_ys"]:
        cut_xy_circle(comp, "M4 splice through hole", p["m4_x"], y, p["m4_d"], p["step_t"] + 0.05, -(p["step_t"] + 0.2))
        cut_xy_hex(comp, "M4 bottom hex nut pocket", p["m4_x"], y, p["m4_nut_af"], -0.05, p["m4_nut_depth"] + 0.05)

    slot_cx = (p["slot_x1"] + p["slot_x2"]) / 2.0
    for y in p["slot_ys"]:
        cut_xy_slot(comp, "M3 coarse adjustment through slot", slot_cx, y, p["slot_l"], p["slot_w"], p["base_t"] + 0.05, -(p["base_t"] + 0.2))

    cut_yz_circle(comp, "M3 fine adjustment through hole", p["wall_x2"] + 0.05, p["m3_y"], p["m3_z"], p["m3_d"], -(p["wall_x2"] - p["wall_x1"] + 0.2))

    cut_xy_rect(comp, "drawer shallow reserved pocket", p["drawer_x1"], p["drawer_x2"], -p["drawer_w"] / 2.0, p["drawer_w"] / 2.0, p["base_t"] + 0.05, -(p["drawer_depth"] + 0.1))

    chamfer_matching_edges(comp, p["slot_top_chamfer"], is_slot_top_edge)
    chamfer_matching_edges(comp, p["slot_bottom_chamfer"], is_slot_bottom_edge)
    chamfer_matching_edges(comp, p["hole_chamfer"], lambda m: is_m4_hole_edge(m) or is_m3_hole_edge(m))

    return comp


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

        root = design.rootComponent
        delete_existing_activity_wall(root)
        comp = add_component(root, "activity_wall_base_v2")
        build_activity_wall_base(comp)
        ui.messageBox("activity_wall_base_v2 regenerated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
