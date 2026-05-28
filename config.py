# Configuration module for Sodal Tech PCB Generator

# Board Dimensions (in mm)
BOARD_WIDTH = 150.0
BOARD_HEIGHT = 100.0

# Trace Widths (in mm)
# 100 mil = 2.54 mm (High-current: AC mains, armature, field outputs)
WIDTH_HIGH_CURRENT = 2.54  
# 30 mil = 0.762 mm (Signal, Snubbers, Control)
WIDTH_SIGNAL = 0.762       

# Design Rules Check (DRC) Constraints (in mm)
# HV creepage clearance (min 6.0mm, preferred 8.0mm)
MIN_CREEPAGE_DISTANCE = 6.0  
# Clearance between signals in same domain
MIN_TRACE_CLEARANCE = 1.2    
# Minimum annular ring width (pad_radius - drill_radius)
MIN_ANNULAR_RING = 0.4       

# Industrial Protections Toggles
ENABLE_MOV = True
ENABLE_TVS = True

# HV Domains mapping for creepage checks
HV_DOMAINS = {
    # 3-Phase AC lines (each phase isolated from others)
    "AC_R": ["R", "net_R1_C1", "net_R8_C7"],
    "AC_Y": ["Y", "net_R2_C2", "net_R9_C8"],
    "AC_B": ["B", "net_R3_C3", "net_R10_C9"],
    
    # Armature outputs (A and AA isolated)
    "ARM_P": ["A"],
    "ARM_N": ["AA"],
    
    # Aux AC input (L and N isolated)
    "AUX_L": ["L", "AC1", "net_R4_C4"],
    "AUX_N": ["N", "AC2"],
    
    # Field outputs (F and FF isolated)
    "FIELD_P": ["F"],
    "FIELD_N": ["FF", "net_R6_C10"]
}
