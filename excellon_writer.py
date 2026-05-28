# Excellon drill file writer module

import os
from components import get_all_components, get_footprint
from placement import get_placed_pads

def make_drill():
    # Group coordinates by drill diameter
    # Map: drill_diameter (float) -> list of (x, y) coordinates
    drill_groups = {}
    
    # 1. Component drill holes
    for ref_des, _, fp_name, _ in get_all_components():
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
            
        drill_dia = fp.drill
        if drill_dia not in drill_groups:
            drill_groups[drill_dia] = []
            
        for pt in pads:
            drill_groups[drill_dia].append(pt)
            
    # 2. Mounting holes (diameter 3.2mm)
    mh_dia = 3.2
    if mh_dia not in drill_groups:
        drill_groups[mh_dia] = []
    m_pads = [(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]
    for pt in m_pads:
        drill_groups[mh_dia].append(pt)
        
    # Sort drill sizes to assign tool numbers consistently
    sorted_drills = sorted(drill_groups.keys())
    
    s = []
    s.append("M48")
    s.append("METRIC,LZ")
    
    # Tool definitions
    tool_map = {}
    for i, dia in enumerate(sorted_drills):
        t_num = i + 1
        tool_map[dia] = f"T{t_num}"
        s.append(f"T{t_num}C{dia:.3f}")
        
    s.append("%")
    s.append("G90")
    s.append("G05")
    
    # Drill coordinates
    for dia in sorted_drills:
        t_code = tool_map[dia]
        s.append(t_code)
        for x, y in sorted(drill_groups[dia]):
            # Using explicit decimal format for maximum parser compatibility
            s.append(f"X{x:.3f}Y{y:.3f}")
            
    s.append("T0")
    s.append("M30")
    
    return "\n".join(s) + "\n"
