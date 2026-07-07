// Central rail base module for antagonistic SMA platform.
// Units: mm. Coordinate origin is the slider nominal center.

$fn = 48;

base_length = 120;
base_width = 54;
base_thickness = 6;

rail_length = 50;
rail_width = 8.5;
rail_center_x = 30;
rail_center_y = 13;
rail_recess_depth = 0.35;

slider_window_width = 16;
slider_window_length = 74;

rail_hole_offsets = [-20, -10, 0, 10, 20];
rail_hole_diameter = 2.3;

wall_slot_travel = 12;
wall_slot_width = 4.5;
wall_slot_y = 17;
wall_slot_x_offset = 7;

readhead_mount_x = 0;
readhead_mount_y = -23;
readhead_hole_pitch = 14;
readhead_hole_diameter = 2.4;

limit_hole_x = 34;
limit_hole_y = -18;
limit_hole_diameter = 3.3;

module rounded_plate(size_x, size_y, size_z, radius) {
    hull() {
        for (x = [-size_x / 2 + radius, size_x / 2 - radius])
            for (y = [-size_y / 2 + radius, size_y / 2 - radius])
                translate([x, y, 0])
                    cylinder(h = size_z, r = radius);
    }
}

module through_hole(x, y, d) {
    translate([x, y, -0.2])
        cylinder(h = base_thickness + 0.4, d = d);
}

module slot_x(x, y, length, width) {
    hull() {
        translate([x - length / 2, y, -0.2])
            cylinder(h = base_thickness + 0.4, d = width);
        translate([x + length / 2, y, -0.2])
            cylinder(h = base_thickness + 0.4, d = width);
    }
}

module rail_recess(x, y) {
    translate([x, y, base_thickness - rail_recess_depth])
        cube([rail_length + 1, rail_width + 0.4, rail_recess_depth + 0.2], center = true);
}

module rail_holes(cx, cy) {
    for (offset = rail_hole_offsets)
        through_hole(cx + offset, cy, rail_hole_diameter);
}

module wall_interface(side) {
    x = side * (base_length / 2 - wall_slot_x_offset);
    for (y = [-wall_slot_y, wall_slot_y])
        slot_x(x, y, wall_slot_travel, wall_slot_width);
}

module readhead_mount_holes() {
    for (x = [readhead_mount_x - readhead_hole_pitch / 2,
              readhead_mount_x + readhead_hole_pitch / 2])
        through_hole(x, readhead_mount_y, readhead_hole_diameter);
}

module limit_holes() {
    for (x = [-limit_hole_x, limit_hole_x])
        through_hole(x, limit_hole_y, limit_hole_diameter);
}

difference() {
    rounded_plate(base_length, base_width, base_thickness, 3);

    // Central clearance for a low moving slider and magnetic scale strip.
    translate([0, 0, -0.2])
        cube([slider_window_length, slider_window_width, base_thickness + 0.4], center = true);

    // Four symmetric guide rail seats. These are shallow locating flats, not counterbores.
    for (x = [-rail_center_x, rail_center_x])
        for (y = [-rail_center_y, rail_center_y]) {
            rail_recess(x, y);
            rail_holes(x, y);
        }

    wall_interface(-1);
    wall_interface(1);
    readhead_mount_holes();
    limit_holes();
}
