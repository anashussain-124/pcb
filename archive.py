# Zip archive packing module

import os
import zipfile

def pack_archive():
    workspace = r"C:\Users\a1n4a\Desktop\pcb"
    zip_path = os.path.join(workspace, "sodal_tech_gerbers.zip")
    
    # List of files to include in the ZIP package
    files_to_pack = [
        # Gerber layers
        "sodal_tech-F.Cu.gtl",
        "sodal_tech-B.Cu.gbl",
        "sodal_tech-F.Mask.gts",
        "sodal_tech-B.Mask.gbs",
        "sodal_tech-F.SilkS.gto",
        "sodal_tech-B.SilkS.gbo",
        "sodal_tech-Edge.Cuts.gm1",
        "sodal_tech-F.Paste.gtp",
        # Drill file
        "sodal_tech.drl",
        # Previews and reports
        "pcb_visualization.svg",
        "sodal_tech_bom.csv",
        "sodal_tech_pnp.csv",
        "drc_report.txt",
        "erc_report.txt"
    ]
    
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in files_to_pack:
            src_path = os.path.join(workspace, fname)
            if os.path.exists(src_path):
                # Write file inside ZIP with its basename
                zf.write(src_path, fname)
                print(f"Packed: {fname}")
            else:
                print(f"Warning: File {fname} not found, skipping.")
                
    print(f"\nManufacturing ZIP created successfully at: {zip_path}")

if __name__ == '__main__':
    pack_archive()
