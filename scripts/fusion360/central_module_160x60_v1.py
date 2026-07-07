# Author: Codex
# Description: Generate the central rail-base module from the user's fixed dimensions.

import math
import traceback

import adsk.core
import adsk.fusion
import adsk.cam


def mm(value):
    # Fusion API internal length unit is cm.
    return value / 10.0


P = {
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
    "rail_clamp_boss_l": 52.0,
    "rail_clamp_boss_t": 2.5,
    "rail_clamp_boss_h": 3.0,
    "step_l": 20.0,
    "step_w": 60.0,
    "step_t": 5.0,
    "m4_d": 4.4,
    "m4_xs": [-70.0, 70.0],
    "m4_ys": [-18.0, 18.0],
    "m4_nut_af": 7.2,
    "m4_nut_depth": 3.4,
    "base_chamfer": 1.0,
    "platform_chamfer": 0.5,
    "slot_chamfer": 0.2,
    "rail_single_h": 3.89,
    "rail_pair_h": 8.5,
    "moving_shell_l": 70.0,
    "moving_shell_w": 24.0,
    "moving_shell_t": 6.0,
    "moving_shell_rail_slot_l": 52.0,
    "moving_shell_rail_slot_w": 4.4,
    "moving_shell_rail_slot_depth": 0.6,
    "moving_shell_clamp_boss_l": 52.0,
    "moving_shell_clamp_boss_t": 2.5,
    "moving_shell_clamp_boss_h": 3.4,
    "moving_shell_chamfer": 0.5,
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


def add_hex(sketch, cx, cy, across_flats):
    lines = sketch.sketchCurves.sketchLines
    radius = across_flats / 1.7320508075688772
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


def cut_rect(comp, name, cx, cy, sx, sy, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"

    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect(sketch, cx, cy, sx, sy)
    extrude_profile(comp, sketch.profiles.item(0), -depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def cut_rect_up(comp, name, cx, cy, sx, sy, z0, depth):
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(z0)))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = name + " plane"

    sketch = comp.sketches.add(plane)
    sketch.name = name
    add_center_rect(sketch, cx, cy, sx, sy)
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


def cut_hex_pockets_from_bottom(comp, pockets):
    for x, y, across_flats, depth in pockets:
        sketch = comp.sketches.add(comp.xYConstructionPlane)
        sketch.name = "bottom hex nut pocket"
        add_hex(sketch, x, y, across_flats)
        extrude_profile(comp, sketch.profiles.item(0), depth, adsk.fusion.FeatureOperations.CutFeatureOperation)


def make_side_boss(comp, boss_y):
    p = P
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(p["base_t"] + p["rail_platform_t"])))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = "low rail clamp boss start plane"

    sketch = comp.sketches.add(plane)
    sketch.name = "low rail clamp boss"
    add_center_rect(sketch, 0, boss_y, p["rail_clamp_boss_l"], p["rail_clamp_boss_t"])
    extrude_profile(comp, sketch.profiles.item(0), p["rail_clamp_boss_h"], adsk.fusion.FeatureOperations.JoinFeatureOperation)


def make_moving_shell_clamp_boss(comp, boss_y):
    p = P
    plane_input = comp.constructionPlanes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(mm(-p["moving_shell_clamp_boss_h"])))
    plane = comp.constructionPlanes.add(plane_input)
    plane.name = "moving shell side boss start plane"

    sketch = comp.sketches.add(plane)
    sketch.name = "moving shell upper-rail side boss"
    add_center_rect(sketch, 0, boss_y, p["moving_shell_clamp_boss_l"], p["moving_shell_clamp_boss_t"])
    extrude_profile(comp, sketch.profiles.item(0), p["moving_shell_clamp_boss_h"], adsk.fusion.FeatureOperations.JoinFeatureOperation)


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


