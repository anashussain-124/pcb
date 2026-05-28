# Component placement and layout positioning module

import math
from config import BOARD_WIDTH, BOARD_HEIGHT
from components import get_footprint, get_all_components

# Component placement configuration: (RefDes, (CenterX, CenterY), RotationDegrees)
# Note: CenterX and CenterY are in mm. Rotation is in degrees (0, 90, 180, 270)
PLACEMENT_DB = {
    # Terminal block: Centered horizontally at the bottom
    "TB1": ((75.0, 10.0), 0),
    
    # --- LEFT SIDE: Armature Snubber Section ---
    # High-side row (R1/C1, R2/C2, R3/C3) - Vertical Columns
    "R1": ((12.0, 80.0), 90),
    "C1": ((24.0, 80.0), 90),
    
    "R2": ((38.0, 80.0), 90),
    "C2": ((50.0, 80.0), 90),
    
    "R3": ((64.0, 80.0), 90),
    "C3": ((76.0, 80.0), 90),
    
    # Low-side row (R8/C7, R9/C8, R10/C9) - Vertical Columns
    "R8": ((12.0, 35.0), 90),
    "C7": ((24.0, 35.0), 90),
    
    "R9": ((38.0, 35.0), 90),
    "C8": ((50.0, 35.0), 90),
    
    "R10": ((64.0, 35.0), 90),
    "C9": ((76.0, 35.0), 90),
    
    # --- RIGHT SIDE: Field Rectifier & Auxiliary Section ---
    # AC input protection and regulation
    "F1": ((138.0, 85.0), 90),       # Vertical fuse shifted to 138
    "R7": ((105.0, 85.0), 90),       # Power resistor
    "R4": ((130.0, 80.0), 90),       # AC snubber R shifted to Y=80
    "C4": ((130.0, 50.0), 270),      # AC snubber C shifted to Y=50 and flipped to 270
    "MOV1": ((118.0, 80.0), 90),      # MOV protection shifted to 118, 80 and rotated 90 to clear AC2 track
    
    # Rectifier Diodes D1-D4
    "D1": ((99.0, 50.0), 90),
    "D2": ((106.0, 50.0), 90),
    "D3": ((113.0, 50.0), 90),
    "D4": ((120.0, 50.0), 90),
    
    # Field output protection and snubbing
    "R5": ((145.0, 50.0), 90),       # Bleeder resistor shifted to 145
    "R6": ((119.0, 28.0), 0),        # Field snubber R shifted to 119
    "C10": ((119.0, 16.0), 0),       # Field snubber C shifted to 119
    "TVS1": ((138.0, 50.0), 90)      # TVS clamp shifted to 138, 50
}

def rotate_pt(dx, dy, angle_deg):
    """Rotate relative offset (dx, dy) by angle_deg counter-clockwise."""
    rad = math.radians(angle_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    # Perform standard 2D rotation transformation
    rx = dx * cos_a - dy * sin_a
    ry = dx * sin_a + dy * cos_a
    return rx, ry

def get_placed_pads(ref_des):
    """Calculate absolute coordinates for all pads of a given component."""
    if ref_des not in PLACEMENT_DB:
        return []
    
    (cx, cy), rotation = PLACEMENT_DB[ref_des]
    
    # Find matching component from database to get footprint
    footprint_name = None
    for comp_ref, _, fp_name, _ in get_all_components():
        if comp_ref == ref_des:
            footprint_name = fp_name
            break
            
    if not footprint_name:
        return []
        
    fp = get_footprint(footprint_name)
    if not fp:
        return []
        
    pads_abs = []
    for pin_idx, (dx, dy) in enumerate(fp.pads):
        rx, ry = rotate_pt(dx, dy, rotation)
        pads_abs.append((cx + rx, cy + ry))
        
    return pads_abs

def get_component_placement(ref_des):
    return PLACEMENT_DB.get(ref_des)

def get_all_placements():
    return PLACEMENT_DB
