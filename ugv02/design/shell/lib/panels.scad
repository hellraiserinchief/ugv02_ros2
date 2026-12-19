// Panel splitting, seam ribs and magnet placement for the shell.
// Needs params.scad, lib/facets.scad and lib/magnets.scad included first.

// ---------------------------------------------------------------- geometry queries
// Distance from p to the outer skin; positive means inside. The bottom face is ignored.
function shell_margin(p) =
    let(pl = shell_planes())
    min([for (i = [1 : len(pl) - 1]) pl[i][1] - _dot(pl[i][0], p)]);

// Walk from `o` along unit direction `u` and return the last point whose margin is ≥ target
function ray_to_margin(o, u, target, t = 0) =
    (t < 400 && shell_margin(o + u * (t + 0.5)) >= target)
        ? ray_to_margin(o, u, target, t + 0.5)
        : o + u * t;

// Magnet centres sit this far inside the outer surface, so the Ø16 boss meets the skin
mag_inset = skin + seam_boss_d / 2 - 1;

// rotate +Z onto vector v
module orient(v) {
    u = _unit(v);
    rotate([0, acos(u[2]), atan2(u[1], u[0])]) children();
}

// ---------------------------------------------------------------- regions
// Each region is a union of boxes, grown by g; a negative g shrinks it. The boxes
// extend far past the shell, so the only boundaries inside the shell are seams.
RR = 400;
module box(x0, x1, y0, y1, z0, z1, g = 0)
    translate([x0 - g, y0 - g, z0 - g]) cube([x1 - x0 + 2 * g, y1 - y0 + 2 * g, z1 - z0 + 2 * g]);

module region_front(g = 0) box(seam_front_x, RR, -RR, RR, -RR, RR, g);
module region_rear(g = 0) box(-RR, seam_rear_x, -RR, RR, -RR, RR, g);
module region_side(s, g = 0) {   // s = +1 left, -1 right
    difference() {
        box(seam_rear_x, seam_front_x, s > 0 ? 0 : -RR, s > 0 ? RR : 0, -RR, RR, g);
        region_front(-g);
    }
}
// Caps (each fits a 175 × 155 bed): nose and tail, split on the centreline. The
// middle of the body is the frame + flat panels of parts/frame.scad.
PANELS = ["front_l", "front_r", "rear_l", "rear_r"];
module region(name, g = 0) {
    if (name == "front") region_front(g);
    else if (name == "rear") region_rear(g);
    else if (name == "left") region_side(1, g);
    else if (name == "right") region_side(-1, g);
    else if (name == "front_l") intersection() { region_front(g); box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "front_r") intersection() { region_front(g); box(-RR, RR, -RR, 0, -RR, RR, g); }
    else if (name == "rear_l")  intersection() { region_rear(g);  box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "rear_r")  intersection() { region_rear(g);  box(-RR, RR, -RR, 0, -RR, RR, g); }
}

// ---------------------------------------------------------------- seams
// [normal pointing from A into B, panel A, panel B, magnet points]
// Frame rev: the caps are screwed to the formers, so no seam magnets.
seams = [];

// +1 if `name` is panel A at seam s, -1 if it's panel B, 0 if not involved
function seam_role(s, p, name) = s[1] == name ? 1 : s[2] == name ? -1 : 0;

// ---------------------------------------------------------------- skin bands
module skin_band(depth) {   // from the inner skin surface inward by `depth`
    difference() { shell_inner(); polytope(shell_planes(), skin + depth, keep = [0]); }
}

// Seam ribs and magnet bosses for panel `name` (positive geometry)
module seam_features(name) {
    difference() {
        intersection() {
            skin_band(rib_depth);
            difference() { region(name); region(name, -rib_t); }
        }
        // no rib where the tail rake runs almost parallel to the rear seam (it would become a wall)
        translate([seam_rear_x - 10, -RR, sh_tail_wall_top_z + 10]) cube([20, 2 * RR, RR]);
    }
    for (s = seams, p = s[3]) {
        r = seam_role(s, p, name);
        if (r != 0) intersection() {
            shell_inner();
            translate(p) orient(-r * s[0]) cylinder(d = seam_boss_d, h = seam_boss_t);
        }
    }
}

// Magnet pockets for panel `name` (negative geometry). Panel A gets "N" faces.
module seam_pockets(name) {
    for (s = seams, p = s[3]) {
        r = seam_role(s, p, name);
        if (r != 0) translate(p) orient(r * s[0]) magnet_pocket(r > 0 ? "N" : "S");
    }
}

function seam_magnet_count(name) = len([for (s = seams, p = s[3]) if (seam_role(s, p, name) != 0) 1]);