def edge_in_rail_slot_region(edge):
    p = P
    v1 = vertex_mm(edge.startVertex)
    v2 = vertex_mm(edge.endVertex)
    slot_half_l = p["rail_slot_l"] / 2.0
    slot_half_w = p["rail_slot_w"] / 2.0
    slot_top = p["base_t"] + p["rail_platform_t"]
    slot_bottom = slot_top - p["rail_slot_depth"]
    z_ok = (
        slot_bottom - 0.03 <= v1[2] <= slot_top + 0.03
        and slot_bottom - 0.03 <= v2[2] <= slot_top + 0.03
    )
    if not z_ok:
        return False
    for cy in p["rail_slot_ys"]:
        on_side = near(abs(v1[1] - cy), slot_half_w, 0.03) and near(abs(v2[1] - cy), slot_half_w, 0.03)
        on_end = near(abs(v1[0]), slot_half_l, 0.03) and near(abs(v2[0]), slot_half_l, 0.03)
        in_x = abs(v1[0]) <= slot_half_l + 0.03 and abs(v2[0]) <= slot_half_l + 0.03
        in_y = abs(v1[1] - cy) <= slot_half_w + 0.03 and abs(v2[1] - cy) <= slot_half_w + 0.03
        if (on_side and in_x) or (on_end and in_y):
            return True
    return False


def edge_in_rail_clamp_boss_region(edge):
    p = P
    v1 = vertex_mm(edge.startVertex)
    v2 = vertex_mm(edge.endVertex)
    boss_top = p["base_t"] + p["rail_platform_t"] + p["rail_clamp_boss_h"]
    boss_bottom = p["base_t"] + p["rail_platform_t"]
    z_ok = (
        boss_bottom - 0.03 <= v1[2] <= boss_top + 0.03
        and boss_bottom - 0.03 <= v2[2] <= boss_top + 0.03
    )
    if not z_ok:
        return False
    slot_half_w = p["rail_slot_w"] / 2.0
    boss_half_t = p["rail_clamp_boss_t"] / 2.0
    for cy in p["rail_slot_ys"]:
        side = 1.0 if cy > 0 else -1.0
        by = cy + side * (slot_half_w + boss_half_t)
        on_boss_side = near(abs(v1[1] - by), boss_half_t, 0.03) and near(abs(v2[1] - by), boss_half_t, 0.03)
        in_x = abs(v1[0]) <= p["rail_clamp_boss_l"] / 2.0 + 0.03 and abs(v2[0]) <= p["rail_clamp_boss_l"] / 2.0 + 0.03
        if on_boss_side and in_x:
            return True
    return False


def try_chamfer_edges(comp, body, distance_mm, label, edge_filter):
    try:
        edges = adsk.core.ObjectCollection.create()
        for edge in body.edges:
            if edge_filter(edge):
                edges.add(edge)
        if edges.count == 0:
            raise RuntimeError("No matching edges")
        chamfers = comp.features.chamferFeatures
        chamfer_input = chamfers.createInput(edges, True)
        chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
        chamfers.add(chamfer_input)
    except Exception:
        # Chamfer API behavior differs between Fusion versions. Geometry is still usable if this fails.
        pass


def try_chamfer_circular_edges(comp, body, distance_mm, label, radius_mm, z_values):
    try:
        edges = adsk.core.ObjectCollection.create()
        for edge in body.edges:
            geom = edge.geometry
            if not hasattr(geom, "radius") or not hasattr(geom, "center"):
                continue
            edge_radius = geom.radius * 10.0
            edge_z = geom.center.z * 10.0
            if abs(edge_radius - radius_mm) > 0.03:
                continue
            if not any(abs(edge_z - z) <= 0.03 for z in z_values):
                continue
            edges.add(edge)
        if edges.count == 0:
            raise RuntimeError("No matching circular edges")
        chamfers = comp.features.chamferFeatures
        chamfer_input = chamfers.createInput(edges, True)
        chamfer_input.setToEqualDistance(adsk.core.ValueInput.createByReal(mm(distance_mm)))
        chamfers.add(chamfer_input)
    except Exception:
        pass


