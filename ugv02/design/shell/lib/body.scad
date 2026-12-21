// The shell body: a convex body built from a cross-section profile plus nose/tail
// parameters (the descriptor is shell_body() in params.scad).
// Needs lib/facets.scad (plane3, polytope, _unit, _dot).

// Look up key k in a list of [key, value] pairs
function kv(P, k, dflt = undef) = let(r = [for (p = P) if (p[0] == k) p[1]]) len(r) ? r[0] : dflt;

// Body descriptor keys:
//   prof        [[z, halfwidth], ...] bottom → top (the half-width should shrink faster as z rises, i.e. stay convex)
//   nose_x      chevron apex X at the centreline
//   sweep       chevron sweep (deg from the Y axis)
//   nose_z      height of the nose "chin" line
//   glacis      rake of the upper nose facets above nose_z (deg from vertical)
//   undercut    rake of the lower nose facets below nose_z (deg from vertical)
//   nose_flat   depth of the flat nose face cut off the apex (0 = sharp)
//   flat_rake   flat face lean-back (deg from vertical)
//   tail_x      rear wall X
//   tail_z      top of the vertical rear wall
//   tail_rake   rake of the tail facet above tail_z (deg from vertical)
//   tail_cham   [Y where the plan-view chamfer starts on the rear wall, X length]
function body_planes(B) =
    let(
        prof = kv(B, "prof"),
        n = len(prof),
        z0 = prof[0][0], zt = prof[n - 1][0],
        nx = kv(B, "nose_x"), tw = tan(kv(B, "sweep")),
        nz = kv(B, "nose_z"), gl = tan(kv(B, "glacis")), uc = tan(kv(B, "undercut")),
        IN = [0, 0, (z0 + zt) / 2],
        // nose corner over profile point (z, w): on the chevron, set back by the glacis/undercut
        corner = function(z, w, s) [nx - w * tw - max(0, z - nz) * gl - max(0, nz - z) * uc, s * w, z],
        apex = [nx, 0, nz],
        sides = [for (i = [0 : n - 2]) let(a = prof[i], b = prof[i + 1])
                    plane3([0, a[1], a[0]], [1, a[1], a[0]], [0, b[1], b[0]], IN)],
        nose = [for (i = [0 : n - 2]) let(a = prof[i], b = prof[i + 1])
                    if (abs(a[1] - b[1]) > 1e-6 || abs(a[0] - b[0]) > 1e-6)
                    plane3(apex, corner(a[0], a[1], 1), corner(b[0], b[1], 1), IN)],
        top_front = plane3(apex, corner(zt, prof[n - 1][1], 1), corner(zt, prof[n - 1][1], -1), IN),
        chevron = plane3([nx, 0, 0], [nx - 100 * tw, 100, 0], [nx, 0, 1], IN),
        fd = kv(B, "nose_flat", 0), fr = tan(kv(B, "flat_rake", 0)),
        flat = fd > 0 ? [[_unit([1, 0, fr]), _dot(_unit([1, 0, fr]), [nx - fd, 0, nz])]] : [],
        tx = kv(B, "tail_x"), tz = kv(B, "tail_z"), tr = tan(kv(B, "tail_rake")),
        tc = kv(B, "tail_cham"),
        tail = [
            [[-1, 0, 0], -tx],
            plane3([tx, 0, tz], [tx, 1, tz], [tx + (zt - tz) * tr, 0, zt], IN),
            plane3([tx, tc[0], 0], [tx + tc[1], prof[0][1] + 40, 0], [tx, tc[0], 1], IN),
        ],
        half = concat(sides, nose, [chevron], [tail[2]]),
        mir = function(p) [[p[0][0], -p[0][1], p[0][2]], p[1]]
    )
    concat([[[0, 0, -1], -z0], [[0, 0, 1], zt], top_front, tail[0], tail[1]],
           flat, half, [for (p = half) mir(p)]);
