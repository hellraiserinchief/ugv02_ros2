# U1: a DIY low-voltage disconnect (LVD) for the TX2 pack

This board cuts the whole TX2 side off the battery when the pack falls to about **11.8 V** (2.95 V per cell), and reconnects above about **12.8 V**. It sits between F1 and the INA219 in [the power diagram](tx2_power.svg).

**It's optional now that the pack has a Daly BMS.** The BMS protects each cell, but it cuts low: about 2.0–2.5 V per cell, 8–10 V for the pack. The LVD's job is narrower: after the TX2 has shut down, it stops the 5 V buck, hub, amp and Kinect from draining the pack all the way to the BMS cutoff. Build it if you don't want to rely on unplugging J1 after a low-battery shutdown.

It's the **last pack-level** cut before the BMS. Software acts first: `ugv02_power` requests a clean shutdown when the TX2 supply stays below **12.0 V** for 30 s. The host's `ugv02-oled` service then shows a 15 s countdown and runs `systemctl poweroff`. The LVD catches everything else: a hung TX2, the container not running, or the hub, amp and Kinect still drawing after the TX2 is off.

## Parts (the ones you have, plus small parts)

| Ref | Part | Job | Why this one |
|---|---|---|---|
| U1A | **MCP6002** (one half) | comparator with hysteresis | rail-to-rail in and out, 1.8–6 V supply, about 100 µA per amp. An op amp is fine as a slow comparator here. |
| Q1 (**×2 in parallel**) | **FQU11P06TU** P-MOSFET (60 V, 0.185 Ω max at V_GS −10 V, V_GS ±25 V, 37.6 A pulsed, I-PAK) | the switch, in the **+** line | P-channel high-side keeps one shared ground, the BMS P− (INA219, TX2, USB to the ESP32). Use two in parallel: one alone runs too hot at peak current and is near its pulse rating at switch-on (see the numbers) |
| Q2 | **FQP30N06L** N-MOSFET (logic level, 60 V) | pulls Q1's gate down | turns fully on from the op amp's 5 V. Any small logic-level N-FET (even a 2N7000) would do |
| (spare) | **IRF3708** N-MOSFET (30 V, about 12 mΩ, V_GS **±12 V** max) | alternative low-side switch, see the end | |
| D1 | 5.1 V zener, 0.5 W (BZX55C5V1 or similar) | about 5 V supply **and** reference for U1 | cheap and on hand. It runs at only about 0.5 mA here (rated at 5 mA), so expect a 4.6–4.9 V rail that shifts slightly with battery voltage and temperature; the trimmer calibrates the cut point (see the numbers) |
| R1 | 6.8 kΩ | zener feed | about 1 mA at 11.8 V, of which U1, the reference and R4/R8 take about half |
| R2, R3 | 39 kΩ, 10 kΩ (1 %) | battery sense divider | |
| R4 | 200 kΩ | hysteresis (positive feedback) | sets the 1 V gap |
| R5, R6 + RV1 | 18 kΩ, 18 kΩ + 5 kΩ multi-turn trimmer | reference about 2.5 V, adjustable about 2.20–2.80 V (on a 5.0 V rail) | |
| R7, R8 | 1 kΩ, 100 kΩ | Q2 gate resistor, pull-down | Q2 stays off while U1 has no supply |
| R9, R10 | 2.2 kΩ, 10 kΩ | Q1 gate divider | V_GS about −10 V at 12.8 V, −12 V at 14.6 V (full charge), inside the ±25 V rating |
| C1 | 10 µF | across D1 | |
| C2 | 10 µF | on the sense node | 80 ms filter: rides through switch-on sags and load spikes |
| C3 | 100 nF | on the reference | |

## Schematic