def build_central_base(comp):
    p = P

    base = make_block(comp, "central base 160x60x10", p["base_l"], p["base_w"], p["base_t"])

    # Left/right print-joining steps: keep only 5 mm thickness over the outer 20 mm zones.
    step_cut_depth = p["base_t"] - p["step_t"]
    cut_rect(comp, "left 20x60x5 joining step", -p["base_l"] / 2.0 + p["step_l"] / 2.0, 0, p["step_l"], p["step_w"], p["base_t"], step_cut_depth)
    cut_rect(comp, "right 20x60x5 joining step", p["base_l"] / 2.0 - p["step_l"] / 2.0, 0, p["step_l"], p["step_w"], p["base_t"], step_cut_depth)

    make_block(
        comp,
        "rail platform 120x36x8",
        p["rail_platform_l"],
        p["rail_platform_w"],
        p["rail_platform_t"],
        z0=p["base_t"],
        operation=adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )

    for y in p["rail_slot_ys"]:
        cut_rect(
            comp,
            "vertical rail locating slot 52x4.2x1.0",
            0,
            y,
            p["rail_slot_l"],
            p["rail_slot_w"],
            p["base_t"] + p["rail_platform_t"],
            p["rail_slot_depth"],
        )

    slot_half_w = p["rail_slot_w"] / 2.0
    boss_half_t = p["rail_clamp_boss_t"] / 2.0
    for y in p["rail_slot_ys"]:
        side = 1.0 if y > 0 else -1.0
        boss_y = y + side * (slot_half_w + boss_half_t)
        make_side_boss(comp, boss_y)

    holes = []
    for x in p["m4_xs"]:
        for y in p["m4_ys"]:
            holes.append((x, y, p["m4_d"]))

    cut_holes_from_top(comp, holes, p["base_t"], p["base_t"] + 1.0)
    cut_hex_pockets_from_bottom(
        comp,
        [(x, y, p["m4_nut_af"], p["m4_nut_depth"]) for x in p["m4_xs"] for y in p["m4_ys"]],
    )

    try_chamfer_edges(
        comp,
        base,
        p["base_chamfer"],
        "base outer edges",
        lambda edge: edge_on_same_boundary(edge, x_abs=p["base_l"] / 2.0, y_abs=p["base_w"] / 2.0),
    )
    try_chamfer_edges(
        comp,
        base,
        p["platform_chamfer"],
        "rail platform edges",
        lambda edge: edge_on_same_boundary(
            edge,
            x_abs=p["rail_platform_l"] / 2.0,
            y_abs=p["rail_platform_w"] / 2.0,
            z_min=p["base_t"] - 0.01,
            z_max=p["base_t"] + p["rail_platform_t"] + 0.01,
        ),
    )
    try_chamfer_edges(
        comp,
        base,
        p["slot_chamfer"],
        "vertical rail locating slot edges",
        edge_in_rail_slot_region,
    )
    try_chamfer_edges(
        comp,
        base,
        p["slot_chamfer"],
        "low outer rail clamp boss edges",
        edge_in_rail_clamp_boss_region,
    )


def build_moving_slider_shell(comp):
    p = P
    body = make_block(
        comp,
        "moving slider shell 70x24x6",
        p["moving_shell_l"],
        p["moving_shell_w"],
        p["moving_shell_t"],
    )

    for y in p["rail_slot_ys"]:
        cut_rect_up(
            comp,
            "upper moving rail underside locating slot",
            0,
            y,
            p["moving_shell_rail_slot_l"],
            p["moving_shell_rail_slot_w"],
            0,
            p["moving_shell_rail_slot_depth"],
        )

    slot_half_w = p["moving_shell_rail_slot_w"] / 2.0
    boss_half_t = p["moving_shell_clamp_boss_t"] / 2.0
    for y in p["rail_slot_ys"]:
        side = 1.0 if y > 0 else -1.0
        boss_y = y + side * (slot_half_w + boss_half_t)
        make_moving_shell_clamp_boss(comp, boss_y)

    try_chamfer_edges(
        comp,
        body,
        p["moving_shell_chamfer"],
        "moving slider shell outer edges",
        lambda edge: edge_on_same_boundary(edge, x_abs=p["moving_shell_l"] / 2.0, y_abs=p["moving_shell_w"] / 2.0),
    )


def add_component(root, name, z=0.0):
    matrix = adsk.core.Matrix3D.create()
    matrix.translation = adsk.core.Vector3D.create(0, 0, mm(z))
    occ = root.occurrences.addNewComponent(matrix)
    comp = occ.component
    comp.name = name
    return comp


def delete_existing_generated_components(root):
    for i in range(root.occurrences.count - 1, -1, -1):
        occ = root.occurrences.item(i)
        if occ.component.name.startswith("central_module_160x60x18") or occ.component.name.startswith("moving_slider_shell"):
            occ.deleteMe()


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
        delete_existing_generated_components(root)
        central = add_component(root, "central_module_160x60x18")
        build_central_base(central)
        shell_z = P["base_t"] + P["rail_platform_t"] - P["rail_slot_depth"] + P["rail_pair_h"]
        moving_shell = add_component(root, "moving_slider_shell", z=shell_z)
        build_moving_slider_shell(moving_shell)
        ui.messageBox("Central base and moving_slider_shell generated.")
    except Exception:
        if ui:
            ui.messageBox("Script failed:\n{}".format(traceback.format_exc()))


def stop(context):
    pass
