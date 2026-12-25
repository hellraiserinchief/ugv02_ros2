// Main electronics, modelled from official drawings where they exist.
// Values marked EST are estimates; measure them on the real parts.

// ------------------------------------------------------------ Jetson TX2 dev kit (P2597)
// NVIDIA drawing 145-62597-0000-000 plus the carrier spec Fig. 1 and kit photos.
// In board coords the origin is the lower-left corner, X runs along the front
// edge (buttons, J21), and the I/O edge is at Y = 170.18. J26 sits on the +X edge.
tx2_board = 170.18;
tx2_holes_b = [[6.35, 5.08], [163.83, 5.08], [163.83, 137.16], [6.35, 160.02]];  // Ø3.95
tx2_module_b = [[31, 49], [81, 136]];        // 50 × 87 module footprint
tx2_sink_h = 45;                             // EST heatsink + fan above PCB top
// Camera (E3326): a flat adapter PCB on J22 (centre ≈ (123, 71), long axis along X).
// The OV5693 sensor stands on a bracket at its +X end, right beside J26, and the
// lens (blue cover) looks along board +X over the J26 edge.
tx2_cam_b = [158, 71];                       // EST lens position (board XY)
tx2_lens_h = 15;                             // EST lens centre above PCB top (12–18 per photos)
tx2_cam_adapter = [[102, 60.5], [158, 81.5]];// EST flat adapter PCB footprint, ~6 mm above the carrier
tx2_j26 = [[162, 50], [167, 88], 9];         // 30-pin header J26 on the +X edge
tx2_io = [ // [x0, x1, height, label] along the I/O edge
    [13, 33, 14, "RJ45"], [44, 68, 3, "SD"], [74, 90, 7, "HDMI"],
    [97, 110, 8, "USB3"], [118, 126, 4, "uUSB"], [155, 168, 11, "DC"]];
tx2_ant_b = [133, 147];                      // RP-SMA bracket centres (X), at the I/O edge

// Board → deck: no rotation. Board +X → deck +X (camera forward), and board +Y
// (I/O edge) → deck +Y, so the DC jack is at the front-left corner.
tx2_cx = -3;                                 // deck X of the board centre
tx2_cy = -8;                                 // deck Y of the board centre (biased right: the DIY 90° plugs on the left edge need ~20 mm; the rear-left tower limits it, against the battery corner)
function tx2_to_deck(p) = [p[0] - tx2_board / 2 + tx2_cx, p[1] - tx2_board / 2 + tx2_cy];
tx2_top_z = tx2_pcb_z + pcb_t;
tx2_holes = [for (h = tx2_holes_b) tx2_to_deck(h)];
tx2_lens = concat(tx2_to_deck(tx2_cam_b), [tx2_top_z + tx2_lens_h]);
tx2_io_edge_y = tx2_cy + tx2_board / 2;      // deck Y of the I/O edge (left side)

