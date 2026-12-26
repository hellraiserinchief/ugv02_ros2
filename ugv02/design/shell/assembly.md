# UGV02 shell: assembly guide

This is the build order for the printed body on the Waveshare UGV02, step by step, with the screws, nuts and wiring for each step.

**The order matters.** Every step was checked against the model, because some steps make later ones impossible:
- **Tool access:** a driver line from every screw head, checked against everything already fitted.
- **Insertion paths:** every bulky part, tested at several positions along the way it goes in.

What the checks found is noted in each step and summarised in the [appendix](#appendix-what-was-checked). Follow the steps in order. Where a step says **"before X"**, doing X first traps something.

**The panels can wait.** The side panels, nose caps and tail caps are cosmetic. Steps 1–17 give you a complete, working robot without them, and step 18 adds them later.

**Images:** orange marks the parts added in that step, drawn lifted along the way they go in. Grey is everything fitted earlier. The images come from `assembly.scad`; run `./render.sh assembly` to redo them.

**Directions:** front, rear, left and right are as the rover drives (the rear is the end with the power switch). "Down" is toward the deck.

---

## Fasteners: the rules

Everything is M3 into a **captive nut** or **self-tapped** into PETG. There are no heat-set inserts.

| Hole type in the print | Screw | Head goes | How it's held | Tightness |
|---|---|---|---|---|
| Counterbore Ø6.4, or plain hole on a flat face | socket cap (DIN 912) | on the counterbore / top side | hex nut in a pocket on the far side | snug, then about ¼ turn. Stop when the head seats: overtightening spins the nut in its pocket or cracks the counterbore floor |
| 90° countersink | countersunk (DIN 7991) | flush in the countersink | nut pocket, or self-tap | snug until flush. Overtightening splits the countersink |
| Ø2.8 tap hole (no nut pocket) | socket cap or pan, **self-tap** | outside | cuts its own thread in PETG | drive it in once, back it out, drive again. Stop at the first firm resistance: PETG strips easily, and a stripped hole means reprinting |

**Nut pockets** (5.8 mm across flats, 2.6 deep, for a 2.4 mm M3 nut):
- **Under the floor** (opening downward): fit them on the bench with the floor upside down, and hold them with a strip of masking or Kapton tape. Once the floor is on the deck they can't be reached.
- **Side-entry slots** (the TX2 towers, the rear tower's I/O pads): push the nut in with a small screwdriver until its hole lines up, then start the screw before the nut can drop out.
- **Flush pockets on top** (splice nuts): press in flush.

**Threadlocker:** only on metal-to-metal joints (the lidar screws and the lidar-hat nuts), and only a dab on the nut. Never let it touch PETG, because it makes PETG crack. **Nyloc nuts** are the alternative: use them for the hat → lid joint.

**Washers:**
- M3 flat washers under the hub screws, which sit over open slots.
- Nylon M3 washers under the TX2 screws, to protect the board's pads.
- An M3 washer under each lidar-hat nut.

---

## Hardware kit (fitted in steps 1–17)

These counts are from the model. **Rule:** the screw must pass through the nut by at least one thread, and its tip must not hit anything. Where the README hardware table disagreed, it has been corrected to match. The ones that changed, and why, are marked **(was …)**.

| # | Joint | Step | Screw | Head side → nut/thread | Why this length |
|---|---|---|---|---|---|
| 6 | floor splice strap | 1 | **M3 × 6** socket (was × 10) | head under the strap (in its counterbore) → nut flush in the floor top | strap 1.5 + floor 4 under the nut; × 6 ends 0.5 mm above the floor top, **right under the battery**. × 10 would stick 4.5 mm into it. Put foam tape under the battery (step 7) |
| 2 | front frame → floor | 1 | M3 × 8 socket | head on the floor top → nut in the front frame's tongue | lap 2 + tongue nut; the tip ends in the raceway gap |
| 6 | deck spacers | 1 | **M3 × 6 countersunk** (tested: works best) | flush in the floor / front-frame top → self-tap into the spacer | 4 mm plate, then about 2 mm into the spacer's tap hole, well clear of its closed bottom. Enough: the spacers only stand on the deck, they're never pulled on |
| 6 | floor → rails | 4 | **M4 × 10 socket** + M4 T-nut (used on the build) | head on the floor → T-nut in the rail slot | the printed floor's holes already take M4 (checked on the build); the tip goes about 6 mm into the rail |
| 4 | TX2 tower nuts | 2 | (nuts only) | side slots, 10 mm below each tower top | fit them before the hoops and SSD are in the way |
| 4 | rear tower → floor | 2 | M3 × 10 socket | head on the 4 mm foot → nut under the floor | 4 + 4 grip; the tip 2 mm into the raceway. The two at X −103 sit under the I/O webs: **30 mm clear above the head**, so use the short arm of a 2.5 mm hex key |
| 4 | I/O plate → tower pads | 5 | M3 × 10 countersunk | flush on the outside → nut in the pad (side or top slot) | passes the nut by about 1.7 threads |
| 4 | speaker pods → floor | 2 | M3 × 10 socket (was × 8) | head on the foot → nut under the floor | × 8 only just clears the nut; × 10 gives margin |
| 4 | hub → floor | 2 | **for now: double-sided foam tape**, hub shifted 6–8 mm toward the right wall (the printed holes leave no room for its input plugs). Later: M3 × 10 socket + flat washer into new holes | washer over the hub's ear slot → nut under the floor | flange 2.1 + floor 4 |
| 2 | amp on the hub lid | 2 | double-sided foam tape (or M2 × 6 self-tap if your lid takes it) | | |
| 4 | SSD → hoop bridges | 6 | **M3 × 5 button head** (ISO 7380; was × 4) | head *under* the 3 mm bridge → the SSD's own threads | only **1.5 mm** between the bridge and the battery top: a socket head (3 mm) won't fit. × 5 gives 2 mm of thread in the SSD. No button heads? Use 2 strips of VHB tape instead |
| 4 | battery hoops → floor | 7 | M3 × 10 socket | head on the 3 mm foot → nut under the floor | 3 + 4 grip |
| 8 | speakers → pod → cup | 8 | M3 × 12 pan or socket | head on the speaker frame (outside) → self-tap into the cup's 3 mm flange | frame + plate 3 + flange 3. **Head height:** only 1.2 mm between the speaker frame and the lower panel's skin. Fine until the panels go on; see step 18 |
| 2 | buck converter | 9 | M3 × 6 self-tap (or M3 × 10 + 3 mm nylon spacers) | head on the board → front frame's Ø2.8 holes | 4 mm plate |
| 4 | rear + front former feet | 10, 13 | **M3 × 18** socket (was × 12) | head on top of the 11 mm foot → nut under the floor | foot 11 + floor 4 = 15 mm grip. × 12 doesn't reach the nut |
| 3 | TX2 → towers | 11 | **M3 × 16** socket + nylon washer (was × 12) | head on the board → nut in the tower's side slot | the nut is 10 mm below the board: × 12 only just reaches through it (no washer room). The hole goes 20 mm deeper, so × 16 is safe |
| 1 | TX2 front-right + fan bracket | 12 | **M3 × 20** socket + nylon washer (was × 16) | head on the bracket foot (4 mm) → same tower nut | 4 mm more than the others |
| 4 | fan → fan bracket | 12 | M3 × 20 + a **5 mm spacer** each (2 stacked nuts, or a nylon spacer) | head on the fan's rear (outlet) side → self-tap into the bracket plate | the model leaves 5 mm between the fan and the plate |
| 4 | longerons → formers | 14 | M3 × 20 socket | head on the former's front face (nose side) / rear face (tail side) → self-tap into the longeron's boss | former 4, 8 mm gap, then about 8 mm into the boss |
| 4 | lidar → hat | 15 | M2.5 × 12 | head in the recess under the hat floor → up through the boss nut into the **RPLidar's threaded base holes** | boss stack 9.4 mm, then 2.6 mm into the lidar. Check your lidar's holes are threaded; if they're plain, use M2.5 × 16 and a nut on top |
| 4 | lidar hat → lid | 15 | **M3 × 8** socket (was × 10) **+ washer + nyloc nut** | head in the hat floor's counterbore → nut under the lid | the two front bolts sit **over the TX2 heatsink**, 2.1 mm below the nut: × 10 would hit its fins. × 8 clears by 0.4 mm and still passes the nut |
| 3 | ReSpeaker cover → board → ring → lid | 15 | M2 × 20 + M2 nut | head recessed in the cover post → nut under the lid | post 10.4 + board 1.5 + ring 3 + lid 2.4 = 17.3; the nut takes the rest |
| 4 | lid → formers | 16 | M3 × 10 countersunk | flush in the lid → self-tap into the former boss | 2.4 lid, 7.4 mm into the boss |
| 1 | E-stop | 17 | its own ring nut | head on top → ring nut under the shelf | hand-tight, then a small nip with a spanner: it takes the slap loads |

**Totals for steps 1–17** (add about 20 % spares):

| Size | Count |
|---|---|
| M3 × 5 button head | 4 |
| M3 × 6 socket | 6 |
| M3 × 6 self-tap / pan | 2 |
| M3 × 8 socket | 6 (front frame 2, hat 4) |
| M3 × 10 socket | 16 |
| M3 × 6 countersunk | 6 (deck spacers) |
| M3 × 10 countersunk | 8 (I/O plate 4, lid 4) |
| M3 × 12 pan/socket | 8 |
| M3 × 16 socket | 3 |
| M3 × 18 socket | 4 |
| M3 × 20 socket | 9 (longerons 4, fan 4, TX2 fan corner 1) |
| M3 hex nuts | 40 (under floor 20, splice 6, front frame 2, TX2 towers 4, I/O pads 4, plus 4 as fan spacers) |
| M3 nyloc nuts | 4 |
| M3 flat washers | 8 (hub 4, hat nuts 4) |
| M3 nylon washers | 4 |
| M4 × 10 socket + M4 T-nuts (rails) | 6 |
| M2.5 × 12 | 4 |
| M2 × 20 + nut | 3 |

The I/O plate parts use their own nuts: switch, DC jack, RP-SMA and SMA bulkheads, the 12 mm button, and the OLEDs. The 1.3" OLED takes 4 × M2 × 8 + nuts (Ø2.5 holes); the rover's 0.91" OLED takes 2 × M3 × 8 + nuts.

The caps added in step 18 need 8 more M3 × 10 countersunk screws (self-tap into the former tabs).

**Tools:**
- hex keys 2.5 mm (M3 socket) and 2 mm (M3 countersunk), including a **ball-end 2.5 mm** and a **short-arm L-key**;
- 1.5 mm hex key (M2), and M2.5 to suit your screws;
- a small flat screwdriver for pushing nuts in;
- tweezers;
- masking or Kapton tape;
- side cutters and zip ties (2.5 mm);
- soldering iron, heat-shrink, multimeter.

## Wiring: the rules

The full power design is in [`../power/README.md`](../power/README.md) (schematic `../power/tx2_power.svg`). The cable routes are drawn in `renders/internals_iso.png`.

| Run | Wire | Ends |
|---|---|---|
| Battery + / − through J1, F1, INA219, E-stop, to the TX2 DC jack | **18 AWG** silicone, red/black | battery's female barrel ↔ male barrel (J1); 5.5 × 2.5 centre-positive DIY 90° plug at the TX2 |
| E-stop → buck in; buck 5 V → hub, amp | 20 AWG | hub: 5.5 × 2.1 centre-positive plug; amp: solder or screw terminal |
| BMS P+/P− activation port | 18 AWG | XT30 pigtail |
| J21 I²C/3.3 V → OLED, INA219; rear button → S4 | 26 AWG Dupont | female Dupont on J21 |
| Amp → speakers | 24–26 AWG twisted pair | solder at the speaker tabs |
| Rover OLED extension | 4-wire Dupont, about 10 cm | |

**Rules:**
1. **Every TX2-side ground goes to the BMS's P−, never B−.** That includes the INA219, J21 pin 6, the buck's input, and any jumper to the rover board. Only the battery's − (through J1) goes to B−.
2. **The E-stop doesn't stop the wheels.** It cuts the TX2 and the 5 V rail; the motors stop when the ESP32 stops getting commands, about 3 s later.
3. **Label both ends of every cable** before it disappears under the floor or the TX2.
4. **Plug order, battery side:** J1 first, then the balance lead. To switch off, unplug the balance lead first, then J1.
5. **Leave service loops:** about 15 cm on everything that goes up to the lid (lidar USB, ReSpeaker USB, 3.5 mm audio), because the lid lifts off as a unit.

---

## Step 0: before you start

- **Test a nut and a screw first.** Push an M3 nut into a pocket on a spare or cheap part, such as a deck spacer's sibling. It should go in with a firm push. If it's loose, use a dab of CA on the floor nuts; if it's too tight, warm the nut with the iron and press it in.
- **Mark the magnets** (for step 18): stack all 24 and mark one face with a marker.
- **Build the BMS sense adapter and check it with the meter** before the BMS ever sees it ([power README, rule 2](../power/README.md)). Reading from B0, each pin should be about 3.3 V higher than the one before: 3.3, 6.6, 9.9, 13.2 V.
- **Make the DIY 90° plugs** now, at the bench: the TX2 barrel, TX2 USB-A, micro-USB ×2, the four hub USB-A plugs, the hub input, and the 3.5 mm plug. Check each one against the gap in the README's Hardware table.
- **Charge the battery** (iMax B6 mini, balance mode).
- **Measure the TX2 camera adapter.** The fan's left edge and the camera's flat adapter board overlap by about 4.5 mm in the model (Y −32.5 to −28), and the adapter's footprint there is an estimate. With the board in your hand, check there's room for the 40 mm fan on the right of the camera adapter, from about 20 mm right of the lens axis outward. If not, see [Known issues](#known-issues-found-while-checking).

---

## Step 1: floor sub-assembly (bench, upside down)

![step 1](renders/assembly/01_bench_floor.png)

**Parts:** `floor_left`, `floor_right`, `splice_strap`, `front_frame_l/_r`, 6 × `deck_spacer`.

1. **Floor halves top-up, side by side.** Press 6 M3 nuts **flush** into the splice pockets along the centre seam (3 per half, Y ±6) and cover them with tape.
2. **Front frame:** drop one M3 nut into each pocket in the tongue's top (one per half), slide the tongue into the floor's front rabbet (the floor's nut slots ride over the nuts), and bolt down with **2 × M3 × 8 socket** from the floor top.
3. **Flip the whole floor upside down.** Put an M3 nut into **every** pocket on the underside, **20 in total**:

   | Pockets | Count | Used in |
   |---|---|---|
   | rear-tower foot | 4 | step 2 |
   | speaker-pod feet | 4 | step 2 |
   | hub ears | 4 | step 2 |
   | hoop feet | 4 | step 7 |
   | former feet | 4 | steps 10, 13 |

   Tape over them. The ones used in step 2 you can also just hold with a finger from below. (There are 2 more in the front frame, for the Kinect bracket; skip those without the Kinect.)
4. **Splice strap:** lay it over the seam (still upside down) and fit **6 × M3 × 6 socket**, heads in the strap's counterbores, into the flush nuts. Not × 10: they would poke 4.5 mm out of the floor's top into the battery.
5. **Deck spacers:** turn the floor top-up and stand it on two blocks at least 15 mm high. Hold each spacer under its hole and drive **M3 × 6 countersunk** down from the top. It self-taps, so stop when the head is flush:
   - 4 under the floor: X −81, Y ±45 and X 47, Y ±65;
   - 2 under the front frame: X 96, Y ±10.

**Why now:** every nut under the floor is unreachable once the floor is on the deck, and so is the splice strap underneath.

**Check:** shake the floor. No nut should rattle; re-tape any that do.

## Step 2: rear tower, pods, hub and amp onto the floor (bench)

![step 2](renders/assembly/02_bench_mounts.png)

Keep the floor top-up on its blocks, so you can reach under it and hold each nut while you tighten.

1. **TX2 tower nuts:** push an M3 nut into the side slot of each of the 4 printed towers, 10 mm below the top. The left towers' slots open toward the front, the right towers' toward the rear. Push each one in until the hole lines up (look down the tower bore). They can't fall out while the floor stays upright.
2. **Rear tower:** fit **4 × M3 × 10 socket** into the under-floor nuts. **The two rear screws (X −103) sit under the diagonal webs:** there's 30 mm of clear height above the head, so use the short arm of the L-key. The front two are open. Leave the **I/O plate off** for now (step 5).
3. **Speaker pods:** `speaker_pod_left` (X −10) and `speaker_pod_right` (X −45.5), feet in the floor-lip notches, **2 × M3 × 10 socket** each. Pods only, no speakers or cups yet: the cup's barrel sits right over both foot screws, so there's no way to reach them once it's on.
4. **Hub (temporary fix: double-sided tape, not the floor holes):** flat on the right floor, A ports facing the right wall, DC 5V and USB-B input facing the battery. **At the modelled position there's no room for the input plugs:** the hub's input face is only about 10 mm from the front battery hoop (and the hoop's foot ear), and a straight barrel or USB-B plug needs about 30 mm (see Known issues). So:
   - **Shift it 6–8 mm toward the right wall** (−Y). That leaves about 16–18 mm on the input side for 90° plugs, and about 12–14 mm between the A ports and the inside of the (future) lower panel. The A ports sit above the floor lip, so the lip isn't in the way.
   - **Don't shift it in X:** the right speaker pod's foot is about 4 mm behind it, and the front former's foot is just ahead of it.
   - Plug the 90° DC and USB-B plugs in **before** sticking it down, and check the hoop still drops in past them (step 7).
   - Stick it down with **double-sided foam tape** (two strips under the body). Leave the floor's 4 hub holes and their nuts empty; new hole positions come later.
5. **Amp:** the PAM8403 sits on the hub lid with double-sided foam tape, terminals toward the front.
6. **Hub plugs:** plug in the hub's DIY 90° plugs now, each bent along the wall: lidar USB adapter cable, ReSpeaker (micro-USB end), spare. Label the loose ends.
7. **Amp → right speaker:** a twisted pair, about 25 cm, toward X −45 along the right wall. The amp's 5 V and 3.5 mm inputs stay loose for now (steps 9 and 15).

**Why on the bench:** each of these screws goes into a nut under the floor, and here you can hold that nut instead of trusting tape. None of these parts covers a rail bolt (those are at Y ±101.5, outboard of everything here).

**Why the tower nuts now:** the rear-left tower's slot faces the rear hoop, and the SSD bridges are at the same height. Once those are in (step 7), you can't get a nut in.

## Step 3: deck prep

![step 3](renders/assembly/03_deck_prep.png)

1. **Free the rover's I/O:** unscrew the stock power switch, charge port, 0.91" OLED and SMA antenna from the deck. Leave them hanging up out of the deck's display cut-out (X −87 to −66, behind the battery's future spot) on their own leads.
2. **Raceway cables** (the 10 mm gap under the floor, drawn in the image): lay them now and tape them to the deck, each with **about 15 cm of slack** at both ends and labelled:
   - **TX2 OTG → ESP32:** a micro-USB (DIY 90°, wire down) to USB-C cable. Run it from the **left pass-hole** (X 62, Y 56) along the deck to the **driver-board access hole** (X 33–70, Y ±30). Plug the USB-C end into the ESP32 port of the driver board now.
   - **Amp → left speaker:** a twisted pair from the **right-rear pass-hole** (X −80, Y −60) across to the **left pass-hole**.
   - Optional: a spare pull-string along the same run, for later cables.

**Why now:** fishing cables through a 10 mm gap later is miserable. The ESP32's USB-C port is also reachable only through the access hole, and the battery covers that from step 7.

## Step 4: floor assembly onto the deck, rail bolts

![step 4](renders/assembly/04_floor_on.png)

1. **Lower the whole floor assembly onto the deck** (floor, rear tower, pods, hub):
   - thread the rover I/O leads up through the **rear floor hole** and the notch in the rear tower's foot (they sit right over the display cut-out);
   - bring the two raceway cable ends up through their pass-holes;
   - the spacers stand on the deck plate on plain spots; they're not screwed into the rover.
2. **Rail bolts:** slide 6 M4 T-nuts into the two 10 × 10 side rails, under the floor's 6 counterbored holes (X −55, 0, 55, Y ±101.5). **First check the holes sit over the slots:** the floor's holes are 203 mm apart across the rover, so the two slot centrelines must be too. If a hole is off, elongate it sideways with a file rather than forcing the screw. Fit **6 × M4 × 10 socket** from above. Tighten **centre first, then the ends**, firmly: this is the main load path between the body and the chassis.
3. **Amp → left speaker:** connect the raceway pair's right-rear end to the amp's left output.

**Removing the body later:** take out the 6 rail bolts and the whole body lifts off. They sit just outside the skin at floor level, but the walls lean out over them and the longerons are directly above (about 85 mm up). So a long driver can't reach them straight down; use a short L-key or a stubby driver.

## Step 5: I/O plate and the rover's I/O

![step 5](renders/assembly/05_io_plate.png)

1. **Bench:** mount the I/O parts on the `io_plate`, from the outside, each with its own nut:
   - rover power switch, DC charge port, rover SMA, rover 0.91" OLED (2 × M3 × 8 + nuts);
   - TX2 1.3" OLED (4 × M2 × 8 + nuts);
   - 12 mm TX2 power button;
   - 2 × RP-SMA bulkheads.

   The rover's switch and charge port are still wired to the rover, so fit them into the plate right behind the rover. Solder or extend the other leads now:
   - rover OLED: a 4-wire Dupont extension, about 10 cm;
   - TX2 OLED: a 4-wire Dupont lead, long enough to reach the TX2's J21 at the carrier's right edge, about 40 cm;
   - button: 2 wires, about 40 cm, to the carrier's S4;
   - RP-SMA pigtails, about 30 cm.

   Label all of them.
2. **Pad nuts:** an M3 nut into each of the rear tower's 4 pad pockets. The top pads load from above; the bottom pads load from the inboard side.
3. **Plate on:** fit **4 × M3 × 10 countersunk** from outside. Snug only: they're in plastic pads.

**Wiring now:**
- rover switch, charge port, 0.91" OLED and SMA, back to the rover's own connectors (the same function as before, just moved);
- TX2 items: leave them loose and labelled. They connect in step 11.

## Step 6: SSD onto the hoops (bench)

![step 6](renders/assembly/06_bench_ssd.png)

Set the two `battery_hoop`s upright, 76.6 mm apart (the SSD's screw lines), and put the SSD on their bridges, label up. Fit **4 × M3 × 5 button head** from *under* the bridges into the SSD's bottom holes.

There's only 1.5 mm between the bridge and the battery top, so a socket head won't fit. No button heads? Use two strips of VHB tape between the SSD and the bridges instead.

Plug the **SATA data + power cable** into the SSD now, while you can see the connector.

**Why on the bench:** the screws go in from below the bridges, and in the rover that's the battery's top face.

## Step 7: battery, hoops, BMS and charge leads

![step 7](renders/assembly/07_battery.png)

1. **Foam tape** (1–2 mm) on the floor under the battery's footprint. It cushions the pack and covers the 0.5 mm the splice screws stand proud.
2. **Battery:** lower it left of centre (X −85 to 70, Y −14 to 61), **leads toward the rear**. Route the barrel and balance leads under where the TX2's rear edge will be, to the **left-rear corner** (X −98, Y 55–72).
3. **Hoops + SSD:** lower the pair over the battery. The **notched hoop goes at the front**; on the old un-notched print, see [the note](#known-issues-found-while-checking). Fit **4 × M3 × 10 socket**, two per hoop, through the feet into the under-floor nuts. Leave the SATA cable's free end up and toward the left-rear, where the TX2's port will be.
4. **Left-rear corner: power junction.** Following the power README:
   - J1, the barrel junction (battery socket ↔ robot plug);
   - the BMS on the robot side of J1 (B− from J1's −; the balance lead to the sense adapter; an XT30 pigtail on P+/P−);
   - F1, the 5 A breaker or slow-blow fuse, on the + line right after J1;
   - the INA219 shunt after F1.

   Zip-tie J1 and the balance plug upright through the floor slot at X −90, Y 61. Keep the J1 → F1 and J1 → B− wires **short**.
5. Leave the balance lead **unplugged** from the BMS. It's the master switch, and it stays out until step 17.

**Why now:** the hoops need their tower nuts in place first (step 2), and the speaker cups need the front hoop in place (step 8).

## Step 8: speakers and back cups

![step 8](renders/assembly/08_speakers.png)

For each side:
1. Solder the speaker leads to the driver, then feed them out through the cup's **front-facing side hole**: that's local +X on the left cup, local −X on the right. Hot-glue the spare hole, and the wire's hole around the wire, so the box stays sealed.
2. **Right cup:** hold it against the pod plate from inside (it goes straight down into place).
3. **Left cup:** it fits into the notch in the front hoop's wall. **Lower it about 3 mm behind its spot** (toward the rear), then slide it forward into the notch. Straight down at its final spot is blocked by the hoop wall.
4. From outside (no panel yet), set the speaker on the pod plate, cone outward. Fit **4 × M3 × 12** through the speaker frame and the plate into the cup's flange. They self-tap: drive, back out, drive, snug.

**Wiring now:** connect the speakers to the amp leads from step 2 (left through the raceway, right direct).

## Step 9: buck converter and the power chain

![step 9](renders/assembly/09_buck_power.png)

1. **Buck** on the front frame in the nose (X 86, long axis along Y), on **2 × M3 × 6 self-tap**. Before connecting any load, set the output to **5.1 V**: feed it from a bench supply or the battery, and check with the meter.
2. **Power chain**, 18 AWG. Run it up the left wall from the left-rear corner (see `renders/internals_iso.png`):
   - INA219 out → E-stop (NC contact) → TX2 DC plug;
   - E-stop → buck input.

   The E-stop goes in at step 17, so leave its two wires **loose and long enough** (about 20 cm) to reach the shelf on top of the nose. Insulate the bare ends.
3. **Buck 5 V out** (20 AWG):
   - → hub DC input (5.5 × 2.1 centre-positive plug);
   - → amp 5 V.

   All grounds go to **P−**.
4. **INA219 sense wiring** (26 AWG, 4 wires to J21, in parallel with the TX2 OLED): route it toward the carrier's right edge, loose until step 11.

**Check, with the battery's balance lead still out:** with the meter, there's no continuity between P+ and P−, and the polarity at the TX2 plug is centre-positive.

## Step 10: rear formers (before the TX2)

![step 10](renders/assembly/10_rear_formers.png)

**Parts:** `former_rear_l`, `former_rear_r`, 2 TPU seat strips.
**Hardware:** 2 × M3 × 18 socket (feet), into nuts already in the floor pockets (step 1).

1. **How the halves fit:** each former is a 4 mm ring band in two halves that meet at the centreline (Y = 0). The halves don't screw to each other: each is held by its own foot now, and is tied to the other side later by the longerons (step 14) and the lid (step 16). Until then, **don't lever on them**; a half on one foot screw can crack at the foot.
2. **Left half:** lower `former_rear_l` straight down, foot first, inside the floor lip; the band passes over the rear tower's beam. Its foot sits on the floor over the former-foot nut (rear left).
3. **Foot screw:** **1 × M3 × 18 socket**, head on the foot, down into the nut under the floor. The former's own upper band hangs over the screw (about 75 mm up), so use a **ball-end key tilted slightly inboard**. Snug plus ¼ turn.
4. **Right half** the same way. Check the two halves meet at the centre with no step between them; if one leans, loosen its foot, push it upright, retighten.
5. **TPU strips:** press them into the groove round the L seat (the ledge the panel ends sit on). Step 18 needs them; they're easier to fit now.

**Why before the TX2:** the TX2 drops in past the rear formers with no problem, but not past the front ones (step 13).

**Check:** the top bosses of both halves (where the lid screws go, step 16) should be level with each other.

## Step 11: TX2 carrier

![step 11](renders/assembly/11_tx2.png)

1. **Front formers must still be off.** Their top band runs over the carrier's front edge, so the carrier only goes in straight down with them out.
2. Plug the **SATA cable** (from the SSD) into the carrier's SATA port first, while you can reach it; route it round the carrier's left-rear corner. There's only 1.5 mm between the SSD and the carrier.
3. Lower the carrier onto the 4 towers. Fit **3 × M3 × 16 socket + nylon washer** (rear-left, rear-right, front-left) into the tower nuts from step 2. Tighten **diagonally**, finger-tight plus a little, so the board doesn't flex. Leave the **front-right** hole empty for step 12.
4. **Connectors**, left edge:
   - 90° DC plug (power chain);
   - 90° USB-A → hub USB-B;
   - 90° micro-USB OTG → the raceway cable to the ESP32;
   - 2 RP-SMA pigtails → the rear bulkheads.
5. **J21** (right edge): TX2 OLED and INA219 in parallel:

   | J21 pin | Signal |
   |---|---|
   | 1 | 3.3 V, **not** 5 V |
   | 3 | SDA |
   | 5 | SCL |
   | 6 | GND |

   The OLED is at 0x3C and the INA219 at 0x40, both on `/dev/i2c-1`.
6. **Rear power button** → in parallel with the carrier's S4 power button. Solder to S4's pads, or use your carrier's front-panel header if it has the power-button pins (check the carrier documentation first).

## Step 12: fan bracket and fan

![step 12](renders/assembly/12_fan.png)

1. **Bench:** fit the 40 mm fan to `fan_bracket`. Use **4 × M3 × 20** from the fan's rear (outlet) side, through the fan corners, a **5 mm spacer** each (two M3 nuts), and self-tapping into the plate. Airflow arrow pointing to the rear, over the board.
2. Lower the bracket onto the carrier, foot over the front-right hole. Fit **M3 × 20 socket + nylon washer** through the foot and board into the tower nut.
3. **Wiring:** fan 2-pin → the rover board's **IO4** output (red to pin 2, battery +; black to pin 1). The 2-pin lead runs down to the chassis through the nose pass-hole.

**Why before the front-right former:** the fan sits in a window in that former's band, with no room above it once the former is on. With the former off, it drops straight in.

## Step 13: front formers

![step 13](renders/assembly/13_front_formers.png)

**Parts:** `former_front_r`, `former_front_l` (the one with the E-stop shelf), 2 TPU seat strips.
**Hardware:** 2 × M3 × 18 socket (feet), into the floor nuts. Same as the rear: the halves meet at Y = 0 and aren't screwed to each other.

1. **Right half first.** The carrier's right edge sits in a slot in its band, and the band runs past the board edge. So it can't go straight down onto its foot:
   - lower it with its **top tipped about 4–5° outward** (to the right), foot first, onto the floor inside the lip;
   - then **roll the top inward** to upright; the board edge slides into the slot.

   Checked clear from 0° to 4°, with the fan in place. More than about 7° just touches the floor lip.
2. **Right foot screw** (M3 × 18): the TX2 board is over it, 47 mm above the head. Put the **short arm of an L-key** in the screw and turn it with the long arm under the board, swinging toward the hub side.
3. **Left half:** straight down, then its foot screw (M3 × 18, ball-end, tilted inboard). Its E-stop shelf faces forward.
4. TPU strips into the front seats.
5. **Check:** the halves meet at the centre with no step; the top bosses are level with the rear formers' (lay a straight edge front to rear on each side).

## Step 14: longerons

![step 14](renders/assembly/14_longerons.png)

**Parts:** `longeron_l`, `longeron_r` (the fixed strip on each side, between the chine and the shoulder; they tie the front and rear formers together).
**Hardware:** 4 × M3 × 20 socket, self-tapping, no nuts.

1. **Lower each longeron straight down** onto the formers' seats; from the side doesn't work, because it hits the formers' bands. The bosses on its inner face sit just inside each former, one at each end.
2. **Screws:** per longeron, **1 × M3 × 20 socket at each end**, horizontally (along X): head on the former's **outer** face, through the former's Ø3.4 clearance hole (in the round pad), into the boss's Ø2.8 pilot. So at the front former you drive from the **nose side**, at the rear former from the **tail side**. Both are open while there are no caps.
3. **Tension:** start both ends of one longeron loosely first, so it can settle on both seats. Then drive each in, back out half a turn, drive again, and stop at snug: the 4 mm former is between the head and the boss, and over-tightening bends the band.
4. **Squareness:** before snugging the second longeron, check the formers stand upright: the distance between the front and rear formers should be the same at the top and at the feet on both sides.

**Magnets, now or at step 18:** glue the frame-side magnets, **N side out**, into the longeron flanges (2 per flange, upper and lower: X −50 and 30). Check against a panel magnet before the glue sets.

**Why now:** the longerons are what holds the formers upright before the lid goes on, and the lid's screw bosses line up only once the formers are square.

## Step 15: lid unit (bench)

![step 15](renders/assembly/15_bench_lid.png)

1. **Lidar onto the hat:** put the 4 M2.5 nuts into the boss tops, set the RPLidar on the bosses with its **head toward the front**, and drive **4 × M2.5 × 12** up from the recesses under the hat floor, through the nuts, into the lidar's base. Use a dab of threadlocker on the nuts only.
2. **Hat onto the top plate:**
   - plug the lidar's 7-pin cable into its underside first, through the slot (left side, about 18 mm forward of the tail-left standoff);
   - then **4 × M3 × 8 socket**, heads in the hat floor, with a **washer + nyloc nut** under the lid;
   - the lid's two front nuts sit right over the TX2 heatsink, which is why it's × 8.
3. **ReSpeaker:** ring, board (plug edge to the right), then cover; **3 × M2 × 20** down through the cover posts, nuts under the lid. Snug only: the board is between plastic.
4. **Plugs:**
   - 90° micro-USB → the hub lead;
   - 90° 3.5 mm → the amp input lead;
   - both drop through the lid's slot. Leave **15 cm loops**.

## Step 16: lid unit on

![step 16](renders/assembly/16_lid_on.png)

**Parts:** the lid unit from step 15 (`top_plate` with the lidar, hat and ReSpeaker).
**Hardware:** 4 × M3 × 10 countersunk, self-tapping into the formers' top bosses: 2 at the front former (Y ±25) and 2 at the rear (Y ±47.5, outside the hat so the lid unit lifts off without removing it).

1. Connect the lidar USB, the ReSpeaker USB and the audio from below, with the loops folded.
2. Lower the lid straight down onto the formers.
3. **Line up:** the lid's side flanges sit behind the upper panels' top edges, inside the longerons' line. Wiggle it until all 4 countersinks sit over the boss holes. If one is off by a millimetre, loosen the two longeron screws on that side (reachable from the nose and tail), let the lid pull the formers into place, then retighten them. Don't loosen the feet: with the lid on, the foot screws are hard to reach.
4. Fit **4 × M3 × 10 countersunk** into the former bosses (self-tap). Start all four, then tighten the corners **diagonally**, and stop when the heads are flush: a countersunk head pulled below flush splits the 2.4 mm lid.
5. **Magnets** in the lid's side flanges (2 per side, X 0 and 45), N side out, if not done yet.

The front-left screw sits just outside the E-stop's head (fitted next): drive it now while it's open. Later, a slim 2 mm key straight down still clears the head by about 0.7 mm.

**Taking the lid off later** (with the E-stop fitted):
1. Remove the upper panels and the 4 screws.
2. Lift the lid **about 5 mm**.
3. Slide it **about 5 mm to the rear** so its front edge clears the E-stop's red head.
4. Lift it off; the loops come with it.

## Step 17: E-stop (last)

![step 17](renders/assembly/17_estop.png)

1. From above, put the E-stop's bushing down through the shelf on the front-left former (X 85, Y 36), with the anti-rotation tab in the notch.
2. Reach in under the shelf from the open nose: run the ring nut up the bushing and tighten it (hand-tight plus a nip).
3. Clip the **NC** contact block on underneath. Without the nose cap the head sits 2.65 mm lower than its final height; that's fine, and nothing touches it.
4. Connect the two loose power-chain wires from step 9 to the NC contacts.

**Why last:**
- its body hangs over the carrier's front edge, so the carrier can't go in with it fitted;
- a lid screw is right beside its head;
- it's the master interlock, so it should be the last thing wired before power.

### First power-up

1. **E-stop pressed (open).** Plug J1, then the balance lead into the BMS.
   - The TX2 must stay dark. Check P+/P− is about 13 V at the junction.
   - If the BMS doesn't wake, put a charger on the XT30 port once ([power README](../power/README.md)).
2. **Release the E-stop.**
   - The buck reads 5.1 V and the hub LED comes on.
   - The TX2 boots: its OLED starts within about 20 s, the fan follows its temperature, and the lidar spins once the ROS stack starts.
3. **Press the E-stop.** Everything on the TX2 side goes off at once.

   Use the E-stop for emergencies only, because it's a hard cut. Shut down normally with the rear button or `sudo poweroff`.
4. **ROS bring-up:** follow the repo README (driver, lidar, audio). The EKF/SLAM steps are in the roadmap.

**To switch off for storage:** unplug the balance lead first, then J1.

## Step 18: later, when the panels are printed

![step 18](renders/assembly/18_panels_later.png)

1. **Magnets:** if not done in step 14, glue them into the longerons and top plate, **N side out**. Glue the panel magnets into the panels' bosses, **S side out**. Check every pair attracts before the glue sets.
2. **Nose caps** (`panel_front_l/_r`):
   - glue the light bar into the face slot from inside, and lay the WS2812B strip in its channel;
   - the E-stop passes through the left cap: unscrew its ring nut, lift the E-stop out, fit the cap, then refit the E-stop through the cap and shelf. It now clamps cap + shelf (5.7 mm) and sits at its final height;
   - fit **2 × M3 × 10 countersunk** per cap into the former tabs (self-tap).
3. **Tail caps** (`panel_rear_l/_r`): rest them on the I/O plate, **2 × M3 × 10 countersunk** each.
4. **Upper panels** onto their magnets.
5. **Lower panels:** tongues into the floor lip windows, then swing them onto the magnets. **Before printing them, check the speaker screw heads**: see Known issues.

---

## Known issues found while checking

The ones still waiting on a decision or a measurement are tracked in [open-question.md](open-question.md).

These came out of the checks. **None of them blocks steps 1–17.**

1. **Speaker screw heads vs the lower panels.** There's only 1.2 mm between the speaker frame and the lower panel's inner skin, and an M3 pan head is about 2 mm, a socket head 3 mm. The panels aren't printed yet, so the fix is cheap: add 4 head recesses (Ø7, about 1.5 mm deep) to the inside of each lower panel at the speaker screws. Not changed yet; your call.
2. **Fan vs TX2 camera adapter.** They overlap by about 4.5 mm in the model (Y −32.5 to −28, X 55–65). The adapter's footprint is an estimate, so check on the real board (step 0). If they clash, the fan can move right a little; that changes `fan_c` and reprints the fan bracket.
3. **README screw sizes corrected:**

   | Joint | Was | Now | Why |
   |---|---|---|---|
   | splice strap | M3 × 10 | M3 × 6 | × 10 would stick into the battery |
   | former feet | M3 × 12 | M3 × 18 | × 12 doesn't reach the nut |
   | TX2 towers | M3 × 12 | M3 × 16 | × 12 only just reaches through the nut |
   | fan corner | M3 × 16 | M3 × 20 | 4 mm bracket foot on top |
   | lidar hat → lid | M3 × 10 | M3 × 8 | × 10 would hit the TX2 heatsink |
   | SSD | M3 × 4 | M3 × 5 button head | room for the head, and enough thread in the SSD |
   | pods | M3 × 8 | M3 × 10 | margin past the nut |

   Also added: fan screws and spacers, the buck screws, the hub washers.
4. **Old front hoop:** if you're using the battery hoop printed before 2026-12-26 at the front, file the notch first: about 3 mm deep into the rear edge of its left wall, between 16 and 40 mm above its foot.
5. **Hub input plugs vs the battery hoop** (found on the build, 2026-12-26). In the model the hub's input face (DC 5V, USB-B) is about 10 mm from the front hoop's wall, which isn't enough even for a 90° plug. The total width between the battery side (Y −14) and the inside of the right wall is about 76 mm; the hub is 45 mm, which leaves about 31 mm for plugs on both faces, so both sides need 90° plugs. The hub can't move in X (pod foot behind, front former ahead). For now: hub shifted 6–8 mm toward the right wall and taped (step 2). Later: new hub hole positions in the floor, or a hub bracket, once you've settled where it sits.

## Appendix: what was checked

All of these were checked in `assembly.scad` against the model, on `main`.

**Tool access:** a Ø6 driver line from every screw head, intersected with everything fitted up to that step, for 44 joints.
- Clear: rail bolts, hub, pods, hoops, TX2 towers (the fan-corner one grazes the bracket by 1.7 mm³, so a hex key is fine), longerons, top plate, hat bolts (with the lidar fitted).
- Rear-tower X −103 screws: 30 mm under the I/O webs; short-arm key.
- Former feet: their own upper band is 75 mm above them; ball-end, tilted.
- Front-right former foot: under the TX2 board (47 mm); L-key.
- Rear-right longeron screw: the right RP-SMA whip is 30 mm out; fine.
- Lid front-left screw: E-stop head edge about 0.7 mm from a slim key.

**Insertion paths** (part moved along its path, intersected with everything already fitted):

| Move | Result |
|---|---|
| TX2 straight down, with rear formers | clear |
| TX2 straight down, with front formers | **blocked** |
| Front-right former slid from the nose | **blocked** by the TX2 tower |
| Front-right former straight down | **blocked** by the board edge in its slot |
| Front-right former rolled in about its foot | clear 0–4° (fan in or out) |
| Front-left former straight down | clear |
| Fan + bracket straight down, before the front formers | clear |
| Fan + bracket straight down, after the front formers | **blocked** |
| Left cup straight down | **blocked** by the hoop |
| Left cup 3 mm behind, then slid forward | clear |
| Right cup straight down | clear |
| Rear formers straight down | clear |
| Longerons straight down | clear |
| Longerons from the side | **blocked** |
| Lid straight down | clear |
| Lid lifted with the E-stop fitted | 5–7 mm, then it must slide 5 mm back |
