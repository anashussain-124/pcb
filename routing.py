# PCB trace routing module

from config import WIDTH_HIGH_CURRENT, WIDTH_SIGNAL
from placement import PLACEMENT_DB

# List of pre-routed track segments
# Format: (net_name, layer, width_mm, [(x1, y1), (x2, y2), ...])
# Layers: "F.Cu" (Top), "B.Cu" (Bottom)
TRACKS = [
    # ==========================================
    # --- LEFT SIDE: Armature & Snubbers ---
    # ==========================================
    
    # --- Net A (Armature +) on F.Cu ---
    # Horizontal bus at Y=87.5 directly connecting C1, C2, C3 pin 1
    ("A", "F.Cu", WIDTH_HIGH_CURRENT, [(24.0, 87.5), (76.0, 87.5)]),
    # Trunk going to left edge and down to A terminal (bypasses R1/R8 with 45-degree diagonal and runs at X=3.0)
    ("A", "F.Cu", WIDTH_HIGH_CURRENT, [(24.0, 87.5), (18.0, 87.5), (3.0, 72.5), (3.0, 15.0), (8.0, 10.0), (34.36, 10.0)]),

    # --- Net AA (Armature -) on F.Cu ---
    # Horizontal bus at y=57.0
    ("AA", "F.Cu", WIDTH_HIGH_CURRENT, [(24.0, 57.0), (76.0, 57.0)]),
    # Vertical drops to C7, C8, C9 pin 1 (which are at (24, 42.5), (50, 42.5), (76, 42.5))
    ("AA", "F.Cu", WIDTH_HIGH_CURRENT, [(24.0, 42.5), (24.0, 57.0)]),
    ("AA", "F.Cu", WIDTH_HIGH_CURRENT, [(50.0, 42.5), (50.0, 57.0)]),
    ("AA", "F.Cu", WIDTH_HIGH_CURRENT, [(76.0, 42.5), (76.0, 57.0)]),
    # Trunk down to AA terminal on B.Cu (runs vertically at X=85.0 to maintain 6.0mm creepage from other domains)
    ("AA", "B.Cu", WIDTH_HIGH_CURRENT, [(76.0, 42.5), (85.0, 33.5), (85.0, 20.0), (80.0, 15.0), (75.0, 15.0), (75.0, 10.0)]),

    # --- AC Phase R, Y, B on B.Cu (Bottom Layer) ---
    # Net R: TB1 pin 1 (44.52, 10) -> R1 pin 0 (12, 67.5) & R8 pin 0 (12, 22.5) (bypasses R8 pin 1 at (12, 47.5) and exits TB1 vertically to Y=15.0)
    ("R", "B.Cu", WIDTH_HIGH_CURRENT, [(44.52, 10.0), (44.52, 15.0), (22.5, 15.0), (20.0, 17.5), (12.0, 17.5), (12.0, 22.5), (6.0, 28.5), (6.0, 61.5), (12.0, 67.5)]),
    
    # Net Y: TB1 pin 2 (54.68, 10) -> R2 pin 0 (38, 67.5) & R9 pin 0 (38, 22.5) (bypasses R9 pin 1 at (38, 47.5) and exits TB1 vertically to Y=19.0)
    ("Y", "B.Cu", WIDTH_HIGH_CURRENT, [(54.68, 10.0), (54.68, 19.0), (40.5, 19.0), (38.0, 21.5), (38.0, 22.5), (34.0, 26.5), (34.0, 63.5), (38.0, 67.5)]),
    
    # Net B: TB1 pin 3 (64.84, 10) -> R3 pin 0 (64, 67.5) & R10 pin 0 (64, 22.5) (bypasses R10 pin 1 at (64, 47.5) and exits TB1 vertically to Y=15.0)
    ("B", "B.Cu", WIDTH_HIGH_CURRENT, [(64.84, 10.0), (64.84, 15.0), (64.0, 15.84), (64.0, 22.5), (60.0, 26.5), (60.0, 63.5), (64.0, 67.5)]),

    # --- Snubber Inner Series Connections on B.Cu ---
    # R1 pin 1 (12, 92.5) -> C1 pin 0 (24, 72.5)
    ("net_R1_C1", "B.Cu", WIDTH_SIGNAL, [(12.0, 92.5), (12.0, 84.5), (24.0, 72.5)]),
    # R2 pin 1 (38, 92.5) -> C2 pin 0 (50, 72.5)
    ("net_R2_C2", "B.Cu", WIDTH_SIGNAL, [(38.0, 92.5), (38.0, 84.5), (50.0, 72.5)]),
    # R3 pin 1 (64, 92.5) -> C3 pin 0 (76, 72.5)
    ("net_R3_C3", "B.Cu", WIDTH_SIGNAL, [(64.0, 92.5), (64.0, 84.5), (76.0, 72.5)]),
    
    # R8 pin 1 (12, 47.5) -> C7 pin 0 (24, 27.5)
    ("net_R8_C7", "F.Cu", WIDTH_SIGNAL, [(12.0, 47.5), (12.0, 39.5), (24.0, 27.5)]),
    # R9 pin 1 (38, 47.5) -> C8 pin 0 (50, 27.5)
    ("net_R9_C8", "F.Cu", WIDTH_SIGNAL, [(38.0, 47.5), (38.0, 39.5), (50.0, 27.5)]),
    # R10 pin 1 (64, 47.5) -> C9 pin 0 (76, 27.5)
    ("net_R10_C9", "F.Cu", WIDTH_SIGNAL, [(64.0, 47.5), (64.0, 39.5), (76.0, 27.5)]),

    # ==========================================
    # --- RIGHT SIDE: Field & Control ---
    # ==========================================
    
    # --- Net L (Aux Line) on F.Cu ---
    # TB1 Pin 6 (L at 95.32, 10) -> Fuse F1 Pin 0 (138.0, 73.75) (routed via X=98.0 to bypass snubber R6 Pin 0)
    ("L", "F.Cu", WIDTH_SIGNAL, [(95.32, 10.0), (95.32, 20.0), (97.32, 22.0), (141.5, 22.0), (141.5, 73.75), (138.0, 73.75)]),
    
    # --- Net N (Aux Neutral) on B.Cu (routed at X=93.0 to bypass D1/D2 with proper clearances)
    ("N", "B.Cu", WIDTH_SIGNAL, [(105.48, 10.0), (105.48, 11.48), (102.5, 14.46), (102.5, 70.0), (105.0, 70.0)]),
    
    # --- Net AC1 (Fused Line) on B.Cu ---
    # Fuse F1 Pin 1 (138.0, 96.25) -> D1 Cathode (99.0, 57.5) & D2 Anode (106.0, 42.5) (bypasses R7 with X=95.5 and Y=93.5)
    ("AC1", "B.Cu", WIDTH_SIGNAL, [(138.0, 96.25), (138.0, 93.5), (95.5, 93.5), (95.5, 57.5), (99.0, 57.5)]),
    ("AC1", "F.Cu", WIDTH_SIGNAL, [(99.0, 57.5), (99.0, 48.0), (106.0, 48.0), (106.0, 42.5)]),
    # Connect to AC Snubber R4 Pin 1 (130.0, 92.5)
    ("AC1", "B.Cu", WIDTH_SIGNAL, [(130.0, 92.5), (130.0, 93.5)]),
    # Connect to MOV1 Pin 0 (118.0, 76.25) (bypasses Pin 1 at X=118.0, Y=83.75)
    ("AC1", "B.Cu", WIDTH_SIGNAL, [(118.0, 76.25), (121.5, 79.75), (121.5, 93.5)]),
    
    # --- Net AC2 (Neutral via Resistor) on F.Cu ---
    # Resistor R7 Pin 1 (105.0, 100) -> D3 Cathode (113.0, 57.5) & D4 Anode (120.0, 42.5)
    ("AC2", "F.Cu", WIDTH_SIGNAL, [(105.0, 100.0), (118.0, 100.0)]),
    ("AC2", "F.Cu", WIDTH_SIGNAL, [(113.0, 100.0), (113.0, 57.5)]),
    ("AC2", "F.Cu", WIDTH_SIGNAL, [(113.0, 57.5), (113.0, 48.0), (120.0, 48.0), (120.0, 42.5)]),
    # Connect to AC Snubber C4 Pin 1 (130.0, 42.5) to D4 Anode (120.0, 42.5)
    ("AC2", "F.Cu", WIDTH_SIGNAL, [(120.0, 42.5), (130.0, 42.5)]),
    # Connect to MOV1 Pin 1 (118.0, 83.75)
    ("AC2", "F.Cu", WIDTH_SIGNAL, [(118.0, 83.75), (118.0, 100.0)]),
    
    # --- Snubber Inner Series Connection (R4/C4) on F.Cu ---
    # R4 Pin 0 (130.0, 67.5) -> C4 Pin 0 (130.0, 57.5)
    ("net_R4_C4", "F.Cu", WIDTH_SIGNAL, [(130.0, 67.5), (130.0, 57.5)]),
    
    # --- Net F (Field +) on F.Cu ---
    # DC+ common bus connecting D2 Cathode (106.0, 57.5) & D4 Cathode (120.0, 57.5) (bypasses D3 Pin 1 at 113.0)
    ("F", "B.Cu", WIDTH_HIGH_CURRENT, [(106.0, 57.5), (110.5, 62.0), (115.5, 62.0), (120.0, 57.5)]),
    # Route to F terminal (runs horizontally at Y=64.5 and vertically at X=89.0 to bypass D1 Pin 0 and maintain clearances)
    ("F", "F.Cu", WIDTH_HIGH_CURRENT, [(106.0, 57.5), (99.0, 64.5), (89.0, 64.5), (89.0, 15.0), (85.16, 11.16), (85.16, 10.0)]),
    # Connect to Bleeder Resistor R5 Pin 1 (145.0, 62.5) via TVS1 Pin 1 (138.0, 57.5) and bypass C4
    ("F", "B.Cu", WIDTH_HIGH_CURRENT, [(120.0, 57.5), (127.0, 50.5), (136.0, 50.5), (138.0, 52.5), (138.0, 57.5), (145.0, 57.5), (145.0, 62.5)]),
    # Connect to DC Snubber R6 Pin 0 (106.5, 28.0)
    ("F", "F.Cu", WIDTH_HIGH_CURRENT, [(90.0, 28.0), (106.5, 28.0)]),

    # --- Net FF (Field -) on F.Cu ---
    # DC- common bus connecting D1 Anode (99.0, 42.5) & D3 Anode (113.0, 42.5) (bypasses D2 Pin 0 at 106.0)
    ("FF", "F.Cu", WIDTH_HIGH_CURRENT, [(99.0, 42.5), (103.5, 38.0), (108.5, 38.0), (113.0, 42.5)]),
    # Route to FF terminal on B.Cu (runs vertically at X=113.0 to bypass L horizontal segment on F.Cu)
    ("FF", "B.Cu", WIDTH_HIGH_CURRENT, [(113.0, 42.5), (113.0, 12.64), (115.64, 10.0)]),
    # Connect to Bleeder Resistor R5 Pin 0 (145.0, 37.5) via TVS1 Pin 0 (138.0, 42.5) and bypass C4/MOV1
    ("FF", "B.Cu", WIDTH_HIGH_CURRENT, [(113.0, 42.5), (117.5, 38.0), (133.5, 38.0), (138.0, 42.5), (145.0, 42.5), (145.0, 37.5)]),
    # Connect to DC Snubber C10 Pin 0 (111.5, 16.0) on B.Cu
    ("FF", "B.Cu", WIDTH_HIGH_CURRENT, [(113.0, 16.0), (111.5, 16.0)]),
    
    # --- Snubber Inner Series Connection (R6/C10) on B.Cu ---
    # R6 Pin 1 (131.5, 28.0) -> C10 Pin 1 (126.5, 16.0)
    ("net_R6_C10", "B.Cu", WIDTH_SIGNAL, [(131.5, 28.0), (131.5, 21.0), (126.5, 16.0)])
]

def get_tracks():
    return TRACKS
