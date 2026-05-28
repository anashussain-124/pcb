# BOM and Pick-and-Place CSV Generator

import csv
import os
from components import get_all_components
from placement import get_all_placements

# Database of LCSC part numbers and descriptions for professional look
PART_INFO = {
    "CAP_FF06": ("Alcon FF-06 0.1uF 1000VDC/440VAC Film Cap", "C1362", "Alcon"),
    "RES_MEGA_5W": ("100R 5W Non-Inductive Metal Oxide Resistor", "C437299", "MEGA"),
    "RES_POWER_10W": ("MEGA 100R 10W Power Resistor", "C28491", "MEGA"),
    "DIODE_6A": ("6A10 6A 1000V Rectifier Diode", "C8324", "MIC"),
    "FUSE_HOLDER": ("5x20mm Fuse Holder with 1A 250V Glass Fuse", "C20689", "LITTELFUSE"),
    "MOV_14D": ("MOV-14D471K Varistor 470V 4.5kA", "C12914", "Bourns"),
    "TVS_AXIAL": ("1.5KE400CA Bidirectional TVS Diode 400V 1500W", "C26916", "LITTELFUSE"),
    "TERM_BLOCK_9P": ("9-Pos 10.16mm Screw Terminal Block", "C47910", "Phoenix Contact")
}

def generate_bom():
    components = get_all_components()
    
    # Group components by Value + Footprint
    bom_groups = {}  # Key: (Footprint, Value) -> list of RefDes
    for ref_des, comp_type, fp_name, val in components:
        key = (fp_name, val)
        if key not in bom_groups:
            bom_groups[key] = []
        bom_groups[key].append(ref_des)
        
    bom_path = r"C:\Users\a1n4a\Desktop\pcb\sodal_tech_bom.csv"
    with open(bom_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Index", "Comment/Value", "Designator", "Footprint", "Description", "LCSC Part Number", "Manufacturer", "Quantity"])
        
        for idx, ((fp_name, val), refs) in enumerate(sorted(bom_groups.items())):
            desc, lcsc, mfg = PART_INFO.get(fp_name, ("Generic Component", "N/A", "Generic"))
            designator_str = ", ".join(sorted(refs))
            writer.writerow([idx + 1, val, designator_str, fp_name, desc, lcsc, mfg, len(refs)])
            
    print(f"BOM generated: {bom_path}")

def generate_pnp():
    components = get_all_components()
    placements = get_all_placements()
    
    pnp_path = r"C:\Users\a1n4a\Desktop\pcb\sodal_tech_pnp.csv"
    with open(pnp_path, "w", newline="") as f:
        writer = csv.writer(f)
        # Standard Pick-and-Place headers
        writer.writerow(["Designator", "Mid X(mm)", "Mid Y(mm)", "Layer", "Rotation(deg)", "Comment", "Footprint"])
        
        for ref_des, comp_type, fp_name, val in components:
            if ref_des not in placements:
                continue
            (cx, cy), rot = placements[ref_des]
            # Since all components are THT, they are placed on the Top layer
            writer.writerow([ref_des, f"{cx:.3f}", f"{cy:.3f}", "Top", rot, val, fp_name])
            
    print(f"Pick-and-Place file generated: {pnp_path}")

def generate_reports():
    generate_bom()
    generate_pnp()

if __name__ == '__main__':
    generate_reports()
