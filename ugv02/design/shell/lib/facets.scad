// Faceted body, built as an intersection of half-spaces.
//
// A convex polytope is the intersection of planes. Shrinking every plane inward
// by the same distance gives an exact uniform-thickness skin, which hull() can't
// do. Each facet is defined by three points on its plane plus one point known
// to be inside the body.

BIG = 1000;

function _cross(a, b) = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
function _dot(a, b) = a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
function _unit(v) = v / norm(v);

// Plane through p1,p2,p3 → [n, d] such that inside satisfies n·x ≤ d
function plane3(p1, p2, p3, inside) =
    let(n0 = _unit(_cross(p2 - p1, p3 - p1)),
        n  = _dot(n0, inside - p1) > 0 ? -n0 : n0)
    [n, _dot(n, p1)];

// Half-space n·x ≤ d - inset, as a big cube
module halfspace(pl, inset = 0) {
    n = pl[0]; d = pl[1] - inset;
    theta = acos(n[2]); phi = atan2(n[1], n[0]);
    translate(n * d) rotate([0, theta, phi])
        translate([-BIG / 2, -BIG / 2, -BIG]) cube(BIG);
}

// Intersection of a list of planes. Planes whose index is in `keep` aren't inset;
// use that for the open bottom face.
module polytope(planes, inset = 0, keep = []) {
    intersection_for (i = [0 : len(planes) - 1])
        halfspace(planes[i], len([for (k = keep) if (k == i) 1]) > 0 ? -5 : inset);
}

// --------------------------------------------------------------------------
// UGV02 shell facet set (deck frame), built from params.scad
function shell_planes() = body_planes(shell_body());   // lib/body.scad, body from params.scad

module shell_outer() { polytope(shell_planes(), 0); }
module shell_inner() { shell_inset(skin); }
module shell_inset(d) { polytope(shell_planes(), d, keep = [0]); }   // the body shrunk by d, open at the bottom
module shell_skin()  { difference() { shell_outer(); shell_inner(); } }

// 2D section of the polytope at height z (exact, no projection()), grown by `grow`.
module halfplane2d(n2, d) {   // n2·p ≤ d
    a = atan2(n2[1], n2[0]); L = norm(n2);
    if (L > 1e-9) rotate(a) translate([d / L - BIG, -BIG / 2]) square([BIG, BIG]);
}
module shell_section(z, grow = 0) {
    pl = shell_planes();
    intersection_for (i = [1 : len(pl) - 1])
        let(n = pl[i][0], dd = pl[i][1] - n[2] * z + grow * norm([n[0], n[1]]))
        if (norm([n[0], n[1]]) > 1e-9) halfplane2d([n[0], n[1]], dd);
        else square(BIG, center = true);
}
