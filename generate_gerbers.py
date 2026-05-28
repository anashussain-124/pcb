# Sodal Tech DC Motor Controller PCB Master Gerber Generator
# Orchestrates validation checks and fabrication file generation

import os
import sys
import io

# Import modular pipeline steps
from erc import run_erc
from drc import run_drc
from gerber_writer import (
    make_copper, make_mask, make_silkscreen, make_edge_cuts, make_paste
)
from excellon_writer import make_drill
from visualize_pcb import generate_visualization
from bom_generator import generate_reports
from archive import pack_archive

WORKSPACE = r"C:\Users\a1n4a\Desktop\pcb"

def run_pipeline():
    print("=========================================")
    # 1. Execute and capture ERC
    old_stdout = sys.stdout
    sys.stdout = erc_buffer = io.StringIO()
    try:
        run_erc()
        erc_success = True
    except Exception as e:
        sys.stdout = old_stdout
        print(f"[ERC CATASTROPHIC EXCEPTION]: {e}")
        return False
    finally:
        sys.stdout = old_stdout
        
    erc_log = erc_buffer.getvalue()
    print(erc_log)
    
    # Write ERC Report
    erc_report_path = os.path.join(WORKSPACE, "erc_report.txt")
    with open(erc_report_path, "w") as f:
        f.write(erc_log)
    print(f"ERC Report written to {erc_report_path}")
    
    # 2. Execute and capture DRC
    sys.stdout = drc_buffer = io.StringIO()
    try:
        run_drc()
        drc_success = True
    except Exception as e:
        sys.stdout = old_stdout
        print(f"[DRC CATASTROPHIC EXCEPTION]: {e}")
        return False
    finally:
        sys.stdout = old_stdout
        
    drc_log = drc_buffer.getvalue()
    print(drc_log)
    
    # Write DRC Report
    drc_report_path = os.path.join(WORKSPACE, "drc_report.txt")
    with open(drc_report_path, "w") as f:
        f.write(drc_log)
    print(f"DRC Report written to {drc_report_path}")
    
    # Check if either failed and raise error (sys.exit on failure)
    if "ERC Status: SUCCESS" not in erc_log:
        print("[PIPELINE ERROR] Electrical Rules Check (ERC) failed. Aborting export!")
        sys.exit(1)
    if "DRC Status: SUCCESS" not in drc_log:
        print("[PIPELINE ERROR] Design Rules Check (DRC) failed. Aborting export!")
        sys.exit(1)
        
    print("=========================================")
    print("All checks passed. Exporting Gerber files...")
    print("=========================================")
    
    # Gerber layer generation dictionary
    gerbers = {
        "sodal_tech-F.Cu.gtl":   make_copper("F.Cu"),
        "sodal_tech-B.Cu.gbl":   make_copper("B.Cu"),
        "sodal_tech-F.Mask.gts": make_mask("F.Mask"),
        "sodal_tech-B.Mask.gbs": make_mask("B.Mask"),
        "sodal_tech-F.SilkS.gto": make_silkscreen("F.SilkS"),
        "sodal_tech-B.SilkS.gbo": make_silkscreen("B.SilkS"),
        "sodal_tech-Edge.Cuts.gm1": make_edge_cuts(),
        "sodal_tech-F.Paste.gtp": make_paste("F.Paste"),
        "sodal_tech.drl":         make_drill()
    }
    
    # Write each file to the workspace
    for fname, content in gerbers.items():
        dest_path = os.path.join(WORKSPACE, fname)
        with open(dest_path, "w") as f:
            f.write(content)
        print(f"Exported: {fname} ({len(content)} bytes)")
        
    print("\nGenerating BOM and Pick-and-Place CSV reports...")
    generate_reports()
    
    print("\nGenerating SVG board preview...")
    generate_visualization()
    
    print("\nPackaging final manufacturing archive...")
    pack_archive()
    
    print("\n=========================================")
    print("PCB GENERATION PIPELINE COMPLETED SUCCESSFULLY")
    print("=========================================")
    return True

if __name__ == '__main__':
    run_pipeline()
