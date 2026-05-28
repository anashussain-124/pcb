# Gerber RS-274X writer module

import os
from config import BOARD_WIDTH, BOARD_HEIGHT, WIDTH_HIGH_CURRENT, WIDTH_SIGNAL
from components import get_all_components, get_footprint
from placement import get_placed_pads, get_all_placements
from routing import get_tracks

class GerberFile:
    def __init__(self, filename, comment=""):
        self.filename = filename
        self.comment = comment
        self.apertures = {}  # Map: D-code (int) -> (shape, params)
        self.aperture_map = {}  # Map: (shape, params_str) -> D-code (int)
        self.next_dcode = 10
        self.commands = []
        
    def add_comment(self, text):
        self.commands.append(f"G04 {text}*")
        
    def declare_aperture(self, shape, params):
        """Declare aperture if not exists and return its D-code."""
        # Convert params to format string
        if isinstance(params, (list, tuple)):
            params_str = ",".join(f"{p:.4f}" for p in params)
        else:
            params_str = f"{params:.4f}"
            
        key = (shape, params_str)
        if key in self.aperture_map:
            return self.aperture_map[key]
            
        dcode = self.next_dcode
        self.next_dcode += 1
        self.apertures[dcode] = (shape, params_str)
        self.aperture_map[key] = dcode
        return dcode
        
    def move(self, x, y):
        xi = int(round(x * 1e6))
        yi = int(round(y * 1e6))
        return f"G00X{xi:+d}Y{yi:+d}D02*\n"
        
    def draw(self, x, y):
        xi = int(round(x * 1e6))
        yi = int(round(y * 1e6))
        return f"G01X{xi:+d}Y{yi:+d}D01*\n"
        
    def flash(self, x, y):
        xi = int(round(x * 1e6))
        yi = int(round(y * 1e6))
        return f"X{xi:+d}Y{yi:+d}D03*\n"
        
    def use_ap(self, dcode):
        return f"D{dcode}*\n"
        
    def generate_content(self):
        s = []
        # Header
        s.append("%MOMM*%")
        s.append("%FSLAX46Y46*%")
        s.append("%LPD*%")
        if self.comment:
            s.append(f"G04 {self.comment}*")
            
        # Write aperture definitions
        for dcode, (shape, params_str) in sorted(self.apertures.items()):
            s.append(f"%ADD{dcode}{shape},{params_str}*%")
            
        # Draw tracks, pads, outline
        s.append("G01*")  # Linear interpolation mode
        s.extend(self.commands)
        
        # Footer
        s.append("M02*")
        return "\n".join(s) + "\n"

def make_edge_cuts():
    gf = GerberFile("sodal_tech-Edge.Cuts.gm1", "Edge Cuts Layer")
    dcode = gf.declare_aperture("C", 0.1)  # 0.1mm line width
    
    gf.commands.append(gf.use_ap(dcode))
    gf.commands.append(gf.move(0, 0))
    gf.commands.append(gf.draw(BOARD_WIDTH, 0))
    gf.commands.append(gf.draw(BOARD_WIDTH, BOARD_HEIGHT))
    gf.commands.append(gf.draw(0, BOARD_HEIGHT))
    gf.commands.append(gf.draw(0, 0))
    return gf.generate_content()

