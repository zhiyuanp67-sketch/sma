# Author: Codex
# Description: Generate activity_wall_slider_v1 as an L-shaped activity-wall slider.

import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "base_l": 40.0,
    "base_w": 36.0,
    "base_t": 10.0,
    "wall_t": 20.0,
    "wall_h": 30.0,
    "foot_l": 40.0,
    "foot_w": 4.0,
    "foot_h": 3.0,
    "foot_ys": [-10.0, 10.0],
    "lock_m4_d": 4.4,
    "lock_x": 10.0,
    "bottom_relief_d": 8.0,
    "drawer_center_z": 26.0,
    "fine_m3_d": 3.4,
    "boss_x": 6.0,
    "boss_y": 8.0,
    "boss_z": 16.0,
    "boss_ys": [-5.0, 5.0],
    "center_window_y": 22.0,
    "center_window_z": 18.0,
    "outer_chamfer": 0.5,
    "small_chamfer": 0.3,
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


def extrude_profile(comp, profile, distance_mm, operation):
    ext = comp.features.extrudeFeatures
    ext_input = ext.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return ext.add(ext_input)


def xy_plane(comp, z0):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    return comp.constructionPlanes.add(plane_input)


def yz_plane(comp, x0):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(mm(x0)))
    return comp.constructionPlanes.add(plane_input)


def make_xy_block(comp, name, sx, sy, sz, z0=0.0, cx=0.0, cy=0.0, operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name + " sketch"
    add_center_rect(sketch, cx, cy, sx, sy)
    result = extrude_profile(comp, sketch.profiles.item(0), sz, operation)
    result.bodies.item(0).name = name
    return result.bodies.item(0)


def cut_xy_circle(comp, name, cx, cy, d, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    sketch.sketchCurves.sketchCircles.addByCenterRadius(point(cx, cy), mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_circle(comp, name, x0, cy, cz, d, depth):
    sketch = comp.sketches.add(yz_plane(comp, x0))
    sketch.name = name
    center = sketch.modelToSketchSpace(point(x0, cy, cz))
    sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(d / 2.0))
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_yz_rect(comp, name, x0, cy, cz, sy, sz, depth):
    sketch = comp.sketches.add(yz_plane(comp, x0))
    sketch.name = name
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
    half_l = p["base_l"] / 2.0
    half_w = p["base_w"] / 2.0
    wall_x1 = -half_l
    wall_x2 = wall_x1 + p["wall_t"]
    wall_top = p["base_t"] + p["wall_h"]
    in_wall_footprint = wall_x1 - eps <= x <= wall_x2 + eps and abs(y) <= half_w + eps
    near_base_side = abs(abs(y) - half_w) <= eps and -half_l - eps <= x <= half_l + eps and -eps <= z <= p["base_t"] + eps
    near_base_front = abs(x - half_l) <= eps and abs(y) <= half_w + eps and -eps <= z <= p["base_t"] + eps
    near_base_top = abs(z - p["base_t"]) <= eps and not in_wall_footprint
    near_wall_side = abs(abs(y) - half_w) <= eps and wall_x1 - eps <= x <= wall_x2 + eps and p["base_t"] <= z <= wall_top + eps
    near_wall_back = abs(x - wall_x1) <= eps and abs(y) <= half_w + eps and p["base_t"] <= z <= wall_top + eps
    near_wall_front = abs(x - wall_x2) <= eps and abs(y) <= half_w + eps and p["base_t"] + eps <= z <= wall_top + eps
    near_wall_top = abs(z - wall_top) <= eps
    return near_base_side or near_base_front or near_base_top or near_wall_side or near_wall_back or near_wall_front or near_wall_top


def is_small_feature_edge(midpoint):
    p = P
    x, y, z = midpoint
    eps = 0.8
    near_foot = -p["foot_h"] - eps <= z <= eps and any(abs(y - fy) <= p["foot_w"] / 2.0 + eps for fy in p["foot_ys"])
    near_lock_hole = abs(x - p["lock_x"]) <= p["lock_m4_d"] / 2.0 + eps and any(abs(y - fy) <= p["lock_m4_d"] / 2.0 + eps for fy in p["foot_ys"])
    near_boss_or_fine_hole = abs(z - p["drawer_center_z"]) <= p["center_window_z"] / 2.0 + eps and abs(y) <= p["center_window_y"] / 2.0 + eps
    return near_foot or near_lock_hole or near_boss_or_fine_hole


def add_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    return comp


def build_activity_wall_slider(comp):
    p = P
    half_l = p["base_l"] / 2.0
    half_w = p["base_w"] / 2.0
    wall_x1 = -half_l
    wall_x2 = wall_x1 + p["wall_t"]
    wall_front_x = wall_x2

    make_xy_block(comp, "L slider base 40x36x10", p["base_l"], p["base_w"], p["base_t"])
    make_xy_block(
        comp,
        "L slider rear wall 8x36x40",
        p["wall_t"],
        p["base_w"],
        p["wall_h"],
        z0=p["base_t"],
        cx=(wall_x1 + wall_x2) / 2.0,
        cy=0,
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    for y in p["foot_ys"]:
        make_xy_block(
            comp,
            "bottom guide foot",
            p["foot_l"],
            p["foot_w"],
            p["foot_h"],
            z0=-p["foot_h"],
            cx=0,
            cy=y,
            operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
        )

    # Vertical M4 locking holes aligned with activity_wall_base_v4 slots.
    for y in p["foot_ys"]:
        cut_xy_circle(comp, "M4 vertical locking hole", p["lock_x"], y, p["lock_m4_d"], p["base_t"] + 0.05, -(p["base_t"] + p["foot_h"] + 0.2))
        cut_yz_circle(
            comp,
            "bottom M4 side relief",
            p["lock_x"] - p["bottom_relief_d"] / 2.0 - 0.05,
            y,
            -p["foot_h"] / 2.0,
            p["bottom_relief_d"],
            p["bottom_relief_d"] + 0.1,
        )

    cut_yz_rect(
        comp,
        "central drawer/window opening",
        wall_x1 - 0.05,
        0,
        p["drawer_center_z"],
        p["center_window_y"],
        p["center_window_z"],
        p["wall_t"] + 0.2,
    )

    chamfer_edges(comp, p["outer_chamfer"], is_outer_edge)
    chamfer_edges(comp, p["small_chamfer"], is_small_feature_edge)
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
        comp = add_component(root, "activity_wall_slider_v1")
        build_activity_wall_slider(comp)
        ui.messageBox("activity_wall_slider_v1 generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
