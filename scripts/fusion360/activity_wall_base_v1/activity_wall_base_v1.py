# Author: Codex
# Description: Generate activity_wall_base_v1 for the antagonistic SMA platform.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "base_l": 60.0,
    "base_w": 36.0,
    "base_t": 10.0,
    "wall_t": 8.0,
    "wall_w": 36.0,
    "wall_h": 40.0,
    "slot_w": 4.4,
    "slot_l": 40.0,
    "slot_ys": [-10.0, 10.0],
    "slot_rear_clearance": 5.0,
    "slot_front_clearance": 15.0,
    "coarse_nut_slide_w": 7.2,
    "coarse_nut_slide_depth": 3.2,
    "drawer_l": 18.0,
    "drawer_w": 12.0,
    "drawer_h": 10.0,
    "drawer_clearance": 0.25,
    "drawer_travel": 5.0,
    "m3_clearance_d": 3.4,
    "m3_nut_af": 5.8,
    "m3_nut_depth": 2.6,
    "sma_center_z": 26.0,
    "ear_t": 5.0,
    "ear_w": 12.0,
    "ear_h": 8.0,
    "m2_d": 2.2,
    "m2_spacing": 7.0,
    "m2_nut_af": 4.2,
    "m2_nut_depth": 1.8,
    "splice_l": 20.0,
    "splice_w": 60.0,
    "splice_t": 5.0,
    "splice_m4_d": 4.4,
    "splice_m4_y": 18.0,
    "chamfer": 0.5,
    "drawer_entry_chamfer": 0.3,
}


def point(x, y, z=0):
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


def add_center_rect_yz(sketch, cy, cz, sy, sz, x0):
    lines = sketch.sketchCurves.sketchLines
    y1 = cy - sy / 2.0
    y2 = cy + sy / 2.0
    z1 = cz - sz / 2.0
    z2 = cz + sz / 2.0
    pts = [
        sketch.modelToSketchSpace(point(x0, y1, z1)),
        sketch.modelToSketchSpace(point(x0, y2, z1)),
        sketch.modelToSketchSpace(point(x0, y2, z2)),
        sketch.modelToSketchSpace(point(x0, y1, z2)),
    ]
    for i in range(4):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 4])


def add_hex_xy(sketch, cx, cy, across_flats):
    lines = sketch.sketchCurves.sketchLines
    radius = across_flats / math.sqrt(3.0)
    pts = []
    for i in range(6):
        angle = math.pi / 6.0 + i * math.pi / 3.0
        pts.append(point(cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    for i in range(6):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 6])


def add_hex_yz(sketch, cy, cz, across_flats, x0):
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