module tx2_devkit() {
    translate([tx2_cx - tx2_board / 2, tx2_cy - tx2_board / 2, tx2_pcb_z]) {
        color([0.1, 0.35, 0.15]) difference() {
            cube([tx2_board, tx2_board, pcb_t]);
            for (h = tx2_holes_b) translate([h[0], h[1], -1]) cylinder(d = 3.95, h = 4);
        }
        // module + heatsink + fan
        color([0.55, 0.55, 0.6]) translate([tx2_module_b[0][0], tx2_module_b[0][1], pcb_t])
            cube([50, 87, tx2_sink_h - 10]);
        color([0.1, 0.1, 0.1]) translate([36, 72.5, pcb_t + tx2_sink_h - 10]) cube([40, 40, 10]);
        // I/O connectors at the edge
        for (c = tx2_io) color([0.7, 0.7, 0.75])
            translate([c[0], tx2_board - 18, pcb_t]) cube([c[1] - c[0], 19.5, c[2]]);
        // antenna bracket + RP-SMA (overhangs the I/O edge)
        for (x = tx2_ant_b) color("gold")
            translate([x, tx2_board - 2, pcb_t + 6]) rotate([-90, 0, 0]) cylinder(d = 6.3, h = 12);
        // J26 header
        color("gold") translate([tx2_j26[0][0], tx2_j26[0][1], pcb_t])
            cube([tx2_j26[1][0] - tx2_j26[0][0], tx2_j26[1][1] - tx2_j26[0][1], tx2_j26[2]]);
        // camera: flat adapter on J22, sensor bracket at the +X end, lens along +X
        color([0.15, 0.15, 0.2]) translate([tx2_cam_adapter[0][0], tx2_cam_adapter[0][1], pcb_t + 5])
            cube([tx2_cam_adapter[1][0] - tx2_cam_adapter[0][0], tx2_cam_adapter[1][1] - tx2_cam_adapter[0][1], 1.6]);
        color("silver") translate([tx2_cam_b[0] - 8, tx2_cam_b[1] - 6, pcb_t + 6.6]) cube([6, 12, tx2_lens_h + 2]);
        color([0.2, 0.45, 0.9]) translate([tx2_cam_b[0] - 2, tx2_cam_b[1], pcb_t + tx2_lens_h]) rotate([0, 90, 0]) cylinder(d = 8, h = 3);
    }
}

// ------------------------------------------------------------ RPLidar A1M8 (Slamtec 2D drawing)
// Origin: rotation axis, on the base mounting face. +X points toward the head end,
// so the motor/tail is at −X in this local frame.
lidar_L = 96.74; lidar_W = 70.28; lidar_H = 55;
lidar_head_d = 70;
lidar_axis_from_head = 35.14;
lidar_holes = [[28, 28], [28, -28], [-42, 20], [-42, -20]];   // Ø3 through; head end +28, tail −42
lidar_boss_d = 32; lidar_boss_drop = 6;      // EST: motor boss hangs below the mounting face
lidar_boss_x = -42;                           // EST: boss sits at the tail, between the 40-apart holes
lidar_scan_h = 37;                            // EST: scan plane above the mounting face
// 7-pin interface header (GND RX TX V5 GND MOTOCTL VMOTO) on the underside, at the LEFT
// edge (+Y), about level with the rotation axis; the plug goes in from below.
// Measured: 22 × 10 mm, starting 18 mm forward of the tail-left standoff, its outer
// side in line with that standoff's outer side (standoff taken as Ø5).
lidar_conn = [[-42 + 2.5 + 18, -42 + 2.5 + 18 + 22], [20 + 2.5 - 10, 20 + 2.5]];   // local X span, Y span
// clearance slot round the connector in the well floor and the shell: 3 mm behind it and
// 2 mm inboard, 10 mm forward (away from the motor) and 10 mm toward the outer edge for the plug and its wires
lidar_conn_slot = [[lidar_conn[0][0] - 3, lidar_conn[0][1] + 10], [lidar_conn[1][0] - 2, lidar_conn[1][1] + 10]];
lidar_conn_drop = 10;                         // EST: header + mated plug below the mounting face; wires then bend forward

module rplidar_a1() {
    color([0.15, 0.15, 0.15]) {
        translate([lidar_axis_from_head - lidar_L, -lidar_W / 2, 0]) cube([lidar_L - lidar_head_d / 2, lidar_W, 20]);
        translate([lidar_boss_x, 0, -lidar_boss_drop]) cylinder(d = lidar_boss_d, h = lidar_boss_drop);
        cylinder(d = lidar_head_d, h = 26);
    }
    color("white") translate([lidar_conn[0][0], lidar_conn[1][0], -lidar_conn_drop])
        cube([lidar_conn[0][1] - lidar_conn[0][0], lidar_conn[1][1] - lidar_conn[1][0], lidar_conn_drop]);
    color([0.3, 0.3, 0.32]) translate([0, 0, 26]) cylinder(d = lidar_head_d, h = lidar_H - 26 - lidar_boss_drop);
    if (show_scan) color([1, 0, 0, 0.2]) translate([0, 0, lidar_scan_h]) cylinder(r = 160, h = 0.3);   // scan plane (preview aid)
}

