# Author: Codex
# Description: Generate the v0.1 central rail base for the antagonistic SMA platform.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    return value / 10.0


PARAMS = {
    "base_length": 120.0,
    "base_width": 54.0,
    "base_thickness": 6.0,
    "corner_radius": 3.0,
    "rail_length": 50.0,
    "rail_width": 8.5,
    "rail_center_x": 30.0,
    "rail_center_y": 13.0,
    "rail_recess_depth": 0.35,
    "rail_hole_offsets": [-5.0, 5.0],
    "rail_hole_diameter": 2.3,
    "slider_window_length": 74.0,
    "slider_window_width": 16.0,
    "wall_slot_travel": 12.0,
    "wall_slot_width": 4.5,
    "wall_slot_y": 17.0,
    "wall_slot_x_offset": 7.0,
    "readhead_mount_x": 0.0,
    "readhead_mount_y": -23.0,
    "readhead_hole_pitch": 14.0,
    "readhead_hole_diameter": 2.4,
    "limit_hole_x": 34.0,
    "limit_hole_y": -18.0,
    "limit_hole_diameter": 3.3,
}


def add_center_rectangle(sketch, cx, cy, sx, sy):
    lines = sketch.sketchCurves.sketchLines
    x1 = mm(cx - sx / 2.0)
    x2 = mm(cx + sx / 2.0)
    y1 = mm(cy - sy / 2.0)
    y2 = mm(cy + sy / 2.0)
    p1 = adsk.core.Point3D.create(x1, y1, 0)
    p2 = adsk.core.Point3D.create(x2, y1, 0)
    p3 = adsk.core.Point3D.create(x2, y2, 0)
    p4 = adsk.core.Point3D.create(x1, y2, 0)
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p4)
    lines.addByTwoPoints(p4, p1)


def add_rounded_rectangle(sketch, cx, cy, sx, sy, radius):
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    r = mm(radius)
    x1 = mm(cx - sx / 2.0)
    x2 = mm(cx + sx / 2.0)
    y1 = mm(cy - sy / 2.0)
    y2 = mm(cy + sy / 2.0)

    lines.addByTwoPoints(adsk.core.Point3D.create(x1 + r, y1, 0), adsk.core.Point3D.create(x2 - r, y1, 0))
    lines.addByTwoPoints(adsk.core.Point3D.create(x2, y1 + r, 0), adsk.core.Point3D.create(x2, y2 - r, 0))
    lines.addByTwoPoints(adsk.core.Point3D.create(x2 - r, y2, 0), adsk.core.Point3D.create(x1 + r, y2, 0))
    lines.addByTwoPoints(adsk.core.Point3D.create(x1, y2 - r, 0), adsk.core.Point3D.create(x1, y1 + r, 0))

    arcs.addByCenterStartSweep(
        adsk.core.Point3D.create(x2 - r, y1 + r, 0),
        adsk.core.Point3D.create(x2 - r, y1, 0),
        math.pi / 2.0,
    )
    arcs.addByCenterStartSweep(
        adsk.core.Point3D.create(x2 - r, y2 - r, 0),
        adsk.core.Point3D.create(x2, y2 - r, 0),
        math.pi / 2.0,
    )
    arcs.addByCenterStartSweep(
        adsk.core.Point3D.create(x1 + r, y2 - r, 0),
        adsk.core.Point3D.create(x1 + r, y2, 0),
        math.pi / 2.0,
    )
    arcs.addByCenterStartSweep(
        adsk.core.Point3D.create(x1 + r, y1 + r, 0),
        adsk.core.Point3D.create(x1, y1 + r, 0),
        math.pi / 2.0,
    )


def add_slot(sketch, cx, cy, length, width):
    lines = sketch.sketchCurves.sketchLines
    arcs = sketch.sketchCurves.sketchArcs
    r = mm(width / 2.0)
    x1 = mm(cx - length / 2.0)
    x2 = mm(cx + length / 2.0)
    y_top = mm(cy + width / 2.0)
    y_bottom = mm(cy - width / 2.0)
    c1 = adsk.core.Point3D.create(x1, mm(cy), 0)
    c2 = adsk.core.Point3D.create(x2, mm(cy), 0)

    lines.addByTwoPoints(adsk.core.Point3D.create(x1, y_top, 0), adsk.core.Point3D.create(x2, y_top, 0))
    lines.addByTwoPoints(adsk.core.Point3D.create(x2, y_bottom, 0), adsk.core.Point3D.create(x1, y_bottom, 0))
    arcs.addByCenterStartSweep(c1, adsk.core.Point3D.create(x1, y_bottom, 0), -math.pi)
    arcs.addByCenterStartSweep(c2, adsk.core.Point3D.create(x2, y_top, 0), -math.pi)


