# SVG PCB Visualization Generator

import os
from config import BOARD_WIDTH, BOARD_HEIGHT, WIDTH_HIGH_CURRENT, WIDTH_SIGNAL
from components import get_all_components, get_footprint
from placement import get_placed_pads, get_all_placements
from nets import get_net_connections
from routing import get_tracks

# Color coding for nets
NET_COLORS = {
    # AC Mains (Red)
    "R": "#ff3333", "Y": "#ff3333", "B": "#ff3333",
    "L": "#ff3333", "N": "#ff3333",
    "AC1": "#ff5555", "AC2": "#ff5555",
    "net_R4_C4": "#ff7777",
    
    # Armature (Yellow)
    "A": "#ffd700", "AA": "#ffd700",
    "net_R1_C1": "#ffd700", "net_R2_C2": "#ffd700", "net_R3_C3": "#ffd700",
    "net_R8_C7": "#ffd700", "net_R9_C8": "#ffd700", "net_R10_C9": "#ffd700",
    
    # DC+ (Orange)
    "F": "#ff8c00",
    
    # DC- (Blue)
    "FF": "#1e90ff",
    
    # Local Snubbers / TVS / Others (Green)
    "net_R6_C10": "#32cd32",
    "ISOLATED": "#888888"
}

def get_color(net_name):
    return NET_COLORS.get(net_name, "#ffffff")

