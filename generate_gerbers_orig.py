import math
import os
import zipfile

OUT = r"C:\Users\a1n4a\Desktop\pcb\sodal_tech_gerbers"
os.makedirs(OUT, exist_ok=True)

# Board dimensions in mm
BW = 150.0  # board width
BH = 100.0  # board height

# ---- Gerber header/footer helpers ----
def gh(name):
    return f"""%FSLAX46Y46*%
%MOMM*%
%LPD*%
G04 {name}*
"""

def gfooter():
    return "M02*\n"

def aperture_circle(n, d):
    return f"%ADD{n}C,{d:.4f}*%\n"

def aperture_rect(n, w, h):
    return f"%ADD{n}R,{w:.4f}X{h:.4f}*%\n"

def aperture_obround(n, w, h):
    return f"%ADD{n}O,{w:.4f}X{h:.4f}*%\n"

def move(x, y):
    xi = int(round(x * 1e6))
    yi = int(round(y * 1e6))
    return f"G00X{xi:+d}Y{yi:+d}D02*\n"

def draw(x, y):
    xi = int(round(x * 1e6))
    yi = int(round(y * 1e6))
    return f"G01X{xi:+d}Y{yi:+d}D01*\n"

def flash(x, y):
    xi = int(round(x * 1e6))
    yi = int(round(y * 1e6))
    return f"X{xi:+d}Y{yi:+d}D03*\n"

def use_ap(n):
    return f"D{n}*\n"

def arc_ccw(sx, sy, ex, ey, cx, cy):
    # G03 arc (counter-clockwise)
    exi = int(round(ex * 1e6))
    eyi = int(round(ey * 1e6))
    ioff = int(round((cx - sx) * 1e6))
    joff = int(round((cy - sy) * 1e6))
    sxi = int(round(sx * 1e6))
    syi = int(round(sy * 1e6))
    return f"G03X{exi:+d}Y{eyi:+d}I{ioff:+d}J{joff:+d}D01*\n"

# ---- Component placement ----
# All coordinates in mm from bottom-left origin

# Terminal block: 9 terminals along bottom, labelled A R Y B AA F L N FF
# Terminal pitch 5.08mm, starting at x=25, y=5
TERM_Y = 5.0
TERM_START_X = 28.0
TERM_PITCH = 10.5
TERMINALS = [
    ("A",  TERM_START_X + 0 * TERM_PITCH, TERM_Y),
    ("R",  TERM_START_X + 1 * TERM_PITCH, TERM_Y),
    ("Y",  TERM_START_X + 2 * TERM_PITCH, TERM_Y),
    ("B",  TERM_START_X + 3 * TERM_PITCH, TERM_Y),
    ("AA", TERM_START_X + 4 * TERM_PITCH, TERM_Y),
    ("F",  TERM_START_X + 5 * TERM_PITCH, TERM_Y),
    ("L",  TERM_START_X + 6 * TERM_PITCH, TERM_Y),
    ("N",  TERM_START_X + 7 * TERM_PITCH, TERM_Y),
    ("FF", TERM_START_X + 8 * TERM_PITCH, TERM_Y),
]

# Alcon FF-06 caps: 0.1µF/1000V blue cylindrical, ~13mm dia, 5mm lead pitch
# Top row (row 1 & 2 - upper portion of board)
CAPS = [
    # Top-left cluster (row1): positions from image
    ("C1",  14.0, 75.0),
    ("C2",  28.0, 75.0),
    ("C3",  45.0, 75.0),
    ("C4",  62.0, 75.0),
    # Right side cap
    ("C5",  88.0, 72.0),
    ("C6", 136.0, 78.0),
    # Bottom cluster
    ("C7",  14.0, 48.0),
    ("C8",  35.0, 48.0),
    ("C9",  55.0, 48.0),
    ("C10", 72.0, 48.0),
]

# MEGA 100Ω 5W wirewound resistors (brown cylindrical, ~10mm body)
RESISTORS = [
    ("R1",  21.0, 75.0),
    ("R2",  37.0, 75.0),
    ("R3",  53.0, 75.0),
    ("R4",  70.0, 78.0),
    ("R5",  95.0, 78.0),
    ("R6",  62.0, 55.0),
    ("R7",  95.0, 85.0),
    ("R8",  21.0, 48.0),
    ("R9",  44.0, 48.0),
    ("R10", 62.0, 48.0),
    ("R11",136.0, 48.0),
]

