# Author: Codex
# Description: Generate activity_wall_base_v4, activity wall base only.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "l": 120.0,
    "w": 60.0,
    "t": 10.0,
    "splice_l": 20.0,
    "splice_lower_cut_h": 5.0,
    "m4_d": 4.4,
    "m4_x": 10.0,
    "m4_ys": [-18.0, 18.0],
    "m4_nut_af": 7.2,
    "m4_nut_depth": 3.4,
    "slot_x1": 15.0,
    "slot_x2": 115.0,
    "slot_w": 4.4,
    "slot_ys": [-10.0, 10.0],
    "nut_rail_l": 105.0,
    "nut_rail_w": 6.0,
    "nut_rail_h": 3.0,
    "nut_window_l": 10.0,
    "nut_window_w": 8.0,
    "nut_stop_t": 2.0,
    "nut_stop_h": 1.0,
    "back_wall_x1": 110.0,
    "back_wall_x2": 120.0,
    "back_wall_h": 40.0,
    "m3_d": 3.4,
    "m3_y": 0.0,
    "m3_z": 26.0,
    "m3_nut_af": 5.8,
    "m3_nut_depth": 3.0,
    "outer_chamfer": 1.0,
    "slot_top_chamfer": 0.5,
    "slot_bottom_chamfer": 0.3,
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


def add_hex_yz(sketch, x0, cy, cz, across_flats):
    lines = sketch.sketchCurves.sketchLines
    radius = across_flats / math.sqrt(3.0)
    pts = []
    for i in range(6):
        angle = math.pi / 6.0 + i * math.pi / 3.0
        y = cy + radius * math.cos(angle)
        z = cz + radius * math.sin(angle)
        pts.append(sketch.modelToSketchSpace(point(x0, y, z)))
    for i in range(6):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 6])


def extrude_profile(comp, profile, distance_mm, operation):
    ext = comp.features.extrudeFeatures
    ext_input = ext.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return ext.add(ext_input)


def xy_plane(comp, z0):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    return comp.constructionPlanes.add(plane_input)