```
(Drawn with one Q1 for clarity: fit two FQU11P06 in parallel, each gate through its own 10 Ω.)

BAT+ (after F1) ──┬─────────────────────────────────┬──────────── S ┐
                  │                                 │                 Q1 FQU11P06 (P)
                  │                                R10 10k            │
                 R1 6k8                             │                 G
                  │                                 ├─────────────────┘
          +5V ────┤                                R9 2k2
                  │                                 │                 D ────────────────── OUT+ → INA219 → E-stop → TX2, buck
                D1 5V1 ┬ C1 10µ                     D
                  │    │                            Q2 FQP30N06L (N)
                 GND  GND            U1A out ──R7 1k── G
                                                    │   ├─ R8 100k ─ GND
                                                    S
                                                    │
                                                   GND
    sense:  BAT+ ── R2 39k ──┬── U1A IN+ (pin 3) ──── R4 200k ──── U1A OUT (pin 1)
                             ├── R3 10k ── GND
                             └── C2 10µ ── GND
    ref:    +5V ── R5 18k ── RV1 5k ── R6 18k ── GND
                              └ wiper ─┬── U1A IN− (pin 2)
                                       └── C3 100n ── GND
    U1 MCP6002: pin 8 = +5V, pin 4 = GND.  Unused half U1B: pin 5 (IN+) to the wiper,
    pin 6 (IN−) tied to pin 7 (OUT): a follower, so it can't oscillate.
```

**How it works:**
1. **Comparing.** U1A compares a fraction of the battery voltage (the R2/R3 divider, about 0.2 × V_bat) with the 2.5 V reference.
2. **Battery OK.** The sense node is above the reference, so U1A's output is high (about 5 V). That turns Q2 on, which pulls Q1's gate down through R9. Q1 conducts and the load is on.
3. **Battery low.** When the sense node falls below the reference, U1A goes low. Q2 turns off, R10 pulls Q1's gate up to its source, and Q1 turns off.
4. **Hysteresis.** R4 feeds the output back to the sense node. While the output is high, it holds the node a little higher, so the battery must fall to 11.8 V to cut. While the output is low, it pulls the node down, so the battery must climb to 12.8 V to reconnect. The 1 V gap is larger than the voltage rebound of a nearly empty LiFePO4 once the load comes off (about 0.2–0.4 V), so the board can't chatter.

## The numbers

With the parts above and V_ref = 2.50 V:
- **cut ≈ 11.76 V, restore ≈ 12.74 V** (hysteresis 0.97 V).
- **Trimmer range:** on a 5.0 V rail, V_ref 2.20–2.80 V moves the cut point over about 10.2–13.3 V; on the real 4.6–4.9 V zener rail the whole range sits a little lower. 11.8 V is well inside either way. The gap scales with it.
- **Thresholds** come from the sense node's Thevenin equivalent: V_th = k·V_bat with k = R3/(R2+R3) = 0.204, and R_th = R2‖R3 = 7.96 kΩ.
  - Output high (5 V), it cuts when (k·V_bat·R4 + 5·R_th)/(R_th + R4) = V_ref.
  - Output low (0 V), it restores when k·V_bat·R4/(R_th + R4) = V_ref.
  - Subtracting gives the hysteresis: ΔV_bat = 5·R_th/(k·R4).

**Heat in Q1.** At V_GS about −10 V, R_DS(on) is about 0.15–0.185 Ω at 25 °C, and about 1.4–1.5 times that (about 0.27 Ω) when hot. The table is per single FET, cold:

| Current | Loss in Q1 | Voltage drop |
|---|---|---|
| 1.5 A (typical) | 0.34–0.42 W | 0.22–0.28 V |
| 2.8 A (peak) | 1.2–1.45 W | 0.42–0.52 V |