# Diodes D1-D4 (rectifier, 1N5408 or 6A10 type)
DIODES = [
    ("D1",  88.0, 42.0),
    ("D2", 100.0, 42.0),
    ("D3", 112.0, 42.0),
    ("D4", 124.0, 42.0),
]

# Fuse F1 (top right)
FUSE = [("F1", 130.0, 92.0)]

# Mounting holes (4 corners, 3mm drill)
HOLES = [
    (5.0,  5.0),
    (145.0, 5.0),
    (5.0,  95.0),
    (145.0, 95.0),
]

# ---- PCB OUTLINE (Edge Cuts) ----
def make_edge_cuts():
    s = gh("Edge Cuts Layer")
    s += aperture_circle(10, 0.1)
    s += "D10*\n"
    s += "G01*\n"
    # Rectangle board outline with corner notches
    s += move(0, 0)
    s += draw(BW, 0)
    s += draw(BW, BH)
    s += draw(0, BH)
    s += draw(0, 0)
    s += gfooter()
    return s

# ---- COPPER FRONT (F.Cu) ----
def make_fcu():
    s = gh("Front Copper F.Cu")
    # Apertures
    s += aperture_circle(11, 2.0)   # pad circle large (caps/res)
    s += aperture_circle(12, 1.6)   # pad circle medium (diodes)
    s += aperture_circle(13, 2.4)   # terminal pads
    s += aperture_circle(14, 0.3)   # trace width
    s += aperture_rect(15, 3.0, 3.0) # square pad (terminal 1)
    s += aperture_circle(16, 1.2)   # fuse pad
    
    s += "G01*\n"  # linear interpolation

    # Terminal block pads
    for i, (name, x, y) in enumerate(TERMINALS):
        s += use_ap(13 if i > 0 else 15)
        s += flash(x, y)

    # Cap pads (2 pads each, 5mm apart horizontally)
    s += use_ap(11)
    for (ref, x, y) in CAPS:
        s += flash(x - 2.5, y)
        s += flash(x + 2.5, y)

    # Resistor pads (2 pads each, 20mm apart)
    for (ref, x, y) in RESISTORS:
        s += flash(x - 10.0, y)
        s += flash(x + 10.0, y)

    # Diode pads
    s += use_ap(12)
    for (ref, x, y) in DIODES:
        s += flash(x - 4.0, y)
        s += flash(x + 4.0, y)

    # Fuse pads
    s += use_ap(16)
    for (ref, x, y) in FUSE:
        s += flash(x - 6.0, y)
        s += flash(x + 6.0, y)

    # Mounting holes (annular ring)
    s += use_ap(11)
    for (x, y) in HOLES:
        s += flash(x, y)

    # ---- TRACES ----
    s += aperture_circle(20, 0.4)   # signal trace
    s += aperture_circle(21, 0.8)   # power trace
    s += aperture_circle(22, 1.2)   # high-current trace (415VAC)
    s += aperture_circle(23, 1.6)   # high-current trace extra

    # 3-phase input R, Y, B -> resistor network top row
    # R terminal -> R1 -> C2
    s += use_ap(22)
    s += move(TERMINALS[1][1], TERMINALS[1][2])  # R terminal
    s += draw(TERMINALS[1][1], 30.0)
    s += draw(RESISTORS[0][1] - 10.0, 30.0)
    s += draw(RESISTORS[0][1] - 10.0, RESISTORS[0][2])  # R1 pin1

    s += move(RESISTORS[0][1] + 10.0, RESISTORS[0][2])  # R1 pin2
    s += draw(CAPS[0][1] - 2.5, CAPS[0][2])  # C1 pin1

    # Y terminal -> R2 -> C2
    s += move(TERMINALS[2][1], TERMINALS[2][2])  # Y terminal
    s += draw(TERMINALS[2][1], 32.0)
    s += draw(RESISTORS[1][1] - 10.0, 32.0)
    s += draw(RESISTORS[1][1] - 10.0, RESISTORS[1][2])

    s += move(RESISTORS[1][1] + 10.0, RESISTORS[1][2])
    s += draw(CAPS[1][1] - 2.5, CAPS[1][2])

    # B terminal -> R3 -> C3
    s += move(TERMINALS[3][1], TERMINALS[3][2])  # B terminal
    s += draw(TERMINALS[3][1], 34.0)
    s += draw(RESISTORS[2][1] - 10.0, 34.0)
    s += draw(RESISTORS[2][1] - 10.0, RESISTORS[2][2])

    s += move(RESISTORS[2][1] + 10.0, RESISTORS[2][2])
    s += draw(CAPS[2][1] - 2.5, CAPS[2][2])

    # Diode bridge connections D1-D4
    # D1 anode from R terminal row
    s += use_ap(21)
    s += move(TERMINALS[1][1], 36.0)
    s += draw(DIODES[0][1] - 4.0, 36.0)
    s += draw(DIODES[0][1] - 4.0, DIODES[0][2])

    # D2 from Y
    s += move(TERMINALS[2][1], 38.0)
    s += draw(DIODES[1][1] - 4.0, 38.0)
    s += draw(DIODES[1][1] - 4.0, DIODES[1][2])

    # D3 from B
    s += move(TERMINALS[3][1], 40.0)
    s += draw(DIODES[2][1] - 4.0, 40.0)
    s += draw(DIODES[2][1] - 4.0, DIODES[2][2])

    # D4 from common
    s += move(DIODES[3][1] - 4.0, DIODES[3][2])
    s += draw(DIODES[3][1] + 4.0, DIODES[3][2])

    # Diode cathode common bus -> Armature output A
    s += use_ap(22)
    s += move(DIODES[0][1] + 4.0, DIODES[0][2])
    s += draw(DIODES[3][1] + 4.0, DIODES[3][2])
    s += draw(DIODES[3][1] + 4.0, 20.0)
    s += draw(TERMINALS[0][1], 20.0)
    s += draw(TERMINALS[0][1], TERMINALS[0][2])

    # AA output
    s += move(DIODES[2][1] + 4.0, DIODES[2][2])
    s += draw(TERMINALS[4][1], 22.0)
    s += draw(TERMINALS[4][1], TERMINALS[4][2])

    # Field coil F, FF -> lower cap/resistor network
    s += use_ap(21)
    s += move(TERMINALS[5][1], TERMINALS[5][2])  # F
    s += draw(TERMINALS[5][1], 25.0)
    s += draw(CAPS[6][1] - 2.5, 25.0)
    s += draw(CAPS[6][1] - 2.5, CAPS[6][2])

    s += move(TERMINALS[8][1], TERMINALS[8][2])  # FF
    s += draw(TERMINALS[8][1], 27.0)
    s += draw(CAPS[9][1] + 2.5, 27.0)
    s += draw(CAPS[9][1] + 2.5, CAPS[9][2])

    # L N power supply for card
    s += use_ap(20)
    s += move(TERMINALS[6][1], TERMINALS[6][2])  # L
    s += draw(TERMINALS[6][1], 18.0)
    s += draw(FUSE[0][1] - 6.0, 18.0)
    s += draw(FUSE[0][1] - 6.0, FUSE[0][2])  # through fuse
    s += draw(FUSE[0][1] + 6.0, FUSE[0][2])

    s += move(TERMINALS[7][1], TERMINALS[7][2])  # N
    s += draw(TERMINALS[7][1], 15.0)
    s += draw(RESISTORS[10][1] - 10.0, 15.0)
    s += draw(RESISTORS[10][1] - 10.0, RESISTORS[10][2])

    # Cap snubber connections (caps across resistors)
    s += use_ap(20)
    for i, ((rref, rx, ry), (cref, cx, cy)) in enumerate(zip(RESISTORS[:4], CAPS[:4])):
        s += move(rx - 10.0, ry)
        s += draw(cx - 2.5, cy)
        s += move(rx + 10.0, ry)
        s += draw(cx + 2.5, cy)

    # GND plane connects through bottom caps
    s += use_ap(22)
    s += move(CAPS[0][1] + 2.5, CAPS[0][2])
    s += draw(CAPS[1][1] - 2.5, CAPS[1][2])
    s += draw(CAPS[2][1] - 2.5, CAPS[2][2])
    s += draw(CAPS[3][1] - 2.5, CAPS[3][2])

    s += gfooter()
    return s

