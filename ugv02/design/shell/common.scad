// The one shared include list. Every top-level file (ugv02_shell.scad,
// templates.scad, options.scad) includes this, so they all build from the same
// parameters, libraries, component models and part modules.
include <params.scad>
include <lib/fasteners.scad>
include <lib/magnets.scad>
include <lib/facets.scad>
include <lib/styles.scad>
include <lib/panels.scad>
include <vitamins/ugv02.scad>
include <vitamins/misc.scad>
include <vitamins/electronics.scad>
include <parts/structure.scad>
include <vitamins/cables.scad>
include <parts/panels.scad>
include <parts/frame.scad>
