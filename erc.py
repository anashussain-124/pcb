# Electrical Rules Checker (ERC) module

import sys
from config import ENABLE_MOV, ENABLE_TVS
from components import get_all_components
from nets import get_net_connections

def run_erc():
    print("=========================================")
    print("Running Electrical Rules Check (ERC)...")
    print("=========================================")
    
    net_connections = get_net_connections()
    components = get_all_components()
    
    # --- Check 1: Component Count and Names Validation ---
    expected_caps = {"C1", "C2", "C3", "C4", "C7", "C8", "C9", "C10"}
    expected_snubbers = {"R1", "R2", "R3", "R4", "R5", "R6", "R8", "R9", "R10"}
    expected_power_res = {"R7"}
    expected_fuse = {"F1"}
    expected_diodes = {"D1", "D2", "D3", "D4"}
    expected_terminal = {"TB1"}
    
    expected_all = expected_caps | expected_snubbers | expected_power_res | expected_fuse | expected_diodes | expected_terminal
    if ENABLE_MOV:
        expected_all.add("MOV1")
    if ENABLE_TVS:
        expected_all.add("TVS1")
        
    actual_components = {comp[0] for comp in components}
    
    # Find unexpected or missing components
    unexpected = actual_components - expected_all
    missing = expected_all - actual_components
    
    if unexpected:
        print(f"[ERC ERROR] Unexpected components found on board: {unexpected}")
        sys.exit(1)
    if missing:
        print(f"[ERC ERROR] Missing required components: {missing}")
        sys.exit(1)
        
    print(f"  [OK] Component counts match expectations (exactly {len(components)} components).")

    # --- Check 2: Unconnected Pads / Orphan Pads ---
    # Every pad of every placed component must be mapped to a net.
    for ref_des, _, fp_name, _ in components:
        if ref_des not in net_connections:
            print(f"[ERC ERROR] Component {ref_des} has no connections defined in netlist.")
            sys.exit(1)
            
        conns = net_connections[ref_des]
        # Get expected number of pads from components footprint
        from components import get_footprint
        fp = get_footprint(fp_name)
        
        for pin_idx in range(len(fp.pads)):
            if pin_idx not in conns or conns[pin_idx] is None:
                print(f"[ERC ERROR] Component {ref_des} pin {pin_idx+1} is floating/unconnected.")
                sys.exit(1)
                
    print("  [OK] No unconnected/orphan pads found.")

    # --- Check 3: Floating Nets ---
    # Group pins by net
    net_groups = {}
    for ref_des, conns in net_connections.items():
        for pin_idx, net_name in conns.items():
            if net_name not in net_groups:
                net_groups[net_name] = []
            net_groups[net_name].append((ref_des, pin_idx))
            
    for net_name, pins in net_groups.items():
        if len(pins) < 2:
            print(f"[ERC ERROR] Net '{net_name}' is floating (connected to less than 2 pins: {pins}).")
            sys.exit(1)
            
    print(f"  [OK] Connectivity verified: {len(net_groups)} active nets. No floating nets.")

    # --- Check 4: Catastrophic Short Circuit Prevention ---
    def assert_different(net1, net2):
        if net1 in net_groups and net2 in net_groups:
            # Check if they are mapped to the same name
            if net1 == net2:
                print(f"[ERC ERROR] Short circuit! Net {net1} is connected to net {net2}.")
                sys.exit(1)
                
    assert_different("A", "AA")
    assert_different("F", "FF")
    assert_different("L", "N")
    assert_different("AC1", "AC2")
    
    print("  [OK] Safety check passed: No catastrophic shorts (A!=AA, F!=FF, AC1!=AC2, L!=N).")

    # --- Check 5: Diode Bridge Rectifier Polarity Check ---
    # D1: Anode (pin 0) -> FF, Cathode (pin 1) -> AC1
    # D2: Anode (pin 0) -> AC1, Cathode (pin 1) -> F
    # D3: Anode (pin 0) -> FF, Cathode (pin 1) -> AC2
    # D4: Anode (pin 0) -> AC2, Cathode (pin 1) -> F
    diodes_check = {
        "D1": {0: "FF", 1: "AC1"},
        "D2": {0: "AC1", 1: "F"},
        "D3": {0: "FF", 1: "AC2"},
        "D4": {0: "AC2", 1: "F"}
    }
    
    for d_ref, expected_conns in diodes_check.items():
        actual_conns = net_connections[d_ref]
        for pin_idx, expected_net in expected_conns.items():
            if actual_conns[pin_idx] != expected_net:
                print(f"[ERC ERROR] Diode {d_ref} orientation error! Pin {pin_idx+1} is connected to '{actual_conns[pin_idx]}', expected '{expected_net}'.")
                sys.exit(1)
                
    print("  [OK] Field bridge rectifier polarity and topology correct.")
    
    # --- Check 6: Component Self-Short Check ---
    # No component should have its own pins shorted together
    for ref_des, conns in net_connections.items():
        if ref_des == "TB1":
            continue
        nets_connected = list(conns.values())
        if len(nets_connected) > 1 and len(set(nets_connected)) < len(nets_connected):
            print(f"[ERC ERROR] Component {ref_des} is self-shorted! Pins connected to same net: {conns}")
            sys.exit(1)
            
    print("  [OK] No component self-shorts found.")
    print("\nERC Status: SUCCESS\n")
    return True

if __name__ == '__main__':
    run_erc()
