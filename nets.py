# Nets and connectivity mapping module

from config import ENABLE_MOV, ENABLE_TVS

# Netlist dictionary: maps RefDes -> PinIndex -> NetName
# THT axial components have Pin 0 (typically left/anode) and Pin 1 (typically right/cathode).
# Terminal block TB1 has Pins 0 to 8 corresponding to [A, R, Y, B, AA, F, L, N, FF].
NETLIST = {
    # Terminal block connections
    "TB1": {
        0: "A",
        1: "R",
        2: "Y",
        3: "B",
        4: "AA",
        5: "F",
        6: "L",
        7: "N",
        8: "FF"
    },
    
    # Armature Snubbers (High-side: R, Y, B -> A)
    "R1": {0: "R", 1: "net_R1_C1"},
    "C1": {0: "net_R1_C1", 1: "A"},
    
    "R2": {0: "Y", 1: "net_R2_C2"},
    "C2": {0: "net_R2_C2", 1: "A"},
    
    "R3": {0: "B", 1: "net_R3_C3"},
    "C3": {0: "net_R3_C3", 1: "A"},
    
    # Armature Snubbers (Low-side: R, Y, B -> AA)
    "R8": {0: "R", 1: "net_R8_C7"},
    "C7": {0: "net_R8_C7", 1: "AA"},
    
    "R9": {0: "Y", 1: "net_R9_C8"},
    "C8": {0: "net_R9_C8", 1: "AA"},
    
    "R10": {0: "B", 1: "net_R10_C9"},
    "C9": {0: "net_R10_C9", 1: "AA"},
    
    # Field Rectifier Diodes (Bridge Rectifier D1-D4)
    # AC1 connects to D1 cathode, D2 anode.
    # AC2 connects to D3 cathode, D4 anode.
    # DC+ (F) connects to D2 cathode, D4 cathode.
    # DC- (FF) connects to D1 anode, D3 anode.
    # Pin 0 = Anode, Pin 1 = Cathode
    "D1": {0: "FF", 1: "AC1"},
    "D2": {0: "AC1", 1: "F"},
    "D3": {0: "FF", 1: "AC2"},
    "D4": {0: "AC2", 1: "F"},
    
    # Auxiliary AC Line In to Bridge (L -> Fuse F1 -> AC1)
    "F1": {0: "L", 1: "AC1"},
    
    # Auxiliary AC Neutral In to Bridge (N -> R7 -> AC2)
    "R7": {0: "N", 1: "AC2"},
    
    # AC Snubber across AC1 and AC2
    "R4": {0: "net_R4_C4", 1: "AC1"},
    "C4": {0: "net_R4_C4", 1: "AC2"},
    
    # Field Snubber (R6/C10 across F and FF)
    "R6": {0: "F", 1: "net_R6_C10"},
    "C10": {0: "FF", 1: "net_R6_C10"},
    
    # Field Discharge/Bleeder Resistor (R5 across F and FF)
    "R5": {0: "FF", 1: "F"}
}

# Optional protections
if ENABLE_MOV:
    # MOV across fused AC1 and AC2
    NETLIST["MOV1"] = {0: "AC1", 1: "AC2"}
    
if ENABLE_TVS:
    # TVS across DC Field outputs F and FF (Pin 0 = Anode, Pin 1 = Cathode)
    NETLIST["TVS1"] = {0: "FF", 1: "F"}

def get_net_name(ref_des, pin_idx):
    if ref_des in NETLIST and pin_idx in NETLIST[ref_des]:
        return NETLIST[ref_des][pin_idx]
    return None

def get_net_connections():
    return NETLIST