The I-PAK's junction-to-air resistance is about 110 °C/W. Hot, inside the shell (about 40 °C), a single FET at 1.5 A dissipates about 0.6 W and reaches about 105 °C: survivable but marginal. At a sustained 2.8 A it would pass its 150 °C limit within tens of seconds.
- **So use two FQU11P06 in parallel** (the default). Join the sources and drains, and give each gate its own 10 Ω resistor from the R9/R10 node. Each FET then carries half the current, a quarter of the heat: about 0.15 W each at 1.5 A and 0.5 W each at 2.8 A when hot. A small stick-on heatsink on each tab adds margin.
- **Switch-on surge:** when Q1 turns on, the TX2's input capacitors (plus C1, if fitted) charge through the loop resistance: battery, wires, F1, the INA219 shunt, Q1 and the E-stop contact, about 0.3–0.4 Ω in all. The peak is about 35 A for well under a millisecond. That is the same surge as the BMS switching on, which is why F1 must be a time-delay type. One FQU11P06 is rated 37.6 A pulsed, so a single part is near its limit. Two in parallel take about half each.
- **No soft start:** a gate-drain capacitor would slow the switch-on, but it also slows the switch-off through R10 to a fraction of a second, with Q1 half on and hot while it cuts. A proper soft start needs a separate fast turn-off path. It's not worth it here.
- **Drop:** the INA219 sits after Q1, so it reads slightly below the battery: about 0.2–0.4 V at peak with two FETs (up to 0.75 V with one, hot). The software's 12.0 V shutdown therefore acts a little early under load, which is the safe direction. Keep the INA219 after U1 as drawn: moved before it, it would read the pack even while the TX2 runs on mains (19 V jack), and the "never triggers on mains" reasoning would no longer hold.
- **Zener rail:** with D1 at about 0.5 mA, the rail sits around 4.6–4.9 V and rises about 0.1 V between the cut and restore points. Calibrate the cut point with the trimmer (below); expect the restore point to land nearer 13.0 V than 12.74 V. That's harmless: a charged LiFePO4 rests at 13.2–13.4 V. For a stiffer rail, drop R1 to 3.3 kΩ (about 2.5 mA, at the cost of more standby drain).

**Standby when cut:** about 1.2 mA. That's about 1 mA through R1 and D1 (which also feeds U1 and the reference), plus 0.24 mA through the sense divider. A pack cut at 11.8 V has roughly 5–10 % left (300–600 mAh), which this drain empties in about 1–3 weeks, down past the damage point. **After a cutoff, unplug the BMS balance lead, then J1, and charge soon.** To cut standby to about 0.3 mA, feed U1 from a micropower LDO (MCP1700-3.3) and use an LM4040-2.5 reference (works at under 0.1 mA; a TLV431 also does, but it is a 1.24 V adjustable part that needs its own divider, and a plain TL431 needs about 1 mA) instead of the zener. U1's output-high level is then 3.3 V, so recompute R4 from ΔV = V_oh·R_th/(k·R4).

## Build and calibrate

1. **Board:** build it on perfboard. Keep the battery-current path short and thick (BAT+ → Q1 source, Q1 drain → OUT+): at least 0.5 mm² wire, or doubled tracks.
2. **Check the MOSFET pins.** FQU11P06: G-D-S, left to right with the label facing you; the tab is the drain. FQP30N06L: G-D-S, tab = drain. A P-FET fitted backwards conducts through its body diode and never switches off.
3. **Power it from a bench supply** with the current limit at 100 mA, and put a 1 kΩ resistor or an LED with a resistor on OUT+ as the load. **Don't connect the TX2 yet.**
4. **Find the cut point.** Start at 13.5 V; the output should be on. Lower slowly to 11.8 V and turn RV1 until the output just cuts.
5. **Check the restore point.** Raise slowly; the output should come back at about 12.8 V. Lower again and check it cuts at 11.8 V, cleanly, with no flicker near either point.
6. **Check standby.** With the output cut, the supply should read about 1–1.5 mA.
7. **Fit it** between F1 and the INA219, as drawn.

## Why not low-side with the IRF3708?

An N-MOSFET in the **−** line is easier: its gate is driven straight from the op amp, with no P-FET and no gate divider. The IRF3708's 12 mΩ would waste only about 0.1 W at 2.8 A. But when it cuts, it **disconnects the TX2 side's ground** from the battery −. That has two consequences:
- **Any other ground path bypasses the LVD** (the same rule as for the BMS, which also switches the − side: see `README.md`). The TX2 ground also reaches the rover's ground through the USB cable to the ESP32. If there is ever a ground wire between the two packs (`ugv02/extra.txt` lists one), current flows battery + → TX2 → USB ground → rover board → jumper → battery −, and the LVD no longer protects anything.
- **The ground is no longer shared:** the INA219, TX2 and buck grounds would no longer equal the battery −.

High-side switching (Q1, as above) avoids both. Use the IRF3708 low-side only if you are sure the TX2 side has no other ground path. Its V_GS limit is ±12 V, which is fine with the op amp's 5 V.