# ---- COPPER BACK (B.Cu) ----
def make_bcu():
    s = gh("Back Copper B.Cu")
    s += aperture_circle(30, 2.0)
    s += aperture_circle(31, 1.6)
    s += aperture_circle(32, 0.8)  # trace
    s += aperture_circle(33, 1.2)  # power trace back
    s += aperture_circle(34, 2.4)

    s += "G01*\n"

    # Ground plane pour (simplified as filled rectangle pours for back copper)
    # We simulate a GND pour with wide traces forming a mesh
    s += use_ap(33)

    # Horizontal ground busses
    for y in [12.0, 22.0, 35.0, 50.0, 65.0, 80.0, 92.0]:
        s += move(3.0, y)
        s += draw(147.0, y)

    # Vertical ground trunks
    for x in [10.0, 30.0, 55.0, 80.0, 100.0, 120.0, 140.0]:
        s += move(x, 3.0)
        s += draw(x, 97.0)

    # Terminal pads on back
    s += use_ap(34)
    for (name, x, y) in TERMINALS:
        s += flash(x, y)

    # Cap back pads
    s += use_ap(30)
    for (ref, x, y) in CAPS:
        s += flash(x - 2.5, y)
        s += flash(x + 2.5, y)

    # Resistor back pads
    for (ref, x, y) in RESISTORS:
        s += flash(x - 10.0, y)
        s += flash(x + 10.0, y)

    # Diode back pads
    s += use_ap(31)
    for (ref, x, y) in DIODES:
        s += flash(x - 4.0, y)
        s += flash(x + 4.0, y)

    s += gfooter()
    return s