def make_view_svg(layer, scale=6.0, offset_x=0.0):
    """Generate SVG elements for a single layer view (F.Cu or B.Cu)."""
    svg_elements = []
    
    # Helper to convert coordinates
    # SVG has Y-down origin. Gerber has Y-up origin.
    # Flip Y: svg_y = BOARD_HEIGHT - y
    def pt(x, y):
        sx = (offset_x + x) * scale
        sy = (BOARD_HEIGHT - y) * scale
        return f"{sx:.2f},{sy:.2f}"

    # Board background (dark green epoxy)
    bx = offset_x * scale
    by = 0.0
    bw = BOARD_WIDTH * scale
    bh = BOARD_HEIGHT * scale
    svg_elements.append(f'  <!-- Board Substrate -->')
    svg_elements.append(f'  <rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="#1b382b" stroke="#254d3b" stroke-width="{0.5*scale:.1f}" rx="{3.0*scale:.1f}" ry="{3.0*scale:.1f}"/>')
    
    # 1. Copper Tracks (drawn first)
    svg_elements.append(f'  <!-- {layer} Copper Tracks -->')
    tracks = get_tracks()
    for net, trk_layer, width, pts in tracks:
        if trk_layer != layer:
            continue
        color = get_color(net)
        stroke_w = width * scale
        path_data = "M " + " L ".join(pt(x, y) for x, y in pts)
        svg_elements.append(f'  <path d="{path_data}" stroke="{color}" stroke-width="{stroke_w:.2f}" fill="none" opacity="0.8" stroke-linecap="round" stroke-linejoin="round"/>')
        
    # 2. Copper Pads
    svg_elements.append(f'  <!-- {layer} Copper Pads -->')
    net_connections = get_net_connections()
    components = get_all_components()
    
    # Components pads
    for ref_des, _, fp_name, _ in components:
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
            
        for i, (x, y) in enumerate(pads):
            net = net_connections[ref_des][i]
            color = get_color(net)
            pad_r = (fp.pad_size / 2.0) * scale
            
            # Special shape for TB1 pin 1
            if ref_des == "TB1" and i == 0:
                # Square pad
                px = (offset_x + x) * scale - pad_r
                py = (BOARD_HEIGHT - y) * scale - pad_r
                sz = fp.pad_size * scale
                svg_elements.append(f'  <rect x="{px:.2f}" y="{py:.2f}" width="{sz:.2f}" height="{sz:.2f}" fill="#d4af37" stroke="{color}" stroke-width="1.5" opacity="0.95"/>')
            else:
                cx = (offset_x + x) * scale
                cy = (BOARD_HEIGHT - y) * scale
                svg_elements.append(f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{pad_r:.2f}" fill="#d4af37" stroke="{color}" stroke-width="1.5" opacity="0.95"/>')
                
    # Mounting holes pads (always circular)
    m_pads = [(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]
    for (x, y) in m_pads:
        cx = (offset_x + x) * scale
        cy = (BOARD_HEIGHT - y) * scale
        svg_elements.append(f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{(4.2/2.0)*scale:.2f}" fill="#d4af37" stroke="#888888" stroke-width="1.5" opacity="0.95"/>')

    # 3. Silkscreen Outlines and Labels (drawn on top)
    # Silkscreen is usually on the top layer, but we can overlay it on both views for clarity
    svg_elements.append(f'  <!-- {layer} Silkscreen -->')
    silk_color = "#ffffff" if layer == "F.Cu" else "#cccccc"
    placements = get_all_placements()
    
    # Outer board border
    bx_in = (offset_x + 0.5) * scale
    by_in = 0.5 * scale
    bw_in = (BOARD_WIDTH - 1.0) * scale
    bh_in = (BOARD_HEIGHT - 1.0) * scale
    svg_elements.append(f'  <rect x="{bx_in:.2f}" y="{by_in:.2f}" width="{bw_in:.2f}" height="{bh_in:.2f}" fill="none" stroke="{silk_color}" stroke-width="1" opacity="0.7"/>')
    
    for ref_des, _, fp_name, _ in components:
        if ref_des not in placements:
            continue
        (cx, cy), rot = placements[ref_des]
        fp = get_footprint(fp_name)
        if not fp:
            continue
            
        w, h = fp.body_w, fp.body_h
        if w == 0.0 or h == 0.0:
            continue
            
        # Draw outline box
        half_w, half_h = w / 2.0, h / 2.0
        corners = [
            (-half_w, -half_h),
            (half_w, -half_h),
            (half_w, half_h),
            (-half_w, half_h)
        ]
        
        from placement import rotate_pt
        corners_abs = []
        for dx, dy in corners:
            rx, ry = rotate_pt(dx, dy, rot)
            corners_abs.append((cx + rx, cy + ry))
            
        path_data = "M " + " L ".join(pt(x, y) for x, y in corners_abs) + " Z"
        svg_elements.append(f'  <path d="{path_data}" fill="none" stroke="{silk_color}" stroke-width="1.2" opacity="0.8"/>')
        
        # Diode cathode mark line
        if fp_name == "DIODE_6A":
            line_pts = [(w/2.0 - 2.0, -half_h), (w/2.0 - 2.0, half_h)]
            line_abs = []
            for dx, dy in line_pts:
                rx, ry = rotate_pt(dx, dy, rot)
                line_abs.append((cx + rx, cy + ry))
            svg_elements.append(f'  <line x1="{(offset_x+line_abs[0][0])*scale:.2f}" y1="{(BOARD_HEIGHT-line_abs[0][1])*scale:.2f}" x2="{(offset_x+line_abs[1][0])*scale:.2f}" y2="{(BOARD_HEIGHT-line_abs[1][1])*scale:.2f}" stroke="{silk_color}" stroke-width="1.5" opacity="0.9"/>')
            
        # Text label (RefDes)
        tx = (offset_x + cx) * scale
        ty = (BOARD_HEIGHT - cy) * scale + 2.0
        # Rotate text label if component is vertical
        t_rot = f' transform="rotate({-rot} {tx} {ty})"' if rot != 0 else ""
        svg_elements.append(f'  <text x="{tx:.2f}" y="{ty:.2f}" fill="{silk_color}" font-family="Arial, sans-serif" font-size="{7.5:.1f}" font-weight="bold" text-anchor="middle" opacity="0.95"{t_rot}>{ref_des}</text>')
        
    # Draw terminal pin labels along bottom
    for i in range(9):
        # TB1 pins center coordinates
        tx = (offset_x + 75.0 + (i - 4) * 10.16) * scale
        ty = (BOARD_HEIGHT - 10.0) * scale - 6.0 * scale
        names = ["A", "R", "Y", "B", "AA", "F", "L", "N", "FF"]
        svg_elements.append(f'  <text x="{tx:.2f}" y="{ty:.2f}" fill="{silk_color}" font-family="Arial, sans-serif" font-size="{7.0:.1f}" font-weight="bold" text-anchor="middle" opacity="0.9">{names[i]}</text>')

    # 4. Drill holes (drawn last as black circles)
    svg_elements.append(f'  <!-- {layer} Drill Holes -->')
    # Mounting holes
    for (x, y) in m_pads:
        cx = (offset_x + x) * scale
        cy = (BOARD_HEIGHT - y) * scale
        svg_elements.append(f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{(3.2/2.0)*scale:.2f}" fill="#000000" stroke="#cccccc" stroke-width="0.5"/>')
        
    # Component drills
    for ref_des, _, fp_name, _ in components:
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
        for (x, y) in pads:
            cx = (offset_x + x) * scale
            cy = (BOARD_HEIGHT - y) * scale
            svg_elements.append(f'  <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{(fp.drill/2.0)*scale:.2f}" fill="#000000"/>')
            
    # 5. Component Bodies (Populated Board View, only for F.Cu)
    if layer == "F.Cu":
        svg_elements.append('  <!-- ========================================== -->')
        svg_elements.append('  <!--     Populated Components Layer     -->')
        svg_elements.append('  <!-- ========================================== -->')
        
        placements = get_all_placements()
        for ref_des, comp_type, fp_name, val in components:
            if ref_des not in placements:
                continue
            (cx, cy), rot = placements[ref_des]
            fp = get_footprint(fp_name)
            if not fp:
                continue
            
            # SVG coordinates for translation
            tx = (offset_x + cx) * scale
            ty = (BOARD_HEIGHT - cy) * scale
            
            # Group translated to component center, rotated, and scaled
            svg_elements.append(f'  <g transform="translate({tx:.2f},{ty:.2f}) rotate({-rot}) scale({scale})">')
            
            if fp_name == "CAP_FF06":
                # Blue film capacitor
                svg_elements.append('    <line x1="-7.5" y1="0" x2="-6.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="7.5" y1="0" x2="6.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-6.5" y="-4.5" width="13.0" height="9.0" rx="1.5" ry="1.5" fill="url(#cap_grad)" stroke="#0d47a1" stroke-width="0.2"/>')
                svg_elements.append('    <rect x="-5.5" y="-4.5" width="1.5" height="9.0" fill="#ffffff" opacity="0.4"/>')
                svg_elements.append('    <text x="0" y="1.0" fill="#ffffff" font-family="Arial, sans-serif" font-size="2.0" font-weight="bold" text-anchor="middle" opacity="0.95">0.1µF</text>')
                
            elif fp_name == "RES_MEGA_5W":
                # Brown 5W snubber resistor
                svg_elements.append('    <line x1="-12.5" y1="0" x2="-8.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.6" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="12.5" y1="0" x2="8.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.6" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-8.0" y="-2.5" width="16.0" height="5.0" rx="1.0" ry="1.0" fill="url(#res_grad)" stroke="#5c2e0b" stroke-width="0.2"/>')
                # Stripes for 100 Ohm (Brown, Black, Brown, Gold)
                svg_elements.append('    <rect x="-5.0" y="-2.5" width="0.8" height="5.0" fill="#4e2c0e"/>')
                svg_elements.append('    <rect x="-3.0" y="-2.5" width="0.8" height="5.0" fill="#000000"/>')
                svg_elements.append('    <rect x="-1.0" y="-2.5" width="0.8" height="5.0" fill="#4e2c0e"/>')
                svg_elements.append('    <rect x="3.0" y="-2.5" width="0.8" height="5.0" fill="#ffd700"/>')
                svg_elements.append('    <text x="0" y="0.8" fill="#ffffff" font-family="Arial, sans-serif" font-size="1.8" font-weight="bold" text-anchor="middle" opacity="0.8">100E</text>')
                
            elif fp_name == "RES_POWER_10W":
                # Larger 10W Power Resistor (R7)
                svg_elements.append('    <line x1="-15.0" y1="0" x2="-11.5" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="15.0" y1="0" x2="11.5" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-11.5" y="-3.5" width="23.0" height="7.0" rx="1.0" ry="1.0" fill="url(#power_res_grad)" stroke="#4a0000" stroke-width="0.3"/>')
                svg_elements.append('    <text x="0" y="1.2" fill="#ffffff" font-family="Arial, sans-serif" font-size="2.4" font-weight="bold" text-anchor="middle">100E 10W</text>')
                
            elif fp_name == "DIODE_6A":
                # 6A Rectifier Diode (black body with silver stripe)
                svg_elements.append('    <line x1="-7.5" y1="0" x2="-5.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="7.5" y1="0" x2="5.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-5.0" y="-2.5" width="10.0" height="5.0" rx="1.0" ry="1.0" fill="url(#diode_grad)" stroke="#000000" stroke-width="0.2"/>')
                # Cathode band on the +x side (Pin 1 Cathode)
                svg_elements.append('    <rect x="3.0" y="-2.5" width="1.0" height="5.0" fill="#dddddd"/>')
                
            elif fp_name == "FUSE_HOLDER":
                # Fuse holder block and glass fuse
                svg_elements.append('    <line x1="-11.25" y1="0" x2="-10.0" y2="0" stroke="url(#lead_grad)" stroke-width="1.0" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="11.25" y1="0" x2="10.0" y2="0" stroke="url(#lead_grad)" stroke-width="1.0" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-10.0" y="-4.0" width="3.0" height="8.0" rx="0.5" ry="0.5" fill="#222222" stroke="#000000" stroke-width="0.2"/>')
                svg_elements.append('    <rect x="7.0" y="-4.0" width="3.0" height="8.0" rx="0.5" ry="0.5" fill="#222222" stroke="#000000" stroke-width="0.2"/>')
                svg_elements.append('    <rect x="-7.0" y="-2.5" width="14.0" height="5.0" fill="#ffffff" opacity="0.35" stroke="#cccccc" stroke-width="0.2"/>')
                svg_elements.append('    <rect x="-7.0" y="-2.5" width="2.5" height="5.0" fill="url(#metal_grad)"/>')
                svg_elements.append('    <rect x="4.5" y="-2.5" width="2.5" height="5.0" fill="url(#metal_grad)"/>')
                svg_elements.append('    <line x1="-4.5" y1="0" x2="4.5" y2="0" stroke="#ffd700" stroke-width="0.3"/>')
                
            elif fp_name == "MOV_14D":
                # Orange disk Varistor (MOV)
                svg_elements.append('    <line x1="-3.75" y1="0" x2="-2.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.6" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="3.75" y1="0" x2="2.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.6" stroke-linecap="round"/>')
                svg_elements.append('    <circle cx="0" cy="0" r="6.0" fill="url(#mov_grad)" stroke="#e65100" stroke-width="0.3"/>')
                svg_elements.append('    <ellipse cx="0" cy="0" rx="6.0" ry="1.5" fill="none" stroke="#e65100" stroke-width="0.2" opacity="0.5"/>')
                
            elif fp_name == "TVS_AXIAL":
                # TVS protection diode (bi-directional, double white bands)
                svg_elements.append('    <line x1="-7.5" y1="0" x2="-5.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <line x1="7.5" y1="0" x2="5.0" y2="0" stroke="url(#lead_grad)" stroke-width="0.8" stroke-linecap="round"/>')
                svg_elements.append('    <rect x="-5.0" y="-2.5" width="10.0" height="5.0" rx="1.0" ry="1.0" fill="url(#diode_grad)" stroke="#000000" stroke-width="0.2"/>')
                svg_elements.append('    <rect x="-1.5" y="-2.5" width="0.5" height="5.0" fill="#ffffff"/>')
                svg_elements.append('    <rect x="1.0" y="-2.5" width="0.5" height="5.0" fill="#ffffff"/>')
                
            elif fp_name == "TERM_BLOCK_9P":
                # 9-position Screw Terminal Block (green block with brass/steel slots)
                svg_elements.append('    <rect x="-47.5" y="-6.0" width="95.0" height="12.0" fill="url(#term_grad)" stroke="#163a24" stroke-width="0.4" rx="1.0" ry="1.0"/>')
                for i_pin in range(9):
                    cx_pin = (i_pin - 4) * 10.16
                    svg_elements.append(f'    <rect x="{cx_pin - 4.0}" y="-4.0" width="8.0" height="8.0" fill="#333333" rx="0.5" ry="0.5"/>')
                    svg_elements.append(f'    <circle cx="{cx_pin}" cy="-1.0" r="3.0" fill="url(#metal_grad)" stroke="#444444" stroke-width="0.2"/>')
                    svg_elements.append(f'    <line x1="{cx_pin - 2.0}" y1="-1.0" x2="{cx_pin + 2.0}" y2="-1.0" stroke="#222222" stroke-width="0.6"/>')
                    svg_elements.append(f'    <rect x="{cx_pin - 2.5}" y="2.5" width="5.0" height="2.5" fill="#111111" rx="0.3" ry="0.3"/>')
            
            svg_elements.append('  </g>')
            
    return "\n".join(svg_elements)

def generate_visualization():
    scale = 6.0
    # Side-by-side visualization
    total_width = (BOARD_WIDTH * 2 + 15.0) * scale  # 15mm gap between views
    total_height = BOARD_HEIGHT * scale
    
    svg = []
    svg.append(f'<svg width="{total_width:.0f}" height="{total_height:.0f}" viewBox="0 0 {total_width:.0f} {total_height:.0f}" xmlns="http://www.w3.org/2000/svg">')
    
    # Add gradients and patterns definitions
    svg.append('  <defs>')
    svg.append('    <!-- Blue film capacitor gradient -->')
    svg.append('    <linearGradient id="cap_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#4ea2e3"/>')
    svg.append('      <stop offset="30%" stop-color="#1e90ff"/>')
    svg.append('      <stop offset="70%" stop-color="#1876d2"/>')
    svg.append('      <stop offset="100%" stop-color="#0d47a1"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Resistor brown gradient -->')
    svg.append('    <linearGradient id="res_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#c68a4c"/>')
    svg.append('      <stop offset="30%" stop-color="#a0522d"/>')
    svg.append('      <stop offset="70%" stop-color="#8b4513"/>')
    svg.append('      <stop offset="100%" stop-color="#5c2e0b"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Power resistor brown gradient -->')
    svg.append('    <linearGradient id="power_res_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#e08244"/>')
    svg.append('      <stop offset="30%" stop-color="#cd5c5c"/>')
    svg.append('      <stop offset="70%" stop-color="#a52a2a"/>')
    svg.append('      <stop offset="100%" stop-color="#800000"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Diode black gradient -->')
    svg.append('    <linearGradient id="diode_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#555555"/>')
    svg.append('      <stop offset="30%" stop-color="#222222"/>')
    svg.append('      <stop offset="70%" stop-color="#111111"/>')
    svg.append('      <stop offset="100%" stop-color="#000000"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Metal lead gradient -->')
    svg.append('    <linearGradient id="lead_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#ffffff"/>')
    svg.append('      <stop offset="50%" stop-color="#cccccc"/>')
    svg.append('      <stop offset="100%" stop-color="#aaaaaa"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Terminal block green gradient -->')
    svg.append('    <linearGradient id="term_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#3c5e4d"/>')
    svg.append('      <stop offset="30%" stop-color="#2e8b57"/>')
    svg.append('      <stop offset="70%" stop-color="#225c3b"/>')
    svg.append('      <stop offset="100%" stop-color="#163a24"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- MOV orange gradient -->')
    svg.append('    <linearGradient id="mov_grad" x1="0%" y1="0%" x2="100%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#ffb74d"/>')
    svg.append('      <stop offset="50%" stop-color="#ff9800"/>')
    svg.append('      <stop offset="100%" stop-color="#f57c00"/>')
    svg.append('    </linearGradient>')
    svg.append('    <!-- Metal cap gradient -->')
    svg.append('    <linearGradient id="metal_grad" x1="0%" y1="0%" x2="0%" y2="100%">')
    svg.append('      <stop offset="0%" stop-color="#e0e0e0"/>')
    svg.append('      <stop offset="50%" stop-color="#9e9e9e"/>')
    svg.append('      <stop offset="100%" stop-color="#757575"/>')
    svg.append('    </linearGradient>')
    svg.append('  </defs>')
    
    # Add CSS style
    svg.append('  <style>')
    svg.append('    text { user-select: none; }')
    svg.append('  </style>')
    
    # 1. Top copper view (F.Cu)
    svg.append('  <!-- ========================================== -->')
    svg.append('  <!--     FRONT VIEW (TOP LAYER)         -->')
    svg.append('  <!-- ========================================== -->')
    svg.append(make_view_svg("F.Cu", scale, 0.0))
    
    # View title
    tx1 = (BOARD_WIDTH / 2.0) * scale
    ty1 = (BOARD_HEIGHT - 4.0) * scale
    svg.append(f'  <text x="{tx1:.2f}" y="{ty1:.2f}" fill="#ffffff" font-family="Arial, sans-serif" font-size="16" font-weight="bold" text-anchor="middle" opacity="0.9">TOP LAYER (F.Cu) VIEW</text>')
    
    # 2. Bottom copper view (B.Cu)
    svg.append('  <!-- ========================================== -->')
    svg.append('  <!--     BACK VIEW (BOTTOM LAYER)       -->')
    svg.append('  <!-- ========================================== -->')
    svg.append(make_view_svg("B.Cu", scale, BOARD_WIDTH + 15.0))
    
    # View title
    tx2 = (BOARD_WIDTH * 1.5 + 15.0) * scale
    ty2 = (BOARD_HEIGHT - 4.0) * scale
    svg.append(f'  <text x="{tx2:.2f}" y="{ty2:.2f}" fill="#ffffff" font-family="Arial, sans-serif" font-size="16" font-weight="bold" text-anchor="middle" opacity="0.9">BOTTOM LAYER (B.Cu) VIEW</text>')
    
    # Color Legend at the top/center
    # Let's place it in the gap area or bottom?
    # Stack views vertically if we want or just add a legend at bottom?
    # We can fit a small legend text on each view
    
    svg.append('</svg>')
    
    out_content = "\n".join(svg) + "\n"
    
    # Write to workspace
    out_path = r"C:\Users\a1n4a\Desktop\pcb\pcb_visualization.svg"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(out_content)
    print(f"SVG visualization generated: {out_path}")
    return out_content

if __name__ == '__main__':
    generate_visualization()
