// The shell body: a chamfered box built from a cross-section profile plus flat
// nose and tail faces (the descriptor is shell_body() in params.scad).
// Needs lib/facets.scad (plane3, polytope, _unit, _dot).

// Look up key k in a list of [key, value] pairs
function kv(P, k, dflt = undef) = let(r = [for (p = P) if (p[0] == k) p[1]]) len(r) ? r[0] : dflt;

// Body descriptor keys:
//   prof     [[z, halfwidth], ...] bottom → top (half-width must shrink faster as z rises: convex)
//   nose_x   flat front face X
//   tail_x   flat rear face X
//   corner   plan-view chamfer on the four vertical corners (45°, leg length)
//   lid_ch   chamfer where the lid meets the nose and tail faces (45°, leg length)
// Plane 0 is the open bottom (polytope keeps it un-inset).
function body_planes(B) =
    let(
        prof = kv(B, "prof"),
        n = len(prof),
        z0 = prof[0][0], zt = prof[n - 1][0], w0 = max([for (p = prof) p[1]]),
        IN = [0, 0, (z0 + zt) / 2],
        nx = kv(B, "nose_x"), tx = kv(B, "tail_x"), c = kv(B, "corner"), lc = kv(B, "lid_ch"),
        sides = [for (i = [0 : n - 2]) let(a = prof[i], b = prof[i + 1])
                    plane3([0, a[1], a[0]], [1, a[1], a[0]], [0, b[1], b[0]], IN)],
        r2 = sqrt(2),
        ends = [
            [[1, 0, 0], nx], [[-1, 0, 0], -tx],
            [[1 / r2, 0, 1 / r2], (nx + zt - lc) / r2],      // lid ↔ nose
            [[-1 / r2, 0, 1 / r2], (-tx + zt - lc) / r2],    // lid ↔ tail
        ],
        corners = [for (e = [[1, nx], [-1, -tx]], sy = [-1, 1])
                    [[e[0] / r2, sy / r2, 0], (e[1] + w0 - c) / r2]],
        mir = function(p) [[p[0][0], -p[0][1], p[0][2]], p[1]]
    )
    concat([[[0, 0, -1], -z0], [[0, 0, 1], zt]], ends, corners, sides, [for (p = sides) mir(p)]);
