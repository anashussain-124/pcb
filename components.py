# Components footprints and properties module

import math
from config import ENABLE_MOV, ENABLE_TVS

class Footprint:
    def __init__(self, name, pads, drill, pad_shape='C', pad_size=2.8, body_w=0.0, body_h=0.0):
        self.name = name
        self.pads = pads  # List of relative (dx, dy) coordinate tuples for pins
        self.drill = drill  # Drill diameter in mm
        self.pad_shape = pad_shape  # 'C' for circle, 'R' for rect, 'S' for square, 'O' for obround
        self.pad_size = pad_size  # Pad outer diameter/width in mm
        self.body_w = body_w  # Silkscreen body width
        self.body_h = body_h  # Silkscreen body height

# Footprint declarations (relative to component origin)
FOOTPRINTS = {
    "CAP_FF06": Footprint(
        name="Alcon FF-06 Capacitor",
        pads=[(-7.5, 0.0), (7.5, 0.0)],  # 15mm pitch
        drill=1.2,
        pad_shape='C',
        pad_size=3.0,
        body_w=18.0,
        body_h=13.0
    ),
    "RES_MEGA_5W": Footprint(
        name="MEGA 5W Resistor",
        pads=[(-12.5, 0.0), (12.5, 0.0)],  # 25mm pitch
        drill=1.2,
        pad_shape='C',
        pad_size=3.0,
        body_w=20.0,
        body_h=6.5
    ),
    "RES_POWER_10W": Footprint(
        name="R7 Power Resistor",
        pads=[(-15.0, 0.0), (15.0, 0.0)],  # 30mm pitch
        drill=1.4,
        pad_shape='C',
        pad_size=3.5,
        body_w=25.0,
        body_h=9.0
    ),
    "DIODE_6A": Footprint(
        name="6A10 Rectifier Diode",
        pads=[(-7.5, 0.0), (7.5, 0.0)],  # 15mm pitch
        drill=1.2,
        pad_shape='C',
        pad_size=3.0,
        body_w=10.0,
        body_h=6.0
    ),
    "FUSE_HOLDER": Footprint(
        name="5x20mm Fuse Holder",
        pads=[(-11.25, 0.0), (11.25, 0.0)],  # 22.5mm pitch
        drill=1.5,
        pad_shape='C',
        pad_size=3.5,
        body_w=25.0,
        body_h=9.0
    ),
    "MOV_14D": Footprint(
        name="MOV-14D471K Varistor",
        pads=[(-3.75, 0.0), (3.75, 0.0)],  # 7.5mm pitch
        drill=1.0,
        pad_shape='C',
        pad_size=2.4,
        body_w=16.0,
        body_h=5.0
    ),
    "TVS_AXIAL": Footprint(
        name="1.5KE TVS Diode",
        pads=[(-7.5, 0.0), (7.5, 0.0)],  # 15mm pitch
        drill=1.2,
        pad_shape='C',
        pad_size=3.0,
        body_w=10.0,
        body_h=6.0
    ),
    # Terminal block: 9 positions, 10.16mm pitch
    "TERM_BLOCK_9P": Footprint(
        name="9-Position Terminal Block",
        pads=[((i - 4) * 10.16, 0.0) for i in range(9)],  # 9 pads centered on origin
        drill=1.6,
        pad_shape='C',  # Pin 1 will be customized as square in routing/pads check
        pad_size=3.8,
        body_w=95.0,
        body_h=12.0
    )
}

# Component database: (RefDes, Type, FootprintName, PartValue)
COMPONENTS_DB = [
    # Capacitors
    ("C1", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C2", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C3", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C4", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C7", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C8", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C9", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    ("C10", "Capacitor", "CAP_FF06", "0.1uF 1000V"),
    
    # Resistors
    ("R1", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R2", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R3", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R4", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R5", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R6", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R8", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R9", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R10", "Resistor", "RES_MEGA_5W", "100R 5W"),
    ("R7", "Resistor", "RES_POWER_10W", "100R 10W"),
    
    # Diodes
    ("D1", "Diode", "DIODE_6A", "6A10"),
    ("D2", "Diode", "DIODE_6A", "6A10"),
    ("D3", "Diode", "DIODE_6A", "6A10"),
    ("D4", "Diode", "DIODE_6A", "6A10"),
    
    # Fuse
    ("F1", "Fuse", "FUSE_HOLDER", "Fuse 5x20mm 1A Fast-Blow"),
    
    # Terminal block
    ("TB1", "TerminalBlock", "TERM_BLOCK_9P", "Screw Terminals")
]

# Add optional protection devices if enabled
if ENABLE_MOV:
    COMPONENTS_DB.append(("MOV1", "Varistor", "MOV_14D", "MOV-14D471K"))
if ENABLE_TVS:
    COMPONENTS_DB.append(("TVS1", "TVS", "TVS_AXIAL", "1.5KE400CA"))

def get_footprint(name):
    return FOOTPRINTS.get(name)

def get_all_components():
    return COMPONENTS_DB
