# Author: Codex
# Description: Generate an independent moving slider shell for VR1-50-13Z upper moving rails.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    "body_l": 50.0,
    "body_w": 24.0,
    "body_t": 6.0,
    "rail_slot_l": 50.0,
    "rail_slot_w": 4.4,
    "rail_slot_depth": 0.6,
    "rail_slot_ys": [-5.0, 5.0],
    "rail_hole_d": 2.2,
    "rail_hole_xs": [-20.0, -10.0, 0.0, 10.0, 20.0],
    "rail_side_boss_l": 50.0,
    "rail_side_boss_t": 2.5,
    "rail_side_boss_h": 3.4,
    "rail_side_hole_z": -1.35,
    "hollow_l": 34.0,
    "hollow_w": 8.0,
    "hollow_depth": 4.0,
    "lock_pin_d": 2.2,
    "lock_pin_x": 0.0,
    "lock_pin_z": 0.1,
    "body_chamfer": 0.5,
    "slot_chamfer": 0.2,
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


def extrude_profile(comp, profile, distance_mm, operation):
    extrudes = comp.features.extrudeFeatures
    ext_input = extrudes.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return extrudes.add(ext_input)


def make_block(comp, name, sx, sy, sz, z0=0.0, operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " start plane"

    sketch = comp.sketches.add(plane)
    sketch.name = name + " sketch"
    add_center_rect(sketch, 0, 0, sx, sy)
    ext = extrude_profile(comp, sketch.profiles.item(0), sz, operation)
    body = ext.bodies.item(0)
    body.name = name
    return body


def cut_rect_up(comp, name, cx, cy, sx, sy, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"

    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect(sketch, cx, cy, sx, sy)
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_rect_y(comp, name, cx, cz, sx, sz, y0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xZConstructionPlane, adsk.core.ValueInput.createByReal(mm(y0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"

    sketch = comp.sketches.add(plane)
    sketch.name = name
    lines = sketch.sketchCurves.sketchLines
    x1 = cx - sx / 2.0
    x2 = cx + sx / 2.0
    z1 = cz - sz / 2.0
    z2 = cz + sz / 2.0
    pts = [
        sketch.modelToSketchSpace(point(x1, y0, z1)),
        sketch.modelToSketchSpace(point(x2, y0, z1)),
        sketch.modelToSketchSpace(point(x2, y0, z2)),
        sketch.modelToSketchSpace(point(x1, y0, z2)),
    ]
    lines.addByTwoPoints(pts[0], pts[1])
    lines.addByTwoPoints(pts[1], pts[2])
    lines.addByTwoPoints(pts[2], pts[3])
    lines.addByTwoPoints(pts[3], pts[0])
    extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_holes_from_top(comp, holes, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = "hole start plane"

    sketch = comp.sketches.add(plane)
    sketch.name = "through holes"
    circles = sketch.sketchCurves.sketchCircles
    for x, y, d in holes:
        circles.addByCenterRadius(point(x, y), mm(d / 2.0))

    for profile in sketch.profiles:
        extrude_profile(comp, profile, -depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_holes_along_y(comp, holes):
    for x, y0, z, d, depth in holes:
        plane_input = comp.constructionPlanes.createInput()
        plane_input.setByOffset(comp.xZConstructionPlane, adsk.core.ValueInput.createByReal(mm(y0)))
        plane = comp.constructionPlanes.add(plane_input)
        plane.name = "side hole start plane"

        sketch = comp.sketches.add(plane)
        sketch.name = "side M2 hole"
        center = sketch.modelToSketchSpace(point(x, y0, z))
        sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(d / 2.0))
        extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def make_rail_side_boss(comp, boss_y):
    p = P
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(-p["rail_side_boss_h"])))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = "rail side boss start plane"

    sketch = comp.sketches.add(plane)
    sketch.name = "rail side boss"
    add_center_rect(sketch, 0, boss_y, p["rail_side_boss_l"], p["rail_side_boss_t"])
    extrude_profile(comp, sketch.profiles.item(0), p["rail_side_boss_h"], adsk.fusion.FeatureOperations.JoinFeatureOperation)


def near(a, b, tol=0.02):
    return abs(a - b) <= tol


def vertex_mm(vertex):
    p = vertex.geometry
    return p.x * 10.0, p.y * 10.0, p.z * 10.0


def edge_on_same_boundary(edge, x_abs=None, y_abs=None, z_min=None, z_max=None):
    v1 = vertex_mm(edge.startVertex)
    v2 = vertex_mm(edge.endVertex)
    if z_min is not None and (v1[2] < z_min - 0.02 or v2[2] < z_min - 0.02):
        return False
    if z_max is not None and (v1[2] > z_max + 0.02 or v2[2] > z_max + 0.02):
        return False
    if x_abs is not None and near(abs(v1[0]), x_abs) and near(abs(v2[0]), x_abs):
        return True
    if y_abs is not None and near(abs(v1[1]), y_abs) and near(abs(v2[1]), y_abs):
        return True
    return False


def try_chamfer_edges(comp, body, distance_mm, edge_filter):
    try:
        edges = adsk.core.ObjectCollection.create()
        for edge in body.edges:
            if edge_filter(edge):
                edges.add(edge)
        if edges.count == 0:
            return
        chamfers = comp.features.chamferFeatures
        chamfer_input = chamfers.createInput(edges, True)
        chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
        chamfers.add(chamfer_input)
    except Exception:
        pass


def build_shell(comp):
    p = P
    body = make_block(comp, "moving slider shell body 50x24x6", p["body_l"], p["body_w"], p["body_t"])

    # Bottom locating slots for the two upper moving rails. Shell local bottom is Z=0.
    for y in p["rail_slot_ys"]:
        cut_rect_up(
            comp,
            "bottom upper-rail locating slot",
            0,
            y,
            p["rail_slot_l"],
            p["rail_slot_w"],
            0,
            p["rail_slot_depth"],
        )

    cut_rect_up(
        comp,
        "bottom internal hollow pocket",
        0,
        0,
        p["hollow_l"],
        p["hollow_w"],
        0,
        p["hollow_depth"],
    )

    rail_side_holes = []
    slot_half_w = p["rail_slot_w"] / 2.0
    boss_half_t = p["rail_side_boss_t"] / 2.0
    for y in p["rail_slot_ys"]:
        side = 1.0 if y > 0 else -1.0
        boss_y = y + side * (slot_half_w + boss_half_t)
        make_rail_side_boss(comp, boss_y)
        outer_face_y = boss_y + side * boss_half_t
        start_y = outer_face_y + side * 0.05
        cut_depth = -side * (p["rail_side_boss_t"] + 0.35)
        for x in p["rail_hole_xs"]:
            rail_side_holes.append((x, start_y, p["rail_side_hole_z"], p["rail_hole_d"], cut_depth))
    cut_holes_along_y(comp, rail_side_holes)

    cut_holes_along_y(
        comp,
        [
            (
                p["lock_pin_x"],
                p["body_w"] / 2.0 + 0.05,
                p["lock_pin_z"],
                p["lock_pin_d"],
                -(p["body_w"] + 0.1),
            )
        ],
    )

    try_chamfer_edges(
        comp,
        body,
        p["body_chamfer"],
        lambda edge: edge_on_same_boundary(edge, x_abs=p["body_l"] / 2.0, y_abs=p["body_w"] / 2.0),
    )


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
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = "moving_slider_shell_v1"
        build_shell(comp)
        ui.messageBox("moving_slider_shell_v1 generated. Drill M2 side holes manually.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