def make_copper(layer):
    """Generate F.Cu or B.Cu Gerber contents."""
    gf = GerberFile(f"sodal_tech-{layer}.g", f"{layer} Copper Layer")
    
    # 1. Place Pads
    for ref_des, _, fp_name, _ in get_all_components():
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
            
        for i, (x, y) in enumerate(pads):
            # Special case for TB1 pin 1: Square pad
            if ref_des == "TB1" and i == 0:
                dcode = gf.declare_aperture("R", (fp.pad_size, fp.pad_size))
            else:
                dcode = gf.declare_aperture(fp.pad_shape, fp.pad_size)
                
            gf.commands.append(gf.use_ap(dcode))
            gf.commands.append(gf.flash(x, y))
            
    # Add mounting holes pads
    m_pads = [(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]
    dcode_mh = gf.declare_aperture("C", 4.2)  # Mounting hole pad outer size
    gf.commands.append(gf.use_ap(dcode_mh))
    for (x, y) in m_pads:
        gf.commands.append(gf.flash(x, y))

    # 2. Draw tracks
    for net_name, trk_layer, width, pts in get_tracks():
        if trk_layer != layer:
            continue
        dcode = gf.declare_aperture("C", width)
        gf.commands.append(gf.use_ap(dcode))
        gf.commands.append(gf.move(pts[0][0], pts[0][1]))
        for pt in pts[1:]:
            gf.commands.append(gf.draw(pt[0], pt[1]))
            
    return gf.generate_content()

def make_mask(layer):
    """Generate Soldermask (F.Mask or B.Mask). Output includes pad expansion."""
    gf = GerberFile(f"sodal_tech-{layer}.g", f"{layer} Soldermask Layer")
    expansion = 0.2  # 0.2mm soldermask expansion
    
    for ref_des, _, fp_name, _ in get_all_components():
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
            
        for i, (x, y) in enumerate(pads):
            size = fp.pad_size + expansion
            if ref_des == "TB1" and i == 0:
                dcode = gf.declare_aperture("R", (size, size))
            else:
                dcode = gf.declare_aperture(fp.pad_shape, size)
                
            gf.commands.append(gf.use_ap(dcode))
            gf.commands.append(gf.flash(x, y))
            
    # Add mounting holes masks
    m_pads = [(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]
    dcode_mh = gf.declare_aperture("C", 4.2 + expansion)
    gf.commands.append(gf.use_ap(dcode_mh))
    for (x, y) in m_pads:
        gf.commands.append(gf.flash(x, y))
        
    return gf.generate_content()

def make_silkscreen(layer):
    """Generate Silkscreen (F.SilkS or B.SilkS). Only F.SilkS is populated."""
    gf = GerberFile(f"sodal_tech-{layer}.g", f"{layer} Silkscreen Layer")
    dcode = gf.declare_aperture("C", 0.15)  # 0.15mm line thickness
    gf.commands.append(gf.use_ap(dcode))
    
    if layer == "B.SilkS":
        return gf.generate_content()  # Empty back silkscreen
        
    # Draw board inner border
    gf.commands.append(gf.move(0.5, 0.5))
    gf.commands.append(gf.draw(BOARD_WIDTH - 0.5, 0.5))
    gf.commands.append(gf.draw(BOARD_WIDTH - 0.5, BOARD_HEIGHT - 0.5))
    gf.commands.append(gf.draw(0.5, BOARD_HEIGHT - 0.5))
    gf.commands.append(gf.draw(0.5, 0.5))
    
    # Draw component outlines
    placements = get_all_placements()
    for ref_des, _, fp_name, _ in get_all_components():
        if ref_des not in placements:
            continue
        (cx, cy), rot = placements[ref_des]
        fp = get_footprint(fp_name)
        if not fp:
            continue
            
        w, h = fp.body_w, fp.body_h
        if w == 0.0 or h == 0.0:
            continue
            
        # Get four corners of the outline box
        # Footprint is aligned horizontally relative to center, so local corners are:
        half_w, half_h = w / 2.0, h / 2.0
        corners = [
            (-half_w, -half_h),
            (half_w, -half_h),
            (half_w, half_h),
            (-half_w, half_h)
        ]
        
        # Rotate and translate corners
        from placement import rotate_pt
        corners_abs = []
        for dx, dy in corners:
            rx, ry = rotate_pt(dx, dy, rot)
            corners_abs.append((cx + rx, cy + ry))
            
        # Draw outline
        gf.commands.append(gf.move(corners_abs[0][0], corners_abs[0][1]))
        for pt in corners_abs[1:]:
            gf.commands.append(gf.draw(pt[0], pt[1]))
        gf.commands.append(gf.draw(corners_abs[0][0], corners_abs[0][1]))
        
        # Draw cathode bar for diodes
        if fp_name == "DIODE_6A":
            # Cathode is on the right (+dx). We draw a vertical line on the right side of the body
            line_pts = [(w/2.0 - 2.0, -half_h), (w/2.0 - 2.0, half_h)]
            line_abs = []
            for dx, dy in line_pts:
                rx, ry = rotate_pt(dx, dy, rot)
                line_abs.append((cx + rx, cy + ry))
            gf.commands.append(gf.move(line_abs[0][0], line_abs[0][1]))
            gf.commands.append(gf.draw(line_abs[1][0], line_abs[1][1]))
            
    return gf.generate_content()

def make_paste(layer):
    """Paste mask is empty for THT boards."""
    gf = GerberFile(f"sodal_tech-{layer}.g", f"{layer} Paste Mask")
    return gf.generate_content()
