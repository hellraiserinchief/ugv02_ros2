#!/usr/bin/env python3
# Generates tx2_power.svg (hand-laid schematic): ./make_svg.py [output.svg]
import os
import sys

if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1].startswith('-')):
    sys.exit('usage: make_svg.py [output.svg]   (default: tx2_power.svg next to this script)')
OUT = sys.argv[1] if len(sys.argv) == 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tx2_power.svg')
W, H = 1500, 1045
out = []
def a(s): out.append(s)
def line(x1, y1, x2, y2, cls='w'): a('<line x1="%g" y1="%g" x2="%g" y2="%g" class="%s"/>' % (x1, y1, x2, y2, cls))
def pl(pts, cls='w'): a('<polyline points="%s" class="%s"/>' % (' '.join('%g,%g' % p for p in pts), cls))
def text(x, y, s, cls='t', anchor='start'): a('<text x="%g" y="%g" class="%s" text-anchor="%s">%s</text>' % (x, y, cls, anchor, s))
def box(x, y, w, h, title, lines=(), cls='box'):
    a('<rect x="%g" y="%g" width="%g" height="%g" rx="6" class="%s"/>' % (x, y, w, h, cls))
    text(x + w / 2, y + 18, title, 'tb', 'middle')
    for i, s in enumerate(lines):
        text(x + w / 2, y + 36 + i * 15, s, 'ts', 'middle')
def dot(x, y): a('<circle cx="%g" cy="%g" r="3.5" class="dot"/>' % (x, y))
def gnd(x, y):
    line(x, y, x, y + 10); line(x - 10, y + 10, x + 10, y + 10); line(x - 6, y + 14, x + 6, y + 14); line(x - 2, y + 18, x + 2, y + 18)

RAIL = 170   # switched + rail
GND = 560    # ground rail

