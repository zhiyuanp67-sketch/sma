# Author: Codex
# Description: SMA antagonistic platform with fixed MSR5000 read-head mount.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
    # Central base
    "base_l": 160.0,
    "base_w": 60.0,
    "base_t": 10.0,
    "rail_platform_l": 120.0,
    "rail_platform_w": 36.0,
    "rail_platform_t": 8.0,
    "rail_slot_l": 52.0,
    "rail_slot_w": 4.2,
    "rail_slot_depth": 0.6,
    "rail_slot_ys": [-5.0, 5.0],
    "rail_boss_l": 52.0,
    "rail_boss_t": 2.5,
    "rail_boss_h": 3.0,
    "m4_d": 4.4,
    "m4_xs": [-70.0, 70.0],
    "m4_ys": [-18.0, 18.0],
    "m4_nut_af": 7.2,
    "m4_nut_depth": 3.4,
    # Moving slider reference body
    "slider_l": 50.0,
    "slider_w": 24.0,
    "slider_t": 6.0,
    "slider_z0": 24.0,
    # Magnetic strip reference on moving slider front side
    "mag_strip_l": 52.0,
    "mag_strip_t": 0.8,
    "mag_strip_h": 6.0,
    "mag_strip_center_z": 26.0,
    # MSR5000 read head from supplied manual figure
    "reader_l": 41.0,
    "reader_h": 25.0,
    "reader_t": 10.0,
    "reader_hole_pitch": 35.0,
    "reader_hole_d": 3.4,
    "reader_hole_z_from_top": 4.0,
    "reader_center_x": 0.0,
    "reader_center_z": 26.0,
    # Keep the sensing face close to the magnetic strip. Manual safe range H=0.1-1.0 mm.
    "reader_air_gap": 0.8,
    # Fixed mount printed on central base
    "reader_mount_plate_l": 50.0,
    "reader_mount_plate_t": 4.0,
    "reader_mount_plate_h": 32.0,
    "reader_mount_foot_l": 56.0,
    "reader_mount_foot_w": 14.0,
    "reader_mount_foot_h": 5.0,
    "reader_mount_rib_t": 4.0,
    "reader_mount_rib_w": 10.0,
    "reader_mount_rib_h": 22.0,
    # Chamfers
    "base_chamfer": 1.0,
    "platform_chamfer": 0.5,
    "small_chamfer": 0.3,
}


def point(x, y, z=0.0):
    return adsk.core.Point3D.create(mm(x), mm(y), mm(z))


def add_center_rect(sketch, cx, cy, sx, sy):
    lines = sketch.sketchCurves.sketchLines
    x1, x2 = cx - sx / 2.0, cx + sx / 2.0
    y1, y2 = cy - sy / 2.0, cy + sy / 2.0
    p1, p2, p3, p4 = point(x1, y1), point(x2, y1), point(x2, y2), point(x1, y2)
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p4)
    lines.addByTwoPoints(p4, p1)


def add_hex(sketch, cx, cy, across_flats):
    lines = sketch.sketchCurves.sketchLines
    radius = across_flats / math.sqrt(3.0)
    pts = []
    for i in range(6):
        angle = math.pi / 6.0 + i * math.pi / 3.0
        pts.append(point(cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    for i in range(6):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 6])


def extrude_profile(comp, profile, distance_mm, operation):
    extrudes = comp.features.extrudeFeatures
    ext_input = extrudes.createInput(profile, operation)
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(mm(distance_mm)))
    return extrudes.add(ext_input)


def make_block(comp, name, sx, sy, sz, cx=0.0, cy=0.0, z0=0.0,
               operation=adsk.fusion.FeatureOperations.NewBodyFeatureOperation):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " start plane"
    sketch = comp.sketches.add(plane)
    sketch.name = name + " sketch"
    add_center_rect(sketch, cx, cy, sx, sy)
    ext = extrude_profile(comp, sketch.profiles.item(0), sz, operation)
    body = ext.bodies.item(0)
    body.name = name
    return body