def profile_at(sketch, x, y):
    point = adsk.core.Point3D.create(mm(x), mm(y), 0)
    for prof in sketch.profiles:
        if prof.profileLoops.count < 1:
            continue
        try:
            if prof.boundingBox.contains(point):
                return prof
        except Exception:
            pass
    return sketch.profiles.item(0)


def extrude_profile(root, profile, distance_mm, operation):
    extrudes = root.features.extrudeFeatures
    ext_input = extrudes.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return extrudes.add(ext_input)


def cut_profile(root, profile, depth_mm):
    return extrude_profile(root, profile, -depth_mm, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_profile_up(root, profile, depth_mm):
    return extrude_profile(root, profile, depth_mm, adsk.fusion.FeatureOperations.CutFeatureOperation)


def create_base(root):
    p = PARAMS
    sketches = root.sketches
    xy = root.xYConstructionPlane

    base_sketch = sketches.add(xy)
    base_sketch.name = "base outline"
    add_rounded_rectangle(base_sketch, 0, 0, p["base_length"], p["base_width"], p["corner_radius"])
    base = extrude_profile(root, base_sketch.profiles.item(0), p["base_thickness"], adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    base.bodies.item(0).name = "central rail base v0.1"

    cut_sketch = sketches.add(xy)
    cut_sketch.name = "through cutouts and holes"
    add_center_rectangle(cut_sketch, 0, 0, p["slider_window_length"], p["slider_window_width"])

    circles = cut_sketch.sketchCurves.sketchCircles
    for cx in [-p["rail_center_x"], p["rail_center_x"]]:
        for cy in [-p["rail_center_y"], p["rail_center_y"]]:
            for offset in p["rail_hole_offsets"]:
                circles.addByCenterRadius(
                    adsk.core.Point3D.create(mm(cx + offset), mm(cy), 0),
                    mm(p["rail_hole_diameter"] / 2.0),
                )

    for side in [-1.0, 1.0]:
        slot_x = side * (p["base_length"] / 2.0 - p["wall_slot_x_offset"])
        for y in [-p["wall_slot_y"], p["wall_slot_y"]]:
            add_slot(cut_sketch, slot_x, y, p["wall_slot_travel"], p["wall_slot_width"])

    for x in [
        p["readhead_mount_x"] - p["readhead_hole_pitch"] / 2.0,
        p["readhead_mount_x"] + p["readhead_hole_pitch"] / 2.0,
    ]:
        circles.addByCenterRadius(
            adsk.core.Point3D.create(mm(x), mm(p["readhead_mount_y"]), 0),
            mm(p["readhead_hole_diameter"] / 2.0),
        )

    for x in [-p["limit_hole_x"], p["limit_hole_x"]]:
        circles.addByCenterRadius(
            adsk.core.Point3D.create(mm(x), mm(p["limit_hole_y"]), 0),
            mm(p["limit_hole_diameter"] / 2.0),
        )

    for prof in cut_sketch.profiles:
        cut_profile_up(root, prof, p["base_thickness"] + 1.0)

    top_plane_input = root.constructionPlanes.createInput()
    top_plane_input.setByOffset(xy, adsk.core.ValueInput.createByReal(mm(p["base_thickness"])))
    top_plane = root.constructionPlanes.add(top_plane_input)
    top_plane.name = "top face reference"

    recess_sketch = sketches.add(top_plane)
    recess_sketch.name = "rail locating flats"
    for cx in [-p["rail_center_x"], p["rail_center_x"]]:
        for cy in [-p["rail_center_y"], p["rail_center_y"]]:
            add_center_rectangle(
                recess_sketch,
                cx,
                cy,
                p["rail_length"] + 1.0,
                p["rail_width"] + 0.4,
            )

    for prof in recess_sketch.profiles:
        cut_profile(root, prof, p["rail_recess_depth"])


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
            design = adsk.fusion.Design.cast(app.activeProduct)

        root = design.rootComponent
        create_base(root)
        ui.messageBox("central rail base v0.1 generated. Units: mm.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
