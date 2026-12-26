# Open questions

These are the decisions and measurements the shell still needs. Most of them came up while building from the printed parts (see [assembly.md](assembly.md)).

**Rule:** everything except the panels and caps is already printed. Any fix that changes a printed part is a proposal until you decide; nothing gets changed in the model without that.

## Needs a decision

| # | Question | Context | Options | Affects |
|---|---|---|---|---|
| 1 | **Where does the USB hub go for good?** | At the modelled spot, the hub's DC 5V and USB-B inputs are only about 10 mm from the front battery hoop. For now it's shifted 6–8 mm toward the right wall and held with double-sided tape (assembly step 2). It can't move front or back: the right pod's foot is behind it and the front former's foot is ahead of it. | a) measure where it ends up and drill new holes in the printed floor (add the matching nuts from below before the floor goes back on); b) a small printed hub bracket that screws to the existing hub nuts; c) keep the tape | floor holes (or a new bracket STL); `hub_c` in `parts/structure.scad` |
| 2 | **Speaker screw heads vs the lower panels** | There's only 1.2 mm between the speaker frame and the lower panel's inner skin. An M3 pan head is about 2 mm; a socket head is 3 mm. | a) add 4 head recesses (Ø7, about 1.5 mm deep) inside each lower panel; b) countersunk or wafer-head screws | `panel_lower_*` (not printed yet, so cheap) |
| 3 | **Fan vs the TX2 camera adapter** | In the model they overlap by about 4.5 mm (Y −32.5 to −28, X 55–65). The adapter's footprint is an estimate. | check on the real board at step 12; if they clash, move the fan right a little | `fan_c`; reprint `fan_bracket` |

## Needs a measurement

| # | What to measure | Why | Where it goes |
|---|---|---|---|
| 4 | **Rail slot centre-to-centre distance** across the rover, and the **slot opening width** | The rails turned out to be 10 × 10, not 20 × 10. The model assumes the slots are centred at Y ±101.5 (203 mm apart). | `rail_y`, `rail_slot` in `params.scad` (vitamin and template only) |
| 5 | **Hub plug clearance** once the 90° plugs are made: how much room each plug needs from the hub face | Decides the final hub position (question 1). | `hub_c` |
| 6 | Real RPLidar, TX2 lens and heatsink, and Kinect dimensions | Several mounts use datasheet or estimated sizes. | `vitamins/` |

## Small fixes, no decision needed

- The model's floor rail holes are drawn for M3 (`m3_clear`, Ø6.4 counterbore in `floor_half`), but the printed floor takes the M4 × 10 rail bolts. Update the model to match the print next time the floor file is touched (the drawing only, not a reprint).
- `parts/panels.scad` has a stale comment: the ReSpeaker cover screw is M2 × 20, not M2 × 16.

## Done (kept for reference)

- Rails are 10 × 10; rail bolts are M4 × 10; deck spacers use M3 × 6 countersunk (all measured or tested on the build, 2026-12-26).
- Speaker cups clear the pod foot, and the battery hoop has a notch for the left cup (2026-12-26). A front hoop printed before that needs the notch filed (assembly.md, Known issues).
