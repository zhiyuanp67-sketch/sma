# Author: Codex
# Description: Generate activity_wall_base_v3, activity wall base with top mating pocket.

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
    "pocket_l": 20.4,
    "pocket_w": 60.4,
    "pocket_h": 5.3,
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
    eps = 0.75
    half_w = p["w"] / 2.0
    near_side = abs(abs(y) - half_w) <= eps
    near_front_or_back = abs(x) <= eps or abs(x - p["l"]) <= eps
    near_bottom = abs(z) <= eps
    near_top = abs(z - p["t"]) <= eps
    pocket_floor_z = p["t"] - p["pocket_h"]
    near_pocket_floor = abs(z - pocket_floor_z) <= eps and -eps <= x <= p["pocket_l"] + eps
    near_pocket_back = abs(x - p["pocket_l"]) <= eps and pocket_floor_z - eps <= z <= p["t"] + eps
    return near_side or near_front_or_back or near_bottom or near_top or near_pocket_floor or near_pocket_back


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
    pocket_floor_z = p["t"] - p["pocket_h"]
    near_z = abs(z - pocket_floor_z) <= 0.75 or abs(z - 0.0) <= 0.75
    near_xy = abs(x - p["m4_x"]) <= p["m4_d"] / 2.0 + 0.9 and any(abs(y - hy) <= p["m4_d"] / 2.0 + 0.9 for hy in p["m4_ys"])
    return near_z and near_xy


def is_nut_rail_or_window_edge(midpoint):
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


def build_activity_wall_base_v3(comp):
    p = P
    half_w = p["w"] / 2.0

    make_xy_block(comp, "activity wall base 120x60x10", 0, p["l"], -half_w, half_w, 0, p["t"])

    # Top female pocket for the central-module joining boss.
    cut_xy_rect(
        comp,
        "top central-module female pocket",
        0,
        p["pocket_l"],
        -p["pocket_w"] / 2.0,
        p["pocket_w"] / 2.0,
        p["t"] + 0.05,
        -(p["pocket_h"] + 0.1),
    )

    for y in p["m4_ys"]:
        cut_xy_circle(comp, "M4 splice through hole", p["m4_x"], y, p["m4_d"], p["t"] + 0.05, -(p["t"] + 0.2))
        cut_xy_hex(comp, "M4 bottom hex nut pocket", p["m4_x"], y, p["m4_nut_af"], -0.05, p["m4_nut_depth"] + 0.05)

    slot_cx = (p["slot_x1"] + p["slot_x2"]) / 2.0
    slot_l = p["slot_x2"] - p["slot_x1"]
    rail_x1 = slot_cx - p["nut_rail_l"] / 2.0
    rail_x2 = slot_cx + p["nut_rail_l"] / 2.0
    for y in p["slot_ys"]:
        cut_xy_slot(comp, "M3 coarse through slot", slot_cx, y, slot_l, p["slot_w"], p["t"] + 0.05, -(p["t"] + 0.2))
        cut_xy_slot(comp, "bottom M3 hex nut rail", slot_cx, y, p["nut_rail_l"], p["nut_rail_w"], -0.05, p["nut_rail_h"] + 0.1)
        cut_xy_rect(
            comp,
            "bottom M3 nut installation window",
            slot_cx - p["nut_window_l"] / 2.0,
            slot_cx + p["nut_window_l"] / 2.0,
            y - p["nut_window_w"] / 2.0,
            y + p["nut_window_w"] / 2.0,
            -0.05,
            p["nut_rail_h"] + 0.1,
        )
        make_xy_block(
            comp,
            "M3 nut rail end stop front",
            rail_x1,
            rail_x1 + p["nut_stop_t"],
            y - p["nut_rail_w"] / 2.0,
            y + p["nut_rail_w"] / 2.0,
            0,
            p["nut_stop_h"],
            operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
        )
        make_xy_block(
            comp,
            "M3 nut rail end stop rear",
            rail_x2 - p["nut_stop_t"],
            rail_x2,
            y - p["nut_rail_w"] / 2.0,
            y + p["nut_rail_w"] / 2.0,
            0,
            p["nut_stop_h"],
            operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
        )

    chamfer_edges(comp, p["outer_chamfer"], is_outer_edge)
    chamfer_edges(comp, p["slot_top_chamfer"], is_slot_top_edge)
    chamfer_edges(comp, p["slot_bottom_chamfer"], is_slot_bottom_edge)
    chamfer_edges(comp, p["slot_bottom_chamfer"], lambda m: is_m4_entry_edge(m) or is_nut_rail_or_window_edge(m))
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
        comp = add_component(root, "activity_wall_base_v3")
        build_activity_wall_base_v3(comp)
        ui.messageBox("activity_wall_base_v3 generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