def make_xy_block(comp, name, x1, x2, y1, y2, z1, z2, operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    sketch = comp.sketches.add(xy_plane(comp, z1))
    sketch.name = name + " sketch"
    add_center_rect(sketch, (x1 + x2) / 2.0, (y1 + y2) / 2.0, x2 - x1, y2 - y1)
    result = extrude_profile(comp, sketch.profiles.item(0), z2 - z1, operation)
    result.bodies.item(0).name = name
    return result.bodies.item(0)


def cut_xy_rect(comp, name, x1, x2, y1, y2, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    add_center_rect(sketch, (x1 + x2) / 2.0, (y1 + y2) / 2.0, x2 - x1, y2 - y1)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_circle(comp, name, cx, cy, d, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    sketch.sketchCurves.sketchCircles.addByCenterRadius(point(cx, cy), mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_hex(comp, name, cx, cy, af, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    add_hex_xy(sketch, cx, cy, af)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_slot(comp, name, cx, cy, length, width, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    add_rounded_slot(sketch, cx, cy, length, width)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def yz_plane(comp, x0):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    return comp.constructionPlanes.add(plane_input)


def cut_yz_circle(comp, name, x0, cy, cz, d, depth):
    sketch = comp.sketches.add(yz_plane(comp, x0))
    sketch.name = name
    center = sketch.modelToSketchSpace(point(x0, cy, cz))
    sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_hex(comp, name, x0, cy, cz, af, depth):
    sketch = comp.sketches.add(yz_plane(comp, x0))
    sketch.name = name
    add_hex_yz(sketch, x0, cy, cz, af)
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


def chamfer_edges(comp, distance_mm, predicate):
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


def is_outer_edge(midpoint):
    p = P
    x, y, z = midpoint
    eps = 1.05
    half_w = p["w"] / 2.0
    near_side = abs(abs(y) - half_w) <= eps
    near_front_or_back = abs(x) <= eps or abs(x - p["l"]) <= eps
    near_bottom = abs(z) <= eps and x >= p["splice_l"] - eps
    in_back_wall_footprint = p["back_wall_x1"] - eps <= x <= p["back_wall_x2"] + eps and abs(y) <= half_w + eps
    near_top = abs(z - p["t"]) <= eps and not in_back_wall_footprint
    near_back_wall_top = abs(z - (p["t"] + p["back_wall_h"])) <= eps
    near_back_wall_front = abs(x - p["back_wall_x1"]) <= eps and p["t"] + eps <= z <= p["t"] + p["back_wall_h"] + eps
    near_splice_bottom = abs(z - p["splice_lower_cut_h"]) <= eps and -eps <= x <= p["splice_l"] + eps
    near_splice_cut_face = abs(x - p["splice_l"]) <= eps and -eps <= z <= p["splice_lower_cut_h"] + eps
    return near_side or near_front_or_back or near_bottom or near_top or near_back_wall_top or near_back_wall_front or near_splice_bottom or near_splice_cut_face


def is_back_wall_outer_edge(midpoint):
    p = P
    x, y, z = midpoint
    eps = 1.2
    half_w = p["w"] / 2.0
    wall_z1 = p["t"]
    wall_z2 = p["t"] + p["back_wall_h"]
    in_wall_z = wall_z1 + eps <= z <= wall_z2 + eps
    side_edges = abs(abs(y) - half_w) <= eps and p["back_wall_x1"] - eps <= x <= p["back_wall_x2"] + eps and in_wall_z
    rear_edges = abs(x - p["back_wall_x2"]) <= eps and abs(y) <= half_w + eps and wall_z1 - eps <= z <= wall_z2 + eps
    front_edges = abs(x - p["back_wall_x1"]) <= eps and abs(y) <= half_w + eps and wall_z1 + eps <= z <= wall_z2 + eps
    top_edges = abs(z - wall_z2) <= eps and p["back_wall_x1"] - eps <= x <= p["back_wall_x2"] + eps and abs(y) <= half_w + eps
    return side_edges or rear_edges or front_edges or top_edges


def is_slot_top_edge(midpoint):
    p = P
    x, y, z = midpoint
    return (
        abs(z - p["t"]) <= 0.75
        and p["slot_x1"] - 1.0 <= x <= p["slot_x2"] + 1.0
        and any(abs(y - sy) <= p["slot_w"] / 2.0 + 0.9 for sy in p["slot_ys"])
    )


def is_slot_bottom_edge(midpoint):
    p = P
    x, y, z = midpoint
    return (
        -0.75 <= z <= 0.75
        and p["slot_x1"] - 1.0 <= x <= p["slot_x2"] + 1.0
        and any(abs(y - sy) <= p["slot_w"] / 2.0 + 0.9 for sy in p["slot_ys"])
    )


def is_m4_entry_edge(midpoint):
    p = P
    x, y, z = midpoint
    near_z = abs(z - p["splice_lower_cut_h"]) <= 0.75 or abs(z - p["t"]) <= 0.75
    near_xy = abs(x - p["m4_x"]) <= p["m4_d"] / 2.0 + 0.9 and any(abs(y - hy) <= p["m4_d"] / 2.0 + 0.9 for hy in p["m4_ys"])
    return near_z and near_xy


def is_nut_rail_entry_edge(midpoint):
    p = P
    x, y, z = midpoint
    slot_cx = (p["slot_x1"] + p["slot_x2"]) / 2.0
    rail_x1 = slot_cx - p["nut_rail_l"] / 2.0
    rail_x2 = slot_cx + p["nut_rail_l"] / 2.0
    return (
        -0.75 <= z <= p["nut_rail_h"] + 0.75
        and rail_x1 - 1.0 <= x <= rail_x2 + 1.0
        and any(abs(y - sy) <= p["nut_window_w"] / 2.0 + 0.9 for sy in p["slot_ys"])
    )


def is_m3_entry_edge(midpoint):
    p = P
    x, y, z = midpoint
    near_wall_face = abs(x - p["back_wall_x1"]) <= 0.8
    near_hole = abs(y - p["m3_y"]) <= p["m3_d"] / 2.0 + 0.9 and abs(z - p["m3_z"]) <= p["m3_d"] / 2.0 + 0.9
    return near_wall_face and near_hole


def add_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    return comp


def build_activity_wall_base_v4(comp):
    p = P
    half_w = p["w"] / 2.0

    make_xy_block(comp, "activity wall base 120x60x10", 0, p["l"], -half_w, half_w, 0, p["t"])

    make_xy_block(
        comp,
        "rear back wall 10x60x40",
        p["back_wall_x1"],
        p["back_wall_x2"],
        -half_w,
        half_w,
        p["t"],
        p["t"] + p["back_wall_h"],
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    # True upper splice step: remove the lower 5 mm from X=0..20.
    cut_xy_rect(
        comp,
        "remove lower splice material",
        0,
        p["splice_l"],
        -half_w - 0.1,
        half_w + 0.1,
        -0.05,
        p["splice_lower_cut_h"] + 0.1,
    )

    for y in p["m4_ys"]:
        cut_xy_circle(comp, "M4 splice through hole", p["m4_x"], y, p["m4_d"], p["t"] + 0.05, -(p["t"] - p["splice_lower_cut_h"] + 0.2))

    slot_cx = (p["slot_x1"] + p["slot_x2"]) / 2.0
    slot_l = p["slot_x2"] - p["slot_x1"]
    rail_x1 = slot_cx - p["nut_rail_l"] / 2.0
    rail_x2 = slot_cx + p["nut_rail_l"] / 2.0
    for y in p["slot_ys"]:
        cut_xy_slot(comp, "M3 coarse through slot", slot_cx, y, slot_l, p["slot_w"], p["t"] + 0.05, -(p["t"] + 0.2))
        cut_xy_slot(comp, "bottom M3 hex nut rail", slot_cx, y, p["nut_rail_l"], p["nut_rail_w"], -0.05, p["nut_rail_h"] + 0.1)

    cut_yz_circle(
        comp,
        "M3 rear back wall through hole",
        p["back_wall_x2"] + 0.05,
        p["m3_y"],
        p["m3_z"],
        p["m3_d"],
        -(p["back_wall_x2"] - p["back_wall_x1"] + 0.2),
    )
    chamfer_edges(comp, p["outer_chamfer"], is_outer_edge)
    chamfer_edges(comp, p["outer_chamfer"], is_back_wall_outer_edge)
    chamfer_edges(comp, p["slot_top_chamfer"], is_slot_top_edge)
    chamfer_edges(comp, p["slot_bottom_chamfer"], is_slot_bottom_edge)
    chamfer_edges(comp, p["slot_bottom_chamfer"], lambda m: is_m4_entry_edge(m) or is_nut_rail_entry_edge(m) or is_m3_entry_edge(m))

    # Cut the rear hex pocket last so no chamfer is applied to its six edges.
    cut_yz_hex(
        comp,
        "M3 rear back wall hex nut pocket",
        p["back_wall_x2"] + 0.05,
        p["m3_y"],
        p["m3_z"],
        p["m3_nut_af"],
        -p["m3_nut_depth"],
    )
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
        comp = add_component(root, "activity_wall_base_v4")
        build_activity_wall_base_v4(comp)
        ui.messageBox("activity_wall_base_v4 generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
