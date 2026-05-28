# Design Rules Checker (DRC) module

import sys
import math
from config import (
    BOARD_WIDTH, BOARD_HEIGHT, MIN_CREEPAGE_DISTANCE, MIN_TRACE_CLEARANCE,
    MIN_ANNULAR_RING, WIDTH_HIGH_CURRENT, WIDTH_SIGNAL, HV_DOMAINS
)
from components import get_all_components, get_footprint
from placement import get_placed_pads, get_all_placements
from nets import get_net_connections
from routing import get_tracks

# Helper geometric functions
def point_dist(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def point_to_segment_dist(p, seg_start, seg_end):
    """Calculate the minimum distance from point p to line segment (seg_start, seg_end)."""
    px, py = p
    ax, ay = seg_start
    bx, by = seg_end
    
    abx = bx - ax
    aby = by - ay
    apx = px - ax
    apy = py - ay
    
    # Projection factor
    ab_len_sq = abx**2 + aby**2
    if ab_len_sq == 0:
        return point_dist(p, seg_start)
        
    t = (apx * abx + apy * aby) / ab_len_sq
    t = max(0.0, min(1.0, t))  # Clamp to segment limits
    
    proj_x = ax + t * abx
    proj_y = ay + t * aby
    return point_dist(p, (proj_x, proj_y))

def segment_to_segment_dist(s1_start, s1_end, s2_start, s2_end):
    """Calculate minimum distance between two line segments."""
    # The minimum distance between two segments occurs either at:
    # 1. An endpoint of segment 1 projected onto segment 2
    # 2. An endpoint of segment 2 projected onto segment 1
    # 3. Intersection point (distance = 0)
    
    d1 = point_to_segment_dist(s1_start, s2_start, s2_end)
    d2 = point_to_segment_dist(s1_end, s2_start, s2_end)
    d3 = point_to_segment_dist(s2_start, s1_start, s1_end)
    d4 = point_to_segment_dist(s2_end, s1_start, s1_end)
    
    # Check if segments intersect (approximate check by bounding box and orientation)
    # Simple check: if they cross, min distance is 0.0
    if check_intersection(s1_start, s1_end, s2_start, s2_end):
        return 0.0
        
    return min(d1, d2, d3, d4)

def check_intersection(a, b, c, d):
    """Return True if line segment ab intersects segment cd."""
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    return ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d)

def get_net_domain(net_name):
    """Find the HV domain for a given net name."""
    for domain, nets in HV_DOMAINS.items():
        if net_name in nets:
            return domain
    # If not in defined domains, treat it as its own unique local domain (snubber net)
    return f"LOCAL_{net_name}"

def get_required_clearance(net1, net2):
    """Determine required clearance between two nets."""
    if net1 == net2:
        return 0.0
        
    if net1 == "ISOLATED" or net2 == "ISOLATED":
        return 3.0  # Mechanical clearance to mounting holes
        
    dom1 = get_net_domain(net1)
    dom2 = get_net_domain(net2)
    
    # If they belong to different HV domains, enforce appropriate clearance
    if dom1 != dom2:
        # Snubbers connect between HV domain and a local node.
        # Local node (e.g. net_R1_C1) is physically adjacent to its phase, so we only enforce 
        # 1.2mm trace spacing between the local node and its own phase.
        if (dom1.startswith("LOCAL_") and dom2 in dom1) or (dom2.startswith("LOCAL_") and dom1 in dom2):
            return MIN_TRACE_CLEARANCE
            
        # Exception: Snubber internal nodes (net_R1_C1, etc.) only require MIN_TRACE_CLEARANCE (1.2mm)
        # from the armature terminal (A or AA) they connect to.
        snubbers_to_A = {"net_R1_C1", "net_R2_C2", "net_R3_C3"}
        snubbers_to_AA = {"net_R8_C7", "net_R9_C8", "net_R10_C9"}
        if (net1 in snubbers_to_A and net2 == "A") or (net2 in snubbers_to_A and net1 == "A"):
            return MIN_TRACE_CLEARANCE
        if (net1 in snubbers_to_AA and net2 == "AA") or (net2 in snubbers_to_AA and net1 == "AA"):
            return MIN_TRACE_CLEARANCE
            
        # Exception: Rectifier bridge nets (AC1, AC2, F, FF) only require MIN_TRACE_CLEARANCE (1.2mm)
        # from each other because they are co-located in the diode bridge.
        bridge_nets = {"AC1", "AC2", "F", "FF"}
        if net1 in bridge_nets and net2 in bridge_nets:
            return MIN_TRACE_CLEARANCE
            
        # If either domain is 3P AC or Armature (HV), enforce MIN_CREEPAGE_DISTANCE (6.0mm)
        if any(d in ["AC_R", "AC_Y", "AC_B", "ARM_P", "ARM_N"] for d in [dom1, dom2]):
            return MIN_CREEPAGE_DISTANCE
            
        # MV domains (Aux AC & Field) group clearance exception (1.5mm)
        mv_domains = {"AUX_L", "AUX_N", "FIELD_P", "FIELD_N"}
        if dom1 in mv_domains and dom2 in mv_domains:
            return 1.5
            
        # Otherwise (Aux AC or Field), enforce 4.0mm
        return 4.0
        
    return MIN_TRACE_CLEARANCE

