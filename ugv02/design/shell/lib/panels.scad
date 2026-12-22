// Cap regions (nose and tail halves), seam ribs and surface queries.
// Needs params.scad and lib/facets.scad included first.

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
// Caps (each fits a 175 × 155 bed): nose and tail, split on the centreline. The
// middle of the body is the frame + flat panels of parts/frame.scad.
PANELS = ["front_l", "front_r", "rear_l", "rear_r"];
module region(name, g = 0) {
    if (name == "front") region_front(g);
    else if (name == "rear") region_rear(g);
    else if (name == "front_l") intersection() { region_front(g); box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "front_r") intersection() { region_front(g); box(-RR, RR, -RR, 0, -RR, RR, g); }
    else if (name == "rear_l")  intersection() { region_rear(g);  box(-RR, RR, 0, RR, -RR, RR, g); }
    else if (name == "rear_r")  intersection() { region_rear(g);  box(-RR, RR, -RR, 0, -RR, RR, g); }
}

// ---------------------------------------------------------------- skin bands
module skin_band(depth) {   // from the inner skin surface inward by `depth`
    difference() { shell_inner(); shell_inset(skin + depth); }
}

// Seam ribs for cap `name` (positive geometry). The caps print face-down (nose or tail
// face on the bed), so the seam rib is a ledge at the top of the print: it gets a 45°
// stepped underside, growing 1 mm thicker per 1 mm closer to the skin.
module seam_features(name) {
    for (i = [0 : rib_depth - 1]) intersection() {
        difference() { shell_inner(); shell_inset(skin + rib_depth - i); }
        difference() { region(name); region(name, -(rib_t + i)); }
    }
}
