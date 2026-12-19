// Shell shape options: outer skin only, over the real internals for scale.
// The styles in lib/styles.scad were drawn for the rev-1 heights (plateau 160); the
// chosen one ("current" body + flare nose, larger flat face) now lives in params.scad.
// It renders pictures; there's no panel split or collision fixing here.
//   openscad -D 'style="skirt"' options.scad      (current | skirt | wedge | apc)
include <common.scad>   // shared include list: keep it in one place

style = "skirt";
show_scan = false;
see_through = false;   // translucent skin

color([0.2, 0.21, 0.23]) render(convexity = 4) ugv02();
color([0.1, 0.42, 0.2]) render(convexity = 4) tx2_devkit();
translate([lidar_xc, 0, lidar_mount_z]) rplidar_a1();
color([0.75, 0.42, 0.12]) render(convexity = 4) lidar_well();
rs_frame() respeaker();
color(see_through ? [0.25, 0.26, 0.29, 0.45] : [0.25, 0.26, 0.29]) render(convexity = 6) style_skin(style_bodies(style), skin);