def make_xy_block(comp, name, sx, sy, sz, z0=0.0, cx=0.0, cy=0.0, operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name + " sketch"
    add_center_rect(sketch, cx, cy, sx, sy)
    result = extrude_profile(comp, sketch.profiles.item(0), sz, operation)
    result.bodies.item(0).name = name
    return result.bodies.item(0)


def cut_xy_slot(comp, name, cx, cy, length, width, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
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
    extrude_profile(comp, sketch.profiles.item(0), -depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_slot_up(comp, name, cx, cy, length, width, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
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
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_xy_circle(comp, name, cx, cy, d, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    sketch.sketchCurves.sketchCircles.addByCenterRadius(point(cx, cy), mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_rect(comp, name, x0, cy, cz, sy, sz, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect_yz(sketch, cy, cz, sy, sz, x0)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_circle(comp, name, x0, cy, cz, d, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    center = sketch.modelToSketchSpace(point(x0, cy, cz))
    sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_hex(comp, name, x0, cy, cz, af, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    plane = comp.constructionPlanes.add(plane_input)
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_hex_yz(sketch, cy, cz, af, x0)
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


def is_coarse_slot_edge(edge):
    p = P
    midpoint = edge_midpoint_mm(edge)
    if midpoint is None:
        return False
    x, y, z = midpoint
    wall_inner_x = p["base_l"] / 2.0
    slot_rear_x = wall_inner_x - p["slot_rear_clearance"]
    slot_front_x = -p["base_l"] / 2.0 + p["slot_front_clearance"]
    slot_center_x = (slot_rear_x + slot_front_x) / 2.0
    in_x = (slot_center_x - p["slot_l"] / 2.0 - 0.8) <= x <= (slot_center_x + p["slot_l"] / 2.0 + 0.8)
    if not in_x:
        return False
    max_slot_half_w = max(p["slot_w"], p["coarse_nut_slide_w"]) / 2.0 + 0.8
    in_y = any(abs(y - slot_y) <= max_slot_half_w for slot_y in p["slot_ys"])
    if not in_y:
        return False
    near_top_slot = -0.3 <= z <= p["base_t"] + 0.3
    near_bottom_nut_slot = -0.3 <= z <= p["coarse_nut_slide_depth"] + 0.5
    return near_top_slot or near_bottom_nut_slot


def is_wall_base_joint_edge(edge):
    p = P
    midpoint = edge_midpoint_mm(edge)
    if midpoint is None:
        return False
    x, y, z = midpoint
    wall_inner_x = p["base_l"] / 2.0
    wall_rear_x = p["base_l"] / 2.0 + p["wall_t"]
    near_wall_x = (wall_inner_x - 0.8) <= x <= (wall_rear_x + 0.8)
    near_wall_y = abs(y) <= (p["wall_w"] / 2.0 + 0.8)
    near_base_top = (p["base_t"] - 0.8) <= z <= (p["base_t"] + 0.8)
    return near_wall_x and near_wall_y and near_base_top


def skip_activity_wall_chamfer_edge(edge):
    return is_coarse_slot_edge(edge) or is_wall_base_joint_edge(edge)


def try_chamfer_body(comp, body, distance_mm, skip_edge_fn=None):
    chamfers = comp.features.chamferFeatures
    try:
        edges = adsk.core.ObjectCollection.create()
        for edge in body.edges:
            if skip_edge_fn and skip_edge_fn(edge):
                continue
            edges.add(edge)
        if edges.count == 0:
            return
        chamfer_input = chamfers.createInput(edges, True)
        chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
        chamfers.add(chamfer_input)
    except Exception:
        # Fusion can reject a mixed edge set after slots/cavities are cut.
        # Fall back to edge-by-edge chamfers so the main visible corners still soften.
        for edge in body.edges:
            try:
                if skip_edge_fn and skip_edge_fn(edge):
                    continue
                one_edge = adsk.core.ObjectCollection.create()
                one_edge.add(edge)
                chamfer_input = chamfers.createInput(one_edge, True)
                chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
                chamfers.add(chamfer_input)
            except Exception:
                pass


def try_chamfer_all_bodies(comp, distance_mm, skip_edge_fn=None):
    for body in comp.bRepBodies:
        try_chamfer_body(comp, body, distance_mm, skip_edge_fn)


def add_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    return comp


def build_drawer_component(root):
    p = P
    comp = add_component(root, "activity_wall_drawer_m3_nut_carrier")
    body = make_xy_block(comp, "drawer 18x12x10", p["drawer_l"], p["drawer_w"], p["drawer_h"])

    # M3 nut slot is centered in the drawer and runs through X enough to seat a hex nut.
    cut_yz_hex(
        comp,
        "M3 hex nut slot",
        -p["m3_nut_depth"] / 2.0,
        0,
        p["drawer_h"] / 2.0,
        p["m3_nut_af"],
        p["m3_nut_depth"] + 0.2,
    )
    try_chamfer_body(comp, body, p["drawer_entry_chamfer"])
    return comp


def build_activity_wall_base(comp):
    p = P
    base = make_xy_block(comp, "activity wall base 60x36x10", p["base_l"], p["base_w"], p["base_t"])

    # Front splice tongue matches the 20 mm central-base joining step.
    splice_cx = -p["base_l"] / 2.0 - p["splice_l"] / 2.0
    make_xy_block(
        comp,
        "front central-module splice tongue 20x60x5",
        p["splice_l"],
        p["splice_w"],
        p["splice_t"],
        z0=0,
        cx=splice_cx,
        cy=0,
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    for y in [-p["splice_m4_y"], p["splice_m4_y"]]:
        cut_xy_circle(
            comp,
            "M4 central splice clearance hole",
            splice_cx,
            y,
            p["splice_m4_d"],
            p["splice_t"] + 0.05,
            -(p["splice_t"] + 0.2),
        )

    wall_center_x = p["base_l"] / 2.0 + p["wall_t"] / 2.0
    make_xy_block(
        comp,
        "rear activity wall 8x36x40",
        p["wall_t"],
        p["wall_w"],
        p["wall_h"],
        z0=p["base_t"],
        cx=wall_center_x,
        cy=0,
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    wall_inner_x = p["base_l"] / 2.0
    slot_rear_x = wall_inner_x - p["slot_rear_clearance"]
    slot_front_x = -p["base_l"] / 2.0 + p["slot_front_clearance"]
    slot_center_x = (slot_rear_x + slot_front_x) / 2.0
    # This is 40 mm with the wall placed behind the 60 mm base.
    # Chamfer the formed solid before cutting the coarse-adjustment slots.
    # This keeps the long slot walls sharp while softening the outside shape.
    try_chamfer_all_bodies(comp, p["chamfer"], skip_activity_wall_chamfer_edge)

    for y in p["slot_ys"]:
        cut_xy_slot(comp, "M3 coarse adjustment slot", slot_center_x, y, p["slot_l"], p["slot_w"], p["base_t"], p["base_t"] + 0.5)
        cut_xy_slot_up(
            comp,
            "bottom M3 hex nut sliding clearance",
            slot_center_x,
            y,
            p["slot_l"],
            p["coarse_nut_slide_w"],
            -0.05,
            p["coarse_nut_slide_depth"] + 0.05,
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
        base_comp = add_component(root, "activity_wall_base_v1")
        build_activity_wall_base(base_comp)
        ui.messageBox("activity_wall_base_v1 generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