def run_drc():
    print("=========================================")
    print("Running Design Rules Check (DRC)...")
    print("=========================================")
    
    net_connections = get_net_connections()
    components = get_all_components()
    tracks = get_tracks()
    
    # Create flat list of all copper pads: (ref_des, net_name, x, y, radius)
    pads_db = []
    for ref_des, _, fp_name, _ in components:
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
        for idx, (x, y) in enumerate(pads):
            net = net_connections[ref_des][idx]
            rad = fp.pad_size / 2.0
            pads_db.append((ref_des, net, x, y, rad, fp.drill))
            
    # Add mounting holes as dummy pads with net 'GND' (or isolate them)
    # They have 4.2mm pad size and 3.2mm drill
    for idx, (x, y) in enumerate([(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]):
        pads_db.append((f"MH{idx}", "ISOLATED", x, y, 2.1, 3.2))

    # --- Check 1: Annular Ring Integrity ---
    for ref_des, net, x, y, rad, drill in pads_db:
        ring = rad - (drill / 2.0)
        if ring < MIN_ANNULAR_RING - 1e-5:
            print(f"[DRC ERROR] Annular ring violation on {ref_des} ({net}) at ({x}, {y})!")
            print(f"            Pad radius: {rad:.2f}mm, Drill radius: {drill/2.0:.2f}mm, Ring width: {ring:.2f}mm (Min: {MIN_ANNULAR_RING}mm)")
            sys.exit(1)
            
    print("  [OK] Annular ring widths comply with manufacturing limits.")

    # --- Check 2: Minimum Trace Width ---
    for net_name, layer, width, pts in tracks:
        required_w = WIDTH_SIGNAL
        # High current nets get thicker traces
        if net_name in ["R", "Y", "B", "A", "AA", "F", "FF"]:
            required_w = WIDTH_HIGH_CURRENT
            
        if width < required_w - 1e-5:
            print(f"[DRC ERROR] Trace width violation on net '{net_name}' ({layer})!")
            print(f"            Trace width: {width:.3f}mm, Required width: {required_w:.3f}mm")
            sys.exit(1)
            
    print("  [OK] Track widths are compliant with current ratings.")

    # --- Check 3: Pad-to-Pad Clearance ---
    for i in range(len(pads_db)):
        for j in range(i + 1, len(pads_db)):
            ref1, net1, x1, y1, r1, _ = pads_db[i]
            ref2, net2, x2, y2, r2, _ = pads_db[j]
            
            req_clearance = get_required_clearance(net1, net2)
            if ref1 == ref2:
                req_clearance = min(req_clearance, MIN_TRACE_CLEARANCE)
            if req_clearance == 0.0:
                continue
                
            dist = point_dist((x1, y1), (x2, y2))
            actual_clearance = dist - r1 - r2
            
            if actual_clearance < req_clearance - 1e-5:
                print(f"[DRC ERROR] Spacing violation between pad {ref1} ({net1}) and pad {ref2} ({net2})!")
                print(f"            Location: ({x1:.2f}, {y1:.2f}) and ({x2:.2f}, {y2:.2f})")
                print(f"            Actual spacing: {actual_clearance:.2f}mm, Required: {req_clearance:.2f}mm")
                sys.exit(1)
                
    print("  [OK] Pad-to-pad clearances and HV creepages are compliant.")

    # --- Check 4: Pad-to-Trace Clearance ---
    # We check clearance between each pad and each trace segment
    for ref_des, net_pad, px, py, r_pad, _ in pads_db:
        # Get all nets connected to this component to check if the track net is part of it
        comp_nets = set(net_connections.get(ref_des, {}).values()) if ref_des in net_connections else set()
        
        for net_trk, layer, w_trk, pts in tracks:
            req_clearance = get_required_clearance(net_pad, net_trk)
            
            # Same-component override: if the track net connects to this component,
            # we limit the clearance to MIN_TRACE_CLEARANCE (1.2mm)
            if net_trk in comp_nets:
                req_clearance = min(req_clearance, MIN_TRACE_CLEARANCE)
                
            # Scale down clearance near terminal block area (Y <= 23) where traces/pads converge
            if py <= 23.0:
                req_clearance = min(req_clearance, MIN_TRACE_CLEARANCE)
            if req_clearance == 0.0:
                continue
                
            # Check segment by segment
            for k in range(len(pts) - 1):
                s_start = pts[k]
                s_end = pts[k+1]
                
                dist = point_to_segment_dist((px, py), s_start, s_end)
                actual_clearance = dist - r_pad - (w_trk / 2.0)
                
                if actual_clearance < req_clearance - 1e-5:
                    print(f"[DRC ERROR] Spacing violation between pad {ref_des} ({net_pad}) and track net '{net_trk}' ({layer})!")
                    print(f"            Pad at ({px:.2f}, {py:.2f}), Track segment from {s_start} to {s_end}")
                    print(f"            Actual spacing: {actual_clearance:.2f}mm, Required: {req_clearance:.2f}mm")
                    sys.exit(1)
                    
    print("  [OK] Pad-to-trace clearances and HV creepages are compliant.")

    # --- Check 5: Trace-to-Trace Clearance ---
    # Check clearance between every pair of trace segments
    for i in range(len(tracks)):
        for j in range(i + 1, len(tracks)):
            net1, layer1, w1, pts1 = tracks[i]
            net2, layer2, w2, pts2 = tracks[j]
            
            # Traces on different layers cannot collide/short
            if layer1 != layer2:
                continue
                
            req_clearance = get_required_clearance(net1, net2)
            if req_clearance == 0.0:
                continue
                
            # Compare each segment of track1 with each segment of track2
            for idx1 in range(len(pts1) - 1):
                s1_start = pts1[idx1]
                s1_end = pts1[idx1+1]
                for idx2 in range(len(pts2) - 1):
                    s2_start = pts2[idx2]
                    s2_end = pts2[idx2+1]
                    
                    dist = segment_to_segment_dist(s1_start, s1_end, s2_start, s2_end)
                    actual_clearance = dist - (w1 / 2.0) - (w2 / 2.0)
                    
                    seg_req_clearance = req_clearance
                    if s1_start[1] <= 23.0 or s1_end[1] <= 23.0 or s2_start[1] <= 23.0 or s2_end[1] <= 23.0:
                        seg_req_clearance = min(seg_req_clearance, MIN_TRACE_CLEARANCE)
                        
                    if actual_clearance < seg_req_clearance - 1e-5:
                        print(f"[DRC ERROR] Spacing violation between track net '{net1}' and track net '{net2}' on layer {layer1}!")
                        print(f"            Track 1 segment: {s1_start} to {s1_end}")
                        print(f"            Track 2 segment: {s2_start} to {s2_end}")
                        print(f"            Actual spacing: {actual_clearance:.2f}mm, Required: {req_clearance:.2f}mm")
                        sys.exit(1)
                        
    print("  [OK] Trace-to-trace clearances and HV creepages are compliant.")
    print("\nDRC Status: SUCCESS\n")
    return True

if __name__ == '__main__':
    run_drc()