def cut_rect_from_top(comp, name, cx, cy, sx, sy, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"
    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect(sketch, cx, cy, sx, sy)
    extrude_profile(comp, sketch.profiles.item(0), -depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_circles_from_top(comp, name, holes, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"
    sketch = comp.sketches.add(plane)
    sketch.name = name
    for x, y, d in holes:
        sketch.sketchCurves.sketchCircles.addByCenterRadius(point(x, y), mm(d / 2.0))
    for prof in sketch.profiles:
        extrude_profile(comp, prof, -depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_hex_from_bottom(comp, pockets):
    for x, y, af, depth in pockets:
        sketch = comp.sketches.add(comp.xYConstructionPlane)
        sketch.name = "M4 hex nut pocket from bottom"
        add_hex(sketch, x, y, af)
        extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_circles_along_y(comp, name, holes):
    for x, y0, z, d, depth in holes:
        plane_input = comp.constructionPlanes.createInput()
        plane_input.setByOffset(comp.xZConstructionPlane, adsk.core.ValueInput.createByReal(mm(y0)))
        plane = comp.constructionPlanes.add(plane_input)
        plane.name = name + " plane"
        sketch = comp.sketches.add(plane)
        sketch.name = name
        center = sketch.modelToSketchSpace(point(x, y0, z))
        sketch.sketchCurves.sketchCircles.addByCenterRadius(center, mm(d / 2.0))
        extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def near(a, b, tol=0.03):
    return abs(a - b) <= tol


def vertex_mm(vertex):
    p = vertex.geometry
    return p.x * 10.0, p.y * 10.0, p.z * 10.0


def try_chamfer(comp, body, distance_mm, edge_filter):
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
        # Some generated/overlapping edges may fail; keep the model usable.
        pass


def edge_on_box_outer(edge, sx, sy, z0, sz, cx=0.0, cy=0.0):
    a = vertex_mm(edge.startVertex)
    b = vertex_mm(edge.endVertex)
    x1, x2 = cx - sx / 2.0, cx + sx / 2.0
    y1, y2 = cy - sy / 2.0, cy + sy / 2.0
    z1, z2 = z0, z0 + sz
    on_x = (near(a[0], x1) and near(b[0], x1)) or (near(a[0], x2) and near(b[0], x2))
    on_y = (near(a[1], y1) and near(b[1], y1)) or (near(a[1], y2) and near(b[1], y2))
    on_z = (near(a[2], z1) and near(b[2], z1)) or (near(a[2], z2) and near(b[2], z2))
    return (on_x and (on_y or on_z)) or (on_y and on_z)


def build_central_base(comp):
    p = P
    base = make_block(comp, "central_base 160x60x10", p["base_l"], p["base_w"], p["base_t"])
    platform = make_block(
        comp,
        "rail platform 120x36x8",
        p["rail_platform_l"],
        p["rail_platform_w"],
        p["rail_platform_t"],
        z0=p["base_t"],
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    # Low locating slots for the two fixed inner rails.
    for y in p["rail_slot_ys"]:
        cut_rect_from_top(
            comp,
            "vertical fixed rail locating slot",
            0,
            y,
            p["rail_slot_l"],
            p["rail_slot_w"],
            p["base_t"] + p["rail_platform_t"],
            p["rail_slot_depth"],
        )

    # Low outer-side bosses. They stay below the upper moving rail area.
    z0 = p["base_t"] + p["rail_platform_t"]
    for y in p["rail_slot_ys"]:
        sign = 1 if y > 0 else -1
        boss_y = y + sign * (p["rail_slot_w"] / 2.0 + p["rail_boss_t"] / 2.0)
        make_block(
            comp,
            "low side clamp boss for fixed rail",
            p["rail_boss_l"],
            p["rail_boss_t"],
            p["rail_boss_h"],
            cy=boss_y,
            z0=z0,
            operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
        )

    # M4 splice holes and bottom nut pockets.
    holes = [(x, y, p["m4_d"]) for x in p["m4_xs"] for y in p["m4_ys"]]
    cut_circles_from_top(comp, "M4 splice holes", holes, p["base_t"], p["base_t"] + 1.0)
    pockets = [(x, y, p["m4_nut_af"], p["m4_nut_depth"]) for x in p["m4_xs"] for y in p["m4_ys"]]
    cut_hex_from_bottom(comp, pockets)

    try_chamfer(comp, base, p["base_chamfer"], lambda e: edge_on_box_outer(e, p["base_l"], p["base_w"], 0, p["base_t"]))
    try_chamfer(comp, platform, p["platform_chamfer"], lambda e: edge_on_box_outer(e, p["rail_platform_l"], p["rail_platform_w"], p["base_t"], p["rail_platform_t"]))


def build_slider_reference(comp):
    p = P
    slider = make_block(
        comp,
        "moving_slider_shell reference 50x24x6",
        p["slider_l"],
        p["slider_w"],
        p["slider_t"],
        z0=p["slider_z0"],
    )
    # Magnetic strip reference body: attached on the front/negative-Y side of the moving slider.
    strip_z0 = p["mag_strip_center_z"] - p["mag_strip_h"] / 2.0
    strip_y = -p["slider_w"] / 2.0 - p["mag_strip_t"] / 2.0
    strip = make_block(
        comp,
        "magnetic strip reference on slider",
        p["mag_strip_l"],
        p["mag_strip_t"],
        p["mag_strip_h"],
        cy=strip_y,
        z0=strip_z0,
    )
    try_chamfer(comp, slider, 0.4, lambda e: edge_on_box_outer(e, p["slider_l"], p["slider_w"], p["slider_z0"], p["slider_t"]))
    try_chamfer(comp, strip, 0.15, lambda e: edge_on_box_outer(e, p["mag_strip_l"], p["mag_strip_t"], strip_z0, p["mag_strip_h"], cy=strip_y))


def build_msr5000_mount(comp):
    p = P
    # Reader sensing face is close to the moving slider magnetic strip.
    mag_front_y = -p["slider_w"] / 2.0 - p["mag_strip_t"]
    reader_inner_y = mag_front_y - p["reader_air_gap"]
    reader_center_y = reader_inner_y - p["reader_t"] / 2.0
    reader_y_outer = reader_center_y - p["reader_t"] / 2.0

    foot_y = reader_y_outer - p["reader_mount_plate_t"] / 2.0
    plate_y = reader_y_outer - p["reader_mount_plate_t"] / 2.0
    plate_z0 = p["base_t"]

    make_block(
        comp,
        "MSR5000 mount foot on central base",
        p["reader_mount_foot_l"],
        p["reader_mount_foot_w"],
        p["reader_mount_foot_h"],
        cy=foot_y,
        z0=p["base_t"],
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    plate = make_block(
        comp,
        "MSR5000 vertical mounting plate",
        p["reader_mount_plate_l"],
        p["reader_mount_plate_t"],
        p["reader_mount_plate_h"],
        cy=plate_y,
        z0=plate_z0,
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    # Two ribs behind the plate, short enough to avoid the slider and reader body.
    for x in [-18.0, 18.0]:
        make_block(
            comp,
            "MSR5000 mount rib",
            p["reader_mount_rib_t"],
            p["reader_mount_rib_w"],
            p["reader_mount_rib_h"],
            cx=x,
            cy=plate_y,
            z0=p["base_t"],
            operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
        )

    # Clearance holes for M3 screws into the MSR5000 reader head.
    hole_z = p["reader_center_z"] + p["reader_h"] / 2.0 - p["reader_hole_z_from_top"]
    hole_y0 = reader_y_outer - p["reader_mount_plate_t"]
    hole_depth = p["reader_mount_plate_t"] + p["reader_t"] + 2.0
    holes = []
    for x in [-p["reader_hole_pitch"] / 2.0, p["reader_hole_pitch"] / 2.0]:
        holes.append((x, hole_y0, hole_z, p["reader_hole_d"], hole_depth))
    cut_circles_along_y(comp, "MSR5000 M3 mount holes along Y", holes)

    # Non-printed/reference reader head envelope, useful for checking gap and interference.
    reader = make_block(
        comp,
        "MSR5000 read head reference envelope 41x10x25",
        p["reader_l"],
        p["reader_t"],
        p["reader_h"],
        cx=p["reader_center_x"],
        cy=reader_center_y,
        z0=p["reader_center_z"] - p["reader_h"] / 2.0,
    )

    try_chamfer(comp, plate, 0.4, lambda e: edge_on_box_outer(e, p["reader_mount_plate_l"], p["reader_mount_plate_t"], plate_z0, p["reader_mount_plate_h"], cy=plate_y))
    try_chamfer(comp, reader, 0.2, lambda e: edge_on_box_outer(e, p["reader_l"], p["reader_t"], p["reader_center_z"] - p["reader_h"] / 2.0, p["reader_h"], cy=reader_center_y))


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent

        build_central_base(root)
        build_slider_reference(root)
        build_msr5000_mount(root)

        if ui:
            ui.messageBox(
                "Generated sma_platform_msr5000_v1 with MSR5000 read-head mount.\n"
                "MSR5000 reference: body 41x25x10 mm, hole pitch 35 mm, safe gap set to 0.8 mm.\n"
                "Magnetic strip is on the moving slider; read head mount is fixed on central base."
            )
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
