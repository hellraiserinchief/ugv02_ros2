// Shell shape styles. Each style is a list of convex bodies, and each body is
// built from a cross-section profile plus nose/tail parameters. The union of
// the bodies is the shell, so non-convex shapes (a flared skirt under straight
// walls) are a skirt body plus a main body.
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

module style_outer(bodies) { union() for (B = bodies) polytope(body_planes(B), 0); }
module style_inner(bodies, t) { union() for (B = bodies) polytope(body_planes(B), t, keep = [0]); }
module style_skin(bodies, t = 3) { difference() { style_outer(bodies); style_inner(bodies, t); } }

// ---------------------------------------------------------------- the styles
// Heights match the current internals (TX2 PCB at z 92, plateau 160) so the
// shapes compare like-for-like. Phase B lowers everything by about 20 mm.
function style_bodies(s) =
    s == "current" ? [[
        ["prof", [[14, 96], [96, 101], [108, 100.4], [136, 84], [160, 44]]],
        ["nose_x", 144], ["sweep", 32], ["nose_z", 72], ["glacis", 22], ["undercut", 25],
        ["nose_flat", 16], ["flat_rake", 10],
        ["tail_x", -118], ["tail_z", 82], ["tail_rake", 16], ["tail_cham", [56, 30]]]]
  : s == "skirt" ? [
        // skirt: wide over the rails, closing in to the wall line
        [["prof", [[10, 112], [22, 110], [46, 101]]],
         ["nose_x", 150], ["sweep", 34], ["nose_z", 30], ["glacis", 40], ["undercut", 10],
         ["nose_flat", 10], ["flat_rake", 30],
         ["tail_x", -124], ["tail_z", 30], ["tail_rake", 40], ["tail_cham", [70, 24]]],
        // main: straight walls, then a steep tumblehome to a narrow top
        [["prof", [[14, 100], [104, 101], [124, 84], [160, 46]]],
         ["nose_x", 144], ["sweep", 32], ["nose_z", 70], ["glacis", 30], ["undercut", 20],
         ["nose_flat", 18], ["flat_rake", 15],
         ["tail_x", -118], ["tail_z", 90], ["tail_rake", 22], ["tail_cham", [56, 30]]]]
  : s == "wedge" ? [[
        // low wall, one long shallow shoulder up to a narrow spine, raked canopy
        ["prof", [[14, 96], [70, 102], [88, 101], [160, 30]]],
        ["nose_x", 150], ["sweep", 36], ["nose_z", 58], ["glacis", 52], ["undercut", 30],
        ["nose_flat", 12], ["flat_rake", 35],
        ["tail_x", -120], ["tail_z", 70], ["tail_rake", 35], ["tail_cham", [40, 34]]]]
  : s == "flare" ? [[
        // from the rail line the side angles OUT, runs straight, then angles back IN
        ["prof", [[14, 97], [48, 112], [102, 112], [132, 90], [160, 46]]],
        ["nose_x", 148], ["sweep", 32], ["nose_z", 48], ["glacis", 34], ["undercut", 28],
        ["nose_flat", 16], ["flat_rake", 12],
        ["tail_x", -120], ["tail_z", 92], ["tail_rake", 24], ["tail_cham", [52, 34]]]]
  // ---- flare variations
  : s == "flare_slim" ? [[   // narrower (±106) and a gentler flare, so it sits inside the track
        ["prof", [[14, 96], [44, 106], [104, 106], [132, 86], [160, 46]]],
        ["nose_x", 146], ["sweep", 32], ["nose_z", 44], ["glacis", 34], ["undercut", 26],
        ["nose_flat", 16], ["flat_rake", 12],
        ["tail_x", -120], ["tail_z", 92], ["tail_rake", 24], ["tail_cham", [52, 34]]]]
  : s == "flare_chine" ? [[  // long outward facet up to a high chine (F-117 inverted chine), short wall, strong taper
        ["prof", [[14, 92], [78, 112], [100, 112], [126, 84], [160, 40]]],
        ["nose_x", 150], ["sweep", 34], ["nose_z", 78], ["glacis", 30], ["undercut", 38],
        ["nose_flat", 16], ["flat_rake", 10],
        ["tail_x", -120], ["tail_z", 96], ["tail_rake", 26], ["tail_cham", [48, 34]]]]
  : s == "flare_arrow" ? [[  // swept arrowhead plan, raked flat nose, wedgier canopy and tail
        ["prof", [[14, 97], [48, 110], [98, 110], [128, 84], [160, 40]]],
        ["nose_x", 162], ["sweep", 42], ["nose_z", 48], ["glacis", 48], ["undercut", 30],
        ["nose_flat", 14], ["flat_rake", 30],
        ["tail_x", -122], ["tail_z", 74], ["tail_rake", 38], ["tail_cham", [40, 40]]]]
  : s == "flare_broad" ? [[  // flare + short shoulders + a broad flat top (room for the ReSpeaker, E-stop and lidar well)
        ["prof", [[14, 97], [48, 110], [110, 110], [142, 80], [160, 64]]],
        ["nose_x", 146], ["sweep", 30], ["nose_z", 48], ["glacis", 40], ["undercut", 28],
        ["nose_flat", 20], ["flat_rake", 25],
        ["tail_x", -120], ["tail_z", 100], ["tail_rake", 22], ["tail_cham", [56, 32]]]]
  : s == "flare_double" ? [  // two chines: a lower flared hull, then a narrower upper body stepping in
        [["prof", [[14, 96], [42, 111], [84, 111]]],
         ["nose_x", 150], ["sweep", 33], ["nose_z", 42], ["glacis", 40], ["undercut", 28],
         ["nose_flat", 14], ["flat_rake", 20],
         ["tail_x", -121], ["tail_z", 60], ["tail_rake", 30], ["tail_cham", [54, 34]]],
        [["prof", [[80, 102], [122, 101], [146, 74], [160, 44]]],
         ["nose_x", 140], ["sweep", 32], ["nose_z", 84], ["glacis", 30], ["undercut", 10],
         ["nose_flat", 16], ["flat_rake", 12],
         ["tail_x", -118], ["tail_z", 96], ["tail_rake", 24], ["tail_cham", [50, 32]]]]
  // ---- angular, non-F-117 options
  : s == "bevel_box" ? [[    // a clean box with big 45° bevels on every edge, flat front face
        ["prof", [[14, 92], [30, 108], [126, 108], [160, 74]]],
        ["nose_x", 222], ["sweep", 45], ["nose_z", 78], ["glacis", 42], ["undercut", 42],
        ["nose_flat", 92], ["flat_rake", 0],
        ["tail_x", -120], ["tail_z", 126], ["tail_rake", 45], ["tail_cham", [88, 22]]]]
  : s == "hex_pod" ? [[      // hexagonal section: narrow keel, widest mid-height, flat top; hex front face
        ["prof", [[14, 80], [82, 110], [160, 58]]],
        ["nose_x", 196], ["sweep", 40], ["nose_z", 82], ["glacis", 34], ["undercut", 34],
        ["nose_flat", 62], ["flat_rake", 0],
        ["tail_x", -120], ["tail_z", 82], ["tail_rake", 34], ["tail_cham", [70, 30]]]]
  : s == "ridge" ? [[        // cybertruck-ish: long front slope up to a ridge, rear slope down, trapezoid section
        ["prof", [[14, 102], [96, 108], [168, 38]]],
        ["nose_x", 150], ["sweep", 18], ["nose_z", 64], ["glacis", 62], ["undercut", 12],
        ["nose_flat", 10], ["flat_rake", 62],
        ["tail_x", -120], ["tail_z", 70], ["tail_rake", 52], ["tail_cham", [80, 18]]]]
  : s == "tiered" ? [        // rover/mech: low wide hull with a long nose deck, set-back upright cabin
        [["prof", [[14, 100], [26, 112], [64, 112], [84, 98]]],
         ["nose_x", 176], ["sweep", 38], ["nose_z", 40], ["glacis", 55], ["undercut", 35],
         ["nose_flat", 26], ["flat_rake", 40],
         ["tail_x", -122], ["tail_z", 64], ["tail_rake", 30], ["tail_cham", [80, 24]]],
        [["prof", [[60, 94], [138, 94], [164, 64]]],
         ["nose_x", 112], ["sweep", 22], ["nose_z", 120], ["glacis", 28], ["undercut", 8],
         ["nose_flat", 18], ["flat_rake", 12],
         ["tail_x", -118], ["tail_z", 120], ["tail_rake", 26], ["tail_cham", [64, 26]]]]
  : s == "diamond" ? [[      // rhombic section (widest at mid-height), pointed nose and tail in plan
        ["prof", [[14, 66], [74, 112], [148, 72], [162, 48]]],
        ["nose_x", 172], ["sweep", 42], ["nose_z", 74], ["glacis", 30], ["undercut", 30],
        ["nose_flat", 22], ["flat_rake", 0],
        ["tail_x", -126], ["tail_z", 74], ["tail_rake", 30], ["tail_cham", [24, 60]]]]
  // ---- combos
  : s == "current_flarenose" ? [[   // today's body sections with the flare nose
        ["prof", [[14, 96], [96, 101], [108, 100.4], [136, 84], [160, 44]]],
        ["nose_x", 148], ["sweep", 32], ["nose_z", 48], ["glacis", 34], ["undercut", 28],
        ["nose_flat", 16], ["flat_rake", 12],
        ["tail_x", -118], ["tail_z", 82], ["tail_rake", 16], ["tail_cham", [56, 30]]]]
  : s == "box_flarenose" ? [[       // bevel_box sections with the flare nose
        ["prof", [[14, 92], [30, 108], [126, 108], [160, 74]]],
        ["nose_x", 152], ["sweep", 32], ["nose_z", 48], ["glacis", 34], ["undercut", 28],
        ["nose_flat", 16], ["flat_rake", 12],
        ["tail_x", -120], ["tail_z", 126], ["tail_rake", 45], ["tail_cham", [88, 22]]]]
  : s == "apc" ? [
        [["prof", [[10, 112], [26, 110], [52, 100]]],
         ["nose_x", 148], ["sweep", 24], ["nose_z", 34], ["glacis", 35], ["undercut", 10],
         ["nose_flat", 8], ["flat_rake", 30],
         ["tail_x", -124], ["tail_z", 34], ["tail_rake", 35], ["tail_cham", [76, 22]]],
        // steep front glacis, short straight walls, broad flat top
        [["prof", [[14, 98], [118, 100], [142, 86], [160, 62]]],
         ["nose_x", 140], ["sweep", 22], ["nose_z", 64], ["glacis", 52], ["undercut", 15],
         ["nose_flat", 20], ["flat_rake", 52],
         ["tail_x", -118], ["tail_z", 100], ["tail_rake", 30], ["tail_cham", [64, 26]]]]
  : [];