# ---- DRILL FILE (Excellon) ----
def make_drill():
    s = ""
    s += "M48\n"
    s += "METRIC,TZ\n"
    s += "FMAT,2\n"
    s += "T1C1.000\n"  # 1.0mm - cap/resistor leads
    s += "T2C0.800\n"  # 0.8mm - diode leads
    s += "T3C3.200\n"  # 3.2mm - mounting holes
    s += "T4C1.200\n"  # 1.2mm - terminal block
    s += "T5C0.700\n"  # 0.7mm - fuse
    s += "%\n"
    s += "G90\n"
    s += "G05\n"

    def dc(x, y):
        return f"X{int(round(x*1000)):+07d}Y{int(round(y*1000)):+07d}\n"

    # Caps T1
    s += "T1\n"
    for (ref, x, y) in CAPS:
        s += dc(x - 2.5, y)
        s += dc(x + 2.5, y)

    # Resistors T1
    for (ref, x, y) in RESISTORS:
        s += dc(x - 10.0, y)
        s += dc(x + 10.0, y)

    # Diodes T2
    s += "T2\n"
    for (ref, x, y) in DIODES:
        s += dc(x - 4.0, y)
        s += dc(x + 4.0, y)

    # Mounting holes T3
    s += "T3\n"
    for (x, y) in HOLES:
        s += dc(x, y)

    # Terminal block T4
    s += "T4\n"
    for (name, x, y) in TERMINALS:
        s += dc(x, y)

    # Fuse T5
    s += "T5\n"
    for (ref, x, y) in FUSE:
        s += dc(x - 6.0, y)
        s += dc(x + 6.0, y)

    s += "T0\n"
    s += "M30\n"
    return s

# ---- SOLDERMASK FRONT (F.Mask) ----
def make_fmask():
    s = gh("Front Soldermask F.Mask")
    s += aperture_circle(40, 2.4)
    s += aperture_circle(41, 2.0)
    s += aperture_circle(42, 1.6)
    s += aperture_circle(43, 2.8)
    s += aperture_circle(44, 1.4)
    s += aperture_rect(45, 3.4, 3.4)

    s += "G01*\n"

    for i, (name, x, y) in enumerate(TERMINALS):
        s += use_ap(45 if i == 0 else 43)
        s += flash(x, y)

    s += use_ap(41)
    for (ref, x, y) in CAPS:
        s += flash(x - 2.5, y)
        s += flash(x + 2.5, y)

    for (ref, x, y) in RESISTORS:
        s += flash(x - 10.0, y)
        s += flash(x + 10.0, y)

    s += use_ap(42)
    for (ref, x, y) in DIODES:
        s += flash(x - 4.0, y)
        s += flash(x + 4.0, y)

    s += use_ap(44)
    for (ref, x, y) in FUSE:
        s += flash(x - 6.0, y)
        s += flash(x + 6.0, y)

    s += use_ap(41)
    for (x, y) in HOLES:
        s += flash(x, y)

    s += gfooter()
    return s

