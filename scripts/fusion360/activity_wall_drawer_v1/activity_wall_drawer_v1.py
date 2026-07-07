# Author: Codex
# Description: Generate activity_wall_drawer_v1 for the L-shaped activity-wall slider.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "slider_wall_back_x": -20.0,
    "slider_wall_front_x": 0.0,
    "center_z": 26.0,
    "tongue_l": 28.0,
    "tongue_y": 20.0,
    "tongue_z": 16.0,
    "keeper_t": 4.0,
    "keeper_y": 28.0,
    "keeper_z": 24.0,
    "m3_d": 3.4,
    "m3_nut_af": 5.8,
    "m3_nut_depth": 3.0,
    "m3_nut_x": -15.0,
    "coin_slot_y": 7.4,
    "coin_slot_x": 4.2,
    "outer_chamfer": 0.4,
    "small_chamfer": 0.25,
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


def add_center_rect_yz(sketch, x0, cy, cz, sy, sz):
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


def cut_xy_rect(comp, name, cx, cy, sx, sy, z0, depth):
    sketch = comp.sketches.add(xy_plane(comp, z0))
    sketch.name = name
    add_center_rect(sketch, cx, cy, sx, sy)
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
    tongue_x1 = p["slider_wall_back_x"]
    tongue_x2 = tongue_x1 + p["tongue_l"]
    keeper_x1 = p["slider_wall_back_x"] - p["keeper_t"]
    keeper_x2 = p["slider_wall_back_x"]
    z1 = p["center_z"] - p["keeper_z"] / 2.0
    z2 = p["center_z"] + p["keeper_z"] / 2.0
    in_x = keeper_x1 - eps <= x <= tongue_x2 + eps
    in_y = abs(y) <= p["keeper_y"] / 2.0 + eps
    in_z = z1 - eps <= z <= z2 + eps
    return in_x and in_y and in_z or (keeper_x1 - eps <= x <= keeper_x2 + eps)


def is_hole_edge(midpoint):
    return False


def add_component(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = name
    return comp


def build_activity_wall_drawer(comp):
    p = P
    tongue_x1 = p["slider_wall_back_x"]
    tongue_x2 = tongue_x1 + p["tongue_l"]
    tongue_cx = (tongue_x1 + tongue_x2) / 2.0
    tongue_z0 = p["center_z"] - p["tongue_z"] / 2.0

    make_xy_block(
        comp,
        "drawer tongue through L-slider window",
        p["tongue_l"],
        p["tongue_y"],
        p["tongue_z"],
        z0=tongue_z0,
        cx=tongue_cx,
        cy=0,
    )

    make_xy_block(
        comp,
        "rear keeper plate behind L-slider",
        p["keeper_t"],
        p["keeper_y"],
        p["keeper_z"],
        z0=p["center_z"] - p["keeper_z"] / 2.0,
        cx=p["slider_wall_back_x"] - p["keeper_t"] / 2.0,
        cy=0,
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    # M3 fine-adjust screw/nut axis through the drawer.
    cut_yz_circle(
        comp,
        "M3 fine screw clearance hole",
        p["slider_wall_back_x"] - p["keeper_t"] - 0.05,
        0,
        p["center_z"],
        p["m3_d"],
        p["tongue_l"] + p["keeper_t"] + 0.2,
    )
    # Coin-style M3 nut loading pocket in the middle of the drawer tongue.
    nut_x0 = p["m3_nut_x"] - p["m3_nut_depth"] / 2.0
    cut_yz_hex(
        comp,
        "middle M3 hex nut anti-rotation pocket",
        nut_x0,
        0,
        p["center_z"],
        p["m3_nut_af"],
        p["m3_nut_depth"],
    )
    tongue_top_z = p["center_z"] + p["tongue_z"] / 2.0
    coin_slot_bottom_z = p["center_z"] - p["m3_nut_af"] / 2.0 - 0.4
    cut_xy_rect(
        comp,
        "top coin slot for M3 hex nut",
        p["m3_nut_x"],
        0,
        p["coin_slot_x"],
        p["coin_slot_y"],
        tongue_top_z + 0.05,
        -(tongue_top_z - coin_slot_bottom_z + 0.1),
    )

    chamfer_edges(comp, p["outer_chamfer"], is_outer_edge)
    chamfer_edges(comp, p["small_chamfer"], is_hole_edge)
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
        comp = add_component(root, "activity_wall_drawer_v1")
        build_activity_wall_drawer(comp)
        ui.messageBox("activity_wall_drawer_v1 generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