a('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
a('''<style>
.w{stroke:#c0392b;stroke-width:2.4;fill:none} .g{stroke:#222;stroke-width:2;fill:none}
.v5{stroke:#d35400;stroke-width:2.2;fill:none} .v33{stroke:#8e44ad;stroke-width:2;fill:none}
.v18{stroke:#16a085;stroke-width:2;fill:none} .i2c{stroke:#2471a3;stroke-width:1.8;fill:none;stroke-dasharray:6 3}
.usb{stroke:#555;stroke-width:1.8;fill:none;stroke-dasharray:2 3} .sym{stroke:#222;stroke-width:2;fill:none}
.box{fill:#fbfbf7;stroke:#333;stroke-width:1.5} .opt{fill:#f4f8fb;stroke:#2471a3;stroke-width:1.5;stroke-dasharray:5 3}
.rover{fill:#f7f3ee;stroke:#7f6a52;stroke-width:1.5} .note{fill:#fffbe6;stroke:#c9a227;stroke-width:1.2}
.dot{fill:#222} .t{font-size:13px;fill:#222} .ts{font-size:11.5px;fill:#333} .tb{font-size:13.5px;font-weight:bold;fill:#111}
.lbl{font-size:12px;fill:#c0392b;font-weight:bold} .h{font-size:22px;font-weight:bold;fill:#111}
</style>''')
a('<rect width="100%" height="100%" fill="white"/>')
text(30, 38, 'UGV02 — TX2 power (own 4S LiFePO4 pack + Daly BMS) · planned wiring', 'h')
text(30, 60, 'Rover motors and ESP32 run from the rover\'s separate 3S 18650 pack (bottom left). Values from ugv02/design/shell/README.md. Not to scale.', 'ts')

# --- BT1 battery (vertical, + at top)
bx = 70
line(bx, RAIL, bx, 300)
for i, (w, y) in enumerate([(36, 300), (18, 310), (36, 320), (18, 330)]):
    line(bx - w / 2, y, bx + w / 2, y, 'sym')
line(bx, 330, bx, 343); line(bx, 383, bx, 405)
a('<circle cx="%g" cy="352" r="9" class="sym"/><circle cx="%g" cy="374" r="9" class="sym"/>' % (bx, bx))
text(bx - 14, 368, 'J1', 'tb', 'end')
text(bx - 2, 293, '+', 'lbl', 'end')
text(bx - 4, 402, 'B−', 'lbl', 'end')
box(95, 270, 150, 95, 'BT1  4S LiFePO4', ['12.8 V nominal, 6 Ah', '14.4 V full (LiFe 4S)', 'balance lead: JST-XH 5p', 'no BMS inside'])
# BMS on the − leg (common port: P− is the ground for everything after it)
box(20, 405, 175, 95, 'BMS  Daly 4S 10 A', ['LiFePO4, common port', 'switches the − side', 'cell limits: see label', 'B− in · P− out'])
pl([(150, 365), (150, 385), (215, 385), (215, 452), (195, 452)], 'usb')
text(222, 430, 'sense: balance', 'ts'); text(222, 444, 'lead B0–B4', 'ts')
line(bx, 500, bx, GND)
text(bx - 4, 520, 'P−', 'lbl', 'end')

# --- J1 barrel junction (power-off / charge disconnect)
line(bx, RAIL, 150, RAIL)
a('<circle cx="160" cy="%g" r="9" class="sym"/><circle cx="182" cy="%g" r="9" class="sym"/>' % (RAIL, RAIL))
text(171, RAIL - 22, 'J1', 'tb', 'middle'); text(171, RAIL + 30, 'barrel junction', 'ts', 'middle'); text(171, RAIL + 44, '(+ and − legs)', 'ts', 'middle')
line(191, RAIL, 240, RAIL)

# --- F1 push-button resettable breaker
a('<rect x="240" y="%g" width="56" height="20" rx="3" class="sym"/>' % (RAIL - 10))
line(248, RAIL, 288, RAIL, 'sym')
line(268, RAIL - 10, 268, RAIL - 24, 'sym'); line(260, RAIL - 24, 276, RAIL - 24, 'sym')
text(268, RAIL - 32, 'F1', 'tb', 'middle'); text(268, RAIL + 28, '5 A push-button', 'ts', 'middle'); text(268, RAIL + 42, 'resettable breaker', 'ts', 'middle'); text(268, RAIL + 56, '(or 5 A slow-blow fuse)', 'ts', 'middle')
line(296, RAIL, 340, RAIL)

# --- U1 LVD board
box(340, RAIL - 40, 130, 95, 'U1  LVD (optional)', ['high-side, ≥ 5 A', 'cut ≈ 11.8 V', 'BMS guards the cells', 'DIY: lvd.md'], 'opt')
line(470, RAIL, 520, RAIL)
line(405, RAIL + 55, 405, GND); dot(405, GND)

# --- R_SH INA219 shunt
x0 = 520
pts = [(x0, RAIL)]
for i in range(6):
    pts.append((x0 + 8 + i * 12, RAIL + (-8 if i % 2 == 0 else 8)))
pts.append((x0 + 80, RAIL))
pl(pts, 'sym')
text(560, RAIL - 18, 'R_SH 0.1 Ω', 'tb', 'middle')
dot(520, RAIL); dot(600, RAIL)
line(520, RAIL, 520, 245, 'g'); line(600, RAIL, 600, 245, 'g')
box(490, 245, 140, 100, 'U2  INA219  @0x40', ['VIN+ (battery side)', 'VIN− (load side)', 'stock 0.1 Ω shunt', 'range ≈ 3.2 A'])
line(600, RAIL, 660, RAIL)

# --- S1 E-stop NC (mushroom)
line(660, RAIL, 690, RAIL); dot(690, RAIL); dot(730, RAIL)
line(686, RAIL + 7, 734, RAIL + 7, 'sym')   # NC contact bar touching both
line(710, RAIL + 7, 710, RAIL - 30, 'sym')
a('<path d="M690,%g A20,12 0 0 1 730,%g Z" class="sym" fill="#e74c3c"/>' % (RAIL - 30, RAIL - 30))
text(710, RAIL - 50, 'S1  E-stop (NC)', 'tb', 'middle'); text(710, RAIL + 30, '22 mm, one NC block', 'ts', 'middle'); text(710, RAIL + 44, 'slap = cut TX2 + 5 V', 'ts', 'middle')
line(730, RAIL, 820, RAIL)
dot(820, RAIL); text(826, RAIL - 8, '+BATT_SW', 'lbl')

# --- C1 buffer capacitor
line(860, RAIL, 860, 215)
line(842, 215, 878, 215, 'sym'); a('<path d="M842,229 Q860,221 878,229" class="sym"/>')
line(860, 225, 860, GND); dot(860, RAIL); dot(860, GND)
text(850, 262, 'C1  optional, leave out: 470 µF only if', 'ts', 'end'); text(850, 276, 'the TX2 resets on load steps (adds inrush)', 'ts', 'end')

# --- TX2 box
line(820, RAIL, 1060, RAIL)
box(1060, 85, 310, 280, 'Jetson TX2 dev-kit carrier', ['DC jack 5.5 × 2.5 (90° DIY plug)', 'input 5.5–19.6 V'])
text(1052, RAIL - 6, 'DC IN', 'ts', 'end')
# power button
def pushbutton(x, y):   # momentary, normally open: gap with a plunger bar above
    dot(x, y); dot(x + 30, y); line(x - 2, y - 9, x + 32, y - 9, 'sym'); line(x + 15, y - 9, x + 15, y - 17, 'sym')
line(1110, 180, 1205, 180, 'g'); line(1235, 180, 1330, 180, 'g'); pushbutton(1205, 180)
text(1220, 158, 'S4 power button (on board)', 'ts', 'middle')
line(1110, 180, 1110, 212, 'g'); line(1330, 180, 1330, 212, 'g')
line(1110, 212, 1205, 212, 'g'); line(1235, 212, 1330, 212, 'g'); pushbutton(1205, 212)
text(1220, 230, 'SW2 12 mm momentary (rear plate), parallel to S4', 'ts', 'middle')
# J21 header
a('<rect x="1080" y="235" width="120" height="110" class="box"/>')
text(1140, 252, 'J21 header', 'tb', 'middle')
for i, s in enumerate(['pin 1  3.3 V', 'pin 3  SDA (i2c-1)', 'pin 5  SCL', 'pin 6  GND']):
    text(1088, 272 + i * 17, s, 'ts')
# USB ports
a('<rect x="1230" y="235" width="125" height="110" class="box"/>')
text(1292, 252, 'USB', 'tb', 'middle')
text(1238, 274, 'USB3 A → hub', 'ts'); text(1238, 292, 'micro-B OTG → ESP32', 'ts'); text(1238, 310, 'SATA → 2.5" SSD', 'ts')
line(1215, 365, 1215, GND); dot(1215, GND); text(1222, 380, 'GND', 'ts')

# --- I2C bus to INA219 + OLED (from J21)
line(1080, 272, 1040, 272, 'v33'); line(1040, 272, 1040, 395, 'v33')
line(1080, 289, 1030, 289, 'i2c'); line(1030, 289, 1030, 405, 'i2c')
line(1080, 306, 1020, 306, 'i2c'); line(1020, 306, 1020, 415, 'i2c')
pl([(1040, 395), (560, 395), (560, 345)], 'v33')
pl([(1030, 405), (575, 405), (575, 345)], 'i2c')
pl([(1020, 415), (590, 415), (590, 345)], 'i2c')
box(660, 440, 170, 70, 'OLED SH1106 1.3"', ['I²C @0x3C, 3.3 V', 'ugv02-oled service'], 'box')
line(720, 395, 720, 440, 'v33'); line(735, 405, 735, 440, 'i2c'); line(750, 415, 750, 440, 'i2c')
dot(720, 395); dot(735, 405); dot(750, 415)
text(870, 390, '3.3 V', 'ts'); text(870, 403 - 1, '', 'ts'); text(905, 401, 'SDA', 'ts'); text(905, 428, 'SCL', 'ts')
line(630, 330, 645, 330, 'g'); line(645, 330, 645, GND, 'g'); dot(645, GND)
line(830, 490, 845, 490, 'g'); line(845, 490, 845, GND, 'g'); dot(845, GND)
line(1080, 323, 1050, 323, 'g'); line(1050, 323, 1050, GND, 'g'); dot(1050, GND)

# --- Buck branch: from +BATT_SW down
dot(1000, RAIL); line(1000, RAIL, 1000, 610, 'w')
box(900, 610, 150, 85, 'U3  buck → 5 V', ['XL4015 / LM2596', '≈ 1.1 A peak load', '(in the nose)'])
line(975, 695, 975, 720, 'g'); gnd(975, 720)
line(1050, 650, 1440, 650, 'v5'); text(1060, 642, '+5 V', 'lbl')
# 5 V taps
taps = [(1100, 'USB hub DC in', ['lidar, ReSpeaker,', 'Kinect USB']), (1215, 'PAM8403 amp', ['2 × 3 W', 'speakers']), (1330, 'Kinect 5 V', ['stripped', 'Kinect lite'])]
for x, t, ls in taps:
    dot(x, 650); line(x, 650, x, 680, 'v5'); box(x - 52, 680, 104, 62, t, ls)
    line(x + 40, 742, x + 40, 752, 'g'); gnd(x + 40, 752)
# 3.3 / 1.8 regs from 5 V
dot(1440, 650); line(1440, 650, 1440, 770, 'v5')
pl([(1440, 770), (1240, 770)], 'v5')
box(1150, 760, 90, 50, 'U4 3.3 V', ['LDO/buck ≥0.5 A'])
box(1150, 830, 90, 50, 'U5 1.8 V', ['LDO/buck ≥0.5 A'])
gnd(1195, 810); gnd(1195, 880); gnd(1010, 880)
pl([(1440, 770), (1440, 855), (1240, 855)], 'v5')
line(1150, 785, 1080, 785, 'v33'); line(1150, 855, 1080, 855, 'v18')
box(940, 760, 140, 120, 'Kinect lite', ['5 V (above)', '3.3 V ←', '1.8 V ←', 'all on the', 'Kinect bracket'])

# --- ground rail
line(60, GND, 1230, GND, 'g'); gnd(640, GND); text(650, GND + 30, 'GND = BMS P− (never B−)', 'ts')
dot(bx, GND)

# --- rover side
box(30, 640, 420, 230, 'Rover (separate): 3S 18650 pack, 9.9–12.6 V', [], 'rover')
text(48, 690, '• Waveshare driver board (ESP32): motors, IMU, rover INA219', 'ts')
text(48, 708, '• IO4 2-pin: pin 2 = pack +, pin 1 = MOSFET-switched −', 'ts')
text(48, 726, '   → 12 V 40 mm fan, PWM via {"T":132,"IO4":0–255}', 'ts')
text(48, 744, '• Rover power switch + charge port on the rear I/O plate', 'ts')
text(48, 768, '• Its ground meets the TX2 ground through the USB cable', 'ts')
text(48, 786, '   (TX2 OTG → ESP32). Any extra link: to P−, never B−.', 'ts')
text(48, 810, '• E-stop does NOT cut the motors: they stop when the ESP32', 'ts')
text(48, 828, '   stops hearing commands (firmware heartbeat, 3 s default).', 'ts')
text(48, 852, '• E-stop hard-cuts the TX2: an unclean shutdown.', 'ts')
pl([(1292, 345), (1292, 600), (470, 600), (470, 700), (450, 700)], 'usb'); text(480, 618, 'USB OTG → ESP32 (data, VBUS 5 V, ground)', 'ts')

# --- notes
a('<rect x="470" y="905" width="1010" height="130" rx="6" class="note"/>')
for i, s in enumerate([
    '+ line: BT1 + → J1 → F1 → U1 LVD (optional) → INA219 shunt → S1 E-stop → +BATT_SW → TX2 jack and buck. − line: BT1 − → J1 → BMS B−; BMS P− is the GND rail. Peak ≈ 2.8 A.',
    'BMS: robot side of J1. Plug J1, then the balance lead; OFF = pull the balance lead first, then J1 (never J1 alone). XT30 on P+/P− for wake-up/charge.',
    'Bench / now: the TX2 runs from its 19 V mains adapter in the same DC jack, so none of this chain is in circuit and /tx2/battery reads ≈ 19 V (VDD_IN).',
    'F1: a push-button thermal breaker resets by pressing it; a blade fuse must be replaced. Both must be time-delay types for the switch-on inrush.',
    'Software: ugv02_power warns below 12.4 V and asks the host for a clean power-off below 12.0 V (30 s), ahead of the LVD and BMS.',
    'INA219 and OLED share J21 3.3 V/I²C (~20 mA); their grounds go to the GND rail. Wire colours: red battery, orange 5 V, purple 3.3 V, teal 1.8 V; dotted grey: USB and BMS sense.',
    ]):
    text(482, 925 + i * 20, s, 'ts')
a('</svg>')
import re
STY = {
 'w':'stroke:#c0392b;stroke-width:2.4;fill:none', 'g':'stroke:#222;stroke-width:2;fill:none',
 'v5':'stroke:#d35400;stroke-width:2.2;fill:none', 'v33':'stroke:#8e44ad;stroke-width:2;fill:none',
 'v18':'stroke:#16a085;stroke-width:2;fill:none', 'i2c':'stroke:#2471a3;stroke-width:1.8;fill:none;stroke-dasharray:6 3',
 'usb':'stroke:#555;stroke-width:1.8;fill:none;stroke-dasharray:2 3', 'sym':'stroke:#222;stroke-width:2;fill:none',
 'box':'fill:#fbfbf7;stroke:#333;stroke-width:1.5', 'opt':'fill:#f4f8fb;stroke:#2471a3;stroke-width:1.5;stroke-dasharray:5 3',
 'rover':'fill:#f7f3ee;stroke:#7f6a52;stroke-width:1.5', 'note':'fill:#fffbe6;stroke:#c9a227;stroke-width:1.2',
 'dot':'fill:#222', 't':'font-size:13px;fill:#222', 'ts':'font-size:11.5px;fill:#333', 'tb':'font-size:13.5px;font-weight:bold;fill:#111',
 'lbl':'font-size:12px;fill:#c0392b;font-weight:bold', 'h':'font-size:22px;font-weight:bold;fill:#111'}
doc = '\n'.join(out)
doc = re.sub(r'<style>.*?</style>', '', doc, flags=re.S)
doc = doc.replace('class="sym" fill="#e74c3c"', 'style="stroke:#222;stroke-width:2;fill:#e74c3c"')
doc = re.sub(r'class="(\w+)"', lambda m: 'style="%s"' % STY[m.group(1)], doc)
open(OUT, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n' + doc)