// ------------------------------------------------------------ ReSpeaker Mic Array v2.0 (Seeed)
// Origin: PCB centre, PCB top face at z=0. The USB/jack edge is at −X.
rs_d = 70; rs_pcb_t = 1.5;
rs_holes = [[-11.5, 19.9], [-11.5, -19.9], [27.1, 7.7]];      // ~Ø2.4 → M2
rs_mic_r = 32.3;
rs_under = 6.5;                                                  // header pins below
module respeaker() {
    color([0.1, 0.1, 0.1]) translate([0, 0, -rs_pcb_t]) cylinder(d = rs_d, h = rs_pcb_t);
    color([0.85, 0.85, 0.85]) {
        translate([-rs_d / 2 - 1.5, -7.6 - 3, 0]) cube([14, 6, 5.3]);  // 3.5 mm jack
        translate([-rs_d / 2, 6.8 - 4, 0]) cube([6, 8, 2.8]);          // micro-USB
    }
    color([0.8, 0.8, 1]) for (a = [45 : 90 : 315]) rotate(a) translate([rs_mic_r, 0, 0]) cylinder(d = 3, h = 1);
    color([0.4, 0.4, 0.4]) for (s = [-1, 1]) translate([-4, s * 21.6 - 1.25, -rs_pcb_t - rs_under]) cube([20, 2.5, rs_under]);
}

// ------------------------------------------------------------ Waveshare USB-HUB-4U
// Body 72.2 × 44.8, 27.6 tall incl. 2.1 flange, flange 86 × 47.8, slots 3.6 × 10.
// Origin: flange bottom centre; USB-A ports on +Y, input/DC on −Y.
hub_body = [72.2, 44.8, 27.6]; hub_flange = [86, 47.8, 2.1];
hub_slots = [for (x = [-39.5, 39.5], y = [-14, 14]) [x, y]];    // EST slot centres
module usb_hub4u() {
    color([0.25, 0.3, 0.5]) {
        translate([-hub_flange[0] / 2, -hub_flange[1] / 2, 0]) cube(hub_flange);
        translate([-hub_body[0] / 2, -hub_body[1] / 2, 0]) cube(hub_body);
    }
    color("silver") for (i = [0 : 3]) translate([-27 + i * 18 - 6.5, hub_body[1] / 2, 8]) cube([13, 8, 6]);
}

// ------------------------------------------------------------ Kinect lite (Xbox 360 Kinect v1, stripped)
// ALL ESTIMATES (measure the stripped unit): bar ~230 W × 40 D × 34 H mm with the tilt
// motor and base removed. IR projector and IR camera are ~75 mm apart; FOV 57° × 43°;
// minimum range ~0.5–0.8 m. Power: 5 V, 3.3 V and 1.8 V rails (stripped board, no 12 V).
// Origin: centre of the underside; +X is the viewing direction.
kinect_dims = [40, 230, 34];
kinect_ir_proj_y = 37;  kinect_rgb_y = 12;  kinect_ir_cam_y = -38;   // EST lens positions across the bar
module kinect_lite() {
    color([0.12, 0.12, 0.13]) translate([-kinect_dims[0] / 2, -kinect_dims[1] / 2, 0]) cube(kinect_dims);
    for (y = [kinect_ir_proj_y, kinect_rgb_y, kinect_ir_cam_y])
        color(y == kinect_rgb_y ? [0.2, 0.4, 0.9] : [0.5, 0.1, 0.1])
            translate([kinect_dims[0] / 2, y, kinect_dims[2] / 2]) rotate([0, 90, 0]) cylinder(d = 9, h = 1.5);
}