# ---- SILKSCREEN FRONT (F.SilkS) ----
def make_fsilk():
    s = gh("Front Silkscreen F.SilkS")
    s += aperture_circle(50, 0.15)

    s += "G01*\n"
    s += "D50*\n"

    # Board outline marker lines
    s += move(0.5, 0.5)
    s += draw(149.5, 0.5)
    s += draw(149.5, 99.5)
    s += draw(0.5, 99.5)
    s += draw(0.5, 0.5)

    # Component outlines - caps (circle ~13mm dia -> box for silkscreen)
    for (ref, x, y) in CAPS:
        r = 6.5
        s += move(x - r, y - r)
        s += draw(x + r, y - r)
        s += draw(x + r, y + r)
        s += draw(x - r, y + r)
        s += draw(x - r, y - r)

    # Resistors (body ~10mm long, 5mm dia)
    for (ref, x, y) in RESISTORS:
        s += move(x - 9.0, y - 3.0)
        s += draw(x + 9.0, y - 3.0)
        s += draw(x + 9.0, y + 3.0)
        s += draw(x - 9.0, y + 3.0)
        s += draw(x - 9.0, y - 3.0)

    # Diodes (line + triangle symbol simplified as box)
    for (ref, x, y) in DIODES:
        s += move(x - 4.0, y - 2.5)
        s += draw(x + 4.0, y - 2.5)
        s += draw(x + 4.0, y + 2.5)
        s += draw(x - 4.0, y + 2.5)
        s += draw(x - 4.0, y - 2.5)
        # Cathode bar
        s += move(x + 2.0, y - 2.5)
        s += draw(x + 2.0, y + 2.5)

    # Terminal polarity marks
    for (name, x, y) in TERMINALS:
        s += move(x - 2.0, y + 5.0)
        s += draw(x + 2.0, y + 5.0)

    # Fuse outline
    for (ref, x, y) in FUSE:
        s += move(x - 7.0, y - 3.0)
        s += draw(x + 7.0, y - 3.0)
        s += draw(x + 7.0, y + 3.0)
        s += draw(x - 7.0, y + 3.0)
        s += draw(x - 7.0, y - 3.0)

    s += gfooter()
    return s

# ---- BOARD OUTLINE / PASTE FRONT ----
def make_fpaste():
    s = gh("Front Paste F.Paste")
    # For through-hole board, paste layer is typically empty
    s += gfooter()
    return s

# ---- WRITE ALL FILES ----
files = {
    "sodal_tech-F.Cu.gtl":   make_fcu(),
    "sodal_tech-B.Cu.gbl":   make_bcu(),
    "sodal_tech-F.Mask.gts": make_fmask(),
    "sodal_tech-B.Mask.gbs": "%" + gh("Back Mask")[1:] + gfooter(),
    "sodal_tech-F.SilkS.gto": make_fsilk(),
    "sodal_tech-B.SilkS.gbo": "%" + gh("Back Silk")[1:] + gfooter(),
    "sodal_tech-Edge.Cuts.gm1": make_edge_cuts(),
    "sodal_tech-F.Paste.gtp": make_fpaste(),
    "sodal_tech.drl":         make_drill(),
}

for fname, content in files.items():
    path = os.path.join(OUT, fname)
    with open(path, "w") as f:
        f.write(content)
    print(f"Written: {fname} ({len(content)} bytes)")

# ---- ZIP everything ----
zip_path = r"C:\Users\a1n4a\Desktop\pcb\sodal_tech_gerbers.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for fname in files:
        zf.write(os.path.join(OUT, fname), fname)

print(f"\nZIP created: {zip_path}")
print(f"Files included: {list(files.keys())}")
